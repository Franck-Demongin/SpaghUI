"""Provider adapter contract, static registry and per-kind adapters.

Adapted from AI Studio core/providers_adapters.py (MIT, same author).
"""
from __future__ import annotations

import time
import urllib.parse
from pathlib import Path
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from typing import Any, ClassVar

from .client import send_events
from .config import (
    ADAPTER_KINDS,
    OPENCODE_CONSOLE_MODELS_URL,
    CapabilitiesSpec,
    ProviderConfigError,
    ProviderSpec,
    ProviderUnavailableError,
    ThinkingSpec,
    normalize_thinking_value,
    resolve_capabilities,
    resolve_local,
    sort_thinking_values,
)
from .contracts import ChatSession
from .context_window import (
    parse_health_context,
    parse_models_entry_context,
    parse_ollama_ps_context,
    parse_ollama_show_context,
    parse_props_context,
)
from .http import JsonFetchResult, derive_url, request_json
from .ollama_native import stream_ollama_native
from .thinking import (
    _thinking_from_polystrata_props,
    thinking_from_basalt_entry,
    thinking_from_basalt_payload,
    thinking_from_opencode_entry,
    thinking_from_ollama_show,
)


#: Bounded startup wait for managed local servers (PolyStrata model load can be slow).
READY_TIMEOUT_S = 180.0
POLL_INTERVAL_S = 0.5


def wait_until_ready(ctx: AdapterContext, probe_url: str, runtime: Any = None, *,
                     timeout: float | None = None, interval: float | None = None) -> None:
    """Poll the readiness probe after launching a managed server."""
    limit = READY_TIMEOUT_S if timeout is None else timeout
    delay = POLL_INTERVAL_S if interval is None else interval
    deadline = time.monotonic() + limit
    while True:
        if runtime is not None and hasattr(runtime, "exited") and runtime.exited():
            raise ProviderUnavailableError(
                "Le serveur local s'est arrêté pendant le démarrage "
                f"(sonde {probe_url})."
            )
        if ctx.probe_ok(probe_url):
            return
        if time.monotonic() >= deadline:
            raise ProviderUnavailableError(
                f"Le serveur local n'est pas prêt après {limit:.0f} s (sonde {probe_url})."
            )
        time.sleep(delay)


def _runtime_state(runtime: Any) -> str:
    state = getattr(runtime, "state", None)
    if isinstance(state, str):
        return state
    return "ready" if getattr(runtime, "ensured", False) else "idle"


def _mark_ready(runtime: Any, *, model: str | None = None,
                identity: dict[str, Any] | None = None,
                served_models: tuple[str, ...] | list[str] | None = None) -> None:
    try:
        runtime.mark_ready(model=model, identity=identity, served_models=served_models)
    except TypeError:
        runtime.mark_ready()


def _runtime_exited(runtime: Any) -> bool:
    checker = getattr(runtime, "exited", None)
    return bool(checker()) if callable(checker) else False


def _stage(on_stage: Any, stage: str) -> None:
    if callable(on_stage):
        try:
            on_stage(stage)
        except Exception:
            pass


@dataclass(frozen=True)
class InventoryError:
    kind: str
    message: str
    status: int | None = None


@dataclass(frozen=True)
class ModelDescriptor:
    id: str
    name: str
    capabilities: CapabilitiesSpec
    thinking: ThinkingSpec
    local: bool
    source: str = "config"
    loaded: bool = False
    current: bool = False
    eligible_agent: bool = True
    error: str | None = None
    label: str | None = None
    alias: str | None = None
    provenance: str | None = None
    state: str = "unknown"
    warnings: tuple[str, ...] = ()
    size_bytes: int | None = None
    parameters: str | int | None = None
    quantization: str | None = None

    def as_dict(self) -> dict[str, Any]:
        from .config import thinking_to_dict
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label or self.name,
            "alias": self.alias,
            "local": self.local,
            "eligible_agent": self.eligible_agent,
            "source": self.source,
            "provenance": self.provenance,
            "state": self.state,
            "loaded": self.loaded,
            "current": self.current,
            "error": self.error,
            "warnings": list(self.warnings),
            "size_bytes": self.size_bytes,
            "parameters": self.parameters,
            "quantization": self.quantization,
            "thinking": thinking_to_dict(self.thinking),
            "capabilities": {
                "streaming": self.capabilities.streaming,
                "tools": self.capabilities.tools,
                "usage": self.capabilities.usage,
                "seed": self.capabilities.seed,
                "temperature": self.capabilities.temperature,
                "vision": self.capabilities.vision,
                "context_window": self.capabilities.context_window,
            },
        }


@dataclass(frozen=True)
class InventoryResult:
    models: list[ModelDescriptor] = field(default_factory=list)
    error: InventoryError | None = None
    warning: str | None = None
    degraded: bool = False
    state: str = "ok"


@dataclass
class AdapterContext:
    token_for: Callable[[ProviderSpec], str | None]
    probe_ok: Callable[[str], bool]
    request_json: Callable[..., dict[str, Any] | None]
    models_probe: Callable[[str, str | None], list[str] | None]
    loaded_model_probe: Callable[[str, str | None], str | None]
    capacity_probe: Callable[[str], int | None]
    upstream_list: Callable[[str], list[dict[str, Any]]]
    release_local_models: Callable[[ProviderSpec], Any]
    release_competing: Callable[[str], None]
    record_effective_model: Callable[[str, str, str], None]
    model_override: str | None = None
    request_json_result: Callable[..., JsonFetchResult] | None = None


def eligible_agent(caps: CapabilitiesSpec) -> bool:
    return bool(caps.streaming and caps.tools and caps.usage)


@dataclass(frozen=True)
class AdapterDefaults:
    base_url: str | None = None
    lifecycle: str = "remote"
    probe_path: str | None = None
    capacity_path: str | None = None
    check_models: bool = True
    local: bool | None = None
    session_header: str | None = None
    capabilities: CapabilitiesSpec = field(default_factory=CapabilitiesSpec)


def _positive_int(value: Any) -> int | None:
    if type(value) is int and value > 0:
        return value
    return None


def _clean_text(value: Any) -> str | None:
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned:
            return cleaned
    return None


def _ollama_metadata(entry: dict[str, Any], show: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize Ollama /api/tags details (and /api/show fallback) metadata."""
    details = entry.get("details") if isinstance(entry.get("details"), dict) else {}
    show_details = show.get("details") if isinstance(show, dict) and isinstance(show.get("details"), dict) else {}
    size_bytes = _positive_int(entry.get("size"))
    parameters = _clean_text(details.get("parameter_size")) or _clean_text(show_details.get("parameter_size"))
    quantization = (
        _clean_text(details.get("quantization_level"))
        or _clean_text(show_details.get("quantization_level"))
    )
    context = _positive_int(details.get("context_length"))
    if context is None and isinstance(show, dict):
        parsed_context = parse_ollama_show_context(show)
        context = parsed_context.get("provider_context") or parsed_context.get("architecture_context")
    return {
        "size_bytes": size_bytes,
        "parameters": parameters,
        "quantization": quantization,
        "context": context,
    }


def _polystrata_profile(entry: dict[str, Any]) -> dict[str, Any] | None:
    config = entry.get("source_config") if isinstance(entry, dict) else None
    if not isinstance(config, str) or not config:
        return None
    try:
        import json
        from pathlib import Path
        data = json.loads(Path(config).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _polystrata_profile_vision(profile: dict[str, Any] | None) -> bool:
    if not isinstance(profile, dict):
        return False
    vision = profile.get("vision")
    if not isinstance(vision, dict):
        return False
    mmproj = vision.get("mmproj")
    if not isinstance(mmproj, str) or not mmproj or not Path(mmproj).is_file():
        return False
    exe = vision.get("exe")
    if isinstance(exe, str) and exe and not Path(exe).is_file():
        return False
    return True


def _polystrata_profile_max_context(profile: dict[str, Any] | None) -> int | None:
    if not isinstance(profile, dict):
        return None
    args = profile.get("args")
    if not isinstance(args, list):
        return None
    for index, value in enumerate(args):
        if value == "--max-context" and index + 1 < len(args):
            candidate = args[index + 1]
            if isinstance(candidate, str) and candidate.isdigit():
                candidate = int(candidate)
            return _positive_int(candidate)
        if isinstance(value, str) and value.startswith("--max-context="):
            raw = value.split("=", 1)[1]
            if raw.isdigit():
                parsed = _positive_int(int(raw))
                if parsed is not None:
                    return parsed
    return None


def _opencode_console_models(payload: Any, spec: ProviderSpec) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        return None
    keys = [_opencode_console_key(spec)]
    if "opencode" not in keys:
        keys.append("opencode")
    for key in keys:
        provider = payload.get(key)
        models = provider.get("models") if isinstance(provider, dict) else None
        if isinstance(models, dict):
            return models
    return None


def _opencode_entry_context(entry: dict[str, Any]) -> int | None:
    limit = entry.get("limit") if isinstance(entry, dict) else None
    if isinstance(limit, dict):
        return _positive_int(limit.get("context"))
    return None


class ProviderAdapter(ABC):
    kind: ClassVar[str]
    defaults: ClassVar[AdapterDefaults] = AdapterDefaults()

    @abstractmethod
    def stream(self, spec: ProviderSpec, session: ChatSession, user_text: str | None, *, images: list[Any] | None = None) -> Iterator[Any]:
        ...

    @abstractmethod
    def describe_thinking(self, spec: ProviderSpec, model: str) -> ThinkingSpec:
        ...

    @abstractmethod
    def probe_thinking(self, spec: ProviderSpec, model: str, token: str | None = None, *, fetch: Callable[..., dict[str, Any] | None] | None = None, timeout: float = 2.0) -> ThinkingSpec | None:
        ...

    @abstractmethod
    def list_models(self, spec: ProviderSpec, ctx: AdapterContext) -> InventoryResult:
        ...

    @abstractmethod
    def probe_capacity(self, spec: ProviderSpec, ctx: AdapterContext) -> int | None:
        ...

    @abstractmethod
    def probe_loaded_model(self, spec: ProviderSpec, token: str | None, ctx: AdapterContext) -> str | None:
        ...

    @abstractmethod
    def ensure_ready(self, spec: ProviderSpec, runtime: Any, *, desired_model: str | None, allow_model_switch: bool, ctx: AdapterContext, on_stage: Any = None) -> None:
        ...

    def probe_vision(self, spec: ProviderSpec, model: str, ctx: AdapterContext) -> bool | None:
        """Optional provider probe; None means fall back to declared capability."""
        return None

    def describe_vision(self, spec: ProviderSpec, model: str, ctx: AdapterContext) -> bool:
        caps = resolve_capabilities(spec, model)
        probed = self.probe_vision(spec, model, ctx)
        return bool(caps.vision or probed) if probed is not None else bool(caps.vision)

    def probe_context(self, spec: ProviderSpec, model: str, ctx: AdapterContext) -> dict[str, Any]:
        """Optional provider probe for declared context capacities."""
        return {}

    def release_competing_resources(self, spec: ProviderSpec, ctx: AdapterContext) -> None:
        return None


class OpenAIChatAdapter(ProviderAdapter):
    """OpenAI Chat Completions family (SSE, /models inventory)."""

    kind = "openai-chat"
    defaults = AdapterDefaults(lifecycle="remote", capabilities=CapabilitiesSpec())

    def stream(self, spec, session, user_text, *, images=None):
        return send_events(session, user_text, images=images)

    def describe_thinking(self, spec, model):
        caps = resolve_capabilities(spec, model)
        if caps.thinking is not None:
            return caps.thinking
        default_thinking = self.defaults.capabilities.thinking
        if default_thinking is not None:
            return default_thinking
        return ThinkingSpec(supported=False, source="default")

    def probe_thinking(self, spec, model, token=None, *, fetch=None, timeout=2.0):
        return None

    def list_models(self, spec, ctx):
        token = ctx.token_for(spec)
        payload = ctx.request_json(spec.models_url, token=token, timeout=2.5)
        if payload is None:
            return InventoryResult([], InventoryError(
                "unavailable", f"provider {spec.provider_id!r} injoignable ou inventaire illisible"))
        entries = payload.get("data")
        if not isinstance(entries, list):
            entries = payload.get("models")
        if not isinstance(entries, list):
            return InventoryResult([], InventoryError(
                "format", f"inventaire illisible pour {spec.provider_id!r}"))
        models: list[ModelDescriptor] = []
        seen: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            ident = entry.get("id") or entry.get("name")
            if not isinstance(ident, str) or not ident.strip():
                continue
            ident = ident.strip()
            if ident in seen:
                continue
            seen.add(ident)
            caps = resolve_capabilities(spec, ident)
            models.append(ModelDescriptor(
                id=ident, name=ident, capabilities=caps,
                thinking=self.describe_thinking(spec, ident),
                local=resolve_local(spec, ident), source="probe",
                eligible_agent=eligible_agent(caps),
            ))
        return InventoryResult(models)

    def probe_capacity(self, spec, ctx):
        if spec.capacity_url is None:
            return None
        return ctx.capacity_probe(spec.capacity_url)

    def probe_loaded_model(self, spec, token, ctx):
        return ctx.loaded_model_probe(spec.models_url, token)

    def probe_context(self, spec, model, ctx):
        token = ctx.token_for(spec)
        payload = ctx.request_json(spec.models_url, token=token, timeout=1.5)
        value = parse_models_entry_context(payload, model)
        return {"provider_context": value} if value is not None else {}

    def ensure_ready(self, spec, runtime, *, desired_model, allow_model_switch, ctx, on_stage=None):
        if spec.lifecycle == "remote":
            if spec.api_key_env is not None and ctx.token_for(spec) is None:
                raise ProviderConfigError(
                    f"clé API absente : variable {spec.api_key_env} requise pour le provider {spec.provider_id!r}")
            _mark_ready(runtime, model=desired_model)
            return
        if _runtime_exited(runtime):
            runtime.invalidate("processus managé arrêté")
            runtime.stop()
        probe = spec.probe_url or derive_url(spec.base_url, "/health") or spec.models_url
        if spec.lifecycle == "external":
            if not ctx.probe_ok(probe):
                invalidate = getattr(runtime, "invalidate", None)
                if callable(invalidate):
                    invalidate(f"serveur injoignable ({probe})")
                raise ProviderUnavailableError(
                    f"provider {spec.provider_id!r} indisponible (sonde {probe}) — démarrer le service manuellement")
            if desired_model and resolve_local(spec, desired_model):
                _stage(on_stage, "loading_model")
            _mark_ready(runtime, model=desired_model)
            return
        # managed: reuse a verified running server, otherwise launch an owned one
        if ctx.probe_ok(probe):
            _mark_ready(runtime, model=desired_model)
            return
        ctx.release_competing(spec.provider_id)
        _stage(on_stage, "starting_server")
        runtime.start_managed(spec)
        try:
            wait_until_ready(ctx, probe, runtime)
            _stage(on_stage, "loading_model")
            _mark_ready(runtime, model=desired_model)
        except Exception:
            runtime.stop()
            raise


class OllamaNativeAdapter(OpenAIChatAdapter):
    """Ollama local family: native /api/chat and /api/tags."""

    kind = "ollama-native"
    defaults = AdapterDefaults(
        base_url="http://127.0.0.1:11434/v1",
        lifecycle="external",
        probe_path="/api/tags",
        local=True,
        capabilities=CapabilitiesSpec(
            seed=True,
            temperature=True,
            thinking=ThinkingSpec(
                supported=True, values=("off", "on"),
                request_param="think", response_field="reasoning", source="config"),
        ),
    )

    def stream(self, spec, session, user_text, *, images=None):
        from .ollama_native import native_chat_url
        return stream_ollama_native(native_chat_url(spec.base_url), session, user_text, images=images)

    def probe_thinking(self, spec, model, token=None, *, fetch=None, timeout=2.0):
        fetch_fn = fetch or (lambda url, **kw: request_json(url, token=token, timeout=timeout, **kw))
        payload = fetch_fn(
            derive_url(spec.base_url, "/api/show") or "",
            data={"model": model}, token=None,
        )
        return thinking_from_ollama_show(payload) if isinstance(payload, dict) else None

    def list_models(self, spec, ctx):
        token = ctx.token_for(spec)
        url = spec.probe_url or derive_url(spec.base_url, "/api/tags") or ""
        payload = ctx.request_json(url, token=token, timeout=2.5)
        if payload is None:
            return InventoryResult([], InventoryError(
                "unavailable", f"provider {spec.provider_id!r} injoignable ou inventaire illisible"))
        entries = payload.get("models")
        if not isinstance(entries, list):
            return InventoryResult([], InventoryError(
                "format", f"inventaire illisible pour {spec.provider_id!r}"))
        models: list[ModelDescriptor] = []
        seen: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            ident = entry.get("name") or entry.get("model")
            if not isinstance(ident, str) or not ident.strip():
                continue
            ident = ident.strip()
            raw_caps = entry.get("capabilities")
            caps_list = raw_caps if isinstance(raw_caps, list) else []
            if "completion" not in caps_list or "tools" not in caps_list:
                continue
            base = resolve_capabilities(spec, ident)
            thinking_cap = "thinking" in caps_list
            thinking = ThinkingSpec(
                supported=thinking_cap,
                values=("off", "on") if thinking_cap else (),
                request_param="think" if thinking_cap else None,
                response_field="reasoning", source="probe",
            )
            metadata = _ollama_metadata(entry, None)
            context_window = base.context_window if base.context_window is not None else metadata["context"]
            needs_show = (
                metadata["size_bytes"] is None
                or metadata["parameters"] is None
                or metadata["quantization"] is None
                or context_window is None
            )
            if needs_show:
                show_url = derive_url(spec.base_url, "/api/show") or ""
                if show_url:
                    payload = ctx.request_json(show_url, data={"model": ident}, token=None, timeout=1.5)
                    show = payload if isinstance(payload, dict) else None
                    metadata = _ollama_metadata(entry, show)
                    if base.context_window is None and metadata["context"] is not None:
                        context_window = metadata["context"]
            caps = CapabilitiesSpec(
                streaming=base.streaming, tools=True, usage=base.usage,
                seed=base.seed, temperature=base.temperature,
                vision=base.vision or ("vision" in caps_list), thinking=thinking,
                context_window=context_window,
            )
            if ident in seen:
                continue
            seen.add(ident)
            models.append(ModelDescriptor(
                id=ident, name=ident, capabilities=caps, thinking=thinking,
                local=resolve_local(spec, ident), source="probe",
                eligible_agent=eligible_agent(caps),
                size_bytes=metadata["size_bytes"],
                parameters=metadata["parameters"],
                quantization=metadata["quantization"],
            ))
        return InventoryResult(models)

    def probe_vision(self, spec, model, ctx):
        url = spec.probe_url or derive_url(spec.base_url, "/api/tags") or ""
        payload = ctx.request_json(url, token=ctx.token_for(spec), timeout=2.5)
        entries = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(entries, list):
            return None
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name") or entry.get("model")
            if name != model:
                continue
            caps = entry.get("capabilities")
            if isinstance(caps, list):
                return "vision" in caps
            return None
        return None

    def probe_context(self, spec, model, ctx):
        show_url = derive_url(spec.base_url, "/api/show") or ""
        show = ctx.request_json(show_url, data={"model": model}, token=None, timeout=1.5)
        parsed = parse_ollama_show_context(show)
        ps_url = derive_url(spec.base_url, "/api/ps") or ""
        ps = ctx.request_json(ps_url, token=None, timeout=1.0)
        ps_context = parse_ollama_ps_context(ps, model)
        return {
            "architecture_context": parsed.get("architecture_context"),
            "provider_context": ps_context or parsed.get("provider_context"),
        }

    def ensure_ready(self, spec, runtime, *, desired_model, allow_model_switch, ctx, on_stage=None):
        target = (desired_model or spec.default_model or "").strip()
        if target and resolve_local(spec, target):
            if (_runtime_state(runtime) != "ready"
                    or getattr(runtime, "loaded_model", None) != target):
                ctx.release_competing(spec.provider_id)
                from . import resources as provider_resources
                provider_resources.release_ollama_models(spec.base_url, timeout=2.0, keep=target)
        result = super().ensure_ready(
            spec, runtime, desired_model=desired_model,
            allow_model_switch=allow_model_switch, ctx=ctx, on_stage=on_stage)
        if target:
            _mark_ready(runtime, model=target)
        return result

    def release_competing_resources(self, spec, ctx):
        ctx.release_local_models(spec)


class BasaltAdapter(OpenAIChatAdapter):
    """Basalt family: OpenAI chat + /health + /props, managed local server."""

    kind = "basalt"
    defaults = AdapterDefaults(
        base_url="http://127.0.0.1:8081/v1",
        lifecycle="managed",
        probe_path="/health",
        capacity_path="/props",
        check_models=False,
        local=True,
        session_header="x-session-id",
        capabilities=CapabilitiesSpec(seed=True, temperature=True),
    )

    @staticmethod
    def _entry_vision(entry: dict[str, Any]) -> bool | None:
        architecture = entry.get("architecture")
        if not isinstance(architecture, dict):
            return None
        modalities = architecture.get("input_modalities")
        if not isinstance(modalities, list):
            return None
        for item in modalities:
            if isinstance(item, str) and (
                item.lower() == "image" or item.lower().startswith("image/")
            ):
                return True
        return False

    @staticmethod
    def _models_entries(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        entries = payload.get("data")
        if not isinstance(entries, list):
            entries = payload.get("models")
        if not isinstance(entries, list):
            return []
        return [entry for entry in entries if isinstance(entry, dict)]

    @classmethod
    def _entry_for_model(cls, payload: dict[str, Any] | None, model: str) -> dict[str, Any] | None:
        for entry in cls._models_entries(payload):
            ident = entry.get("id") or entry.get("name")
            if isinstance(ident, str) and ident.strip() == str(model).strip():
                return entry
        return None

    def probe_thinking(self, spec, model, token=None, *, fetch=None, timeout=2.0):
        fetch_fn = fetch or (lambda url, **kw: request_json(url, **kw))
        payload = fetch_fn(spec.models_url, token=token, timeout=timeout)
        parsed = thinking_from_basalt_payload(payload, model)
        if parsed is not None:
            return parsed
        props_url = spec.capacity_url or derive_url(spec.base_url, "/props") or ""
        if props_url:
            query = urllib.parse.urlencode({"model": model})
            joiner = "&" if "?" in props_url else "?"
            props = fetch_fn(f"{props_url}{joiner}{query}", token=token, timeout=timeout)
            if isinstance(props, dict):
                caps = props.get("chat_template_caps")
                if isinstance(caps, dict):
                    levels = caps.get("reasoning_effort_levels")
                    if isinstance(levels, list):
                        values = [
                            normalize for item in levels
                            if (normalize := normalize_thinking_value(item)) is not None
                        ]
                        if values:
                            ordered = sort_thinking_values(values)
                            return ThinkingSpec(
                                supported=True, values=ordered,
                                default="high" if "high" in ordered else ordered[0],
                                request_param="reasoning_effort",
                                response_field="reasoning_content", source="probe",
                            )
        return None

    def list_models(self, spec, ctx):
        from .resources import basalt_config_models
        config_entries = basalt_config_models(spec)
        token = ctx.token_for(spec)
        fetch: JsonFetchResult | None = None
        result_fn = getattr(ctx, "request_json_result", None)
        if callable(result_fn):
            fetch = result_fn(spec.models_url, token=token, timeout=2.5)
        else:
            payload = ctx.request_json(spec.models_url, token=token, timeout=2.5)
            fetch = JsonFetchResult(ok=payload is not None, payload=payload, status=200 if payload is not None else None)

        online_models: list[ModelDescriptor] = []
        online_error: InventoryError | None = None
        if fetch.ok and isinstance(fetch.payload, dict):
            entries = fetch.payload.get("data")
            if not isinstance(entries, list):
                entries = fetch.payload.get("models")
            if not isinstance(entries, list):
                online_error = InventoryError(
                    "format", f"inventaire illisible pour {spec.provider_id!r}", fetch.status)
            else:
                seen: set[str] = set()
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    ident = entry.get("id") or entry.get("name")
                    if not isinstance(ident, str) or not ident.strip():
                        continue
                    ident = ident.strip()
                    if ident in seen:
                        continue
                    seen.add(ident)
                    caps = resolve_capabilities(spec, ident)
                    probed_thinking = thinking_from_basalt_entry(entry)
                    thinking = probed_thinking if probed_thinking is not None else (
                        caps.thinking or self.describe_thinking(spec, ident)
                    )
                    probed_vision = self._entry_vision(entry)
                    vision = probed_vision if probed_vision is not None else caps.vision
                    probed_context = parse_models_entry_context({"data": [entry]}, ident)
                    context_window = caps.context_window if caps.context_window is not None else probed_context
                    caps = replace(
                        caps, vision=vision, thinking=thinking,
                        context_window=context_window,
                    )
                    status = entry.get("status")
                    status_value = status.get("value") if isinstance(status, dict) else status
                    state = {
                        "loaded": "ready", "ready": "ready",
                        "loading": "loading", "unloaded": "unloaded",
                        "failed": "failed",
                    }.get(str(status_value or ""), "ready")
                    error = None
                    if state == "failed" and isinstance(status, dict) and isinstance(status.get("error"), str):
                        error = status["error"]
                    online_models.append(ModelDescriptor(
                        id=ident, name=ident, capabilities=caps,
                        thinking=thinking,
                        local=resolve_local(spec, ident), source="probe",
                        eligible_agent=eligible_agent(caps),
                        state=state, error=error,
                        loaded=(status_value == "loaded" or state == "ready"),
                        alias=ident,
                    ))
        else:
            detail = fetch.detail or fetch.error
            if fetch.status is not None:
                kind = "auth" if fetch.status in (401, 403) else "unavailable"
                message = f"inventaire Basalt indisponible (HTTP {fetch.status})"
                if detail:
                    message += f" : {detail}"
            else:
                kind = "unavailable"
                message = f"provider {spec.provider_id!r} injoignable ou inventaire illisible"
            online_error = InventoryError(kind, message, fetch.status)

        # Merge online rows with discovered config models by id/alias/file name.
        by_id: dict[str, ModelDescriptor] = {model.id: model for model in online_models}
        for entry in config_entries:
            matched = None
            for key in [entry.alias, entry.model_file, Path(entry.model_file).stem if entry.model_file else None]:
                if key and key in by_id:
                    matched = by_id[key]
                    break
            if matched is not None:
                caps = matched.capabilities
                if caps.context_window is None and entry.max_context:
                    caps = replace(caps, context_window=entry.max_context)
                thinking = matched.thinking
                by_id[matched.id] = replace(
                    matched,
                    alias=entry.alias,
                    label=entry.label or matched.label,
                    provenance=str(entry.config_path),
                    capabilities=caps,
                    thinking=thinking,
                )
            else:
                caps = resolve_capabilities(spec, entry.alias)
                if caps.context_window is None and entry.max_context:
                    caps = replace(caps, context_window=entry.max_context)
                if entry.vision is not None:
                    caps = replace(caps, vision=entry.vision)
                thinking = caps.thinking or self.describe_thinking(spec, entry.alias)
                caps = replace(caps, thinking=thinking)
                by_id[entry.alias] = ModelDescriptor(
                    id=entry.alias,
                    name=entry.alias,
                    label=entry.label or entry.alias,
                    alias=entry.alias,
                    provenance=str(entry.config_path),
                    capabilities=caps,
                    thinking=thinking,
                    local=resolve_local(spec, entry.alias),
                    source="config",
                    eligible_agent=eligible_agent(caps),
                    state="unverified",
                )

        # Declared settings.models/default_model remain available even without config discovery.
        declared_names: list[str] = []
        if (spec.default_model or "").strip():
            declared_names.append(spec.default_model.strip())
        for name in spec.models:
            if name not in declared_names:
                declared_names.append(name)
        for ident in declared_names:
            if ident in by_id:
                continue
            caps = resolve_capabilities(spec, ident)
            by_id[ident] = ModelDescriptor(
                id=ident, name=ident, capabilities=caps,
                thinking=self.describe_thinking(spec, ident),
                local=resolve_local(spec, ident), source="config",
                eligible_agent=eligible_agent(caps), state="unverified",
                provenance="settings.toml",
            )

        models = list(by_id.values())
        if online_error is not None:
            if models:
                return InventoryResult(
                    models,
                    error=None,
                    warning=online_error.message,
                    degraded=True,
                    state="degraded",
                )
            return InventoryResult([], online_error)
        if not models:
            return InventoryResult([], InventoryError(
                "empty", f"aucun modèle découvert pour le provider {spec.provider_id!r}"))
        return InventoryResult(models)

    @staticmethod
    def _health_identity(payload: Any) -> dict[str, Any] | None:
        if not isinstance(payload, dict):
            return None
        service = payload.get("service")
        if service is not None and str(service).strip().lower() != "basalt":
            return None
        if service is None and not any(
            key in payload for key in ("loaded", "model", "status", "max_context")
        ):
            return None
        identity: dict[str, Any] = {"service": "basalt"}
        for key in ("version", "build_info"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                identity["version"] = value.strip()
                break
        return identity

    @staticmethod
    def _entry_state(entry: dict[str, Any]) -> tuple[str, str | None]:
        status = entry.get("status")
        value = status.get("value") if isinstance(status, dict) else status
        state = {
            "loaded": "ready", "ready": "ready",
            "loading": "loading", "starting": "loading",
            "unloaded": "unloaded", "failed": "failed",
        }.get(str(value or ""), "ready")
        error = None
        if isinstance(status, dict) and isinstance(status.get("error"), str):
            error = status["error"]
        return state, error

    def _models_for_server(self, spec, ctx, token: str | None) -> list[dict[str, Any]]:
        payload = ctx.request_json(spec.models_url, token=token, timeout=1.5)
        return self._models_entries(payload)

    @staticmethod
    def _entry_ids(entries: list[dict[str, Any]]) -> tuple[str, ...]:
        ids: list[str] = []
        for entry in entries:
            ident = entry.get("id") or entry.get("name")
            if isinstance(ident, str) and ident.strip() and ident.strip() not in ids:
                ids.append(ident.strip())
        return tuple(ids)

    def _match_server_entry(self, entries: list[dict[str, Any]], desired: str) -> dict[str, Any] | None:
        wanted = str(desired or "").strip()
        if not wanted:
            return None
        for entry in entries:
            ident = entry.get("id") or entry.get("name")
            if isinstance(ident, str) and ident.strip() == wanted:
                return entry
        for entry in entries:
            if self._entry_for_model({"data": [entry]}, wanted) is not None:
                return entry
        return None

    def _validate_running_server(self, spec, runtime, ctx, desired: str, health_payload: Any) -> None:
        identity = self._health_identity(health_payload)
        if identity is None:
            raise ProviderUnavailableError(
                f"provider {spec.provider_id!r} : le service qui répond sur "
                f"{spec.probe_url or spec.base_url} n'est pas un serveur Basalt identifiable"
            )
        token = None
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        entries = self._models_for_server(spec, ctx, token)
        served = self._entry_ids(entries)
        entry = self._match_server_entry(entries, desired) if desired else None
        if desired and entries and entry is None:
            if spec.lifecycle == "managed" and getattr(runtime, "owns_process", False):
                return False  # caller may stop the owned process and relaunch its config
            preview = ", ".join(served[:20]) + ("…" if len(served) > 20 else "")
            raise ProviderConfigError(
                f"serveur Basalt déjà lancé sur {spec.base_url} mais ne sert pas "
                f"{desired!r} (modèles disponibles : [{preview}]) — arrêter/redémarrer "
                "le serveur ou choisir un modèle servi"
            )
        if entry is not None:
            state, error = self._entry_state(entry)
            if state == "failed":
                raise ProviderUnavailableError(
                    f"modèle Basalt {desired!r} en échec"
                    + (f" : {error}" if error else "")
                )
            actual = str(entry.get("id") or entry.get("name") or desired).strip()
        else:
            health_model = health_payload.get("model") if isinstance(health_payload, dict) else None
            if isinstance(health_model, str) and health_model.strip():
                if desired and health_model.strip() != desired:
                    preview = ", ".join(served[:20]) + ("…" if len(served) > 20 else "")
                    raise ProviderConfigError(
                        f"serveur Basalt sur {spec.base_url} sert {health_model.strip()!r}, "
                        f"modèle demandé {desired!r}"
                        + (f" (disponibles : [{preview}])" if served else "")
                    )
                actual = health_model.strip()
            else:
                actual = desired
        _mark_ready(runtime, model=actual, identity=identity, served_models=served)
        if actual:
            ctx.record_effective_model(spec.provider_id, desired or actual, actual)
        return True

    def ensure_ready(self, spec, runtime, *, desired_model, allow_model_switch, ctx, on_stage=None):
        desired = (desired_model or spec.default_model or "").strip()
        if spec.lifecycle != "managed":
            super().ensure_ready(
                spec, runtime, desired_model=desired_model,
                allow_model_switch=allow_model_switch, ctx=ctx, on_stage=on_stage,
            )
            if spec.lifecycle == "external" and desired:
                probe = spec.probe_url or derive_url(spec.base_url, "/health") or spec.models_url
                try:
                    token = ctx.token_for(spec)
                except Exception:
                    token = None
                health = ctx.request_json(probe, token=token, timeout=1.5)
                self._validate_running_server(spec, runtime, ctx, desired, health)
            return
        if _runtime_exited(runtime):
            runtime.invalidate("processus managé arrêté")
            runtime.stop()
        probe = spec.probe_url or derive_url(spec.base_url, "/health") or spec.models_url
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        if ctx.probe_ok(probe):
            health = ctx.request_json(probe, token=token, timeout=1.5)
            if self._validate_running_server(spec, runtime, ctx, desired, health) is not False:
                return
            # Owned process serves another model/config: restart it with the resolved config.
            _stage(on_stage, "starting_server")
            runtime.stop()
        from .resources import launch_basalt
        ctx.release_competing(spec.provider_id)
        _stage(on_stage, "starting_server")
        launch_basalt(spec, runtime, desired)
        try:
            wait_until_ready(ctx, probe, runtime)
            _stage(on_stage, "loading_model")
            self._wait_loaded(spec, runtime, ctx, desired)
        except Exception:
            runtime.stop()
            raise

    def _wait_loaded(self, spec, runtime, ctx, desired: str | None = None):
        """Wait until the managed Basalt server reports the target model ready."""
        health = spec.probe_url or derive_url(spec.base_url, "/health") or spec.models_url
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        target = str(desired or "").strip()
        deadline = time.monotonic() + READY_TIMEOUT_S
        while True:
            if _runtime_exited(runtime):
                raise ProviderUnavailableError(
                    "Le serveur Basalt s'est arrêté pendant le chargement du modèle.")
            payload = ctx.request_json(health, token=token, timeout=2.5)
            identity = self._health_identity(payload)
            if identity is None:
                if time.monotonic() >= deadline:
                    raise ProviderUnavailableError(
                        f"Le serveur Basalt n'est pas identifiable après {READY_TIMEOUT_S:.0f} s "
                        f"(sonde {health}).")
                time.sleep(POLL_INTERVAL_S)
                continue
            loaded = isinstance(payload, dict) and payload.get("loaded") is True
            health_model = payload.get("model") if isinstance(payload, dict) else None
            entries = self._models_for_server(spec, ctx, token)
            served = self._entry_ids(entries)
            entry = self._match_server_entry(entries, target) if target else None
            if entry is not None:
                state, error = self._entry_state(entry)
                if state == "failed":
                    raise ProviderUnavailableError(
                        f"modèle Basalt {target!r} en échec" + (f" : {error}" if error else ""))
                if loaded and state in {"ready", "unloaded"}:
                    actual = str(entry.get("id") or entry.get("name") or target).strip()
                    _mark_ready(runtime, model=actual, identity=identity, served_models=served)
                    ctx.record_effective_model(spec.provider_id, target or actual, actual)
                    return
                if loaded and state == "loading":
                    pass
                elif loaded and not entries:
                    pass
            elif loaded and not entries and not (isinstance(health_model, str) and health_model.strip()):
                # Legacy v0.11/mocked health: no model list nor model name to contradict target.
                _mark_ready(runtime, model=target or None, identity=identity, served_models=served)
                if target:
                    ctx.record_effective_model(spec.provider_id, target, target)
                return
            elif loaded and isinstance(health_model, str) and health_model.strip():
                actual = health_model.strip()
                if not target or actual == target:
                    _mark_ready(runtime, model=actual, identity=identity, served_models=served)
                    ctx.record_effective_model(spec.provider_id, target or actual, actual)
                    return
            if time.monotonic() >= deadline:
                raise ProviderUnavailableError(
                    f"Le modèle Basalt {target or 'demandé'} n'est pas chargé/disponible après "
                    f"{READY_TIMEOUT_S:.0f} s (sonde {health}).")
            time.sleep(POLL_INTERVAL_S)

    def probe_vision(self, spec, model, ctx):
        payload = ctx.request_json(spec.models_url, token=ctx.token_for(spec), timeout=1.5)
        entry = self._entry_for_model(payload, model)
        if entry is not None:
            probed = self._entry_vision(entry)
            if probed is not None:
                return probed
        props_url = spec.capacity_url or derive_url(spec.base_url, "/props") or ""
        if props_url:
            query = urllib.parse.urlencode({"model": model})
            joiner = "&" if "?" in props_url else "?"
            props = ctx.request_json(f"{props_url}{joiner}{query}", token=ctx.token_for(spec), timeout=1.0)
            if isinstance(props, dict):
                modalities = props.get("modalities")
                if isinstance(modalities, dict) and isinstance(modalities.get("vision"), bool):
                    return modalities["vision"]
        return None

    def describe_vision(self, spec, model, ctx):
        probed = self.probe_vision(spec, model, ctx)
        if probed is not None:
            return probed
        caps = resolve_capabilities(spec, model)
        return bool(caps.vision)

    def release_competing_resources(self, spec, ctx):
        from . import resources as provider_resources
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        probe = spec.probe_url or derive_url(spec.base_url, "/health") or spec.models_url
        if probe and not ctx.probe_ok(probe):
            return
        loaded = provider_resources.basalt_loaded_models(
            spec.chat_url, token=token, timeout=5.0,
        )
        targets = loaded if loaded else [""]
        if loaded == []:
            return
        busy: list[str] = []
        for name in targets:
            try:
                status = provider_resources.unload_basalt_model(
                    spec.chat_url, name, token, timeout=10.0,
                )
            except ProviderUnavailableError:
                if probe and not ctx.probe_ok(probe):
                    return
                raise
            if status == "busy":
                busy.append(name or "<shown>")
            elif status not in {"unloaded", "not loaded"}:
                raise ProviderConfigError(
                    f"basalt : libération du modèle {name or '<shown>'!r} refusée ({status})"
                )
        if busy:
            raise ProviderConfigError(
                "basalt : libération impossible (busy) avant lancement d'un provider concurrent "
                f"({', '.join(busy)})"
            )

    def probe_context(self, spec, model, ctx):
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        props_url = spec.capacity_url or derive_url(spec.base_url, "/props") or ""
        provider = None
        if props_url:
            query = urllib.parse.urlencode({"model": model})
            joiner = "&" if "?" in props_url else "?"
            props = ctx.request_json(f"{props_url}{joiner}{query}", token=token, timeout=1.0)
            provider = parse_props_context(props)
        if provider is None:
            models = ctx.request_json(spec.models_url, token=token, timeout=1.5)
            provider = parse_models_entry_context(models, model)
        if provider is None:
            health_url = spec.probe_url or derive_url(spec.base_url, "/health") or ""
            health = ctx.request_json(health_url, token=token, timeout=1.0)
            provider = parse_health_context(health)
        return {"provider_context": provider}



class PolystrataAdapter(OpenAIChatAdapter):
    """PolyStrata family: OpenAI chat + upstream managed server, /props."""

    kind = "polystrata"
    defaults = AdapterDefaults(
        base_url="http://127.0.0.1:8080/v1",
        lifecycle="managed",
        probe_path="/health",
        capacity_path="/props",
        check_models=False,
        local=True,
        capabilities=CapabilitiesSpec(
            seed=True,
            temperature=True,
            thinking=ThinkingSpec(
                supported=True, values=("off", "low", "medium", "high", "xhigh"),
                default="high", request_param="reasoning_effort",
                response_field="reasoning_content", source="default"),
        ),
    )

    @staticmethod
    def _profile_vision(entry):
        return _polystrata_profile_vision(_polystrata_profile(entry))

    def _probe_vision(self, spec, model, ctx):
        token = None
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        props_url = spec.capacity_url or derive_url(spec.base_url, "/props") or ""
        payload = ctx.request_json(props_url, token=token, timeout=1.0)
        if isinstance(payload, dict):
            modalities = payload.get("modalities")
            if isinstance(modalities, dict) and isinstance(modalities.get("vision"), bool):
                return modalities["vision"]
        health_url = spec.probe_url or derive_url(spec.base_url, "/health") or ""
        health = ctx.request_json(health_url, token=token, timeout=1.0)
        if isinstance(health, dict) and isinstance(health.get("images"), bool):
            return health["images"]
        return None

    def probe_vision(self, spec, model, ctx):
        return self._probe_vision(spec, model, ctx)

    def release_competing_resources(self, spec, ctx):
        from . import resources as provider_resources
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        probe = spec.probe_url or derive_url(spec.base_url, "/health") or spec.models_url
        if probe and not ctx.probe_ok(probe):
            return
        try:
            status = provider_resources.unload_polystrata_model(
                spec.chat_url, token, timeout=10.0,
            )
        except ProviderUnavailableError:
            if probe and not ctx.probe_ok(probe):
                return
            raise
        if status == "busy":
            raise ProviderConfigError(
                "polystrata : libération impossible (busy) avant lancement d'un provider concurrent"
            )

    def probe_context(self, spec, model, ctx):
        try:
            token = ctx.token_for(spec)
        except Exception:
            token = None
        props_url = spec.capacity_url or derive_url(spec.base_url, "/props") or ""
        props = ctx.request_json(props_url, token=token, timeout=1.0)
        provider = parse_props_context(props)
        if provider is None:
            models = ctx.request_json(spec.models_url, token=token, timeout=1.5)
            provider = parse_models_entry_context(models, model)
        return {"provider_context": provider}

    def describe_vision(self, spec, model, ctx):
        probed = self._probe_vision(spec, model, ctx)
        if probed is not None:
            return probed
        caps = resolve_capabilities(spec, model)
        if caps.vision:
            return True
        if spec.directory:
            try:
                from .resources import select_upstream_model
                config = select_upstream_model(spec.directory, model)
                return self._profile_vision({"source_config": str(config)})
            except Exception:
                pass
        return False

    def probe_thinking(self, spec, model, token=None, *, fetch=None, timeout=2.0):
        fetch_fn = fetch or (lambda url, **kw: request_json(url, token=token, timeout=timeout, **kw))
        url = spec.capacity_url or derive_url(spec.base_url, "/props") or ""
        payload = fetch_fn(url, data=None, token=token)
        return _thinking_from_polystrata_props(payload) if isinstance(payload, dict) else None

    def list_models(self, spec, ctx):
        if spec.directory:
            try:
                entries = ctx.upstream_list(spec.directory)
            except ProviderUnavailableError as exc:
                return InventoryResult([], InventoryError("unavailable", str(exc)))
            models: list[ModelDescriptor] = []
            seen: set[str] = set()
            probed_vision: bool | None = None
            probed_once = False
            for entry in entries:
                if not isinstance(entry, dict) or entry.get("component_status") != "present":
                    continue
                ident = entry.get("name") or entry.get("id")
                if not isinstance(ident, str) or not ident.strip():
                    continue
                ident = ident.strip()
                if ident in seen:
                    continue
                seen.add(ident)
                caps = resolve_capabilities(spec, ident)
                profile = _polystrata_profile(entry)
                vision = _polystrata_profile_vision(profile) or bool(caps.vision)
                if not probed_once:
                    probed_vision = self._probe_vision(spec, "", ctx)
                    probed_once = True
                if probed_vision is not None:
                    vision = probed_vision
                context_window = caps.context_window
                if context_window is None:
                    context_window = (
                        _positive_int(entry.get("context_tokens"))
                        or _polystrata_profile_max_context(profile)
                    )
                if vision != caps.vision or context_window != caps.context_window:
                    caps = replace(caps, vision=vision, context_window=context_window)
                label = None
                if isinstance(profile, dict):
                    label = _clean_text(profile.get("display_name")) or _clean_text(profile.get("model_name"))
                models.append(ModelDescriptor(
                    id=ident, name=ident, label=label, capabilities=caps,
                    thinking=self.describe_thinking(spec, ident),
                    local=resolve_local(spec, ident), source="probe",
                    eligible_agent=eligible_agent(caps),
                ))
            if not models:
                return InventoryResult([], InventoryError(
                    "config", f"aucun modèle installé pour le provider {spec.provider_id!r}"))
            return InventoryResult(models)
        return super().list_models(spec, ctx)

    def ensure_ready(self, spec, runtime, *, desired_model, allow_model_switch, ctx, on_stage=None):
        if spec.lifecycle == "managed" and spec.command is None and spec.directory is not None:
            self._ensure_upstream(
                spec, runtime, desired_model, allow_model_switch=allow_model_switch, ctx=ctx,
                on_stage=on_stage,
            )
            return
        super().ensure_ready(
            spec, runtime, desired_model=desired_model,
            allow_model_switch=allow_model_switch, ctx=ctx, on_stage=on_stage)

    def _ensure_upstream(self, spec, runtime, desired, *, allow_model_switch, ctx, on_stage=None):
        if _runtime_exited(runtime):
            runtime.invalidate("processus managé arrêté")
            runtime.stop()
        from .resources import select_upstream_model, launch_upstream
        token = ctx.token_for(spec)
        probe = spec.probe_url or derive_url(spec.base_url, "/health") or ""
        if ctx.probe_ok(probe):
            loaded = ctx.loaded_model_probe(spec.models_url, token)
            if loaded and desired and desired != loaded:
                if allow_model_switch:
                    _stage(on_stage, "loading_model")
                    from .resources import switch_polystrata_model
                    switch_polystrata_model(spec.chat_url, desired, token)
                    switched = ctx.loaded_model_probe(spec.models_url, token)
                    if switched is not None and switched != desired:
                        raise ProviderConfigError(
                            f"polystrata : bascule demandée vers {desired!r} mais le serveur sert {switched!r}")
                    loaded = desired
                else:
                    raise ProviderConfigError(
                        f"polystrata : le serveur sert {loaded!r}, modèle demandé {desired!r} — "
                        "bascule non autorisée pour cette opération"
                    )
            actual = str(desired or loaded or "").strip() or None
            _mark_ready(runtime, model=actual)
            if actual:
                ctx.record_effective_model(spec.provider_id, desired or actual, actual)
            return
        target = (desired or spec.default_model or "").strip()
        if not target:
            raise ProviderConfigError(
                "polystrata : définir `default_model` dans [providers.polystrata] (ou un `model` d'agent)")
        ctx.release_competing(spec.provider_id)
        _stage(on_stage, "starting_server")
        launch_upstream(spec, runtime, target)
        try:
            wait_until_ready(ctx, probe, runtime)
            _stage(on_stage, "loading_model")
            loaded = self._wait_loaded(spec, runtime, ctx, token, target)
        except Exception:
            runtime.stop()
            raise
        if loaded is not None and loaded != target:
            runtime.stop()
            raise ProviderConfigError(
                f"polystrata : le serveur lancé sert {loaded!r}, attendu {target!r}")
        _mark_ready(runtime, model=target)
        ctx.record_effective_model(spec.provider_id, target, target)

    def _wait_loaded(self, spec, runtime, ctx, token, target):
        """Wait until the managed server reports the requested model loaded."""
        deadline = time.monotonic() + READY_TIMEOUT_S
        while True:
            if hasattr(runtime, "exited") and runtime.exited():
                raise ProviderUnavailableError(
                    "Le serveur PolyStrata s'est arrêté pendant le chargement du modèle.")
            loaded = ctx.loaded_model_probe(spec.models_url, token)
            if loaded == target:
                return loaded
            if loaded is not None:
                return loaded
            if time.monotonic() >= deadline:
                return None
            time.sleep(POLL_INTERVAL_S)


def _opencode_console_key(spec: ProviderSpec) -> str:
    parts = urllib.parse.urlsplit(spec.base_url)
    return "opencode-go" if "/go/" in (parts.path or "") else "opencode"


def _opencode_modalities_vision(entry: dict[str, Any]) -> bool | None:
    """Read the console ``modalities.input`` image capability when present."""
    modalities = entry.get("modalities")
    if not isinstance(modalities, dict):
        return None
    inputs = modalities.get("input")
    if not isinstance(inputs, list):
        return None
    return any(
        isinstance(item, str)
        and (item.lower() == "image" or item.lower().startswith("image/"))
        for item in inputs
    )


def _opencode_entry(entry: dict[str, Any]):
    ident = entry.get("id")
    if not isinstance(ident, str) or not ident.strip():
        return None
    if entry.get("type") != "chat":
        return None
    api = entry.get("api")
    if not isinstance(api, dict) or "chat-completions" not in api:
        return None
    raw_caps = entry.get("capabilities")
    if not isinstance(raw_caps, dict):
        raw_caps = {}
    tools_raw = raw_caps.get("tools")
    tools = bool(tools_raw.get("supported") if isinstance(tools_raw, dict) else tools_raw)
    if not tools:
        return None
    temperature_raw = raw_caps.get("temperature")
    temperature = bool(temperature_raw) if temperature_raw is not None else False
    vision_raw = raw_caps.get("vision")
    if vision_raw is not None:
        vision = bool(vision_raw.get("supported") if isinstance(vision_raw, dict) else vision_raw)
    else:
        vision = bool(_opencode_modalities_vision(entry))
    caps = CapabilitiesSpec(
        streaming=True, tools=True, usage=True, seed=False,
        temperature=temperature, vision=vision, thinking=thinking_from_opencode_entry(entry),
        context_window=_opencode_entry_context(entry),
    )
    label = entry.get("name")
    name = str(label).strip() if isinstance(label, str) and label.strip() else ident.strip()
    return ident.strip(), name, caps


class OpencodeAdapter(OpenAIChatAdapter):
    """OpenCode family: OpenAI-compatible chat + console model catalogue."""

    kind = "opencode"
    defaults = AdapterDefaults(
        lifecycle="remote",
        local=False,
        session_header="x-opencode-session",
        capabilities=CapabilitiesSpec(seed=False, temperature=False),
    )

    def probe_thinking(self, spec, model, token=None, *, fetch=None, timeout=2.0):
        fetch_fn = fetch or (lambda url, **kw: request_json(url, token=token, timeout=timeout, **kw))
        payload = fetch_fn(OPENCODE_CONSOLE_MODELS_URL, data=None, token=token)
        models = _opencode_console_models(payload, spec)
        entry = models.get(model) if isinstance(models, dict) else None
        return thinking_from_opencode_entry(entry) if isinstance(entry, dict) else None

    def probe_vision(self, spec, model, ctx):
        payload = ctx.request_json(OPENCODE_CONSOLE_MODELS_URL, token=ctx.token_for(spec), timeout=1.5)
        models = _opencode_console_models(payload, spec)
        entry = models.get(model) if isinstance(models, dict) else None
        if not isinstance(entry, dict):
            return None
        caps = entry.get("capabilities")
        raw = caps.get("vision") if isinstance(caps, dict) else None
        if raw is not None:
            return bool(raw.get("supported") if isinstance(raw, dict) else raw)
        return _opencode_modalities_vision(entry)

    def probe_context(self, spec, model, ctx):
        token = ctx.token_for(spec)
        payload = ctx.request_json(OPENCODE_CONSOLE_MODELS_URL, token=token, timeout=1.5)
        models = _opencode_console_models(payload, spec)
        entry = models.get(model) if isinstance(models, dict) else None
        if isinstance(entry, dict):
            value = parse_models_entry_context(
                {"data": [dict(entry, id=entry.get("id") or model)]}, model
            )
            if value is not None:
                return {"provider_context": value}
        return super().probe_context(spec, model, ctx)

    def list_models(self, spec, ctx):
        token = ctx.token_for(spec)
        payload = ctx.request_json(OPENCODE_CONSOLE_MODELS_URL, token=token, timeout=2.5)
        entries: list[Any] | None = None
        strict = False
        models = _opencode_console_models(payload, spec)
        if isinstance(models, dict):
            entries = list(models.values())
            strict = True
        if entries is None:
            payload = ctx.request_json(spec.models_url, token=token, timeout=2.5)
            if payload is None:
                return InventoryResult([], InventoryError(
                    "unavailable", f"provider {spec.provider_id!r} injoignable ou inventaire illisible"))
            raw_entries = payload.get("data")
            if not isinstance(raw_entries, list):
                raw_entries = payload.get("models")
            if not isinstance(raw_entries, list):
                return InventoryResult([], InventoryError(
                    "format", f"inventaire illisible pour {spec.provider_id!r}"))
            entries = raw_entries
            strict = any(
                isinstance(entry, dict) and isinstance(entry.get("api"), dict)
                and "chat-completions" in entry["api"] for entry in entries)
        models_out: list[ModelDescriptor] = []
        seen: set[str] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            if strict:
                parsed = _opencode_entry(entry)
                if parsed is None:
                    continue
                ident, name, caps = parsed
                if ident in seen:
                    continue
                seen.add(ident)
                configured = resolve_capabilities(spec, ident)
                if configured.context_window is not None and caps.context_window != configured.context_window:
                    caps = replace(caps, context_window=configured.context_window)
                models_out.append(ModelDescriptor(
                    id=ident, name=name, label=name, capabilities=caps,
                    thinking=caps.thinking or self.describe_thinking(spec, ident),
                    local=resolve_local(spec, ident), source="probe",
                    eligible_agent=eligible_agent(caps),
                ))
                continue
            simple_id = entry.get("id") or entry.get("name")
            if not isinstance(simple_id, str) or not simple_id.strip():
                continue
            simple_id = simple_id.strip()
            if simple_id in seen:
                continue
            seen.add(simple_id)
            caps = resolve_capabilities(spec, simple_id)
            if caps.context_window is None:
                probed_context = _opencode_entry_context(entry) or parse_models_entry_context(
                    {"data": [dict(entry, id=simple_id)]}, simple_id
                )
                if probed_context is not None:
                    caps = replace(caps, context_window=probed_context)
            simple_name = _clean_text(entry.get("name")) or simple_id
            models_out.append(ModelDescriptor(
                id=simple_id, name=simple_name, label=simple_name, capabilities=caps,
                thinking=self.describe_thinking(spec, simple_id),
                local=resolve_local(spec, simple_id), source="probe",
                eligible_agent=eligible_agent(caps),
            ))
        return InventoryResult(models_out)


_ADAPTERS: dict[str, ProviderAdapter] = {}


def register_adapter(adapter: ProviderAdapter) -> None:
    if adapter.kind not in ADAPTER_KINDS:
        raise ProviderConfigError(
            f"kind d'adaptateur inconnu {adapter.kind!r} — attendus : {list(ADAPTER_KINDS)}")
    if adapter.kind in _ADAPTERS:
        raise ProviderConfigError(f"adaptateur déjà enregistré pour le kind {adapter.kind!r}")
    _ADAPTERS[adapter.kind] = adapter


def get_adapter(spec: ProviderSpec) -> ProviderAdapter:
    adapter = _ADAPTERS.get(spec.kind)
    if adapter is None:
        raise ProviderConfigError(
            f"kind de provider non implémenté : {spec.kind!r} (implémentés : {sorted(_ADAPTERS)})")
    return adapter


def registered_kinds() -> tuple[str, ...]:
    return tuple(sorted(_ADAPTERS))


def adapter_defaults(kind: str) -> AdapterDefaults:
    if kind not in ADAPTER_KINDS:
        raise ProviderConfigError(f"kind inconnu {kind!r} — attendus : {list(ADAPTER_KINDS)}")
    adapter = _ADAPTERS.get(kind)
    if adapter is None:
        raise ProviderConfigError(f"kind de provider non implémenté : {kind!r}")
    return adapter.defaults


for _adapter in (
    OpenAIChatAdapter(),
    OllamaNativeAdapter(),
    PolystrataAdapter(),
    OpencodeAdapter(),
    BasaltAdapter(),
):
    register_adapter(_adapter)
