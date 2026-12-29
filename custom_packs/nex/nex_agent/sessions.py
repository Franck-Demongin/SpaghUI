"""Bounded JSON session store for nexAgent (data/nex_agent/sessions).

Sessions are isolated per atelier: the historical Prompt sessions live in the
store root (legacy compatible), other ateliers use a subdirectory named after
the atelier (for example ``sessions/code/``).
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from app_paths import PROJECT_ROOT

SESSION_ID = re.compile(r"[a-zA-Z0-9_-]{1,64}")
ATELIER_ID = re.compile(r"[a-z][a-z0-9_-]{0,31}")
MAX_SESSIONS = 50
MAX_MESSAGES = 60
MAX_TOOL_MESSAGES = 128
MAX_AUDIT = 200


def agent_root() -> Path:
    return PROJECT_ROOT / "data" / "nex_agent"


def default_sessions_dir() -> Path:
    return agent_root() / "sessions"


class SessionStore:
    """Small persistent store: one JSON file per session, bounded size."""

    def __init__(self, root: Path | None = None, *, max_sessions: int = MAX_SESSIONS,
                 max_messages: int = MAX_MESSAGES,
                 max_tool_messages: int = MAX_TOOL_MESSAGES) -> None:
        self.root = Path(root) if root is not None else default_sessions_dir()
        self.max_sessions = max_sessions
        self.max_messages = max_messages
        self.max_tool_messages = max_tool_messages
        self._lock = threading.RLock()

    def _validate(self, session_id: str) -> str:
        if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
            raise ValueError("Invalid session id.")
        return session_id

    @staticmethod
    def _validate_atelier(atelier: object) -> str:
        value = str(atelier or "prompt").strip() or "prompt"
        if not ATELIER_ID.fullmatch(value):
            raise ValueError("Invalid atelier id.")
        return value

    def _dir(self, atelier: str) -> Path:
        return self.root if atelier == "prompt" else self.root / atelier

    def _path(self, session_id: str, atelier: str = "prompt") -> Path:
        return self._dir(self._validate_atelier(atelier)) / (self._validate(session_id) + ".json")

    def _find_path(self, session_id: str) -> Path | None:
        session_id = self._validate(session_id)
        legacy = self.root / (session_id + ".json")
        if legacy.is_file():
            return legacy
        if not self.root.is_dir():
            return None
        for folder in sorted(self.root.iterdir()):
            if not folder.is_dir() or not ATELIER_ID.fullmatch(folder.name):
                continue
            candidate = folder / (session_id + ".json")
            if candidate.is_file():
                return candidate
        return None

    @staticmethod
    def new_id() -> str:
        return "s_" + uuid.uuid4().hex[:16]

    @staticmethod
    def _decorate(data: dict[str, Any], session_id: str | None = None) -> dict[str, Any]:
        data["atelier"] = str(data.get("atelier") or "prompt")
        messages = data.get("messages")
        data["messages"] = messages if isinstance(messages, list) else []
        owned = data.get("owned_paths")
        data["owned_paths"] = [str(item) for item in owned] if isinstance(owned, list) else []
        data["auto_approve_owned"] = bool(data.get("auto_approve_owned", False))
        audit = data.get("audit")
        data["audit"] = audit if isinstance(audit, list) else []
        if session_id is not None:
            data["id"] = session_id
        return data

    def new_session(self, *, provider: str = "", model: str = "",
                    thinking: str = "", prompt_profile: str = "text",
                    atelier: str = "prompt") -> dict[str, Any]:
        atelier = self._validate_atelier(atelier)
        now = time.time()
        record = {
            "id": self.new_id(),
            "atelier": atelier,
            "provider": str(provider or ""),
            "model": str(model or ""),
            "thinking": str(thinking or ""),
            "prompt_profile": str(prompt_profile or "text"),
            "created_at": now,
            "updated_at": now,
            "messages": [],
            "owned_paths": [],
            "auto_approve_owned": False,
            "audit": [],
        }
        self.save(record)
        return record

    def get(self, session_id: str, atelier: str | None = None) -> dict[str, Any] | None:
        with self._lock:
            session_id = self._validate(session_id)
            if atelier is not None:
                atelier = self._validate_atelier(atelier)
                path = self._path(session_id, atelier)
            else:
                path = self._find_path(session_id)
            if path is None or not path.is_file():
                return None
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
            if not isinstance(data, dict) or data.get("id") != session_id:
                return None
            data = self._decorate(data, session_id)
            if atelier is not None and data["atelier"] != atelier:
                return None
            return data

    def require(self, session_id: str, atelier: str | None = None) -> dict[str, Any]:
        record = self.get(session_id, atelier)
        if record is None:
            raise ValueError("Session not found.")
        return record

    def _trim_messages(self, messages: list[Any]) -> list[Any]:
        """Keep conversation history bounded without letting tool cards evict it."""
        if not messages:
            return []
        if self.max_messages <= 0 and self.max_tool_messages <= 0:
            return list(messages)
        conversation = [
            index for index, item in enumerate(messages)
            if not (isinstance(item, dict) and item.get("role") == "tool")
        ]
        kept_conv = conversation[-(self.max_messages):] if self.max_messages > 0 else conversation
        cutoff = kept_conv[0] if kept_conv else 0
        tools = [
            index for index, item in enumerate(messages)
            if isinstance(item, dict) and item.get("role") == "tool" and index >= cutoff
        ]
        kept_tools = tools[-(self.max_tool_messages):] if self.max_tool_messages > 0 else tools
        kept = sorted(set(kept_conv) | set(kept_tools))
        return [messages[index] for index in kept]

    def save(self, record: dict[str, Any]) -> dict[str, Any]:
        session_id = self._validate(str(record.get("id", "")))
        atelier = self._validate_atelier(record.get("atelier", "prompt"))
        record["atelier"] = atelier
        messages = record.get("messages")
        messages = messages if isinstance(messages, list) else []
        record["messages"] = self._trim_messages(messages)
        audit = record.get("audit")
        if not isinstance(audit, list):
            audit = []
        record["audit"] = audit[-MAX_AUDIT:]
        owned = record.get("owned_paths")
        record["owned_paths"] = list(dict.fromkeys(str(item) for item in owned)) if isinstance(owned, list) else []
        record["auto_approve_owned"] = bool(record.get("auto_approve_owned", False))
        record["updated_at"] = time.time()
        with self._lock:
            folder = self._dir(atelier)
            folder.mkdir(parents=True, exist_ok=True)
            target = self._path(session_id, atelier)
            payload = json.dumps(record, ensure_ascii=False, indent=2)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=folder,
                prefix=".session-", suffix=".tmp", delete=False,
            ) as handle:
                temporary = Path(handle.name)
                try:
                    handle.write(payload)
                except BaseException:
                    handle.close()
                    temporary.unlink(missing_ok=True)
                    raise
            temporary.replace(target)
            self._prune(atelier)
        return record

    def _prune(self, atelier: str = "prompt") -> None:
        folder = self._dir(atelier)
        if not folder.is_dir():
            return
        files = sorted(
            (path for path in folder.glob("*.json") if SESSION_ID.fullmatch(path.stem)),
            key=lambda path: path.stat().st_mtime, reverse=True,
        )
        for extra in files[self.max_sessions:]:
            extra.unlink(missing_ok=True)

    def _collect(self, folder: Path, default_atelier: str | None) -> list[dict[str, Any]]:
        if not folder.is_dir():
            return []
        items: list[dict[str, Any]] = []
        for path in sorted(folder.glob("*.json"),
                           key=lambda item: item.stat().st_mtime, reverse=True):
            if not SESSION_ID.fullmatch(path.stem):
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            data = self._decorate(data, path.stem)
            atelier = data["atelier"] if default_atelier is None else default_atelier
            messages = data.get("messages") if isinstance(data.get("messages"), list) else []
            preview = ""
            for message in reversed(messages):
                if isinstance(message, dict) and message.get("role") == "assistant" and message.get("content"):
                    preview = str(message["content"])[:120]
                    break
            items.append({
                "id": path.stem,
                "atelier": atelier,
                "provider": str(data.get("provider", "")),
                "model": str(data.get("model", "")),
                "prompt_profile": str(data.get("prompt_profile", "text")),
                "updated_at": data.get("updated_at", 0),
                "message_count": len(messages),
                "preview": preview,
            })
        return items

    def list(self, atelier: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            if atelier is not None:
                atelier = self._validate_atelier(atelier)
                items = self._collect(self._dir(atelier), atelier)
            else:
                items = self._collect(self.root, "prompt" if self.root.is_dir() else None)
                items.extend(self._collect(self.root / "prompt", "prompt"))
                if self.root.is_dir():
                    for folder in sorted(self.root.iterdir()):
                        if folder.is_dir() and ATELIER_ID.fullmatch(folder.name) and folder.name != "prompt":
                            items.extend(self._collect(folder, folder.name))
                items.sort(key=lambda item: item.get("updated_at", 0), reverse=True)
            return items[:self.max_sessions]

    def delete(self, session_id: str, atelier: str | None = None) -> bool:
        with self._lock:
            session_id = self._validate(session_id)
            path = self._path(session_id, atelier) if atelier is not None else self._find_path(session_id)
            if path is not None and path.is_file():
                path.unlink(missing_ok=True)
                return True
            return False

    def reset(self, session_id: str, atelier: str | None = None) -> dict[str, Any]:
        record = self.require(session_id, atelier)
        record["messages"] = []
        return self.save(record)

    @staticmethod
    def append_message(record: dict[str, Any], role: str, content: str, *,
                       reasoning: str = "", stats: dict[str, Any] | None = None,
                       attachments: list[dict[str, Any]] | None = None,
                       tool_name: str = "", tool_call_id: str = "",
                       arguments: Any = None, status: str = "",
                       prompt_profile: str = "",
                       segments: list[dict[str, Any]] | None = None) -> None:
        entry: dict[str, Any] = {"role": role, "content": str(content or "")}
        if reasoning:
            entry["reasoning"] = str(reasoning)
        if segments:
            clean = [
                {"type": str(item.get("type")), "text": str(item.get("text") or "")}
                for item in segments
                if isinstance(item, dict)
                and item.get("type") in {"reasoning", "content"}
                and str(item.get("text") or "")
            ]
            if clean:
                entry["segments"] = clean
        if stats is not None:
            entry["stats"] = stats
        if attachments:
            allowed = ("asset", "label", "width", "height", "mime")
            entry["attachments"] = [
                {key: item[key] for key in allowed if key in item}
                for item in attachments if isinstance(item, dict) and item.get("asset")
            ]
        if tool_name:
            entry["tool_name"] = str(tool_name)
        if tool_call_id:
            entry["tool_call_id"] = str(tool_call_id)
        if arguments is not None:
            entry["arguments"] = arguments
        if status:
            entry["status"] = str(status)
        if prompt_profile:
            entry["prompt_profile"] = str(prompt_profile)
        record.setdefault("messages", []).append(entry)

    @staticmethod
    def append_audit(record: dict[str, Any], event: dict[str, Any]) -> None:
        entry = {"ts": time.time(), **event}
        audit = record.setdefault("audit", [])
        if isinstance(audit, list):
            audit.append(entry)
            del audit[:-MAX_AUDIT]
