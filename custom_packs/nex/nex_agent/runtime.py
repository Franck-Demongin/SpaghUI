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

MAX_MESSAGE_CHARS = 32768
SANDBOX_PROJECT_MARKER = ".nex_agent_sandbox.json"
_PROJECT_NAME = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}")
MAX_INPUT_CHARS = 65536
TURN_TTL_S = 300.0
RELEASE_CANCEL_TIMEOUT_S = 10.0


def serialize_stats(stats: Any) -> dict[str, Any] | None:
    """Normalize ChatStats into a JSON-safe dict for /poll and sessions."""
    if stats is None:
        return None
    tokens_per_s = stats.completion_tokens_per_s
    return {
        "duration_s": stats.total_s,
        "prompt_tokens": stats.prompt_tokens,
        "completion_tokens": stats.completion_tokens,
        "ttft_s": stats.ttft_s,
        "generation_s": stats.generation_s,
        "tokens_per_s": tokens_per_s if math.isfinite(tokens_per_s) else None,
        "completion_estimated": bool(getattr(stats, "completion_estimated", False)),
        "estimated_prompt_tokens": getattr(stats, "estimated_prompt_tokens", None),
    }


def context_call_record(stats: Any, *, step: int | None = None) -> dict[str, Any] | None:
    """Build one normalized per-call context record from ChatStats."""
    base = serialize_stats(stats)
    if base is None:
        return None
    return context_usage.build_context_call(
        provider_prompt_tokens=base.get("prompt_tokens"),
        estimated_prompt_tokens=base.get("estimated_prompt_tokens"),
        completion_tokens=base.get("completion_tokens"),
        completion_estimated=bool(base.get("completion_estimated")),
        duration_s=base.get("duration_s"),
        ttft_s=base.get("ttft_s"),
        generation_s=base.get("generation_s"),
        tokens_per_s=base.get("tokens_per_s"),
        step=step,
    )


def validate_attachments(value: Any) -> list[dict[str, Any]]:
    """Validate chat attachment descriptors (images or text files, max 4)."""
    return attachment_factory().validate_all(value)


def bounded_input(value: Any, name: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string.")
    if len(value) > MAX_INPUT_CHARS:
        raise ValueError(f"{name} is limited to {MAX_INPUT_CHARS} characters.")
    return value


class AgentRuntime:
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

    def settings_path(self) -> Path:
        return Path(self._settings_path_fn())

    @property
    def settings_reload_pending(self) -> bool:
        return self._reload_pending

    @staticmethod
    def _signature_for(path: Path, catalog: ProviderCatalog | None = None) -> tuple[Any, ...]:
        try:
            stat = path.stat()
            base: tuple[Any, ...] = (str(path), stat.st_mtime_ns, stat.st_size)
        except OSError:
            base = (str(path), None, None)
        if catalog is None:
            return base
        parts: list[Any] = [base]
        try:
            from .providers.resources import basalt_config_paths
        except Exception:
            return base
        for provider_id, spec in sorted(catalog.providers.items()):
            if spec.kind != "basalt":
                continue
            entries: list[tuple[str, int | None, int | None]] = []
            for config_path in basalt_config_paths(spec):
                try:
                    config_stat = config_path.stat()
                    entries.append((str(config_path), config_stat.st_mtime_ns, config_stat.st_size))
                except OSError:
                    entries.append((str(config_path), None, None))
            parts.append((provider_id, tuple(entries)))
        return tuple(parts)

    def _has_active_turns(self) -> bool:
        return any(
            isinstance(turn, dict)
            and turn.get("status") in {"running", "stopping", "awaiting_confirmation"}
            for turn in self._turns.values()
        )

    def factory(self) -> ProviderFactory:
        path = self.settings_path()
        with self._lock:
            current_catalog = self._factory.catalog if self._factory is not None else None
            signature = self._signature_for(path, current_catalog)
            if self._factory is not None and self._signature == signature:
                return self._factory
            # Validate/load before touching the live factory or its server processes.
            catalog = load_providers_config(path)
            new_signature = self._signature_for(path, catalog)
            if self._factory is not None and self._has_active_turns():
                # Never kill a managed server while a turn still uses the old factory.
                self._reload_pending = True
                return self._factory
            old = self._factory
            kwargs: dict[str, Any] = {
                "default_model": "",
                "require_api_keys": True,
                "env": self._env,
                "probe_thinking_enabled": False,
            }
            kwargs.update(self._factory_kwargs)
            factory = ProviderFactory(catalog, **kwargs)
            if old is not None:
                old.stop()
            self._factory = factory
            self._signature = new_signature
            self._reload_pending = False
            return factory

    def web_tools_payload(self, *, adapter_factory: Any = None) -> dict[str, Any]:
        """Read-only web tool provider status (isolated from LLM providers)."""
        from .web_tools import build_web_tools_payload

        path = self._settings_path_fn()
        env = self._env if self._env is not None else None
        factory = adapter_factory or self._web_tool_adapter_factory
        if factory is None:
            from .web_tools import default_adapter_factory
            factory = default_adapter_factory(http_post=self._web_tool_http_post)
        return build_web_tools_payload(path=path, env=env, adapter_factory=factory)

    def providers_payload(self, *, provider: str | None = None,
                          refresh: bool = False) -> dict[str, Any]:
        path = self.settings_path()
        factory = self.factory()
        catalog = factory.catalog
        if refresh:
            invalidator = getattr(factory, "invalidate_inventory", None)
            if callable(invalidator):
                invalidator(provider)
        items: list[dict[str, Any]] = []
        for provider_id in sorted(catalog.providers):
            spec = catalog.get(provider_id)
            entry: dict[str, Any] = {
                "id": provider_id,
                "is_default": provider_id == catalog.default,
                "kind": spec.kind,
                "lifecycle": spec.lifecycle,
                "local": spec.local,
                "default_model": spec.default_model,
                "session_header": spec.session_header,
                "key_required": bool(spec.lifecycle == "remote" and spec.api_key_env),
                "api_key_env": spec.api_key_env,
                "key_present": factory.token_present(provider_id),
                "models": [],
                "error": None,
                "error_kind": None,
                "inventory_state": "ok",
                "warning": None,
                "degraded": False,
            }
            try:
                result = factory.inventory_models(provider_id)
            except ProviderConfigError as exc:
                entry["error"] = str(exc)
                entry["error_kind"] = "key_missing" if "clé API absente" in str(exc) else "config"
                entry["inventory_state"] = "error"
            except Exception as exc:  # inventory must not break the whole catalogue
                entry["error"] = str(exc)
                entry["error_kind"] = "unavailable"
                entry["inventory_state"] = "error"
            else:
                if result.error is not None:
                    entry["error"] = result.error.message
                    entry["error_kind"] = result.error.kind
                    entry["inventory_state"] = "error"
                else:
                    entry["warning"] = result.warning
                    entry["degraded"] = bool(result.degraded or result.warning)
                    entry["models"] = [
                        descriptor.as_dict()
                        for descriptor in result.models
                        if descriptor.eligible_agent
                    ]
                    if result.degraded or result.warning:
                        entry["inventory_state"] = "degraded"
                    elif entry["models"]:
                        entry["inventory_state"] = "ok"
                    else:
                        entry["inventory_state"] = "empty"
            items.append(entry)
        payload = {
            "version": VERSION,
            "settings_path": str(path),
            "settings_reload_pending": bool(self._reload_pending),
            "default_provider": catalog.default,
            "providers": items,
            "prompt_profiles": [],
            "ateliers": list_ateliers_payload(),
        }
        try:
            from .prompts import profiles_payload
            payload["prompt_profiles"] = profiles_payload()
        except ImportError:
            pass
        return payload

    # --- sessions ---

    def list_sessions(self, atelier: str | None = None) -> list[dict[str, Any]]:
        if atelier is not None:
            atelier = normalize_atelier(atelier)
        return self.store.list(atelier)

    def list_sessions_page(self, atelier: str | None = None, *, query: str = "",
                           limit: int | None = None, offset: int = 0) -> dict[str, Any]:
        if atelier is not None:
            atelier = normalize_atelier(atelier)
        return self.store.list_page(
            atelier, query=query, limit=limit, offset=offset,
        )

    def new_session(self, *, provider: str = "", model: str = "",
                    thinking: str = "", prompt_profile: str = "text",
                    atelier: str = DEFAULT_ATELIER,
                    title: str = "") -> dict[str, Any]:
        atelier = normalize_atelier(atelier)
        config = self._validate_session_config(
            {}, provider=provider, model=model, thinking=thinking,
            prompt_profile=prompt_profile, factory=self.factory(),
        )
        return self.store.new_session(
            provider=config["provider"], model=config["model"],
            thinking=config["thinking"], prompt_profile=config["prompt_profile"],
            atelier=atelier, title=title,
        )

    def get_session(self, session_id: str, atelier: str | None = None) -> dict[str, Any]:
        if atelier is not None:
            atelier = normalize_atelier(atelier)
        record = self.store.require(session_id, atelier)
        if atelier is not None and record.get("atelier", DEFAULT_ATELIER) != atelier:
            raise ValueError("Session belongs to another atelier.")
        return record

    @staticmethod
    def _validate_session_config(record: dict[str, Any], *, provider: Any = None,
                                  model: Any = None, thinking: Any = None,
                                  prompt_profile: Any = None,
                                  factory: ProviderFactory) -> dict[str, str]:
        """Validate and return the next session config values (None keeps current)."""
        for name, value in (("provider", provider), ("model", model),
                            ("thinking", thinking), ("prompt_profile", prompt_profile)):
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{name} must be a string.")
        provider_value = (record.get("provider") or "") if provider is None else str(provider).strip()
        model_value = (record.get("model") or "") if model is None else str(model).strip()
        provider_id, model_id = factory.resolve(
            provider=provider_value or None, model=model_value or None,
        )
        validator = getattr(factory, "validate_model", None)
        if callable(validator):
            descriptor = validator(provider_id, model_id)
            if descriptor is not None:
                model_id = descriptor.id
        thinking_value = (record.get("thinking") or "") if thinking is None else str(thinking).strip()
        if thinking_value:
            decision_for = getattr(factory, "thinking_decision_for", None)
            if callable(decision_for):
                decision = decision_for(provider_id, model_id, thinking=thinking_value)
                if decision.applied is None:
                    raise ValueError(
                        f"thinking {thinking_value!r} n'est pas supporté par {provider_id}/{model_id}"
                    )
                thinking_value = decision.applied
        profile_value = ((record.get("prompt_profile") or "text")
                         if prompt_profile is None else (str(prompt_profile).strip() or "text"))
        from . import prompts
        prompts.get_profile(profile_value)
        return {
            "provider": provider_id,
            "model": model_id,
            "thinking": thinking_value,
            "prompt_profile": profile_value,
        }

    def edit_user_message(
        self,
        session_id: str,
        entry_id: str,
        message: Any,
        *,
        atelier: str | None = None,
    ) -> dict[str, Any]:
        """Truncate from a user message, persist the edited replacement and start a turn."""
        atelier_id = normalize_atelier(atelier) if atelier is not None else DEFAULT_ATELIER
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message is required.")
        if len(message) > MAX_MESSAGE_CHARS:
            raise ValueError(f"Message is limited to {MAX_MESSAGE_CHARS} characters.")
        if not session_id:
            raise ValueError("A session_id is required; create a session first.")
        if not isinstance(entry_id, str) or not entry_id:
            raise ValueError("entry_id is required.")
        with self._lock:
            for turn in self._turns.values():
                if (turn.get("session_id") == session_id
                        and turn.get("status") in {"running", "stopping", "awaiting_confirmation"}):
                    raise ValueError("Cannot edit a session message while a turn is active.")
        record = self.store.require(session_id, atelier_id)
        if record.get("atelier", DEFAULT_ATELIER) != atelier_id:
            raise ValueError("Session belongs to another atelier.")
        entries = record.get("entries") or []
        index = next((
            i for i, entry in enumerate(entries)
            if isinstance(entry, dict) and entry.get("id") == entry_id
        ), None)
        if index is None:
            raise ValueError("User message not found in this session.")
        target = entries[index]
        if not isinstance(target, dict) or target.get("type") == "compaction" or target.get("role") != "user":
            raise ValueError("Only user messages can be edited.")
        attachments = copy.deepcopy(target.get("attachments") or [])
        factory = self.factory()
        provider_id, model_id = factory.resolve(
            provider=record.get("provider") or None, model=record.get("model") or None,
        )
        validator = getattr(factory, "validate_model", None)
        if callable(validator):
            validator(provider_id, model_id)
        capable = getattr(factory, "vision_capable", None)
        vision_capable_flag = bool(capable(provider_id, model_id)) if callable(capable) else True
        adapted = attachment_factory().adapt_all(attachments)
        if any(item.kind == "image" for item in adapted) and not vision_capable_flag:
            raise ValueError(
                f"Model {provider_id}/{model_id} does not support vision; "
                "select a vision-capable model or remove the images."
            )
        original = copy.deepcopy(record)
        trunc = self.store.truncate_from_entry(record, entry_id)
        new_entry_id = self.store.append_message(
            record, "user", message, attachments=attachments,
        )
        self.store.append_audit(record, {
            "kind": "edit_message",
            "atelier": atelier_id,
            "entry_id": entry_id,
            "removed_entries": trunc["removed"],
        })
        saved = self.store.save(record)
        session_payload = copy.deepcopy(saved)
        try:
            turn = self.start_turn(
                session_id, message, atelier=atelier_id,
                attachments=attachments, _existing_user_entry_id=new_entry_id,
            )
        except Exception:
            self.store.save(original)
            raise
        return {"session": session_payload, "turn": turn}

    def update_session_config(self, session_id: str, *, atelier: str | None = None,
                              provider: Any = None, model: Any = None,
                              thinking: Any = None,
                              prompt_profile: Any = None) -> dict[str, Any]:
        """Persist one session's execution config immediately (owner atelier only)."""
        atelier_id = normalize_atelier(atelier)
        with self._lock:
            record = self.store.require(session_id, atelier_id)
            if record.get("atelier", DEFAULT_ATELIER) != atelier_id:
                raise ValueError("Session belongs to another atelier.")
            for turn in self._turns.values():
                if (turn.get("session_id") == session_id
                        and turn.get("atelier", DEFAULT_ATELIER) == atelier_id
                        and turn.get("status") in {"running", "stopping", "awaiting_confirmation"}):
                    raise ValueError("Cannot change session configuration while a turn is active.")
            config = self._validate_session_config(
                record, provider=provider, model=model, thinking=thinking,
                prompt_profile=prompt_profile, factory=self.factory(),
            )
            record.update(config)
            return self.store.save(record)

    def rename_session(self, session_id: str, title: Any, *,
                       atelier: str | None = None) -> dict[str, Any]:
        """Persist a session title (owner atelier only, no active turn)."""
        atelier_id = normalize_atelier(atelier)
        from .sessions import normalize_title

        clean = normalize_title(title, allow_empty=False)
        with self._lock:
            record = self.store.require(session_id, atelier_id)
            if record.get("atelier", DEFAULT_ATELIER) != atelier_id:
                raise ValueError("Session belongs to another atelier.")
            for turn in self._turns.values():
                if (turn.get("session_id") == session_id
                        and turn.get("atelier", DEFAULT_ATELIER) == atelier_id
                        and turn.get("status") in {"running", "stopping", "awaiting_confirmation"}):
                    raise ValueError("Cannot rename a session while a turn is active.")
            record["title"] = clean
            return self.store.save(record)

    def reset_session(self, session_id: str, atelier: str | None = None) -> dict[str, Any]:
        if atelier is not None:
            atelier = normalize_atelier(atelier)
        return self.store.reset(session_id, atelier)

    def delete_session(self, session_id: str, atelier: str | None = None) -> bool:
        with self._lock:
            for turn in self._turns.values():
                if (turn.get("session_id") == session_id
                        and turn.get("status") in {"running", "stopping", "awaiting_confirmation"}):
                    raise ValueError("Cannot delete a session while a turn is active.")
        return self.store.delete(session_id, atelier)

    # --- tools / approvals ---

    def sandbox_root(self) -> Path:
        """Common sandbox pack root: data/custom_nodes/nex_agent_sandbox."""
        return (self.project_root / "data" / "custom_nodes" / "nex_agent_sandbox").resolve()

    def _is_sandbox_path(self, path: Path | None) -> bool:
        if path is None:
            return False
        resolved = Path(path).resolve(strict=False)
        return resolved.is_relative_to(self.sandbox_root())

    def list_sandbox_projects(self) -> list[dict[str, Any]]:
        root = self.sandbox_root()
        if not root.is_dir():
            return []
        reserved = {"web", "tests", "__pycache__"}
        projects: list[dict[str, Any]] = []
        for child in sorted(root.iterdir(), key=lambda item: item.name.lower()):
            if (child.name in reserved or child.name.startswith(".")
                    or not _PROJECT_NAME.fullmatch(child.name)
                    or child.is_symlink() or not child.is_dir()):
                continue
            projects.append({
                "name": child.name,
                "has_init": (child / "__init__.py").is_file(),
                "has_web": (root / "web" / child.name).is_dir(),
            })
        return projects

    def _project_dir(self, project: object) -> Path:
        name = str(project or "").strip()
        if not _PROJECT_NAME.fullmatch(name) or name in {"web", "tests", "__pycache__"} or name.startswith("."):
            raise ValueError("Invalid sandbox project name.")
        root = self.sandbox_root()
        folder = root / name
        if folder.is_symlink() or not folder.is_dir() or not folder.resolve().is_relative_to(root):
            raise ValueError(f"Unknown sandbox project: {name}.")
        return folder.resolve()

    def _project_web_dir(self, project: object, *, create: bool = False) -> Path:
        root = self.sandbox_root()
        name = str(project or "").strip()
        if not _PROJECT_NAME.fullmatch(name):
            raise ValueError("Invalid sandbox project name.")
        folder = root / "web" / name
        if folder.is_symlink() or not folder.resolve(strict=False).is_relative_to(root / "web"):
            raise ValueError("Invalid sandbox web directory.")
        if create:
            folder.mkdir(parents=True, exist_ok=True)
        return folder.resolve()

    @staticmethod
    def _tree_entries(current: Path, base: Path, *, prefix: str = "", skip: set[str] | None = None,
                     limit: int = 500) -> list[dict[str, Any]]:
        skip = skip or set()
        entries: list[dict[str, Any]] = []
        try:
            children = sorted(current.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
        except OSError:
            return entries
        for child in children:
            if child.name in skip or child.name.startswith(".") or child.is_symlink():
                continue
            try:
                resolved = child.resolve(strict=False)
            except (OSError, RuntimeError):
                continue
            if not resolved.is_relative_to(base):
                continue
            rel = resolved.relative_to(base).as_posix()
            item_path = f"{prefix}/{rel}" if prefix else rel
            if child.is_dir():
                entries.append({"name": child.name, "path": item_path, "type": "dir", "size": 0})
            else:
                try:
                    size = child.stat().st_size
                except OSError:
                    size = 0
                entries.append({"name": child.name, "path": item_path, "type": "file", "size": size})
            if len(entries) >= limit:
                break
        return entries

    def sandbox_project_tree(self, project: object, raw_path: object = "", *, limit: int = 500) -> dict[str, Any]:
        name = str(project or "").strip()
        root = self._project_dir(name)
        web_root = self._project_web_dir(name)
        text = str(raw_path or "").strip().replace("\\", "/").strip("/")
        if "\x00" in text or ".." in Path(text).parts:
            raise ValueError("Invalid project path.")
        if text == "web" or text.startswith("web/"):
            base = web_root
            sub = text[3:].strip("/") if text.startswith("web/") else ""
        else:
            base = root
            sub = text
        current = (base / sub).resolve(strict=False) if sub else base
        if not current.is_relative_to(base):
            raise ValueError("Path escapes the sandbox project.")
        if not current.is_dir():
            raise ValueError("Project path is not a directory.")
        depth = len(text.split("/")) if text else 0
        if text.startswith("web"):
            rel_display = text
            prefix = text
        else:
            rel_display = current.relative_to(root).as_posix() if sub else ""
            prefix = rel_display
        skip = {SANDBOX_PROJECT_MARKER, "__pycache__"}
        entries = self._tree_entries(current, base, prefix=prefix, skip=skip, limit=limit)
        if not text and web_root.is_dir():
            entries.insert(0, {"name": "web", "path": "web", "type": "dir", "size": 0})
        return {"project": name, "path": rel_display, "depth": depth, "entries": entries}

    def sandbox_project_read(self, project: object, raw_path: object, *, max_bytes: int = 200_000) -> dict[str, Any]:
        name = str(project or "").strip()
        root = self._project_dir(name)
        web_root = self._project_web_dir(name)
        text = str(raw_path or "").strip().replace("\\", "/").strip("/")
        if not text or "\x00" in text or ".." in Path(text).parts:
            raise ValueError("Invalid project file path.")
        if text.startswith("web/"):
            base = web_root
            sub = text[4:]
        else:
            base = root
            sub = text
        try:
            path = (base / sub).resolve(strict=False)
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError(f"Invalid project file path: {exc}") from exc
        if not path.is_relative_to(base):
            raise ValueError("Path escapes the sandbox project.")
        if not path.is_file():
            raise ValueError("Project file not found.")
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot read project file: {exc}") from exc
        if len(raw) > max_bytes:
            raise ValueError(f"Project file is too large ({len(raw)} bytes).")
        if b"\x00" in raw[:4096]:
            raise ValueError("Binary file refused.")
        return {"project": name, "path": text, "content": raw.decode("utf-8", "replace")}

    @staticmethod
    def _supports_tools(factory: Any, provider_id: str, model_id: str) -> bool:
        resolver = getattr(factory, "supports_tools", None)
        if callable(resolver):
            try:
                return bool(resolver(provider_id, model_id))
            except Exception:
                return True
        catalog = getattr(factory, "catalog", None)
        spec = catalog.get(provider_id) if catalog is not None else None
        if spec is None:
            return True
        try:
            from .providers.config import resolve_capabilities

            return bool(resolve_capabilities(spec, model_id).tools)
        except Exception:
            return True

    def _web_tool_context(self):
        """Build a web tool context from current settings (never network)."""
        from .web_tools import (
            WebToolConfigError,
            default_adapter_factory,
            load_web_tools_config,
        )
        from .tools.web import WebToolContext

        try:
            catalog = load_web_tools_config(self._settings_path_fn())
        except WebToolConfigError as exc:
            return None, str(exc)
        env = self._env if self._env is not None else None
        factory = self._web_tool_adapter_factory
        if factory is None:
            factory = default_adapter_factory(http_post=self._web_tool_http_post)
        return WebToolContext(
            catalog, env=env, adapter_factory=factory, resolver=self._web_tool_resolver,
        ), None

    def _requested_web_capabilities(self, atelier_spec) -> list[str]:
        caps = atelier_spec.resolved_capabilities() if hasattr(atelier_spec, "resolved_capabilities") else {}
        names = set(getattr(atelier_spec, "tool_names", ()) or ())
        requested = []
        if caps.get("web.search") and "web_search" in names:
            requested.append("search")
        if caps.get("web.fetch") and "web_fetch" in names:
            requested.append("fetch")
        return requested

    def _web_tool_statuses(self, atelier_spec) -> dict[str, dict[str, Any]]:
        requested = self._requested_web_capabilities(atelier_spec)
        if not requested:
            return {}
        context, error = self._web_tool_context()
        if context is None:
            return {
                capability: {
                    "capability": capability, "available": False, "provider": None,
                    "state": "invalid", "error": error,
                }
                for capability in requested
            }
        return {capability: context.capability_status(capability) for capability in requested}

    def _tools_for(self, atelier_spec, record: dict[str, Any] | None = None) -> tuple[ToolRegistry, Any]:
        if not atelier_spec.tool_names:
            return ToolRegistry(), None
        filesystem_tools = {
            "list_directory", "read_text_file", "search_files",
            "write_text_file", "edit_text_file",
        }
        if any(name in filesystem_tools for name in atelier_spec.tool_names):
            base_registry, filesystem = build_filesystem_registry(
                self.project_root, write_deny_prefixes=atelier_spec.write_deny_prefixes,
            )
        else:
            base_registry, filesystem = ToolRegistry(project_root=self.project_root), None
        if "read_guide" in atelier_spec.tool_names:
            from .tools.guides import build_guide_tool

            base_registry.register(build_guide_tool(
                self.project_root, self.sandbox_root(),
                list_projects=self.list_sandbox_projects,
                allowed_tools=atelier_spec.tool_names,
            ))
        if "validate_sandbox_node" in atelier_spec.tool_names:
            from .tools.validation import build_validation_tool

            base_registry.register(build_validation_tool(self.project_root, self.sandbox_root()))
        if "read_resource" in atelier_spec.tool_names and record is not None:
            from .tools.resources import build_resource_tool

            base_registry.register(build_resource_tool(self.project_root, record))
        if "poc_echo" in atelier_spec.tool_names:
            from .tools.poc import build_poc_tool

            base_registry.register(build_poc_tool())
        requested_web = self._requested_web_capabilities(atelier_spec)
        if requested_web:
            from .tools.web import build_web_tool_spec

            context, _error = self._web_tool_context()
            if context is not None:
                for capability in requested_web:
                    status = context.capability_status(capability)
                    if status["available"]:
                        base_registry.register(build_web_tool_spec(capability, context))
        allowed = [base_registry.get(name) for name in atelier_spec.tool_names]
        tools = [tool for tool in allowed if tool is not None]
        return ToolRegistry(tools, project_root=self.project_root), filesystem

    def sandbox_listing(self, limit: int = 500) -> list[dict[str, Any]]:
        root = self.sandbox_root()
        root.mkdir(parents=True, exist_ok=True)
        entries: list[dict[str, Any]] = []
        stack = [root]
        while stack and len(entries) < limit:
            folder = stack.pop()
            try:
                children = sorted(folder.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
            except OSError:
                continue
            for child in children:
                if child.is_symlink():
                    continue
                try:
                    resolved = child.resolve(strict=False)
                except (OSError, RuntimeError):
                    continue
                if not resolved.is_relative_to(root):
                    continue
                rel = child.relative_to(root).as_posix()
                if child.is_dir():
                    entries.append({"path": rel, "type": "dir", "size": 0})
                    stack.append(child)
                else:
                    try:
                        size = child.stat().st_size
                    except OSError:
                        size = 0
                    entries.append({"path": rel, "type": "file", "size": size})
                if len(entries) >= limit:
                    break
        entries.sort(key=lambda item: (item["type"] == "file", item["path"].lower()))
        return entries

    def sandbox_read(self, raw_path: object, *, max_bytes: int = 200_000) -> dict[str, Any]:
        root = self.sandbox_root()
        text = str(raw_path or "").strip()
        if not text or "\x00" in text:
            raise ValueError("Invalid sandbox path.")
        try:
            path = (root / text).resolve(strict=False)
            if not path.is_relative_to(root):
                raise ValueError("Sandbox path escapes the workspace.")
            if not path.is_file():
                raise ValueError("Sandbox file not found.")
            raw = path.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot read sandbox file: {exc}") from exc
        if len(raw) > max_bytes:
            raise ValueError(f"Sandbox file is too large ({len(raw)} bytes).")
        if b"\x00" in raw[:4096]:
            raise ValueError("Binary file refused.")
        return {"path": path.relative_to(root).as_posix(),
                "content": raw.decode("utf-8", "replace")}

    def validate_sandbox(self, raw_path: object) -> str:
        from .tools.validation import validate_sandbox_node

        return validate_sandbox_node(self.project_root, self.sandbox_root(), raw_path)

    def _approval_pending(self, turn: dict[str, Any]) -> dict[str, Any] | None:
        pending = turn.get("pending_approval")
        return dict(pending) if isinstance(pending, dict) else None

    def approve_turn(self, turn_id: str, approval_id: str, decision: str) -> dict[str, Any]:
        if decision not in {"once", "session", "reject"}:
            raise ValueError("decision must be once, session or reject.")
        with self._lock:
            turn = self._turns.get(turn_id)
            if turn is None:
                raise ValueError("Turn not found.")
            if turn.get("status") != "awaiting_confirmation":
                raise ValueError("Turn is not awaiting confirmation.")
            pending = turn.get("pending_approval")
            if not isinstance(pending, dict) or pending.get("approval_id") != approval_id:
                raise ValueError("Unknown or stale approval request.")
            options = pending.get("options") or []
            if decision not in options:
                raise ValueError(f"Decision {decision!r} is not allowed for this request.")
            self._approval_choices[approval_id] = decision
            event = self._approvals.get(approval_id)
            if event is not None:
                event.set()
            return dict(turn)

    def set_auto_approve_owned(self, session_id: str, enabled: bool, *,
                               atelier: str = "code") -> dict[str, Any]:
        """Mechanically switch a session between strict and sandbox auto-approval."""
        atelier_id = normalize_atelier(atelier)
        atelier_spec = get_atelier(atelier_id)
        if not getattr(atelier_spec, "hitl", False):
            raise ValueError(f"Atelier {atelier_id!r} does not expose HITL controls.")
        if not isinstance(enabled, bool):
            raise ValueError("auto_approve_owned must be a boolean.")
        with self._lock:
            record = self.store.require(session_id, atelier_id)
            if record.get("atelier", DEFAULT_ATELIER) != atelier_id:
                raise ValueError("Session belongs to another atelier.")
            record["auto_approve_owned"] = enabled
            mode = "auto_session" if enabled else "strict"
            event = {
                "kind": "approval_mode", "mode": mode,
                "auto_approve_owned": enabled, "atelier": atelier_id,
            }
            self.store.append_audit(record, dict(event))
            active_records = []
            for turn_id, active in list(self._turn_records.items()):
                turn = self._turns.get(turn_id)
                if not turn or active is record:
                    continue
                if (turn.get("session_id") == session_id
                        and turn.get("atelier", DEFAULT_ATELIER) == atelier_id):
                    active["auto_approve_owned"] = enabled
                    self.store.append_audit(active, dict(event))
                    active_records.append(active)
            self.store.save(record)
            return record

    # --- turns ---

    def start_turn(
        self,
        session_id: str | None,
        message: str,
        *,
        atelier: str = DEFAULT_ATELIER,
        source_prompt: str = "",
        instructions: str = "",
        attachments: list[dict[str, Any]] | None = None,
        _existing_user_entry_id: str | None = None,
    ) -> dict[str, Any]:
        atelier_id = normalize_atelier(atelier)
        atelier_spec = get_atelier(atelier_id)
        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message is required.")
        if len(message) > MAX_MESSAGE_CHARS:
            raise ValueError(f"Message is limited to {MAX_MESSAGE_CHARS} characters.")
        if not session_id:
            raise ValueError("A session_id is required; create a session first.")
        source_prompt = bounded_input(source_prompt, "source_prompt")
        instructions = bounded_input(instructions, "instructions")
        adapted_attachments = attachment_factory().adapt_all(attachments)
        factory = self.factory()
        record = self.store.require(session_id, atelier_id)
        if record.get("atelier", DEFAULT_ATELIER) != atelier_id:
            raise ValueError("Session belongs to another atelier.")
        provider_id, model_id = factory.resolve(
            provider=record.get("provider") or None, model=record.get("model") or None,
        )
        validator = getattr(factory, "validate_model", None)
        if callable(validator):
            validator(provider_id, model_id)
        capable = getattr(factory, "vision_capable", None)
        vision_capable_flag = bool(capable(provider_id, model_id)) if callable(capable) else True
        adapted_images = [item for item in adapted_attachments if item.kind == "image"]
        adapted_texts = [item for item in adapted_attachments if item.kind == "text"]
        if adapted_images and not vision_capable_flag:
            raise ValueError(
                f"Model {provider_id}/{model_id} does not support vision; "
                "select a vision-capable model or remove the images."
            )
        history_has_images = bool(record and any(
            isinstance(attachment, dict) and attachment.get("asset")
            for item in context_projection.projected_messages(record.get("entries", []))
            if isinstance(item, dict) and item.get("role") == "user"
            and str(item.get("id") or "") != str(_existing_user_entry_id or "")
            for attachment in (item.get("attachments") or [])
        ))
        normalized_current = [item.image for item in adapted_images]
        spec = factory.catalog.get(provider_id)
        is_local = resolve_local(spec, model_id)
        if is_local:
            with self._lock:
                self._touched_local.add((provider_id, model_id))
        chosen_thinking = record.get("thinking") or None
        profile = record.get("prompt_profile") or "text"
        system_prompt = atelier_spec.system_prompt(
            profile=profile, instructions=instructions, source_prompt=source_prompt
        )
        registry, filesystem = self._tools_for(atelier_spec, record=record)
        web_tool_statuses = self._web_tool_statuses(atelier_spec)
        tools_supported = self._supports_tools(factory, provider_id, model_id)
        schemas = registry.schemas() if tools_supported else []
        chat = factory.build_session(
            record["id"], provider=provider_id, model=model_id,
            thinking=chosen_thinking, system_prompt=system_prompt,
            max_history=0, tools=schemas or None,
        )
        try:
            chat.tools = list(schemas)
        except Exception:
            pass
        self._load_chat_history(
            record, chat, vision=vision_capable_flag,
            exclude_entry_id=_existing_user_entry_id,
        )
        current_images = [item.data_uri for item in normalized_current]
        turn_id = "t_" + uuid.uuid4().hex[:16]
        turn = {
            "turn_id": turn_id,
            "session_id": record["id"],
            "atelier": atelier_id,
            "status": "running",
            "phase": "loading",
            "load_stage": "",
            "content": "",
            "reasoning": "",
            "segments": [],
            "tool_calls": [],
            "tool_events": [],
            "current_tool": "",
            "pending_approval": None,
            "error": None,
            "provider": provider_id,
            "model": model_id,
            "thinking": chosen_thinking or "",
            "prompt_profile": profile,
            "created_at": time.time(),
            "updated_at": time.time(),
            "stats": None,
            "context": None,
            "compaction": None,
            "vision_capable": vision_capable_flag,
            "tools_capable": tools_supported,
            "tool_warning": (
                None if tools_supported
                else f"Model {provider_id}/{model_id} does not support tools; chat continues without tools."
            ),
            "web_tools": web_tool_statuses,
            "web_tool_warning": (
                "; ".join(
                    f"web_{capability} unavailable ({status.get('state')}): {status.get('error')}"
                    for capability, status in web_tool_statuses.items()
                    if not status.get("available")
                ) or None
            ),
            "image_placeholder_warning": (
                "Modèle sans vision : les images historiques sont remplacées par un placeholder "
                "[image — asset <label>]."
                if (history_has_images and not vision_capable_flag) else None
            ),
            "context_entries": [],
            "attachments": [item.metadata for item in adapted_attachments],
            "images": current_images,
            "user_context_text": (
                message + ("\n\n" + "\n\n".join(
                    item.context_text for item in adapted_texts if item.context_text
                ) if adapted_texts else "")
            ),
        }
        if _existing_user_entry_id:
            turn["existing_user_entry_id"] = str(_existing_user_entry_id)
        cancel = threading.Event()
        with self._lock:
            if is_local:
                for active_turn, pair in self._active_local.items():
                    if active_turn != turn_id and pair != (provider_id, model_id):
                        raise ValueError(
                            f"Un modèle local différent est déjà actif ({pair[0]}/{pair[1]}). "
                            f"Arrêtez-le ou attendez sa fin avant {provider_id}/{model_id}."
                        )
                self._active_local[turn_id] = (provider_id, model_id)
            self._turns[turn_id] = turn
            self._turn_records[turn_id] = record
            self._cancel[turn_id] = cancel
            self._prune_turns()
        runner = self._turn_runner or self._run_turn
        if self._turn_runner is None:
            thread = threading.Thread(
                target=self._run_turn,
                args=(turn, factory, provider_id, chat, record, message, cancel,
                      registry, filesystem, atelier_spec),
                name=f"nex-agent-{turn_id}", daemon=True,
            )
            with self._lock:
                self._threads[turn_id] = thread
            thread.start()
        else:
            try:
                runner(turn, factory, provider_id, chat, record, message, cancel,
                       registry, filesystem, atelier_spec)
            finally:
                with self._lock:
                    self._turn_records.pop(turn_id, None)
        return {
            "turn_id": turn_id,
            "session_id": record["id"],
            "atelier": atelier_id,
            "status": turn["status"],
        }

    def _tool_message_result(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        try:
            return json.dumps(value, ensure_ascii=False)
        except (TypeError, ValueError):
            return str(value)

    def _tool_target_path(self, args: dict[str, Any], filesystem: Any) -> Path | None:
        raw = args.get("path")
        if not isinstance(raw, str) or not raw.strip() or filesystem is None:
            return None
        from .tools import canonical_path

        try:
            return canonical_path(raw, self.project_root)
        except ToolError:
            return None

    def _needs_approval(self, registry: ToolRegistry, tool: str) -> bool:
        return registry.mutating(tool)

    def _request_approval(self, turn: dict[str, Any], record: dict[str, Any], *,
                          tool: str, args: dict[str, Any], registry: ToolRegistry,
                          filesystem: Any, cancel: threading.Event) -> tuple[str, bool]:
        """Ask the UI for approval and wait. Returns (decision, stopped)."""
        pending_path = self._tool_target_path(args, filesystem)
        inside_sandbox = self._is_sandbox_path(pending_path)
        owned_paths = record.setdefault("owned_paths", [])
        path_key = str(pending_path) if pending_path is not None else ""
        owned = bool(inside_sandbox or (path_key and path_key in owned_paths))
        if bool(record.get("auto_approve_owned")) and inside_sandbox:
            self.store.append_audit(record, {
                "kind": "approval", "tool": tool, "path": path_key or str(args.get("path") or ""),
                "decision": "auto", "owned": owned, "atelier": turn.get("atelier", DEFAULT_ATELIER),
            })
            return "once", False
        options = ["once", "session", "reject"] if owned else ["once", "reject"]
        preview = filesystem.mutation_preview(tool, args) if filesystem is not None else {
            "path": str(args.get("path") or ""), "operation": "edit", "exists": False,
        }
        approval_id = "a_" + uuid.uuid4().hex[:16]
        event = threading.Event()
        pending = {
            "approval_id": approval_id,
            "tool": tool,
            "arguments": args,
            "path": preview.get("path", ""),
            "owned": owned,
            "options": options,
            "preview": preview,
            "session_id": record.get("id", ""),
            "atelier": turn.get("atelier", DEFAULT_ATELIER),
            "created_at": time.time(),
        }
        with self._lock:
            self._approvals[approval_id] = event
            self._approval_choices.pop(approval_id, None)
            turn["pending_approval"] = pending
            turn["status"] = "awaiting_confirmation"
            turn["phase"] = "awaiting_confirmation"
            turn["updated_at"] = time.time()
        self.store.append_audit(record, {
            "kind": "tool_request", "tool": tool, "path": pending["path"],
            "owned": owned, "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        choice: str | None = None
        stopped = False
        try:
            while True:
                if cancel.is_set():
                    stopped = True
                    break
                if event.wait(0.2):
                    choice = self._approval_choices.get(approval_id)
                    if choice:
                        break
        finally:
            with self._lock:
                turn["pending_approval"] = None
                self._approvals.pop(approval_id, None)
                self._approval_choices.pop(approval_id, None)
                if not stopped and choice is not None:
                    turn["status"] = "running"
                    turn["phase"] = "generating"
                    turn["updated_at"] = time.time()
        if stopped or choice is None:
            return "reject", True
        if choice == "session":
            record["auto_approve_owned"] = True
        if choice in {"once", "session"} and owned and path_key and path_key not in owned_paths:
            owned_paths.append(path_key)
        self.store.append_audit(record, {
            "kind": "approval", "tool": tool, "path": pending["path"],
            "decision": choice, "owned": owned, "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        return choice, False

    def _tool_error_text(self, tool: str, reason: str, allowed: list[str]) -> str:
        low = str(reason).lower()
        lines = [f"Tool error: {reason}"]
        if "read blacklist" in low:
            hint = ("Choose another path; the read blacklist protects secrets, .git, .venv, "
                    "caches, model weights and sessions.")
            if tool == "read_guide":
                hint = "Use read_guide with a valid topic: architecture, node-api, web-panel, routes, policies, examples, environment."
            lines.append("Hint: " + hint)
            lines.append('Guide: read_guide("policies")')
        elif "not found in the file" in low or "occurs" in low and "old_text" in low:
            lines.append("Hint: Read the file first and copy an exact unique snippet, or set replace_all=true when appropriate.")
            lines.append('Guide: read_guide("examples")')
        elif "writes under custom_packs" in low:
            lines.append("Hint: Write sandbox projects under data/custom_nodes/nex_agent_sandbox/<project>/ instead; custom_packs/ is dev-only.")
            lines.append('Guide: read_guide("policies")')
        elif "is not allowed in this atelier" in low:
            lines.append("Hint: Allowed tools here: " + (", ".join(allowed) or "(none)"))
        elif "json arguments" in low or "arguments for" in low:
            lines.append("Hint: Provide a JSON object matching the tool schema (required fields and types).")
            lines.append('Guide: read_guide("environment")')
        elif "path is required" in low:
            lines.append("Hint: Provide a path relative to the SpaghUI root or inside data/custom_nodes/nex_agent_sandbox/.")
            lines.append('Guide: read_guide("architecture")')
        elif "not a directory" in low or "not a file" in low or "not found" in low:
            lines.append("Hint: Use list_directory or search_files to check the path first.")
        elif "must be" in low or "integer" in low or "invalid" in low:
            lines.append('Hint: Check the tool schema and arguments; see read_guide("environment") for context.')
        else:
            lines.append('Hint: Fix the reported issue and retry; use read_guide("architecture") or read_guide("examples") if unsure.')
        return "\n".join(lines)

    def _execute_tool_call(self, turn: dict[str, Any], record: dict[str, Any], *,
                           call: dict[str, Any], registry: ToolRegistry,
                           filesystem: Any, cancel: threading.Event) -> tuple[str, bool]:
        """Execute one provider tool call. Returns (result_text, stopped)."""
        function = call.get("function") if isinstance(call, dict) else None
        function = function if isinstance(function, dict) else {}
        name = str(function.get("name") or call.get("name") or "").strip()
        if not name:
            return "Tool error: missing tool name.", False
        raw_arguments = function.get("arguments", call.get("arguments", "{}"))
        if isinstance(raw_arguments, dict):
            args = raw_arguments
        else:
            text = str(raw_arguments or "{}").strip() or "{}"
            try:
                parsed = json.loads(text)
            except ValueError as exc:
                return self._tool_error_text(
                    name, f"invalid JSON arguments for {name}: {exc}", registry.names()
                ), False
            if not isinstance(parsed, dict):
                return self._tool_error_text(
                    name, f"arguments for {name} must be a JSON object.", registry.names()
                ), False
            args = parsed
        self.store.append_audit(record, {
            "kind": "tool_call", "tool": name, "path": str(args.get("path") or ""),
            "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        if registry.get(name) is None:
            return self._tool_error_text(
                name, f"tool {name!r} is not allowed in this atelier.", registry.names()
            ), False
        stopped = False
        decision = "once"
        if self._needs_approval(registry, name):
            decision, stopped = self._request_approval(
                turn, record, tool=name, args=args, registry=registry,
                filesystem=filesystem, cancel=cancel,
            )
            if stopped:
                return "Stopped by user.", True
            if decision == "reject":
                self.store.append_audit(record, {
                    "kind": "tool_result", "tool": name, "status": "rejected",
                    "atelier": turn.get("atelier", DEFAULT_ATELIER),
                })
                return "Rejected by user; no change was made.", False
        with self._lock:
            turn["phase"] = "tool"
            turn["current_tool"] = name
            turn["updated_at"] = time.time()
        try:
            window = None
            context_info = turn.get("context")
            if isinstance(context_info, dict) and isinstance(context_info.get("window"), int):
                window = context_info["window"]
            result = registry.execute(
                name, args, window=window, project_root=self.project_root
            )
            status = "error" if isinstance(result, str) and (
                result.startswith("Tool error:") or result.startswith("FAILED:")
            ) else "ok"
        except Exception as exc:
            result = self._tool_error_text(name, str(exc), registry.names())
            status = "error"
        self.store.append_audit(record, {
            "kind": "tool_result", "tool": name, "status": status,
            "atelier": turn.get("atelier", DEFAULT_ATELIER),
        })
        return self._tool_message_result(result), False

    @staticmethod
    def _append_segment(turn: dict[str, Any], kind: str, text: str, *,
                        force_new: bool = False) -> None:
        """Append a display segment, merging consecutive chunks of one step."""
        if not text:
            return
        segments = turn.setdefault("segments", [])
        if not isinstance(segments, list):
            segments = []
            turn["segments"] = segments
        last = segments[-1] if segments else None
        if force_new or not last or last.get("type") != kind:
            segments.append({"type": kind, "text": str(text)})
        else:
            last["text"] = str(last.get("text", "")) + str(text)

    def _consume_stream(self, turn: dict[str, Any], stream: Any,
                        cancel: threading.Event, *, separate: bool = False) -> bool:
        stopped = False
        content_started = False
        reasoning_started = False
        segment_step_started = False
        try:
            for event in stream:
                if cancel.is_set():
                    stopped = True
                    close = getattr(stream, "close", None)
                    if callable(close):
                        close()
                    break
                with self._lock:
                    if event.phase == "reasoning":
                        turn["phase"] = "thinking"
                        if separate and not reasoning_started and turn["reasoning"]:
                            if not turn["reasoning"].endswith("\n\n"):
                                turn["reasoning"] += "\n\n"
                        reasoning_started = True
                        turn["reasoning"] += event.text
                        self._append_segment(
                            turn, "reasoning", event.text,
                            force_new=separate and not segment_step_started,
                        )
                        segment_step_started = True
                    elif event.phase == "content":
                        turn["phase"] = "generating"
                        if separate and not content_started and turn["content"]:
                            if not turn["content"].endswith("\n\n"):
                                turn["content"] += "\n\n"
                        content_started = True
                        turn["content"] += event.text
                        self._append_segment(
                            turn, "content", event.text,
                            force_new=separate and not segment_step_started,
                        )
                        segment_step_started = True
                    elif event.phase == "tool_call":
                        turn["phase"] = "generating"
                        turn["tool_calls"].append({"name": event.name or "", "arguments": event.text})
                    turn["updated_at"] = time.time()
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass
        return stopped

    @staticmethod
    def _step_entry(turn: dict[str, Any], *, content: str, reasoning: str,
                    segments: list[dict[str, Any]], tool_calls: list[dict[str, Any]]) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "type": "message",
            "role": "assistant",
            "content": content,
            "prompt_profile": turn.get("prompt_profile", ""),
        }
        if reasoning:
            entry["reasoning"] = reasoning
        if segments:
            entry["segments"] = segments
        if tool_calls:
            entry["tool_calls"] = tool_calls
        return entry

    def _record_step(self, turn: dict[str, Any], *, content_before: int,
                     reasoning_before: int, segment_before: int,
                     separate: bool, tool_calls: list[dict[str, Any]]) -> None:
        content = str(turn.get("content") or "")[content_before:]
        reasoning = str(turn.get("reasoning") or "")[reasoning_before:]
        if separate and content_before > 0 and content.startswith("\n\n"):
            content = content[2:]
        if separate and reasoning_before > 0 and reasoning.startswith("\n\n"):
            reasoning = reasoning[2:]
        segments = [dict(item) for item in (turn.get("segments") or [])[segment_before:]]
        turn.setdefault("context_entries", []).append(self._step_entry(
            turn, content=content, reasoning=reasoning,
            segments=segments, tool_calls=tool_calls,
        ))

    def _load_chat_history(self, record: dict[str, Any], chat: Any, *,
                           vision: bool = True, exclude_entry_id: str | None = None) -> None:
        """Rebuild chat.history from the session projection (summary + kept)."""
        chat.history.clear()
        for item in context_projection.projected_messages(record.get("entries", [])):
            if exclude_entry_id and str(item.get("id") or "") == exclude_entry_id:
                continue
            role = item.get("role")
            content = str(item.get("content") or "")
            if role == "user":
                history_images: list[str] = []
                text_blocks: list[str] = []
                placeholders: list[str] = []
                attachments = item.get("attachments") if item.get("type") != "summary" else None
                if isinstance(attachments, list) and attachments:
                    for attachment in attachments:
                        if not isinstance(attachment, dict):
                            continue
                        if attachment.get("asset"):
                            if vision:
                                history_images.append(
                                    normalize_asset(str(attachment["asset"]),
                                                    label=str(attachment.get("label") or "")).data_uri
                                )
                            else:
                                label = str(attachment.get("label") or attachment["asset"])
                                placeholders.append(f"[image — asset {label}]")
                        elif attachment.get("store_key") or attachment.get("kind") == "text":
                            text_blocks.append(attachment_context_text(attachment))
                if placeholders:
                    content = (content + "\n" if content else "") + "\n".join(placeholders)
                if text_blocks:
                    content = (content + "\n\n" if content else "") + "\n\n".join(text_blocks)
                chat.history.append(ChatMessage("user", content, images=history_images))
            elif role == "assistant":
                chat.history.append(ChatMessage(
                    "assistant", content, tool_calls=item.get("tool_calls") or None
                ))
            elif role == "tool":
                chat.history.append(ChatMessage(
                    "tool", content, tool_call_id=item.get("tool_call_id") or None
                ))

    @staticmethod
    def _find_entry(record: dict[str, Any], entry_id: str | None) -> dict[str, Any] | None:
        if not entry_id:
            return None
        for entry in reversed(record.get("entries") or []):
            if isinstance(entry, dict) and entry.get("id") == entry_id:
                return entry
        return None

    @staticmethod
    def _is_context_overflow_error(exc: Exception) -> bool:
        text = str(exc).lower()
        markers = (
            "context_length_exceeded", "context length", "context window",
            "maximum context", "max context", "prompt is too long", "too many tokens",
            "token limit", "exceeds the context", "n_ctx", "context is too long",
            "out of context", "input is too long",
        )
        return any(marker in text for marker in markers)

    def _provider_summary_call(self, factory: Any, provider_id: str, model_id: str,
                               thinking: str | None, messages: list[dict[str, Any]],
                               max_tokens: int) -> dict[str, Any]:
        system_prompt = next((str(m.get("content") or "") for m in messages
                              if m.get("role") == "system"), "")
        user_prompt = next((str(m.get("content") or "") for m in reversed(messages)
                            if m.get("role") == "user"), "")
        # Summaries run with reasoning disabled so the CoT cannot consume the
        # bounded summary output budget; fall back if a provider rejects "off".
        try:
            chat = factory.build_session(
                "compaction-summary", provider=provider_id, model=model_id,
                thinking="off", system_prompt=system_prompt,
                max_history=0, max_tokens=int(max_tokens), tools=None,
            )
        except Exception:
            chat = factory.build_session(
                "compaction-summary", provider=provider_id, model=model_id,
                thinking=None, system_prompt=system_prompt,
                max_history=0, max_tokens=int(max_tokens), tools=None,
            )
        try:
            chat.tools = []
        except Exception:
            pass
        parts: list[str] = []
        try:
            stream = factory.stream_fn(provider_id)(chat, user_prompt)
            for event in stream:
                if event.phase == "content":
                    parts.append(event.text)
        except ChatError as exc:
            return {"text": "", "stop_reason": "error", "error": str(exc)}
        except Exception as exc:
            return {"text": "", "stop_reason": "error", "error": str(exc)}
        stop_reason = str(getattr(chat, "last_finish_reason", None) or "stop")
        tool_calls = list(getattr(chat, "last_tool_calls", None) or [])
        stats = getattr(chat, "last_stats", None)
        usage = None
        if stats is not None:
            usage = {
                "prompt_tokens": getattr(stats, "prompt_tokens", None),
                "completion_tokens": getattr(stats, "completion_tokens", None),
            }
        return {"text": "".join(parts), "stop_reason": stop_reason,
                "usage": usage, "tool_calls": tool_calls}

    def _make_compaction_caller(self, factory: Any, provider_id: str,
                                model_id: str, thinking: str | None):
        if self._compaction_caller is not None:
            return self._compaction_caller
        def caller(messages, *, max_tokens):
            return self._provider_summary_call(
                factory, provider_id, model_id, thinking, messages, max_tokens,
            )
        return caller

    def _run_compaction(self, *, record: dict[str, Any], factory: Any,
                        provider_id: str, model_id: str, chat: Any,
                        system_prompt: str, tools_schemas: list[dict[str, Any]],
                        window: int, reason: str, instructions: str,
                        caller: Callable[..., dict[str, Any]],
                        turn: dict[str, Any] | None = None) -> dict[str, Any] | None:
        if turn is not None:
            with self._lock:
                turn["compaction"] = {"status": "running", "reason": reason}
                turn["phase"] = "compacting"
                turn["updated_at"] = time.time()
        try:
            result = compaction_engine.compact_record(
                record, window=window, system_prompt=system_prompt,
                tools=tools_schemas, caller=caller, reason=reason,
                instructions=instructions,
            )
        except Exception as exc:
            if turn is not None:
                with self._lock:
                    turn["compaction"] = {"status": "failed", "reason": reason,
                                          "error": str(exc)}
            self.store.append_audit(record, {
                "kind": "compaction", "atelier": record.get("atelier", DEFAULT_ATELIER),
                "reason": reason, "status": "failed", "error": str(exc)[:300],
            })
            raise
        if result is None:
            if turn is not None:
                with self._lock:
                    turn["compaction"] = {"status": "skipped", "reason": reason}
            return None
        summary_event = {
            "status": "done", "reason": reason,
            "entry_id": result["entry_id"],
            "tokens_before": result["tokens_before"],
            "tokens_after_est": result["tokens_after_est"],
            "reduction": result["reduction"],
            "usage": result.get("usage"),
            "first_kept_entry_id": result["first_kept_entry_id"],
        }
        if turn is not None:
            with self._lock:
                turn["compaction"] = summary_event
                turn["updated_at"] = time.time()
        self.store.append_audit(record, {
            "kind": "compaction", "atelier": record.get("atelier", DEFAULT_ATELIER),
            **{key: summary_event.get(key) for key in
               ("reason", "tokens_before", "tokens_after_est", "reduction", "usage")},
        })
        self.store.save(record)
        return result

    def compact_session(self, session_id: str, atelier: str | None = None,
                        instructions: str = "") -> dict[str, Any]:
        atelier_id = normalize_atelier(atelier) if atelier is not None else DEFAULT_ATELIER
        if len(str(instructions or "")) > MAX_MESSAGE_CHARS:
            raise ValueError(f"instructions is limited to {MAX_MESSAGE_CHARS} characters.")
        with self._lock:
            for turn in self._turns.values():
                if (turn.get("session_id") == session_id
                        and turn.get("status") in {"running", "stopping", "awaiting_confirmation"}):
                    raise ValueError("A turn is active for this session; wait for it to finish.")
        record = self.store.require(session_id, atelier_id)
        factory = self.factory()
        provider_id, model_id = factory.resolve(
            provider=record.get("provider") or None, model=record.get("model") or None
        )
        spec = factory.catalog.get(provider_id)
        capacity = None
        resolver = getattr(factory, "resolve_context_capacity", None)
        if callable(resolver):
            try:
                capacity = resolver(provider_id, model_id)
            except Exception:
                capacity = None
        if not isinstance(capacity, dict):
            capacity = build_context_capacity()
        window = int(capacity.get("window") or context_usage.DEFAULT_CONTEXT_WINDOW)
        atelier_spec = get_atelier(atelier_id)
        registry, _filesystem = self._tools_for(atelier_spec, record=record)
        tools_schemas = registry.schemas()
        system_prompt = atelier_spec.system_prompt(
            profile=record.get("prompt_profile") or "text"
        )
        factory.ensure_ready(
            [provider_id], models_by_provider={provider_id: model_id},
            allow_model_switch=True,
        )
        effective = factory.effective_model(provider_id, model_id) if callable(
            getattr(factory, "effective_model", None)
        ) else model_id
        model_id = effective or model_id
        caller = self._make_compaction_caller(
            factory, provider_id, model_id, record.get("thinking") or None
        )
        result = self._run_compaction(
            record=record, factory=factory, provider_id=provider_id, model_id=model_id,
            chat=None, system_prompt=system_prompt, tools_schemas=tools_schemas,
            window=window, reason="manual", instructions=str(instructions or ""),
            caller=caller, turn=None,
        )
        if result is None:
            raise ValueError("Nothing to compact: the active context is already minimal.")
        return {
            "ok": True,
            "session_id": session_id,
            "atelier": atelier_id,
            "entry_id": result["entry_id"],
            "tokens_before": result["tokens_before"],
            "tokens_after_est": result["tokens_after_est"],
            "reduction": result["reduction"],
            "usage": result.get("usage"),
            "first_kept_entry_id": result["first_kept_entry_id"],
            "details": result.get("details"),
            "reason": result.get("reason"),
        }

    def _set_turn_stage(self, turn: dict[str, Any], stage: str) -> None:
        with self._lock:
            if isinstance(turn, dict):
                turn["load_stage"] = str(stage or "")
                turn["updated_at"] = time.time()

    @staticmethod
    def _ensure_ready_staged(factory: Any, provider_ids: Any, *,
                             models_by_provider: Mapping[str, str],
                             allow_model_switch: bool = True,
                             on_stage: Callable[[str], None] | None = None) -> Any:
        kwargs: dict[str, Any] = {
            "models_by_provider": models_by_provider,
            "allow_model_switch": allow_model_switch,
        }
        if on_stage is not None:
            try:
                params = inspect.signature(factory.ensure_ready).parameters
            except (TypeError, ValueError):
                params = {}
            if "on_stage" in params or any(
                param.kind == inspect.Parameter.VAR_KEYWORD for param in params.values()
            ):
                kwargs["on_stage"] = on_stage
        return factory.ensure_ready(provider_ids, **kwargs)

    def _run_turn(self, turn, factory, provider_id, chat, record, message, cancel,
                  registry: ToolRegistry | None = None, filesystem: Any = None,
                  atelier_spec: Any = None) -> None:
        stopped = False
        context_calls: list[dict[str, Any]] = []
        compaction_caller = self._make_compaction_caller(
            factory, provider_id, chat.model, turn.get("thinking") or None
        )
        window = context_usage.DEFAULT_CONTEXT_WINDOW
        system_prompt = str(getattr(chat, "system_prompt", "") or "")
        last_provider_tokens: int | None = None
        anchor_index: int | None = None
        last_assistant_entry_id: str | None = None
        overflow_retried = False
        user_pending = True
        try:
            self._ensure_ready_staged(
                factory, [provider_id], models_by_provider={provider_id: chat.model},
                allow_model_switch=True,
                on_stage=lambda stage: self._set_turn_stage(turn, stage),
            )
            effective = factory.effective_model(provider_id, chat.model) if callable(
                getattr(factory, "effective_model", None)
            ) else chat.model
            if effective and effective != chat.model:
                requested_model = chat.model
                chat.model = effective
                if resolve_local(factory.catalog.get(provider_id), effective):
                    with self._lock:
                        self._touched_local.discard((provider_id, requested_model))
                        self._touched_local.add((provider_id, effective))
                with self._lock:
                    turn["model"] = effective
                compaction_caller = self._make_compaction_caller(
                    factory, provider_id, chat.model, turn.get("thinking") or None,
                )
            capacity: dict[str, Any] | None = None
            resolver = getattr(factory, "resolve_context_capacity", None)
            if callable(resolver):
                try:
                    capacity = resolver(provider_id, chat.model)
                except Exception:
                    capacity = None
            if not isinstance(capacity, dict):
                capacity = build_context_capacity()
            with self._lock:
                turn["context"] = capacity
            window = int(capacity.get("window") or context_usage.DEFAULT_CONTEXT_WINDOW)
            vision_flag = bool(turn.get("vision_capable", True))
            # Materialize the current user entry in the canonical log so the
            # projection and compaction see it immediately (persisted only on commit).
            # Edited messages are pre-appended and persisted by edit_user_message().
            existing_user_entry_id = str(turn.get("existing_user_entry_id") or "")
            if existing_user_entry_id and self._find_entry(record, existing_user_entry_id) is not None:
                user_entry_id = existing_user_entry_id
            else:
                user_entry_id = self.store.append_entry(record, {
                    "type": "message", "role": "user", "content": message,
                    "attachments": turn.get("attachments") or [],
                })
            stream_fn = factory.stream_fn(provider_id)
            user_text: str | None = turn.get("user_context_text", message)
            images = turn.get("images") or []
            max_rounds = getattr(atelier_spec, "max_tool_rounds", 8)
            for step in range(max_rounds + 1):
                if cancel.is_set():
                    stopped = True
                    break
                if step == max_rounds:
                    # Final answer call: no more tools are offered, so the model
                    # hands control back instead of being cut by the limit.
                    try:
                        chat.tools = []
                    except Exception:
                        pass
                while True:
                    # Threshold compaction before every provider call (including
                    # between tool batches inside a Code turn).
                    if not cancel.is_set():
                        tools_schemas = list(getattr(chat, "tools", None) or [])
                        if last_provider_tokens is not None and anchor_index is not None:
                            added = [entry for entry in (record.get("entries") or [])[anchor_index:]
                                     if isinstance(entry, dict) and entry.get("type") != "compaction"]
                            context_tokens = int(last_provider_tokens) + sum(
                                compaction_engine.estimate_entry_tokens(entry) for entry in added
                            )
                        else:
                            context_tokens = compaction_engine.estimate_context_tokens(
                                record, system_prompt=system_prompt, tools=tools_schemas
                            )
                        if context_usage.should_compact(context_tokens, window):
                            try:
                                result = self._run_compaction(
                                    record=record, factory=factory, provider_id=provider_id,
                                    model_id=chat.model, chat=chat,
                                    system_prompt=system_prompt, tools_schemas=tools_schemas,
                                    window=window, reason="threshold", instructions="",
                                    caller=compaction_caller, turn=turn,
                                )
                            except Exception:
                                result = None
                            if result is not None:
                                self._load_chat_history(record, chat, vision=vision_flag)
                                user_pending = False
                                user_text = None
                                images = []
                                last_provider_tokens = None
                                anchor_index = None
                    call_started = time.time()
                    if user_text is None:
                        stream = stream_fn(chat, None)
                    else:
                        stream = stream_fn(chat, user_text, images=images) if images else stream_fn(chat, user_text)
                    content_before = len(turn.get("content") or "")
                    reasoning_before = len(turn.get("reasoning") or "")
                    segment_before = len(turn.get("segments") or [])
                    tool_calls_before = len(turn.get("tool_calls") or [])
                    request_entry_index = len(record.get("entries") or [])
                    try:
                        stopped = self._consume_stream(turn, stream, cancel, separate=step > 0)
                        finish_reason = str(getattr(chat, "last_finish_reason", None) or "")
                        if finish_reason == "length" and not overflow_retried:
                            # Early length stop: try one overflow compaction + retry.
                            self._restore_turn_display(
                                turn, content_before=content_before, reasoning_before=reasoning_before,
                                segment_before=segment_before, tool_calls_before=tool_calls_before,
                            )
                            if self._overflow_compact(
                                    record=record, factory=factory, provider_id=provider_id,
                                    chat=chat, system_prompt=system_prompt, window=window,
                                    caller=compaction_caller, turn=turn):
                                overflow_retried = True
                                self._load_chat_history(record, chat, vision=vision_flag)
                                user_pending = False
                                user_text = None
                                images = []
                                last_provider_tokens = None
                                anchor_index = None
                                continue
                    except Exception as exc:
                        self._restore_turn_display(
                            turn, content_before=content_before, reasoning_before=reasoning_before,
                            segment_before=segment_before, tool_calls_before=tool_calls_before,
                        )
                        if not overflow_retried and self._is_context_overflow_error(exc):
                            if self._overflow_compact(
                                    record=record, factory=factory, provider_id=provider_id,
                                    chat=chat, system_prompt=system_prompt, window=window,
                                    caller=compaction_caller, turn=turn):
                                overflow_retried = True
                                self._load_chat_history(record, chat, vision=vision_flag)
                                user_pending = False
                                user_text = None
                                images = []
                                last_provider_tokens = None
                                anchor_index = None
                                continue
                        raise
                    # Successful provider call: record per-call context stats.
                    call_record = context_call_record(getattr(chat, "last_stats", None), step=step)
                    if call_record is not None:
                        context_calls.append(call_record)
                    tool_calls = list(getattr(chat, "last_tool_calls", None) or [])
                    if not turn.get("tools_capable", True):
                        tool_calls = []
                    step_entry = self._step_entry(
                        turn, content=str(turn.get("content") or "")[content_before:],
                        reasoning=str(turn.get("reasoning") or "")[reasoning_before:],
                        segments=[dict(item) for item in (turn.get("segments") or [])[segment_before:]],
                        tool_calls=tool_calls,
                    )
                    if step > 0:
                        if str(step_entry.get("content") or "").startswith("\n\n"):
                            step_entry["content"] = step_entry["content"][2:]
                        if str(step_entry.get("reasoning") or "").startswith("\n\n"):
                            step_entry["reasoning"] = step_entry["reasoning"][2:]
                    last_assistant_entry_id = self.store.append_entry(record, step_entry)
                    stats = getattr(chat, "last_stats", None)
                    last_provider_tokens = (
                        int(stats.prompt_tokens)
                        if stats is not None and isinstance(stats.prompt_tokens, int)
                        else None
                    )
                    anchor_index = request_entry_index
                    if user_text is not None:
                        user_pending = False
                        user_text = None
                        images = []
                    if stopped:
                        break
                    if not tool_calls:
                        break
                    if step >= max_rounds:
                        raise RuntimeError(
                            f"NEX_AGENT_TOOL_LIMIT: maximum {max_rounds} tool rounds reached."
                        )
                    used_rounds = step + 1
                    remaining_rounds = max_rounds - used_rounds
                    budget_note = (
                        f"\n\n[tool budget: used {used_rounds}/{max_rounds} tool rounds, "
                        f"{remaining_rounds} remaining]"
                    )
                    if remaining_rounds <= 0:
                        budget_note += (
                            "\n[tool budget exhausted: 0 tool rounds remaining. Do not call any "
                            "other tool. Provide your final answer now and hand control back to the user.]"
                        )
                    for call in tool_calls:
                        call = call if isinstance(call, dict) else {}
                        call_id = str(call.get("id") or f"call_{step}_{len(turn.get('tool_events', []))}")
                        result, call_stopped = self._execute_tool_call(
                            turn, record, call=call, registry=registry or ToolRegistry(),
                            filesystem=filesystem, cancel=cancel,
                        )
                        result = f"{result}{budget_note}"
                        function = call.get("function") if isinstance(call.get("function"), dict) else {}
                        name = str(function.get("name") or call.get("name") or "")
                        events = turn.setdefault("tool_events", [])
                        event = {
                            "call_id": call_id, "name": name, "result": result,
                            "status": "error" if result.startswith(("Tool error:", "FAILED:")) else (
                                "rejected" if result.startswith("Rejected by user") else "ok"),
                            "segment_index": len(turn.get("segments", [])),
                        }
                        events.append(event)
                        turn.setdefault("session_tools", []).append(event)
                        self.store.append_entry(record, {
                            "type": "message", "role": "tool", "content": result,
                            "tool_name": name, "tool_call_id": call_id,
                            "status": event["status"],
                        })
                        chat.history.append(ChatMessage("tool", result, tool_call_id=call_id))
                        if name == "read_resource":
                            try:
                                raw_args = function.get("arguments", call.get("arguments", {}))
                                if isinstance(raw_args, str):
                                    parsed_args = json.loads(raw_args)
                                elif isinstance(raw_args, dict):
                                    parsed_args = raw_args
                                else:
                                    parsed_args = {}
                                ref_value = parsed_args.get("ref") if isinstance(parsed_args, dict) else None
                                if isinstance(ref_value, str) and ref_value.strip():
                                    from .tools.resources import asset_is_active, resolve_resource
                                    target_ref = resolve_resource(record, ref_value)
                                    if target_ref.get("kind") == "asset":
                                        asset_id = str(target_ref.get("asset") or target_ref.get("value") or "")
                                        label = str(target_ref.get("label") or asset_id[:12])
                                        if vision_flag and asset_id and not asset_is_active(record, asset_id):
                                            normalized_img = normalize_asset(asset_id, label=label)
                                            note = (
                                                f"Image demandée via read_resource : {label} "
                                                f"(asset {asset_id})"
                                            )
                                            self.store.append_entry(record, {
                                                "type": "message", "role": "user", "content": note,
                                                "attachments": [{"asset": asset_id, "label": label}],
                                            })
                                            chat.history.append(ChatMessage(
                                                "user", note, images=[normalized_img.data_uri]
                                            ))
                            except Exception:
                                pass
                        if call_stopped:
                            stopped = True
                            break
                    if stopped:
                        break
                    if user_text is not None:
                        user_text = None
                        images = []
                    break
                if stopped:
                    break
                # If the inner retry loop finished without tool calls, stop.
                if not list(getattr(chat, "last_tool_calls", None) or []):
                    break
            if stopped:
                turn["status"] = "stopped"
            else:
                turn["status"] = "completed"
        except Exception as exc:
            turn["error"] = str(exc)
            turn["status"] = "error"
        finally:
            with self._lock:
                base_stats = serialize_stats(getattr(chat, "last_stats", None))
                if base_stats is not None:
                    base_stats["calls"] = context_calls
                    base_stats["context"] = turn.get("context")
                turn["stats"] = base_stats
                entry = self._find_entry(record, last_assistant_entry_id)
                if entry is not None:
                    if base_stats is not None:
                        entry["stats"] = base_stats
                        entry["context"] = turn.get("context")
                    entry["prompt_profile"] = turn.get("prompt_profile", "")
                turn["pending_approval"] = None
                if turn["status"] in {"completed", "stopped"}:
                    self._commit_turn(record, message, turn)
                elif turn["status"] == "error" and (turn["content"] or turn.get("session_tools")):
                    self._commit_turn(record, message, turn)
                self._active_local.pop(turn["turn_id"], None)
                self._cancel.pop(turn["turn_id"], None)
                self._threads.pop(turn["turn_id"], None)
                self._turn_records.pop(turn["turn_id"], None)
                turn["updated_at"] = time.time()

    @staticmethod
    def _restore_turn_display(turn: dict[str, Any], *, content_before: int,
                              reasoning_before: int, segment_before: int,
                              tool_calls_before: int) -> None:
        turn["content"] = str(turn.get("content") or "")[:content_before]
        turn["reasoning"] = str(turn.get("reasoning") or "")[:reasoning_before]
        segments = turn.get("segments") or []
        if len(segments) > segment_before:
            del segments[segment_before:]
        tool_calls = turn.get("tool_calls") or []
        if len(tool_calls) > tool_calls_before:
            del tool_calls[tool_calls_before:]
        turn["phase"] = "generating"
        turn["updated_at"] = time.time()

    def _overflow_compact(self, *, record: dict[str, Any], factory: Any,
                          provider_id: str, chat: Any, system_prompt: str,
                          window: int, caller: Callable[..., dict[str, Any]],
                          turn: dict[str, Any]) -> bool:
        try:
            result = self._run_compaction(
                record=record, factory=factory, provider_id=provider_id,
                model_id=chat.model, chat=chat, system_prompt=system_prompt,
                tools_schemas=list(getattr(chat, "tools", None) or []),
                window=window, reason="overflow", instructions="",
                caller=caller, turn=turn,
            )
            return result is not None
        except Exception as exc:
            if not turn.get("error"):
                turn["error"] = str(exc)
            return False

    def _commit_turn(self, record: dict[str, Any], message: str, turn: dict[str, Any]) -> None:
        try:
            self.store.append_audit(record, {
                "kind": "turn", "atelier": record["atelier"],
                "status": turn.get("status", ""), "turns": len(turn.get("tool_events", [])),
            })
            self.store.save(record)
        except Exception as exc:  # persistence must not crash the worker
            turn["error"] = f"Session save failed: {exc}"
            turn["status"] = "error"

    def turn_state(self, turn_id: str, atelier: str | None = None) -> dict[str, Any]:
        with self._lock:
            turn = self._turns.get(turn_id)
            if turn is None:
                raise ValueError("Turn not found.")
            if atelier is not None and turn.get("atelier", DEFAULT_ATELIER) != normalize_atelier(atelier):
                raise ValueError("Turn belongs to another atelier.")
            return dict(turn)

    def stop_turn(self, *, turn_id: str | None = None, session_id: str | None = None,
                  atelier: str | None = None) -> dict[str, Any]:
        atelier_id = normalize_atelier(atelier) if atelier is not None else None
        with self._lock:
            targets = []
            if turn_id:
                if turn_id not in self._turns:
                    raise ValueError("Turn not found.")
                turn = self._turns[turn_id]
                if atelier_id is not None and turn.get("atelier", DEFAULT_ATELIER) != atelier_id:
                    raise ValueError("Turn belongs to another atelier.")
                targets.append(turn_id)
            elif session_id:
                for tid, turn in self._turns.items():
                    if (turn.get("session_id") == session_id
                            and turn.get("status") in {"running", "awaiting_confirmation"}
                            and (atelier_id is None or turn.get("atelier", DEFAULT_ATELIER) == atelier_id)):
                        targets.append(tid)
                if not targets:
                    raise ValueError("No running turn for this session.")
            else:
                raise ValueError("Provide a turn_id or session_id.")
            for tid in targets:
                event = self._cancel.get(tid)
                if event is not None:
                    event.set()
                turn = self._turns.get(tid)
                if turn is not None and turn.get("status") in {"running", "awaiting_confirmation"}:
                    turn["status"] = "stopping"
                    turn["updated_at"] = time.time()
            return dict(self._turns[targets[0]])

    def _prune_turns(self) -> None:
        cutoff = time.time() - TURN_TTL_S
        finished = [
            tid for tid, turn in self._turns.items()
            if turn.get("status") != "running" and turn.get("updated_at", 0) < cutoff
            and tid not in self._threads
        ]
        for tid in sorted(finished, key=lambda key: self._turns[key].get("updated_at", 0)):
            if len(self._turns) <= 100:
                break
            self._turns.pop(tid, None)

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
