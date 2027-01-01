"""Provider factory: resolution, capabilities, sessions, concurrency, lifecycle.

Adapted from AI Studio core/providers.py (MIT, same author).
"""
from __future__ import annotations

import atexit
import os
import subprocess
import time
import uuid
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from app_paths import PROJECT_ROOT

from .adapters import AdapterContext, InventoryResult, ModelDescriptor, get_adapter
from .config import (
    ESSENTIAL_CAPABILITIES,
    ProviderCatalog,
    ProviderConfigError,
    ProviderSpec,
    ProviderUnavailableError,
    ThinkingSpec,
    resolve_capabilities,
    resolve_local,
)
from .context_window import build_context_capacity
from .contracts import (
    DEFAULT_MAX_HISTORY,
    ChatError,
    ChatSession,
)
from .env import load_env
from .http import JsonFetchResult, fetch_json_result, probe_ok, request_json
from .thinking import (
    ThinkingDecision,
    resolve_thinking_application,
    thinking_payload,
)


@dataclass(frozen=True)
class Degradation:
    provider: str
    model: str
    capability: str
    agents: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "capability": self.capability,
            "agents": list(self.agents),
        }


class ProviderRuntime:
    """Runtime of one provider: normalized streaming and verifiable lifecycle state."""

    STOP_TIMEOUT_S = 20.0

    def __init__(self, spec: ProviderSpec) -> None:
        self.spec = spec
        self._state = "idle"
        self._process: subprocess.Popen | None = None
        self._atexit_registered = False
        self._loaded_model: str | None = None
        self._identity: dict[str, Any] | None = None
        self._served_models: tuple[str, ...] = ()
        self._last_error: str | None = None

    def stream(self, session: Any, user_text: str | None, *, images: list[Any] | None = None) -> Iterator[Any]:
        adapter = get_adapter(self.spec)
        return adapter.stream(self.spec, session, user_text, images=images)

    def send(self, session: Any, user_text: str | None) -> None:
        for _event in self.stream(session, user_text):
            pass

    @property
    def state(self) -> str:
        return self._state

    @property
    def ensured(self) -> bool:
        """Backward-compatible readiness flag (derived from verified state)."""
        return self._state == "ready" and not self.exited()

    @property
    def loaded_model(self) -> str | None:
        return self._loaded_model

    @property
    def identity(self) -> dict[str, Any] | None:
        return dict(self._identity) if self._identity is not None else None

    @property
    def served_models(self) -> tuple[str, ...]:
        return self._served_models

    @property
    def last_error(self) -> str | None:
        return self._last_error

    @property
    def owns_process(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def mark_starting(self, *, identity: dict[str, Any] | None = None) -> None:
        self._state = "starting"
        self._last_error = None
        self._loaded_model = None
        self._served_models = ()
        if identity is not None:
            self._identity = dict(identity)

    def mark_ready(self, *, model: str | None = None, identity: dict[str, Any] | None = None,
                   served_models: Iterable[str] | None = None) -> None:
        self._state = "ready"
        self._last_error = None
        self._loaded_model = str(model).strip() if model and str(model).strip() else None
        if identity is not None:
            self._identity = dict(identity)
        if served_models is not None:
            self._served_models = tuple(str(item) for item in served_models if str(item).strip())

    def mark_failed(self, error: str | None = None) -> None:
        self._state = "failed"
        self._last_error = str(error)[:300] if error else None
        self._loaded_model = None
        self._served_models = ()

    def invalidate(self, error: str | None = None) -> None:
        if self.exited():
            self.stop()
        self._state = "idle"
        self._loaded_model = None
        self._served_models = ()
        self._last_error = str(error)[:300] if error else None

    def start_managed(self, spec: ProviderSpec) -> None:
        """Launch a local server for a managed provider (owned process)."""
        if self._process is not None and self._process.poll() is None:
            self._state = "starting"
            return
        if not spec.command:
            raise ProviderUnavailableError(
                f"provider {spec.provider_id!r} : lifecycle managed sans `command` "
                f"ni `directory` exploitable"
            )
        cwd = os.path.expanduser(spec.directory) if spec.directory else None
        # STRATA_EXECV=1 makes PolyStrata exec into the real server on launch;
        # STRATA_EXIT_WITH_PARENT=1 enables PolyStrata's parent watcher so the
        # managed server (and its engine, via serve/lifeline) never outlives
        # SpaghUI, even on crash/kill.
        env = {**os.environ, "STRATA_EXECV": "1", "STRATA_EXIT_WITH_PARENT": "1"}
        stdout: Any = subprocess.DEVNULL
        stderr: Any = subprocess.DEVNULL
        log_handle = None
        if spec.kind == "basalt":
            log_dir = PROJECT_ROOT / "data" / "nex_agent"
            log_dir.mkdir(parents=True, exist_ok=True)
            log_handle = open(log_dir / "basalt.log", "ab", buffering=0)
            stdout, stderr = log_handle, subprocess.STDOUT
        try:
            self._process = subprocess.Popen(
                list(spec.command), cwd=cwd, env=env,
                stdout=stdout, stderr=stderr,
            )
        except OSError as exc:
            raise ProviderUnavailableError(
                f"provider {spec.provider_id!r} : lancement impossible ({exc})"
            ) from exc
        finally:
            if log_handle is not None:
                log_handle.close()
        self.mark_starting()
        if not self._atexit_registered:
            atexit.register(self.stop)
            self._atexit_registered = True

    def exited(self) -> bool:
        """True when an owned managed process has already terminated."""
        return self._process is not None and self._process.poll() is not None

    def stop(self) -> None:
        process = self._process
        self._process = None
        self._state = "stopped"
        self._loaded_model = None
        self._served_models = ()
        self._last_error = None
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=self.STOP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def probe_capacity(capacity_url: str, timeout: float = 2.0) -> int | None:
    payload = request_json(capacity_url, timeout=timeout)
    slots = payload.get("total_slots") if isinstance(payload, dict) else None
    return int(slots) if isinstance(slots, int) and not isinstance(slots, bool) and slots > 0 else None


def probe_models(models_url: str, token: str | None = None, timeout: float = 2.0) -> list[str] | None:
    payload = request_json(models_url, token=token, timeout=timeout)
    if payload is None:
        return None
    entries = payload.get("data")
    if not isinstance(entries, list):
        entries = payload.get("models")
    if not isinstance(entries, list):
        return None
    ids: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        ident = entry.get("id", entry.get("name"))
        if isinstance(ident, str) and ident.strip():
            ids.append(ident.strip())
    return ids


def probe_loaded_model(models_url: str, token: str | None = None, timeout: float = 2.0) -> str | None:
    payload = request_json(models_url, token=token, timeout=timeout)
    if payload is None:
        return None
    entries = payload.get("data")
    if not isinstance(entries, list):
        return None
    ids: list[str] = []
    loaded: str | None = None
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        ident = entry.get("id")
        if not isinstance(ident, str) or not ident.strip():
            continue
        ids.append(ident.strip())
        status = entry.get("status")
        status_value = status.get("value") if isinstance(status, dict) else status
        if status_value == "loaded":
            loaded = ident.strip()
    if loaded is not None:
        return loaded
    return ids[0] if len(ids) == 1 else None


CONTEXT_CAPACITY_TTL_S = 60.0
INVENTORY_CACHE_TTL_S = 30.0


class ProviderFactory:
    """Factory of provider sessions: resolution, capabilities, concurrency."""

    def __init__(
        self,
        catalog: ProviderCatalog,
        *,
        default_model: str = "",
        require_api_keys: bool = True,
        env: Mapping[str, str] | None = None,
        capacity_probe: Callable[[str], int | None] | None = None,
        token_overrides: Mapping[str, str] | None = None,
        model_override: str | None = None,
        models_probe: Callable[[str, str | None], list[str] | None] | None = None,
        loaded_model_probe: Callable[[str, str | None], str | None] | None = None,
        thinking_probe: Callable[[ProviderSpec, str, str | None], ThinkingSpec | None] | None = None,
        probe_thinking_enabled: bool = True,
        fetch_json: Callable[..., dict[str, Any] | None] | None = None,
        upstream_list: Callable[[str], list[dict[str, Any]]] | None = None,
        release_models: Callable[[ProviderSpec], object] | None = None,
        inventory_ttl: float = INVENTORY_CACHE_TTL_S,
    ) -> None:
        self.catalog = catalog
        self.default_model = default_model
        self.require_api_keys = require_api_keys
        self._env = dict(env) if env is not None else None
        self._capacity_probe = capacity_probe or probe_capacity
        self._token_overrides = dict(token_overrides or {})
        self._model_override = (model_override or "").strip() or None
        self._models_probe = models_probe or (lambda url, token: probe_models(url, token))
        self._loaded_model_probe = loaded_model_probe or (lambda url, token: probe_loaded_model(url, token))
        self._thinking_probe = thinking_probe
        self._probe_thinking_enabled = probe_thinking_enabled
        self._fetch_json = fetch_json or request_json
        if fetch_json is not None:
            self._fetch_json_result = self._wrap_fetch_result(fetch_json)
        else:
            self._fetch_json_result = fetch_json_result
        self._upstream_list = upstream_list or self._default_upstream_list
        self._release_models = release_models or self._default_release_models
        self._effective_models: dict[tuple[str, str], str] = {}
        self._runtimes: dict[str, ProviderRuntime] = {}
        self._limits: dict[str, int] = {}
        self._tokens: dict[str, str | None] = {}
        self._thinking: dict[tuple[str, str], ThinkingSpec] = {}
        self._context_capacity: dict[tuple[str, str], tuple[float, dict[str, Any]]] = {}
        self._inventory_ttl = max(0.0, float(inventory_ttl))
        self._inventory_cache: dict[str, tuple[float, InventoryResult]] = {}
        self._degradations: dict[tuple[str, str, str], list[str]] = {}
        self._adapter_ctx = AdapterContext(
            token_for=self._token_for,
            probe_ok=lambda url: probe_ok(url),
            request_json=self._fetch_json,
            models_probe=self._models_probe,
            loaded_model_probe=self._loaded_model_probe,
            capacity_probe=self._capacity_probe,
            upstream_list=self._upstream_list,
            release_local_models=lambda spec: self._release_models(spec),
            release_competing=self._release_competing_local_resources,
            record_effective_model=lambda provider_id, model_id, loaded: self._effective_models.__setitem__(
                (provider_id, model_id), loaded
            ),
            model_override=self._model_override,
            request_json_result=self._fetch_json_result,
        )

    @staticmethod
    def _wrap_fetch_result(fetch: Callable[..., dict[str, Any] | None]):
        def wrapped(url: str, **kwargs: Any) -> JsonFetchResult:
            payload = fetch(url, **kwargs)
            if payload is None:
                return JsonFetchResult(ok=False, error="unavailable",
                                       detail="requête sans réponse exploitable")
            return JsonFetchResult(ok=True, payload=payload, status=200)
        return wrapped

    @staticmethod
    def _default_upstream_list(directory: str) -> list[dict[str, Any]]:
        from .resources import list_upstream_models
        return list_upstream_models(directory)

    @staticmethod
    def _default_release_models(spec: ProviderSpec) -> list[str]:
        from .resources import release_ollama_models
        return release_ollama_models(spec.base_url)

    def runtime(self, provider_id: str) -> ProviderRuntime:
        runtime = self._runtimes.get(provider_id)
        if runtime is None:
            runtime = ProviderRuntime(self.catalog.get(provider_id))
            self._runtimes[provider_id] = runtime
        return runtime

    def resolve(self, *, provider: str | None, model: str | None) -> tuple[str, str]:
        provider_id = provider if provider is not None else self.catalog.default
        spec = self.catalog.get(provider_id)
        model_id = (
            (model or "").strip()
            or (self._model_override or "")
            or (spec.default_model or "").strip()
            or self.default_model.strip()
        )
        if not model_id:
            raise ProviderConfigError(
                f"modèle vide pour le provider {provider_id!r} (pas de model, "
                "pas de default_model déclaré, et modèle par défaut du run absent)"
            )
        return provider_id, model_id

    def effective_model(self, provider_id: str, model_id: str) -> str:
        return self._effective_models.get((provider_id, model_id), model_id)

    def inventory_models(self, provider_id: str) -> InventoryResult:
        spec = self.catalog.get(provider_id)
        self._token_for(spec)
        now = time.monotonic()
        cached = self._inventory_cache.get(provider_id)
        if cached is not None and now - cached[0] < self._inventory_ttl:
            return cached[1]
        result = get_adapter(spec).list_models(spec, self._adapter_ctx)
        self._inventory_cache[provider_id] = (now, result)
        return result

    def invalidate_inventory(self, provider_id: str | None = None) -> None:
        if provider_id is None:
            self._inventory_cache.clear()
            return
        self._inventory_cache.pop(provider_id, None)

    def list_models(self, provider_id: str) -> list[ModelDescriptor]:
        result = self.inventory_models(provider_id)
        if result.error is not None:
            raise ProviderUnavailableError(result.error.message)
        return list(result.models)

    def validate_model(self, provider_id: str, model_id: str) -> ModelDescriptor | None:
        """Validate a model against a live/authoritative inventory.

        Returns the matching descriptor (possibly canonicalising a label/file
        request to the served id), or None when the provider inventory is
        unavailable (offline permissive mode to preserve session preparation).
        Raises ProviderConfigError when an authoritative inventory does not
        contain the requested model.
        """
        spec = self.catalog.get(provider_id)
        self._token_for(spec)
        result = self.inventory_models(provider_id)
        if result.error is not None:
            return None
        descriptors = list(result.models)
        if not descriptors:
            return None
        wanted = str(model_id or "").strip()
        for descriptor in descriptors:
            if wanted in {
                descriptor.id, descriptor.alias, descriptor.label, descriptor.name,
            }:
                if not descriptor.eligible_agent:
                    raise ProviderConfigError(
                        f"modèle {wanted!r} non éligible agent pour le provider "
                        f"{provider_id!r} (streaming/tools/usage requis)"
                    )
                return descriptor
        available = sorted({descriptor.id for descriptor in descriptors})
        preview = ", ".join(available[:20]) + ("…" if len(available) > 20 else "")
        raise ProviderConfigError(
            f"modèle {wanted!r} absent du provider {provider_id!r} — "
            f"disponibles : [{preview}]"
        )

    def vision_capable(self, provider_id: str, model_id: str) -> bool:
        spec = self.catalog.get(provider_id)
        self._token_for(spec)
        return bool(get_adapter(spec).describe_vision(spec, model_id, self._adapter_ctx))

    def resolve_context_capacity(self, provider_id: str, model_id: str) -> dict[str, Any]:
        """Resolve the context window capacity for a provider/model (cached)."""
        spec = self.catalog.get(provider_id)
        key = (provider_id, model_id)
        now = time.monotonic()
        cached = self._context_capacity.get(key)
        if cached is not None and now - cached[0] < CONTEXT_CAPACITY_TTL_S:
            return dict(cached[1])
        caps = resolve_capabilities(spec, model_id)
        probed: dict[str, Any] = {}
        try:
            probed = get_adapter(spec).probe_context(spec, model_id, self._adapter_ctx) or {}
        except Exception:
            probed = {}
        capacity = build_context_capacity(
            architecture_context=probed.get("architecture_context"),
            provider_context=probed.get("provider_context"),
            configured_context=caps.context_window,
        )
        self._context_capacity[key] = (now, capacity)
        return dict(capacity)

    def _get_env(self) -> Mapping[str, str]:
        return self._env if self._env is not None else load_env()

    def _token_for(self, spec: ProviderSpec) -> str | None:
        if spec.provider_id in self._tokens:
            return self._tokens[spec.provider_id]
        override = self._token_overrides.get(spec.provider_id)
        token: str | None = None
        if override is not None and override.strip():
            token = override.strip()
        elif spec.api_key_env is not None:
            raw = self._get_env().get(spec.api_key_env, "")
            token = raw.strip() or None
        if (token is None and self.require_api_keys
                and spec.lifecycle == "remote" and spec.api_key_env is not None):
            raise ProviderConfigError(
                f"clé API absente : variable {spec.api_key_env} requise pour le provider {spec.provider_id!r}"
            )
        self._tokens[spec.provider_id] = token
        return token

    def token_present(self, provider_id: str) -> bool:
        spec = self.catalog.get(provider_id)
        try:
            return self._token_for(spec) is not None
        except ProviderConfigError:
            return False

    def _record_degradation(self, provider_id: str, model: str, capability: str, handle: str) -> None:
        key = (provider_id, model, capability)
        agents = self._degradations.setdefault(key, [])
        if handle and handle not in agents:
            agents.append(handle)

    def degradations(self) -> list[Degradation]:
        return [
            Degradation(provider=provider, model=model, capability=capability, agents=tuple(agents))
            for (provider, model, capability), agents in self._degradations.items()
        ]

    def build_session(
        self,
        handle: str,
        *,
        provider: str | None = None,
        model: str | None = None,
        system_prompt: str | None = None,
        max_history: int = DEFAULT_MAX_HISTORY,
        temperature: float | None = None,
        seed: int | None = None,
        max_tokens: int | None = None,
        thinking: bool | str | None = None,
        tools: list[dict[str, Any]] | None = None,
        timeout: float | None = None,
    ) -> ChatSession:
        provider_id, model_id = self.resolve(provider=provider, model=model)
        effective_model_id = self.effective_model(provider_id, model_id)
        spec = self.catalog.get(provider_id)
        caps = resolve_capabilities(spec, model_id)
        missing = [name for name in ESSENTIAL_CAPABILITIES if not getattr(caps, name)]
        if missing:
            raise ProviderConfigError(
                f"capacité(s) essentielle(s) absente(s) pour {provider_id}/{model_id} : {missing}"
            )
        token = self._token_for(spec)
        extra_headers: dict[str, str] = {}
        if spec.session_header:
            extra_headers[spec.session_header] = f"ses_{uuid.uuid4().hex}"
        eff_temperature = temperature
        if temperature is not None and not caps.temperature:
            self._record_degradation(provider_id, model_id, "temperature", handle)
            eff_temperature = None
        eff_seed = seed
        if seed is not None and not caps.seed:
            self._record_degradation(provider_id, model_id, "seed", handle)
            eff_seed = None
        want_effort: str | None = None
        want_think: bool | str | None = None
        want_thinking_control: dict[str, Any] | None = None
        canonical_thinking: str | None = None
        decision = self.thinking_decision_for(provider_id, model_id, thinking=thinking)
        if decision.degraded:
            self._record_degradation(provider_id, model_id, "thinking", handle)
        if decision.applied is not None:
            canonical_thinking = decision.applied
            if decision.param == "think":
                wire = decision.value
                want_think = wire if isinstance(wire, bool) else str(wire)
            elif decision.param == "thinking":
                want_thinking_control = dict(decision.value) if isinstance(decision.value, dict) else None
            else:
                want_effort = str(decision.value)
        elif not decision.descriptor.supported:
            self._record_degradation(provider_id, model_id, "thinking", handle)
        kwargs: dict[str, Any] = {}
        if timeout is not None:
            kwargs["timeout"] = float(timeout)
        return ChatSession(
            url=spec.chat_url,
            model=effective_model_id,
            token=token,
            system_prompt=system_prompt,
            max_history=max_history,
            temperature=eff_temperature,
            seed=eff_seed,
            max_tokens=max_tokens,
            reasoning_effort=want_effort,
            think=want_think,
            thinking=canonical_thinking,
            thinking_control=want_thinking_control,
            tools=list(tools) if tools else [],
            extra_headers=extra_headers,
            **kwargs,
        )

    def stream_fn(self, provider_id: str) -> Callable[..., Iterator[Any]]:
        return self.runtime(provider_id).stream

    def send_fn(self, provider_id: str) -> Callable[[Any, str | None], None]:
        return self.runtime(provider_id).send

    def default_model_for(self, provider_id: str) -> str:
        spec = self.catalog.get(provider_id)
        override = (self._model_override or "").strip()
        if override:
            return override
        declared = (spec.default_model or "").strip()
        if declared:
            return declared
        return self.default_model.strip()

    def thinking_decision_for(self, provider_id: str, model_id: str, *, thinking: bool | str | None = None) -> ThinkingDecision:
        spec = self.catalog.get(provider_id)
        is_default_model = bool(model_id and model_id == self.default_model_for(provider_id))
        allow_probe = thinking is not None or is_default_model
        descriptor = self.thinking_for(provider_id, model_id, allow_probe=allow_probe)
        default_thinking = spec.default_thinking if is_default_model else None
        return resolve_thinking_application(
            descriptor,
            requested=thinking,
            default_thinking=default_thinking,
            is_default_model=is_default_model,
        )

    def thinking_for(self, provider_id: str, model_id: str, *, allow_probe: bool = True) -> ThinkingSpec:
        key = (provider_id, model_id)
        cached = self._thinking.get(key)
        if cached is not None:
            return cached
        spec = self.catalog.get(provider_id)
        adapter = get_adapter(spec)
        result: ThinkingSpec | None = None
        if allow_probe and self._probe_thinking_enabled:
            if self._thinking_probe is not None:
                result = self._thinking_probe(spec, model_id, self._token_for(spec))
            else:
                result = adapter.probe_thinking(spec, model_id, self._token_for(spec))
        if result is None:
            result = adapter.describe_thinking(spec, model_id)
        self._thinking[key] = result
        return result

    def concurrency_limit(self, provider_id: str) -> int:
        if provider_id in self._limits:
            return self._limits[provider_id]
        spec = self.catalog.get(provider_id)
        limit: int | None = spec.max_concurrent
        if limit is None and spec.capacity_url is not None:
            slots = get_adapter(spec).probe_capacity(spec, self._adapter_ctx)
            if slots is not None and slots > 0:
                limit = slots
        value = limit if limit is not None else 1
        self._limits[provider_id] = value
        return value

    def _release_competing_local_resources(self, target_provider_id: str) -> None:
        for provider_id, spec in self.catalog.providers.items():
            if provider_id == target_provider_id:
                continue
            get_adapter(spec).release_competing_resources(spec, self._adapter_ctx)

    def check_local_exclusivity(self, assignments: Mapping[str, tuple[str, str]]) -> None:
        local_pairs: dict[tuple[str, str], list[str]] = {}
        for handle, (provider_id, model_id) in assignments.items():
            spec = self.catalog.get(provider_id)
            if resolve_local(spec, model_id):
                local_pairs.setdefault((provider_id, model_id), []).append(handle)
        if len(local_pairs) > 1:
            details = "; ".join(
                f"{provider_id}/{model_id} ({', '.join(agents)})"
                for (provider_id, model_id), agents in sorted(local_pairs.items())
            )
            raise ProviderConfigError(
                f"plus d'un couple local distinct dans le run (un seul autorisé, fournisseur par défaut compris) : {details}"
            )

    def ensure_ready(
        self,
        provider_ids: Iterable[str],
        *,
        models_by_provider: Mapping[str, str] | None = None,
        allow_model_switch: bool = False,
        on_stage: Callable[[str], None] | None = None,
    ) -> None:
        desired_models = models_by_provider or {}
        for provider_id in dict.fromkeys(provider_ids):
            spec = self.catalog.get(provider_id)
            if spec.api_key_env is not None and self.require_api_keys:
                self._token_for(spec)
            runtime = self.runtime(provider_id)
            adapter = get_adapter(spec)
            try:
                adapter.ensure_ready(
                    spec, runtime,
                    desired_model=desired_models.get(provider_id),
                    allow_model_switch=allow_model_switch,
                    ctx=self._adapter_ctx,
                    on_stage=on_stage,
                )
            except TypeError as exc:
                if "on_stage" not in str(exc):
                    raise
                adapter.ensure_ready(
                    spec, runtime,
                    desired_model=desired_models.get(provider_id),
                    allow_model_switch=allow_model_switch,
                    ctx=self._adapter_ctx,
                )

    def stop(self) -> None:
        for runtime in self._runtimes.values():
            runtime.stop()
