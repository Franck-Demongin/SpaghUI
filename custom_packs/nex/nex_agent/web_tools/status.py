"""Read-only status payload for web tool providers (PRD-030 T01)."""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from .adapters import WebToolAdapterFactory, default_adapter_factory
from .config import (
    CAPABILITY_NAMES,
    WebToolCatalog,
    WebToolConfigError,
    default_settings_path,
    key_present,
    load_web_tools_config,
)
from ..providers.env import load_env


def provider_status(spec, *, env: Mapping[str, str], factory: WebToolAdapterFactory) -> dict[str, object]:
    missing = bool(spec.api_key_env) and not key_present(spec, env)
    adapter_ok = factory.available(spec.kind)
    error = None
    if missing:
        state = "missing_key"
        error = f"clé API absente : variable d'environnement {spec.api_key_env} non définie"
    elif not adapter_ok:
        state = "unavailable"
        error = f"aucun adaptateur d'outil web pour kind {spec.kind!r}"
    else:
        state = "ready"
    return {
        "id": spec.id,
        "kind": spec.kind,
        "base_url": spec.base_url,
        "api_key_env": spec.api_key_env,
        "key_required": bool(spec.api_key_env),
        "key_present": key_present(spec, env),
        "capabilities": spec.capabilities.as_dict(),
        "timeout_s": spec.timeout_s,
        "max_results": spec.max_results,
        "state": state,
        "error": error,
    }


def build_web_tools_payload(*, path: Path | str | None = None,
                            env: Mapping[str, str] | None = None,
                            adapter_factory: WebToolAdapterFactory | None = None) -> dict[str, object]:
    """Return a JSON-safe status payload; never exposes secret values."""
    target = Path(path) if path is not None else default_settings_path()
    values = env if env is not None else load_env()
    factory = adapter_factory or default_adapter_factory()
    payload: dict[str, object] = {
        "settings_path": str(target),
        "state": "unconfigured",
        "error": None,
        "default_search": None,
        "default_fetch": None,
        "search_provider": None,
        "fetch_provider": None,
        "providers": [],
    }
    try:
        catalog: WebToolCatalog = load_web_tools_config(target)
    except WebToolConfigError as exc:
        payload["state"] = "invalid"
        payload["error"] = str(exc)
        return payload
    if not catalog.present:
        return payload
    providers = [provider_status(spec, env=values, factory=factory) for spec in catalog.providers.values()]
    payload["providers"] = providers
    payload["default_search"] = catalog.default_search
    payload["default_fetch"] = catalog.default_fetch
    for capability, key in (("search", "search_provider"), ("fetch", "fetch_provider")):
        try:
            resolved = catalog.resolve(capability)
        except WebToolConfigError:
            resolved = None
        payload[key] = resolved.id if resolved is not None else None
    states = {item["state"] for item in providers}
    if "ready" in states:
        payload["state"] = "ready"
    elif states == {"missing_key"}:
        payload["state"] = "missing_key"
    else:
        payload["state"] = "unavailable"
    for item in providers:
        if item["state"] == "missing_key" and not payload["error"]:
            payload["error"] = item["error"]
    return payload
