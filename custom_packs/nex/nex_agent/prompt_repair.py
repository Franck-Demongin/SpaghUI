"""PromptRepairMixin for nexAgent AgentRuntime (PRD-041)."""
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


class PromptRepairMixin:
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

    def last_assistant(self, session_id: str) -> str:
        """Return the last assistant message of a persisted session."""
        record = self.store.require(session_id)
        for item in reversed(record.get("messages", [])):
            if isinstance(item, dict) and item.get("role") == "assistant":
                return str(item.get("content") or "")
        raise ValueError("No assistant message in this session.")
