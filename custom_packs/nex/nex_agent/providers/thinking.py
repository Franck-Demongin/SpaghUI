"""Thinking descriptor resolution and provider payload dialects.

Adapted from AI Studio core/providers_thinking.py (MIT, same author).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .config import (
    VALID_THINKING_PARAMS,
    ProviderConfigError,
    ProviderSpec,
    ThinkingSpec,
    fallback_thinking_value,
    normalize_thinking_value,
    sort_thinking_values,
)
from .http import derive_url, request_json


@dataclass(frozen=True)
class ThinkingDecision:
    descriptor: ThinkingSpec
    applied: str | None = None
    param: str | None = None
    value: bool | str | dict[str, str] | None = None
    degraded: bool = False


def thinking_payload(spec: ThinkingSpec, requested: bool | str) -> tuple[str, bool | str | dict[str, str]]:
    """Translate a canonical thinking value to the provider wire dialect."""
    canonical = normalize_thinking_value(requested)
    values = ", ".join(spec.values) if spec.values else "aucune"
    if canonical is None:
        raise ProviderConfigError(
            f"valeur thinking invalide {requested!r} — valeurs possibles : {values}"
        )
    if not spec.supported or canonical not in spec.values:
        raise ProviderConfigError(
            f"valeur thinking {canonical!r} non supportée par ce modèle — valeurs possibles : {values}"
        )
    param = spec.request_param or "reasoning_effort"
    if param not in VALID_THINKING_PARAMS:
        raise ProviderConfigError(
            f"dialecte thinking inconnu {param!r} — attendus : {list(VALID_THINKING_PARAMS)}"
        )
    if param == "think":
        if canonical == "off":
            return param, False
        if canonical == "on":
            return param, True
        return param, canonical
    if param == "thinking":
        if canonical == "off":
            return param, {"type": "disabled"}
        if canonical == "on":
            return param, {"type": "enabled"}
        raise ProviderConfigError(
            f"le modèle attend un thinking à interrupteur (off/on), reçu {canonical!r}"
        )
    if canonical == "off":
        return param, "none"
    if canonical == "on":
        level = spec.default if spec.default not in (None, "off", "on") else "high"
        return param, level
    return param, canonical


def resolve_thinking_application(
    descriptor: ThinkingSpec,
    *,
    requested: bool | str | None = None,
    default_thinking: str | None = None,
    is_default_model: bool = False,
) -> ThinkingDecision:
    candidate: bool | str | None = requested
    from_default = False
    if candidate is None and is_default_model and default_thinking is not None:
        candidate = default_thinking
        from_default = True
    degraded = False
    if candidate is not None:
        try:
            param, value = thinking_payload(descriptor, candidate)
        except ProviderConfigError:
            if requested is not None or not from_default:
                raise
            degraded = True
        else:
            canonical = normalize_thinking_value(candidate)
            return ThinkingDecision(
                descriptor=descriptor, applied=canonical, param=param, value=value,
                degraded=False,
            )
    if is_default_model and descriptor.supported and descriptor.values:
        fallback = descriptor.default
        if fallback not in descriptor.values:
            fallback = fallback_thinking_value(descriptor)
        if fallback is not None and fallback in descriptor.values:
            try:
                param, value = thinking_payload(descriptor, fallback)
            except ProviderConfigError:
                pass
            else:
                return ThinkingDecision(
                    descriptor=descriptor, applied=normalize_thinking_value(fallback),
                    param=param, value=value, degraded=degraded,
                )
    return ThinkingDecision(descriptor=descriptor, degraded=degraded)


def resolve_thinking(provider: ProviderSpec, model: str) -> ThinkingSpec:
    from .adapters import get_adapter
    return get_adapter(provider).describe_thinking(provider, model)


def thinking_from_ollama_show(payload: dict[str, Any]) -> ThinkingSpec | None:
    capabilities = payload.get("capabilities")
    if not isinstance(capabilities, list) or "thinking" not in capabilities:
        return ThinkingSpec(
            supported=False, request_param="think", response_field="reasoning", source="probe"
        )
    return ThinkingSpec(
        supported=True, values=("off", "on"), request_param="think",
        response_field="reasoning", source="probe",
    )


def _thinking_from_polystrata_props(payload: dict[str, Any]) -> ThinkingSpec | None:
    raw = payload.get("reasoning_effort")
    if not isinstance(raw, dict):
        return None
    raw_supported = raw.get("supported_efforts")
    if not isinstance(raw_supported, list):
        return None
    values: list[str] = []
    for item in raw_supported:
        normalized = normalize_thinking_value(item)
        if normalized is not None and normalized not in values:
            values.append(normalized)
    if not values:
        return None
    ordered = sort_thinking_values(values)
    default = normalize_thinking_value(raw.get("default_effort"))
    if default is not None and default not in ordered:
        default = None
    return ThinkingSpec(
        supported=True, values=ordered, default=default,
        request_param="reasoning_effort", response_field="reasoning_content",
        source="probe",
    )


def thinking_from_basalt_entry(entry: dict[str, Any]) -> ThinkingSpec | None:
    """Parse a Basalt v0.12 /v1/models row ``reasoning`` object."""
    if not isinstance(entry, dict) or "reasoning" not in entry:
        return None
    raw = entry.get("reasoning")
    if not isinstance(raw, dict):
        return None
    supported = raw.get("supported_efforts")
    values: list[str] = []
    if isinstance(supported, list):
        for item in supported:
            normalized = normalize_thinking_value(item)
            if normalized is not None and normalized not in values:
                values.append(normalized)
    if not values:
        return ThinkingSpec(
            supported=False, values=(), request_param="reasoning_effort",
            response_field="reasoning_content", source="probe",
        )
    ordered = sort_thinking_values(values)
    default = normalize_thinking_value(raw.get("default_effort"))
    if default is not None and default not in ordered:
        default = None
    return ThinkingSpec(
        supported=True, values=ordered, default=default,
        request_param="reasoning_effort", response_field="reasoning_content",
        source="probe",
    )


def thinking_from_basalt_payload(payload: dict[str, Any], model: str) -> ThinkingSpec | None:
    """Find ``model`` in a Basalt/OpenAI /v1/models payload and parse reasoning."""
    if not isinstance(payload, dict):
        return None
    entries = payload.get("data")
    if not isinstance(entries, list):
        entries = payload.get("models")
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        ident = entry.get("id") or entry.get("name")
        if isinstance(ident, str) and ident.strip() == str(model).strip():
            return thinking_from_basalt_entry(entry)
    return None


def thinking_from_opencode_entry(entry: dict[str, Any]) -> ThinkingSpec:
    api = entry.get("api")
    chat_api = api.get("chat-completions") if isinstance(api, dict) else None
    compatibility = chat_api.get("compatibility") if isinstance(chat_api, dict) else None
    raw_field = compatibility.get("reasoning_field") if isinstance(compatibility, dict) else None
    response_field = raw_field if isinstance(raw_field, str) and raw_field else "reasoning_content"
    raw_caps = entry.get("capabilities")
    caps = raw_caps if isinstance(raw_caps, dict) else {}
    reasoning = caps.get("reasoning")
    if not isinstance(reasoning, dict) or not reasoning.get("supported"):
        return ThinkingSpec(
            supported=False, request_param="reasoning_effort",
            response_field=response_field, source="probe",
        )
    values: list[str] = []
    raw_effort = reasoning.get("effort")
    has_effort = isinstance(raw_effort, list) and bool(raw_effort)
    if isinstance(raw_effort, list):
        for item in raw_effort:
            normalized = normalize_thinking_value(item)
            if normalized is not None and normalized not in values:
                values.append(normalized)
    toggle = reasoning.get("toggle") is True
    if toggle:
        if "off" not in values:
            values.append("off")
        if not has_effort and "on" not in values:
            values.append("on")
    if not values:
        return ThinkingSpec(
            supported=True, values=(), request_param="reasoning_effort",
            response_field=response_field, source="probe",
        )
    ordered = sort_thinking_values(values)
    raw_default = reasoning.get("default")
    if isinstance(raw_default, dict):
        raw_default = raw_default.get("value")
    default = normalize_thinking_value(raw_default) if raw_default is not None else None
    if default is not None and default not in ordered:
        default = None
    request_param = "thinking" if toggle and not has_effort else "reasoning_effort"
    return ThinkingSpec(
        supported=True, values=ordered, default=default,
        request_param=request_param, response_field=response_field, source="probe",
    )


def probe_thinking(
    spec: ProviderSpec,
    model: str,
    token: str | None = None,
    *,
    fetch=None,
    timeout: float = 2.0,
) -> ThinkingSpec | None:
    """Best-effort thinking descriptor probe for a provider kind."""
    fetch_fn = fetch or (lambda url, **kw: request_json(url, token=token, timeout=timeout, **kw))
    if spec.kind == "ollama-native":
        payload = fetch_fn(
            derive_url(spec.base_url, "/api/show") or "",
            data={"model": model}, token=None,
        )
        return thinking_from_ollama_show(payload) if isinstance(payload, dict) else None
    if spec.kind == "polystrata":
        url = spec.capacity_url or derive_url(spec.base_url, "/props") or ""
        payload = fetch_fn(url, data=None, token=token)
        return _thinking_from_polystrata_props(payload) if isinstance(payload, dict) else None
    if spec.kind == "opencode":
        from .config import OPENCODE_CONSOLE_MODELS_URL
        payload = fetch_fn(OPENCODE_CONSOLE_MODELS_URL, data=None, token=token)
        if not isinstance(payload, dict):
            return None
        keys = (["opencode-go", "opencode"] if "/go/" in spec.base_url else ["opencode"])
        for key in keys:
            provider = payload.get(key)
            models = provider.get("models") if isinstance(provider, dict) else None
            if isinstance(models, dict):
                entry = models.get(model)
                return thinking_from_opencode_entry(entry) if isinstance(entry, dict) else None
        return None
    return None
