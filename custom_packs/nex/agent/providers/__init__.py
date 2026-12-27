"""nexAgent provider core (custom node pack nex, no core changes).

Adapted from AI Studio (MIT, same author — see LICENSE-AI_Studio.txt).
Standard library only.
"""
from __future__ import annotations

from .adapters import (
    AdapterContext,
    AdapterDefaults,
    InventoryError,
    InventoryResult,
    ModelDescriptor,
    ProviderAdapter,
    get_adapter,
    register_adapter,
    registered_kinds,
)
from .client import send_events
from .config import (
    ADAPTER_KINDS,
    DEFAULT_ADAPTER_KIND,
    ESSENTIAL_CAPABILITIES,
    OPTIONAL_CAPABILITIES,
    CapabilitiesSpec,
    ModelSpec,
    ProviderCatalog,
    ProviderConfigError,
    ProviderSpec,
    ProviderUnavailableError,
    ThinkingSpec,
    default_settings_path,
    load_providers_config,
    normalize_thinking_value,
    resolve_capabilities,
    resolve_local,
    settings_example,
    thinking_to_dict,
)
from .contracts import (
    ChatError,
    ChatMessage,
    ChatSession,
    ChatStats,
    StreamEvent,
)
from .factory import Degradation, ProviderFactory, ProviderRuntime
from .thinking import (
    ThinkingDecision,
    probe_thinking,
    resolve_thinking,
    resolve_thinking_application,
    thinking_payload,
)

__all__ = [
    "ADAPTER_KINDS", "DEFAULT_ADAPTER_KIND", "ESSENTIAL_CAPABILITIES", "OPTIONAL_CAPABILITIES",
    "AdapterContext", "AdapterDefaults", "CapabilitiesSpec", "ChatError", "ChatMessage",
    "ChatSession", "ChatStats", "Degradation", "InventoryError", "InventoryResult",
    "ModelDescriptor", "ModelSpec", "ProviderAdapter", "ProviderCatalog", "ProviderConfigError",
    "ProviderFactory", "ProviderRuntime", "ProviderSpec", "ProviderUnavailableError",
    "StreamEvent", "ThinkingDecision", "ThinkingSpec", "default_settings_path",
    "get_adapter", "load_providers_config", "normalize_thinking_value", "probe_thinking",
    "register_adapter", "registered_kinds", "resolve_capabilities", "resolve_local",
    "resolve_thinking", "resolve_thinking_application", "send_events", "settings_example",
    "thinking_payload", "thinking_to_dict",
]
