"""JSON session store for nexAgent (data/nex_agent/sessions), schema v2.

Sessions are isolated per atelier: the historical Prompt sessions live in the
store root, other ateliers use a subdirectory named after the atelier (for
example ``sessions/code/``).  Canonical storage is ``entries`` (raw user/
assistant/tool entries + compaction entries); raw entries are never trimmed by
count.  The UI-facing ``messages`` and ``compactions`` views are derived.
"""
from __future__ import annotations

import json
import re
import tempfile
import threading
import time
import unicodedata
import uuid
from pathlib import Path
from typing import Any

from app_paths import PROJECT_ROOT

from . import context_projection as projection
from .ateliers import DEFAULT_ATELIER

SESSION_ID = re.compile(r"[a-zA-Z0-9_-]{1,64}")
ATELIER_ID = re.compile(r"[a-z][a-z0-9_-]{0,31}")
MAX_SESSIONS = 50
MAX_AUDIT = 200
MAX_TITLE_CHARS = 120
AUTO_TITLE_CHARS = 60


def normalize_title(value: Any, *, max_chars: int = MAX_TITLE_CHARS,
                    allow_empty: bool = True) -> str:
    """Normalize a session title to a single bounded line (no fallback)."""
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise ValueError("title must be a string.")
    text = " ".join(value.split())
    if len(text) > max_chars:
        text = text[:max(max_chars - 1, 1)].rstrip() + "…"
    if not text and not allow_empty:
        raise ValueError("Title is required.")
    return text


def title_from_message(message: Any) -> str:
    """Deterministic v1 session title derived from the first user message."""
    text = normalize_title(message, max_chars=AUTO_TITLE_CHARS)
    return text or "New session"


def normalize_search(value: Any) -> str:
    """Normalize search text: accent/case-insensitive, trimmed."""
    text = unicodedata.normalize("NFKD", str(value or ""))
    plain = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(plain.casefold().split())


def _search_haystack(item: dict[str, Any]) -> str:
    return normalize_search(" ".join(str(item.get(key) or "") for key in (
        "title", "provider", "model", "preview",
    )))


def agent_root() -> Path:
    return PROJECT_ROOT / "data" / "nex_agent"


def default_sessions_dir() -> Path:
    return agent_root() / "sessions"


def entry_id() -> str:
    return "e_" + uuid.uuid4().hex[:16]


def _legacy_entries(messages: Any) -> list[dict[str, Any]]:
    """Best-effort conversion of pre-v2 messages for read-only compatibility."""
    if not isinstance(messages, list):
        return []
    entries: list[dict[str, Any]] = []
    for item in messages:
        if not isinstance(item, dict):
            continue
        entry = dict(item)
        entry.setdefault("id", entry_id())
        entry.setdefault("type", "message")
        entries.append(entry)
    return entries


class SessionStore:
    """Persistent store: one JSON file per session."""

    def __init__(self, root: Path | None = None, *, max_sessions: int = MAX_SESSIONS) -> None:
        self.root = Path(root) if root is not None else default_sessions_dir()
        self.max_sessions = max_sessions
        self._lock = threading.RLock()
        self._summary_cache: dict[Path, tuple[int, int, dict[str, Any]]] = {}

    def _validate(self, session_id: str) -> str:
        if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
            raise ValueError("Invalid session id.")
        return session_id

    @staticmethod
    def _validate_atelier(atelier: object) -> str:
        value = str(atelier or DEFAULT_ATELIER).strip() or DEFAULT_ATELIER
        if not ATELIER_ID.fullmatch(value):
            raise ValueError("Invalid atelier id.")
        return value

    def _dir(self, atelier: str) -> Path:
        return self.root / self._validate_atelier(atelier)

    def _path(self, session_id: str, atelier: str = DEFAULT_ATELIER) -> Path:
        return self._dir(atelier) / (self._validate(session_id) + ".json")

    def _find_path(self, session_id: str) -> Path | None:
        session_id = self._validate(session_id)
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
        data["atelier"] = str(data.get("atelier") or DEFAULT_ATELIER)
        data["title"] = normalize_title(data.get("title"))
        entries = data.get("entries")
        if not isinstance(entries, list):
            entries = _legacy_entries(data.get("messages"))
        entries = [dict(item) for item in entries if isinstance(item, dict)]
        for item in entries:
            if not item.get("id"):
                item["id"] = entry_id()
            if not item.get("type"):
                item["type"] = "compaction" if item.get("summary") else "message"
        data["entries"] = entries
        data["messages"] = projection.derive_display_messages(entries)
        data["compactions"] = projection.derive_compactions(entries)
        data["resources"] = projection.derive_resources(entries)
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
                    atelier: str = DEFAULT_ATELIER, title: str = "") -> dict[str, Any]:
        atelier = self._validate_atelier(atelier)
        now = time.time()
        record = {
            "id": self.new_id(),
            "atelier": atelier,
            "title": normalize_title(title),
            "provider": str(provider or ""),
            "model": str(model or ""),
            "thinking": str(thinking or ""),
            "prompt_profile": str(prompt_profile or "text"),
            "created_at": now,
            "updated_at": now,
            "entries": [],
            "owned_paths": [],
            "auto_approve_owned": False,
            "audit": [],
        }
        return self.save(record)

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

    def save(self, record: dict[str, Any]) -> dict[str, Any]:
        session_id = self._validate(str(record.get("id", "")))
        atelier = self._validate_atelier(record.get("atelier"))
        record["atelier"] = atelier
        entries = record.get("entries")
        if not isinstance(entries, list):
            entries = _legacy_entries(record.get("messages"))
        for item in entries:
            if isinstance(item, dict):
                if not item.get("id"):
                    item["id"] = entry_id()
                if not item.get("type"):
                    item["type"] = "compaction" if item.get("summary") else "message"
        record["entries"] = entries
        audit = record.get("audit")
        if not isinstance(audit, list):
            audit = []
        record["audit"] = audit[-MAX_AUDIT:]
        owned = record.get("owned_paths")
        record["owned_paths"] = list(dict.fromkeys(str(item) for item in owned)) if isinstance(owned, list) else []
        record["auto_approve_owned"] = bool(record.get("auto_approve_owned", False))
        record["updated_at"] = time.time()
        # Canonical persisted payload: entries only (derived views recomputed on load).
        persisted = {key: value for key, value in record.items()
                     if key not in {"messages", "compactions", "resources"}}
        with self._lock:
            folder = self._dir(atelier)
            folder.mkdir(parents=True, exist_ok=True)
            target = self._path(session_id, atelier)
            payload = json.dumps(persisted, ensure_ascii=False, indent=2)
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
            self._summary_cache.pop(target, None)
            self._prune(atelier)
        record["messages"] = projection.derive_display_messages(entries)
        record["compactions"] = projection.derive_compactions(entries)
        record["resources"] = projection.derive_resources(entries)
        return record

    def _prune(self, atelier: str = DEFAULT_ATELIER) -> None:
        folder = self._dir(atelier)
        if not folder.is_dir():
            return
        files = sorted(
            (path for path in folder.glob("*.json") if SESSION_ID.fullmatch(path.stem)),
            key=lambda path: path.stat().st_mtime, reverse=True,
        )
        for extra in files[self.max_sessions:]:
            extra.unlink(missing_ok=True)
            self._summary_cache.pop(extra, None)

    def _summary_item(self, path: Path, atelier: str) -> dict[str, Any] | None:
        try:
            stat = path.stat()
        except OSError:
            return None
        cached = self._summary_cache.get(path)
        if cached and cached[0] == stat.st_mtime_ns and cached[1] == stat.st_size:
            return dict(cached[2])
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        data = self._decorate(data, path.stem)
        messages = data.get("messages") or []
        item = {
            "id": path.stem,
            "atelier": atelier,
            "title": str(data.get("title", "")),
            "provider": str(data.get("provider", "")),
            "model": str(data.get("model", "")),
            "prompt_profile": str(data.get("prompt_profile", "text")),
            "updated_at": data.get("updated_at", 0),
            "message_count": len(messages),
            "preview": projection.derive_preview(messages),
        }
        self._summary_cache[path] = (stat.st_mtime_ns, stat.st_size, dict(item))
        return item

    def _collect(self, folder: Path, default_atelier: str | None) -> list[dict[str, Any]]:
        if not folder.is_dir():
            return []
        paths = []
        for path in folder.glob("*.json"):
            if not SESSION_ID.fullmatch(path.stem):
                continue
            try:
                mtime = path.stat().st_mtime
            except OSError:
                continue
            paths.append((mtime, path))
        items: list[dict[str, Any]] = []
        atelier = folder.name if default_atelier is None else default_atelier
        for _mtime, path in sorted(paths, key=lambda pair: pair[0], reverse=True):
            item = self._summary_item(path, atelier)
            if item is not None:
                items.append(item)
        return items

    def _all_items(self, atelier: str | None) -> list[dict[str, Any]]:
        if atelier is not None:
            atelier = self._validate_atelier(atelier)
            items = self._collect(self._dir(atelier), atelier)
        else:
            items = []
            if self.root.is_dir():
                for folder in sorted(self.root.iterdir()):
                    if folder.is_dir() and ATELIER_ID.fullmatch(folder.name):
                        items.extend(self._collect(folder, folder.name))
            items.sort(key=lambda item: item.get("updated_at", 0), reverse=True)
        return items[:self.max_sessions]

    def list_page(self, atelier: str | None = None, *, query: str = "",
                  limit: int | None = None, offset: int = 0) -> dict[str, Any]:
        if query is None:
            query = ""
        if not isinstance(query, str):
            raise ValueError("query must be a string.")
        if limit is None:
            limit = self.max_sessions
        if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
            raise ValueError("limit must be a positive integer.")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValueError("offset must be a non-negative integer.")
        limit = min(limit, self.max_sessions)
        clean_query = " ".join(query.split())
        terms = normalize_search(clean_query).split()
        with self._lock:
            items = self._all_items(atelier)
            if terms:
                items = [
                    item for item in items
                    if all(term in _search_haystack(item) for term in terms)
                ]
            total = len(items)
            page = items[offset:offset + limit]
        return {
            "sessions": [dict(item) for item in page],
            "total": total,
            "has_more": offset + len(page) < total,
            "limit": limit,
            "offset": offset,
            "query": clean_query,
        }

    def list(self, atelier: str | None = None) -> list[dict[str, Any]]:
        return self.list_page(atelier, limit=self.max_sessions)["sessions"]

    def delete(self, session_id: str, atelier: str | None = None) -> bool:
        with self._lock:
            session_id = self._validate(session_id)
            path = self._path(session_id, atelier) if atelier is not None else self._find_path(session_id)
            if path is not None and path.is_file():
                path.unlink(missing_ok=True)
                self._summary_cache.pop(path, None)
                return True
            return False

    def reset(self, session_id: str, atelier: str | None = None) -> dict[str, Any]:
        record = self.require(session_id, atelier)
        record["entries"] = []
        return self.save(record)

    @staticmethod
    def truncate_from_entry(record: dict[str, Any], target_entry_id: str) -> dict[str, Any]:
        """Remove a user entry and everything after it from the canonical log."""
        if not isinstance(target_entry_id, str) or not target_entry_id:
            raise ValueError("entry_id is required.")
        entries = record.get("entries")
        if not isinstance(entries, list):
            raise ValueError("Session entries unavailable.")
        index = next((
            i for i, entry in enumerate(entries)
            if isinstance(entry, dict) and entry.get("id") == target_entry_id
        ), None)
        if index is None:
            raise ValueError("User message not found in this session.")
        target = entries[index]
        if not isinstance(target, dict) or target.get("type") == "compaction" or target.get("role") != "user":
            raise ValueError("Only user messages can be edited.")
        removed = entries[index:]
        record["entries"] = entries[:index]
        return {"entry": target, "removed": len(removed)}

    @staticmethod
    def append_entry(record: dict[str, Any], entry: dict[str, Any]) -> str:
        item = dict(entry)
        item.setdefault("id", entry_id())
        item.setdefault("type", "compaction" if item.get("summary") else "message")
        record.setdefault("entries", []).append(item)
        return str(item["id"])

    @staticmethod
    def append_message(record: dict[str, Any], role: str, content: str, *,
                       reasoning: str = "", stats: dict[str, Any] | None = None,
                       attachments: list[dict[str, Any]] | None = None,
                       tool_name: str = "", tool_call_id: str = "",
                       arguments: Any = None, status: str = "",
                       prompt_profile: str = "",
                       segments: list[dict[str, Any]] | None = None,
                       tool_calls: list[dict[str, Any]] | None = None,
                       context: dict[str, Any] | None = None) -> str:
        entry: dict[str, Any] = {"type": "message", "role": role, "content": str(content or "")}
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
        if tool_calls:
            entry["tool_calls"] = tool_calls
        if stats is not None:
            entry["stats"] = stats
        if context is not None:
            entry["context"] = context
        if attachments:
            allowed = (
                "asset", "label", "width", "height", "mime",
                "kind", "store_key", "size", "path", "context_chars", "truncated",
            )
            entry["attachments"] = [
                {key: item[key] for key in allowed if key in item}
                for item in attachments
                if isinstance(item, dict) and (item.get("asset") or item.get("store_key"))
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
        return SessionStore.append_entry(record, entry)

    @staticmethod
    def append_compaction(record: dict[str, Any], *, summary: str,
                          first_kept_entry_id: str, tokens_before: int,
                          usage: dict[str, Any] | None = None,
                          details: dict[str, Any] | None = None,
                          reason: str = "threshold",
                          instructions: str = "",
                          tokens_after_est: int | None = None,
                          reduction: float | None = None) -> str:
        entry: dict[str, Any] = {
            "type": "compaction",
            "created_at": time.time(),
            "summary": str(summary or ""),
            "first_kept_entry_id": str(first_kept_entry_id or ""),
            "tokens_before": int(tokens_before),
            "reason": str(reason or "threshold"),
        }
        if usage is not None:
            entry["usage"] = dict(usage)
        if details is not None:
            entry["details"] = dict(details)
        if instructions:
            entry["instructions"] = str(instructions)
        if tokens_after_est is not None:
            entry["tokens_after_est"] = int(tokens_after_est)
        if reduction is not None:
            entry["reduction"] = float(reduction)
        return SessionStore.append_entry(record, entry)

    @staticmethod
    def append_audit(record: dict[str, Any], event: dict[str, Any]) -> None:
        entry = {"ts": time.time(), **event}
        audit = record.setdefault("audit", [])
        if isinstance(audit, list):
            audit.append(entry)
            del audit[:-MAX_AUDIT]
