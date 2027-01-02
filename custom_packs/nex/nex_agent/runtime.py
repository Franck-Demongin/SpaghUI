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
from .providers.lifecycle import ProviderLifecycleMixin
from .prompt_repair import PromptRepairMixin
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

class AgentRuntime(SandboxMixin, ProviderStateMixin, ToolsHitlMixin, SessionOpsMixin, TurnRunnerMixin, ProviderLifecycleMixin, PromptRepairMixin):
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
