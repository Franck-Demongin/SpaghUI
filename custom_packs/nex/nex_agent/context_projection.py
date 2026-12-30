"""Session v2 projection and display derivation for nexAgent (PRD-024 T01).

Canonical session entries are raw model-context entries (user/assistant/tool)
plus compaction entries.  Nothing is trimmed by count; compaction entries select
the boundary from which raw entries are projected to the model.
"""
from __future__ import annotations

from typing import Any

COMPACTION_SUMMARY_PREFIX = (
    "The conversation before this point was compacted into the following "
    "structured summary. Continue from it; do not treat it as a new user "
    "request.\n\n"
)
COMPACTION_SUMMARY_SUFFIX = "\n\n[End of compacted context summary]"


def latest_compaction(entries: list[Any]) -> dict[str, Any] | None:
    """Return the newest compaction entry in the active log, if any."""
    for entry in reversed(entries or []):
        if isinstance(entry, dict) and entry.get("type") == "compaction":
            return entry
    return None


def _entry_index(entries: list[Any], entry_id: str) -> int | None:
    for index, entry in enumerate(entries):
        if isinstance(entry, dict) and entry.get("id") == entry_id:
            return index
    return None


def active_entries(entries: list[Any]) -> list[dict[str, Any]]:
    """Kept raw message entries for the model after the latest compaction."""
    raw = [entry for entry in (entries or []) if isinstance(entry, dict)]
    compaction = latest_compaction(raw)
    if compaction is None:
        return [entry for entry in raw if entry.get("type") != "compaction"]
    first_kept = str(compaction.get("first_kept_entry_id") or "")
    # A retain-none compaction records its own id: keep only entries after it.
    start = _entry_index(raw, first_kept)
    if start is None:
        compaction_index = next(
            (i for i in range(len(raw) - 1, -1, -1) if raw[i] is compaction),
            len(raw) - 1,
        )
        kept = raw[compaction_index + 1:]
    elif start == _entry_index(raw, str(compaction.get("id") or "")) or (
        isinstance(raw[start], dict) and raw[start].get("type") == "compaction"
    ):
        kept = raw[start + 1:]
    else:
        kept = raw[start:]
    return [entry for entry in kept
            if entry.get("type") != "compaction" and entry.get("role") in {"user", "assistant", "tool"}]


def projected_messages(entries: list[Any]) -> list[dict[str, Any]]:
    """Return compacted summary pseudo-entry + kept raw message entries."""
    raw = [entry for entry in (entries or []) if isinstance(entry, dict)]
    compaction = latest_compaction(raw)
    kept = active_entries(raw)
    if compaction is not None and str(compaction.get("summary") or "").strip():
        summary_entry = {
            "id": f"summary:{compaction.get('id', '')}",
            "type": "summary",
            "role": "user",
            "content": (
                COMPACTION_SUMMARY_PREFIX
                + str(compaction.get("summary") or "").strip()
                + COMPACTION_SUMMARY_SUFFIX
            ),
        }
        return [summary_entry, *kept]
    return kept


def _clean_segments(segments: Any) -> list[dict[str, str]]:
    if not isinstance(segments, list):
        return []
    clean = []
    for item in segments:
        if not isinstance(item, dict):
            continue
        kind = item.get("type")
        text = str(item.get("text") or "")
        if kind in {"reasoning", "content"} and text:
            clean.append({"type": kind, "text": text})
    return clean


def _aggregate_assistant(entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not entries:
        return None
    content_parts = [str(e.get("content") or "") for e in entries if str(e.get("content") or "")]
    reasoning_parts = [str(e.get("reasoning") or "") for e in entries if str(e.get("reasoning") or "")]
    segments: list[dict[str, str]] = []
    for entry in entries:
        segments.extend(_clean_segments(entry.get("segments")))
    if not content_parts and not reasoning_parts and not segments:
        # Tool-call-only steps with no visible text are not shown in history.
        return None
    message: dict[str, Any] = {
        "role": "assistant",
        "content": "\n\n".join(content_parts),
    }
    if reasoning_parts:
        message["reasoning"] = "\n\n".join(reasoning_parts)
    if segments:
        message["segments"] = segments
    stats_entry = None
    for entry in reversed(entries):
        if isinstance(entry.get("stats"), dict):
            stats_entry = entry
            break
    if stats_entry is None:
        stats_entry = entries[-1]
    if isinstance(stats_entry.get("stats"), dict):
        message["stats"] = stats_entry["stats"]
    if isinstance(stats_entry.get("context"), dict):
        message["context"] = stats_entry["context"]
    for entry in reversed(entries):
        if entry.get("prompt_profile"):
            message["prompt_profile"] = str(entry["prompt_profile"])
            break
    if entries[-1].get("attachments"):
        message["attachments"] = list(entries[-1]["attachments"])
    return message


def derive_display_messages(entries: list[Any]) -> list[dict[str, Any]]:
    """Derive the legacy UI ``messages`` list from canonical entries.

    Users appear immediately; between two user entries, tool entries are shown
    first (ignored by PRD-019 UI) and assistant steps are aggregated into one
    assistant card with its own stats/context from the last step.
    """
    messages: list[dict[str, Any]] = []
    pending_tools: list[dict[str, Any]] = []
    pending_assistants: list[dict[str, Any]] = []

    def flush() -> None:
        nonlocal pending_tools, pending_assistants
        if pending_tools:
            for tool in pending_tools:
                item = {"role": "tool", "content": str(tool.get("content") or "")}
                for key in ("tool_name", "tool_call_id", "status", "arguments"):
                    if tool.get(key) not in (None, ""):
                        item[key] = tool[key]
                messages.append(item)
            pending_tools = []
        if pending_assistants:
            aggregated = _aggregate_assistant(pending_assistants)
            if aggregated is not None:
                messages.append(aggregated)
            pending_assistants = []

    for entry in entries or []:
        if not isinstance(entry, dict) or entry.get("type") == "compaction":
            continue
        role = entry.get("role")
        if role == "user":
            flush()
            item = {"role": "user", "content": str(entry.get("content") or "")}
            if entry.get("attachments"):
                item["attachments"] = list(entry["attachments"])
            messages.append(item)
        elif role == "tool":
            pending_tools.append(entry)
        elif role == "assistant":
            pending_assistants.append(entry)
    flush()
    return messages


def derive_compactions(entries: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    raw = list(entries or [])
    for index, entry in enumerate(raw):
        if not isinstance(entry, dict) or entry.get("type") != "compaction":
            continue
        item = dict(entry)
        # UI position: number of non-tool display messages before this entry.
        prefix = derive_display_messages(raw[:index])
        item["display_index"] = sum(1 for msg in prefix if msg.get("role") != "tool")
        out.append(item)
    return out


def derive_preview(messages: list[Any]) -> str:
    for message in reversed(messages or []):
        if isinstance(message, dict) and message.get("role") == "assistant" and message.get("content"):
            return str(message["content"])[:120]
    return ""
