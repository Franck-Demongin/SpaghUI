"""Web tool providers for nexAgent Chat (PRD-030, separate from LLM providers)."""
from __future__ import annotations

from .adapters import (
    WebToolAdapter,
    WebToolAdapterFactory,
    WebToolError,
    default_adapter_factory,
)
from .config import (
    CAPABILITY_NAMES,
    DEFAULT_BASE_URLS,
    SUPPORTED_KINDS,
    WebToolCapabilities,
    WebToolCatalog,
    WebToolConfigError,
    WebToolProviderSpec,
    key_present,
    load_web_tools_config,
    resolve_key,
)
from .status import build_web_tools_payload, provider_status

__all__ = [
    "CAPABILITY_NAMES", "DEFAULT_BASE_URLS", "SUPPORTED_KINDS",
    "WebToolAdapter", "WebToolAdapterFactory", "WebToolCapabilities",
    "WebToolCatalog", "WebToolConfigError", "WebToolError", "WebToolProviderSpec",
    "build_web_tools_payload", "default_adapter_factory", "key_present",
    "load_web_tools_config", "provider_status", "resolve_key",
]
