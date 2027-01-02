"""nexAgent runtime: provider catalog, background chat turns, sessions.

No workflow execution: conversations live outside the graph engine.
"""
from __future__ import annotations

import copy
import inspect
import json
import math
import re
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from .providers import (
    ChatError,
    ChatMessage,
    ProviderConfigError,
    ProviderFactory,
    ProviderUnavailableError,
    default_settings_path,
    load_providers_config,
    resolve_local,
    thinking_to_dict,
)
from .providers import resources as provider_resources
from . import context as context_usage
from . import context_projection
from . import compaction as compaction_engine
from .providers.context_window import build_context_capacity
from .images import normalize_asset
from .attachments import (
    attachment_context_text,
    attachment_factory,
    context_text_blocks,
)
from .sessions import SessionStore, agent_root
from .version import VERSION
from .ateliers import DEFAULT_ATELIER, get_atelier, list_ateliers_payload, normalize_atelier
from .tools import ToolError, ToolRegistry, build_filesystem_registry

from .sandbox import SandboxMixin
from .providers.state import ProviderStateMixin
from .tools.runner import ToolsHitlMixin
from .session_ops import SessionOpsMixin
from .turn_runner import TurnRunnerMixin
from .runtime_support import (
    MAX_MESSAGE_CHARS,
    SANDBOX_PROJECT_MARKER,
    _PROJECT_NAME,
    MAX_INPUT_CHARS,
    TURN_TTL_S,
    RELEASE_CANCEL_TIMEOUT_S,
    serialize_stats,
    context_call_record,
    validate_attachments,
    bounded_input,
)

class AgentRuntime(SandboxMixin, ProviderStateMixin, ToolsHitlMixin, SessionOpsMixin, TurnRunnerMixin):
    """Owns the provider factory cache, turn registry and session store."""

    def __init__(
        self,
        store: SessionStore | None = None,
        *,
        settings_path_fn: Callable[[], Path] | None = None,
        env: Mapping[str, str] | None = None,
        factory_kwargs: Mapping[str, Any] | None = None,
        turn_runner: Callable[..., None] | None = None,
        project_root: Path | None = None,
        compaction_caller: Callable[..., dict[str, Any]] | None = None,
        web_tool_http_post: Callable[..., dict[str, Any]] | None = None,
        web_tool_resolver: Callable[[str, int], list[Any]] | None = None,
        web_tool_adapter_factory: Any = None,
    ) -> None:
        self.store = store or SessionStore()
        self.project_root = Path(project_root) if project_root is not None else agent_root().parents[1]
        self._settings_path_fn = settings_path_fn or default_settings_path
        self._env = env
        self._factory_kwargs = dict(factory_kwargs or {})
        self._turn_runner = turn_runner
        self._compaction_caller = compaction_caller
        self._web_tool_http_post = web_tool_http_post
        self._web_tool_resolver = web_tool_resolver
        self._web_tool_adapter_factory = web_tool_adapter_factory
        self._lock = threading.RLock()
        self._factory: ProviderFactory | None = None
        self._signature: tuple[Any, ...] | None = None
        self._reload_pending = False
        self._turns: dict[str, dict[str, Any]] = {}
        self._turn_records: dict[str, dict[str, Any]] = {}
        self._cancel: dict[str, threading.Event] = {}
        self._active_local: dict[str, tuple[str, str]] = {}
        self._threads: dict[str, threading.Thread] = {}
        self._touched_local: set[tuple[str, str]] = set()
        self._approvals: dict[str, threading.Event] = {}
        self._approval_choices: dict[str, str] = {}

    # --- settings / factory ---





































    def last_assistant(self, session_id: str) -> str:
        """Return the last assistant message of a persisted session."""
        record = self.store.require(session_id)
        for item in reversed(record.get("messages", [])):
            if isinstance(item, dict) and item.get("role") == "assistant":
                return str(item.get("content") or "")
        raise ValueError("No assistant message in this session.")

    def repair_prompt(self, session_id: str, profile: str, text: str, errors: str, *,
                      source_prompt: str = "", instructions: str = "") -> str:
        """One bounded LLM repair call fed with Pydantic-style validation errors.

        Uses the same provider/model/thinking as the chat session; the repair
        exchange is not appended to the persisted conversation history.
        """
        from . import prompts

        source_prompt = bounded_input(source_prompt, "source_prompt")
        instructions = bounded_input(instructions, "instructions")
        factory = self.factory()
        record = self.store.require(session_id)
        provider_id, model_id = factory.resolve(
            provider=record.get("provider") or None, model=record.get("model") or None
        )
        spec = factory.catalog.get(provider_id)
        if resolve_local(spec, model_id):
            with self._lock:
                for pair in self._active_local.values():
                    if pair != (provider_id, model_id):
                        raise ValueError(
                            f"Un modèle local différent est déjà actif ({pair[0]}/{pair[1]})."
                        )
                self._touched_local.add((provider_id, model_id))
        chat = factory.build_session(
            f"{record['id']}-repair",
            provider=provider_id,
            model=model_id,
            system_prompt=prompts.compose_system_prompt(
                profile, instructions=instructions, source_prompt=source_prompt
            ),
            thinking=record.get("thinking") or None,
            max_history=2,
            max_tokens=2048,
        )
        factory.ensure_ready(
            [provider_id], models_by_provider={provider_id: model_id},
            allow_model_switch=True,
        )
        effective = factory.effective_model(provider_id, chat.model) if callable(
            getattr(factory, "effective_model", None)
        ) else chat.model
        if effective and effective != chat.model:
            requested_model = chat.model
            chat.model = effective
            if resolve_local(spec, effective):
                with self._lock:
                    self._touched_local.discard((provider_id, requested_model))
                    self._touched_local.add((provider_id, effective))
        parts: list[str] = []
        stream = factory.stream_fn(provider_id)(
            chat, prompts.repair_prompt_text(profile, text, errors)
        )
        try:
            for event in stream:
                if event.phase == "content":
                    parts.append(event.text)
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass
        return "".join(parts).strip()

    # --- local resources ---

    def _release_managed(self, factory: ProviderFactory, provider_id: str, spec,
                         result: dict[str, Any], model_id: str | None = None) -> str:
        """Unload managed server model(s) (keeps the server alive); explicit failures."""
        try:
            token_for = getattr(factory, "_token_for", None)
            token = token_for(spec) if callable(token_for) else None
        except ProviderConfigError:
            token = None
        runtime = factory.runtime(provider_id)
        status = "unsupported"
        detail = ""
        try:
            if spec.kind == "basalt":
                target = (model_id or "").strip()
                if target:
                    status = provider_resources.unload_basalt_model(
                        spec.chat_url, target, token, timeout=10.0)
                else:
                    loaded = provider_resources.basalt_loaded_models(
                        spec.chat_url, token=token, timeout=5.0)
                    if loaded is None:
                        # Legacy fallback when /v1/models is unavailable.
                        status = provider_resources.unload_basalt_model(
                            spec.chat_url, "", token, timeout=10.0)
                    elif not loaded:
                        status = "not loaded"
                    else:
                        outcomes: list[str] = []
                        for name in loaded:
                            try:
                                outcome = provider_resources.unload_basalt_model(
                                    spec.chat_url, name, token, timeout=10.0)
                            except ProviderConfigError as exc:
                                outcomes.append("config_error")
                                detail = str(exc)
                                continue
                            except ProviderUnavailableError as exc:
                                outcomes.append("error")
                                detail = str(exc)
                                continue
                            if outcome == "busy":
                                outcomes.append("busy")
                            elif outcome not in {"unloaded", "not loaded"}:
                                outcomes.append("config_error")
                                detail = f"statut inattendu pour {name!r} : {outcome}"
                            else:
                                outcomes.append("unloaded")
                        if "busy" in outcomes:
                            status = "busy"
                        elif "config_error" in outcomes:
                            status = "config_error"
                        elif "error" in outcomes:
                            status = "error"
                        else:
                            status = "unloaded"
            elif spec.kind == "polystrata":
                status = provider_resources.unload_polystrata_model(
                    spec.chat_url, token, timeout=10.0)
            else:
                status = "unsupported"
        except ProviderConfigError as exc:
            status = "config_error"
            detail = str(exc)
        except ProviderUnavailableError as exc:
            status = "error"
            detail = str(exc)
        except Exception as exc:
            status = "error"
            detail = str(exc)
        if status == "busy":
            return "busy"
        if status in {"config_error"}:
            errors = result.setdefault("errors", [])
            message = f"{provider_id}: {detail or 'déchargement refusé (configuration)'}"
            if message not in errors:
                errors.append(message)
            return "error"
        if status in {"unloaded", "not loaded"}:
            if provider_id not in result["unloaded_servers"]:
                result["unloaded_servers"].append(provider_id)
            return "unloaded"
        if status == "unsupported":
            # Server can't unload; stop the owned process as a fallback.
            runtime.stop()
            if provider_id not in result["stopped_servers"]:
                result["stopped_servers"].append(provider_id)
            return "stopped"
        if runtime.exited():
            runtime.stop()
            if provider_id not in result["stopped_servers"]:
                result["stopped_servers"].append(provider_id)
            return "stopped"
        # Transport/5xx: an unreachable server holds no model (nothing to free);
        # a reachable server that refused unload stays busy for a retry.
        from .providers.http import derive_url, probe_ok
        probe_url = spec.probe_url or derive_url(spec.base_url, "/health") or spec.models_url
        if probe_url and not probe_ok(probe_url, timeout=0.5):
            if provider_id not in result["unloaded_servers"]:
                result["unloaded_servers"].append(provider_id)
            return "unloaded"
        if detail:
            errors = result.setdefault("errors", [])
            message = f"{provider_id}: {detail}"
            if message not in errors:
                errors.append(message)
        return "busy"

    def release(self, provider: str | None = None, *, all: bool = False) -> dict[str, Any]:
        """Release local provider memory without killing managed servers.

        all=False (default, used on editor close and when a workflow consumes
        the prompt) releases only local (provider, model) pairs actually used
        by nexAgent: unload those Ollama models and ask managed PolyStrata /
        Basalt servers to unload their model (server stays alive and reloads
        lazily on the next request).
        all=True (explicit "Release local models" button) unloads all Ollama
        models and all managed servers' models from settings.
        Active local turns targeting the released providers are cancelled first,
        bounded, and busy providers are retried once.
        """
        result: dict[str, Any] = {
            "release_ollama": [], "unloaded_servers": [], "stopped_servers": [], "busy_servers": [],
        }
        if not all and not self._touched_local:
            return result
        factory = self._factory or self.factory()
        if all:
            targets = [
                provider_id for provider_id in factory.catalog.providers
                if provider is None or provider_id == provider
            ]
            self.cancel_active_turns(targets)

            def all_pass(only: set[str] | None = None) -> list[str]:
                busy_ids: list[str] = []
                for provider_id in targets:
                    if only is not None and provider_id not in only:
                        continue
                    spec = factory.catalog.providers[provider_id]
                    if spec.kind == "ollama-native":
                        unloaded = provider_resources.release_ollama_models(spec.base_url)
                        for name in unloaded:
                            item = f"{provider_id}:{name}"
                            if item not in result["release_ollama"]:
                                result["release_ollama"].append(item)
                    elif spec.lifecycle == "managed":
                        outcome = self._release_managed(factory, provider_id, spec, result, None)
                        if outcome == "busy" and provider_id not in busy_ids:
                            busy_ids.append(provider_id)
                return busy_ids

            busy = all_pass()
            if busy:
                self.cancel_active_turns(set(busy))
                busy = all_pass(set(busy))
            result["busy_servers"] = list(dict.fromkeys(busy))
            busy_providers = set(busy)
            if provider is None:
                self._touched_local = {
                    pair for pair in self._touched_local if pair[0] in busy_providers
                }
            else:
                self._touched_local = {
                    pair for pair in self._touched_local
                    if pair[0] != provider or pair[0] in busy_providers
                }
            return result
        targeted = sorted(
            pair for pair in self._touched_local if provider is None or pair[0] == provider
        )
        if not targeted:
            return result
        self.cancel_active_turns({pair[0] for pair in targeted})
        pending = list(targeted)
        for attempt in range(2):
            retry: list[tuple[str, str]] = []
            for provider_id, model_id in pending:
                try:
                    spec = factory.catalog.get(provider_id)
                except ProviderConfigError:
                    continue
                if spec.kind == "ollama-native":
                    if provider_resources.release_ollama_model(spec.base_url, model_id):
                        item = f"{provider_id}:{model_id}"
                        if item not in result["release_ollama"]:
                            result["release_ollama"].append(item)
                    continue
                if spec.lifecycle == "managed":
                    outcome = self._release_managed(factory, provider_id, spec, result, model_id)
                    if outcome == "busy":
                        retry.append((provider_id, model_id))
            pending = retry
            if not pending:
                break
            if attempt == 0:
                self.cancel_active_turns({pair[0] for pair in pending})
        busy_pairs = set(pending)
        if provider is None:
            self._touched_local = {
                pair for pair in self._touched_local if pair in busy_pairs or pair not in targeted
            }
        else:
            self._touched_local = {
                pair for pair in self._touched_local
                if not (pair[0] == provider and pair not in busy_pairs)
            }
        result["busy_servers"] = list(dict.fromkeys(pid for pid, _ in pending))
        return result

    def cancel_active_turns(self, provider_ids: Iterable[str]) -> None:
        """Cancel running turns for the given providers and wait for them, bounded."""
        targets = set(provider_ids)
        deadline = time.monotonic() + RELEASE_CANCEL_TIMEOUT_S
        threads: list[threading.Thread] = []
        with self._lock:
            for turn_id, turn in self._turns.items():
                if turn.get("status") not in {"running", "stopping"}:
                    continue
                if turn.get("provider") not in targets:
                    continue
                event = self._cancel.get(turn_id)
                if event is not None:
                    event.set()
                if turn.get("status") == "running":
                    turn["status"] = "stopping"
                    turn["updated_at"] = time.time()
                thread = self._threads.get(turn_id)
                if thread is not None:
                    threads.append(thread)
        for thread in threads:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            thread.join(timeout=remaining)


_DEFAULT_RUNTIME: AgentRuntime | None = None
_DEFAULT_LOCK = threading.Lock()


def default_runtime() -> AgentRuntime:
    global _DEFAULT_RUNTIME
    with _DEFAULT_LOCK:
        if _DEFAULT_RUNTIME is None:
            _DEFAULT_RUNTIME = AgentRuntime()
        return _DEFAULT_RUNTIME


def release_local_resources() -> dict[str, Any]:
    """Free nexAgent local resources before a workflow run consumes the prompt.

    When an unload is refused because a nexAgent turn still targets the
    provider, cancel those turns and retry once (bounded). If a provider stays
    busy, fail explicitly so downstream generation does not run with the model
    still holding VRAM.
    """
    runtime = _DEFAULT_RUNTIME
    if runtime is None:
        return {"release_ollama": [], "unloaded_servers": [], "stopped_servers": [], "busy_servers": []}
    result = runtime.release(all=False)
    busy = list(result.get("busy_servers") or [])
    if busy:
        runtime.cancel_active_turns(set(busy))
        result = runtime.release(all=False)
        busy = list(result.get("busy_servers") or [])
        if busy:
            raise ValueError(
                "NEX_AGENT_RELEASE_BUSY: impossible de libérer les modèles locaux "
                f"({', '.join(busy)}) avant le run — réessayer une fois le tour terminé."
            )
    return result
