"""SessionOpsMixin for nexAgent AgentRuntime (PRD-041)."""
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
from . import runtime_support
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


_ATTACHMENTS_UNSET = object()


class SessionOpsMixin:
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
        attachments: Any = _ATTACHMENTS_UNSET,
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
        if attachments is _ATTACHMENTS_UNSET:
            selected_attachments = copy.deepcopy(target.get("attachments") or [])
        else:
            if not isinstance(attachments, list):
                raise ValueError("attachments must be a list of image or text file objects.")
            selected_attachments = copy.deepcopy(attachments)
        factory = self.factory()
        provider_id, model_id = factory.resolve(
            provider=record.get("provider") or None, model=record.get("model") or None,
        )
        validator = getattr(factory, "validate_model", None)
        if callable(validator):
            validator(provider_id, model_id)
        capable = getattr(factory, "vision_capable", None)
        vision_capable_flag = bool(capable(provider_id, model_id)) if callable(capable) else True
        adapted = runtime_support.attachment_factory().adapt_all(selected_attachments)
        if any(item.kind == "image" for item in adapted) and not vision_capable_flag:
            raise ValueError(
                f"Model {provider_id}/{model_id} does not support vision; "
                "select a vision-capable model or remove the images."
            )
        if attachments is not _ATTACHMENTS_UNSET:
            selected_attachments = [copy.deepcopy(item.metadata) for item in adapted]
        original = copy.deepcopy(record)
        trunc = self.store.truncate_from_entry(record, entry_id)
        new_entry_id = self.store.append_message(
            record, "user", message, attachments=selected_attachments,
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
                attachments=selected_attachments, _existing_user_entry_id=new_entry_id,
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

    @staticmethod
    def _find_entry(record: dict[str, Any], entry_id: str | None) -> dict[str, Any] | None:
        if not entry_id:
            return None
        for entry in reversed(record.get("entries") or []):
            if isinstance(entry, dict) and entry.get("id") == entry_id:
                return entry
        return None
