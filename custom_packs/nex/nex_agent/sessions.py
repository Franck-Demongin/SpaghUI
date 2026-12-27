"""Bounded JSON session store for nexAgent (data/nex_agent/sessions)."""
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
MAX_SESSIONS = 50
MAX_MESSAGES = 20


def agent_root() -> Path:
    return PROJECT_ROOT / "data" / "nex_agent"


def default_sessions_dir() -> Path:
    return agent_root() / "sessions"


class SessionStore:
    """Small persistent store: one JSON file per session, bounded size."""

    def __init__(self, root: Path | None = None, *, max_sessions: int = MAX_SESSIONS,
                 max_messages: int = MAX_MESSAGES) -> None:
        self.root = Path(root) if root is not None else default_sessions_dir()
        self.max_sessions = max_sessions
        self.max_messages = max_messages
        self._lock = threading.RLock()

    def _validate(self, session_id: str) -> str:
        if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
            raise ValueError("Invalid session id.")
        return session_id

    def _path(self, session_id: str) -> Path:
        return self.root / (self._validate(session_id) + ".json")

    @staticmethod
    def new_id() -> str:
        return "s_" + uuid.uuid4().hex[:16]

    def new_session(self, *, provider: str = "", model: str = "",
                    thinking: str = "", prompt_profile: str = "text") -> dict[str, Any]:
        now = time.time()
        record = {
            "id": self.new_id(),
            "provider": str(provider or ""),
            "model": str(model or ""),
            "thinking": str(thinking or ""),
            "prompt_profile": str(prompt_profile or "text"),
            "created_at": now,
            "updated_at": now,
            "messages": [],
        }
        self.save(record)
        return record

    def get(self, session_id: str) -> dict[str, Any] | None:
        with self._lock:
            path = self._path(session_id)
            if not path.is_file():
                return None
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
            if not isinstance(data, dict) or data.get("id") != session_id:
                return None
            messages = data.get("messages")
            data["messages"] = messages if isinstance(messages, list) else []
            return data

    def require(self, session_id: str) -> dict[str, Any]:
        record = self.get(session_id)
        if record is None:
            raise ValueError("Session not found.")
        return record

    def save(self, record: dict[str, Any]) -> dict[str, Any]:
        session_id = self._validate(str(record.get("id", "")))
        messages = record.get("messages")
        messages = messages if isinstance(messages, list) else []
        record["messages"] = messages[-self.max_messages:]
        record["updated_at"] = time.time()
        with self._lock:
            self.root.mkdir(parents=True, exist_ok=True)
            target = self._path(session_id)
            payload = json.dumps(record, ensure_ascii=False, indent=2)
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.root,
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
            self._prune()
        return record

    def _prune(self) -> None:
        files = sorted(
            (path for path in self.root.glob("*.json")),
            key=lambda path: path.stat().st_mtime, reverse=True,
        )
        for extra in files[self.max_sessions:]:
            extra.unlink(missing_ok=True)

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            if not self.root.is_dir():
                return []
            items: list[dict[str, Any]] = []
            for path in sorted(self.root.glob("*.json"),
                               key=lambda item: item.stat().st_mtime, reverse=True):
                if not SESSION_ID.fullmatch(path.stem):
                    continue
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if not isinstance(data, dict):
                    continue
                messages = data.get("messages") if isinstance(data.get("messages"), list) else []
                preview = ""
                for message in reversed(messages):
                    if isinstance(message, dict) and message.get("role") == "assistant" and message.get("content"):
                        preview = str(message["content"])[:120]
                        break
                items.append({
                    "id": path.stem,
                    "provider": str(data.get("provider", "")),
                    "model": str(data.get("model", "")),
                    "prompt_profile": str(data.get("prompt_profile", "text")),
                    "updated_at": data.get("updated_at", 0),
                    "message_count": len(messages),
                    "preview": preview,
                })
                if len(items) >= self.max_sessions:
                    break
            return items

    def delete(self, session_id: str) -> bool:
        with self._lock:
            path = self._path(session_id)
            if path.is_file():
                path.unlink(missing_ok=True)
                return True
            return False

    def reset(self, session_id: str) -> dict[str, Any]:
        record = self.require(session_id)
        record["messages"] = []
        return self.save(record)

    @staticmethod
    def append_message(record: dict[str, Any], role: str, content: str, *,
                       reasoning: str = "", stats: dict[str, Any] | None = None,
                       attachments: list[dict[str, Any]] | None = None) -> None:
        entry: dict[str, Any] = {"role": role, "content": str(content or "")}
        if reasoning:
            entry["reasoning"] = str(reasoning)
        if stats is not None:
            entry["stats"] = stats
        if attachments:
            allowed = ("asset", "label", "width", "height", "mime")
            entry["attachments"] = [
                {key: item[key] for key in allowed if key in item}
                for item in attachments if isinstance(item, dict) and item.get("asset")
            ]
        record.setdefault("messages", []).append(entry)
