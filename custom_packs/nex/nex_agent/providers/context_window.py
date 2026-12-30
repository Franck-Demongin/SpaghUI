"""Context window capacity parsing and resolution (PRD-023 T03).

Provider probes are best-effort and stdlib-only; a missing value never fails a
turn and always falls back to configuration or the shared default window.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from ..context import DEFAULT_CONTEXT_WINDOW

_NUM_CTX_LINE = re.compile(r"(?m)^\s*num_ctx\s+(\d+)\s*$")


def _positive_int(value: Any) -> int | None:
    if type(value) is not int or value < 1:
        return None
    return value


def build_context_capacity(*, architecture_context: Any = None,
                           provider_context: Any = None,
                           configured_context: Any = None) -> dict[str, Any]:
    """Resolve the effective window and keep the declared values and source."""
    architecture = _positive_int(architecture_context)
    provider = _positive_int(provider_context)
    configured = _positive_int(configured_context)
    if configured is not None:
        window, source = configured, "config"
    elif provider is not None:
        window, source = provider, "probe"
    elif architecture is not None:
        window, source = architecture, "probe"
    else:
        window, source = DEFAULT_CONTEXT_WINDOW, "default"
    return {
        "window": window,
        "architecture_context": architecture,
        "provider_context": provider,
        "source": source,
    }


def parse_ollama_show_context(payload: Any) -> dict[str, int | None]:
    """Extract architecture max and Modelfile num_ctx from Ollama /api/show."""
    architecture: int | None = None
    provider: int | None = None
    if isinstance(payload, Mapping):
        info = payload.get("model_info")
        if isinstance(info, Mapping):
            for key, value in info.items():
                if isinstance(key, str) and key.endswith(".context_length"):
                    architecture = _positive_int(value)
                    if architecture is not None:
                        break
        if architecture is None:
            details = payload.get("details")
            if isinstance(details, Mapping):
                architecture = _positive_int(details.get("context_length"))
        parameters = payload.get("parameters")
        if isinstance(parameters, str):
            match = _NUM_CTX_LINE.search(parameters)
            if match:
                provider = _positive_int(int(match.group(1)))
    return {"architecture_context": architecture, "provider_context": provider}


def parse_ollama_ps_context(payload: Any, model: str) -> int | None:
    """Extract the loaded context of a model from Ollama /api/ps."""
    if not isinstance(payload, Mapping):
        return None
    entries = payload.get("models")
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        names = {entry.get("name"), entry.get("model")}
        if model in names:
            return (_positive_int(entry.get("context_length"))
                    or _positive_int(entry.get("context")))
    return None


def parse_props_context(payload: Any) -> int | None:
    """Extract n_ctx/max_context from a llama.cpp-style /props payload."""
    if not isinstance(payload, Mapping):
        return None
    generation = payload.get("default_generation_settings")
    if isinstance(generation, Mapping):
        found = _positive_int(generation.get("n_ctx")) or _positive_int(generation.get("max_context"))
        if found is not None:
            return found
    for key in ("n_ctx", "max_context", "context_length", "max_context_length", "max_model_len"):
        found = _positive_int(payload.get(key))
        if found is not None:
            return found
    return None


def parse_health_context(payload: Any) -> int | None:
    """Extract max_context from a Basalt/PolyStrata /health payload."""
    if not isinstance(payload, Mapping):
        return None
    return _positive_int(payload.get("max_context")) or _positive_int(payload.get("context_length"))


def parse_models_entry_context(payload: Any, model: str) -> int | None:
    """Extract an advertised context window from /v1/models style payloads."""
    if not isinstance(payload, Mapping):
        return None
    entry: Mapping[str, Any] | None = None
    if str(payload.get("id") or payload.get("name") or "") == model:
        entry = payload
    if entry is None:
        raw_entries = payload.get("data")
        if not isinstance(raw_entries, list):
            raw_entries = payload.get("models")
        if isinstance(raw_entries, list):
            for item in raw_entries:
                if not isinstance(item, Mapping):
                    continue
                if str(item.get("id") or item.get("name") or "") == model:
                    entry = item
                    break
    if entry is None:
        return None
    for key in ("context_length", "max_model_len", "max_context_length", "context_window"):
        found = _positive_int(entry.get(key))
        if found is not None:
            return found
    meta = entry.get("meta")
    if isinstance(meta, Mapping):
        found = _positive_int(meta.get("n_ctx"))
        if found is not None:
            return found
    limit = entry.get("limit")
    if isinstance(limit, Mapping):
        found = _positive_int(limit.get("context"))
        if found is not None:
            return found
    return None
