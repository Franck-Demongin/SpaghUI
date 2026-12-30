"""Session v2 projection and display derivation for nexAgent (PRD-024 T01).

Canonical session entries are raw model-context entries (user/assistant/tool)
plus compaction entries.  Nothing is trimmed by count; compaction entries select
the boundary from which raw entries are projected to the model.
"""
from __future__ import annotations

import re
from typing import Any

_SAVED_OUTPUT_RE = re.compile(r"full output saved to\s+([^\s\]\)]+)")
_FILE_TOOLS = {"read_text_file", "list_directory", "search_files", "write_text_file", "edit_text_file"}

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


def _pinned_projection_entry(pinned_resources: list[Any] | None) -> dict[str, Any] | None:
    if not pinned_resources:
        return None
    attachments: list[dict[str, Any]] = []
    lines: list[str] = []
    for item in pinned_resources:
        if not isinstance(item, dict):
            continue
        kind = str(item.get("kind") or "")
        if kind == "asset" and item.get("asset"):
            attachments.append({
                "asset": str(item["asset"]),
                "label": str(item.get("label") or str(item["asset"])[:12]),
            })
        else:
            path = str(item.get("path") or item.get("value") or "")
            label = str(item.get("label") or path)
            if path:
                lines.append(f"- {kind or 'resource'}: {label} ({path})")
    if not attachments and not lines:
        return None
    content = "Pinned resources kept outside compaction:\n" + "\n".join(lines) if lines else (
        "Pinned resources kept outside compaction."
    )
    entry: dict[str, Any] = {
        "id": "pinned:resources",
        "type": "resource_ref",
        "role": "user",
        "content": content,
    }
    if attachments:
        entry["attachments"] = attachments
    return entry


def projected_messages(entries: list[Any], *,
                       pinned_resources: list[Any] | None = None) -> list[dict[str, Any]]:
    """Return compacted summary + pinned resources + kept raw message entries."""
    raw = [entry for entry in (entries or []) if isinstance(entry, dict)]
    compaction = latest_compaction(raw)
    kept = active_entries(raw)
    result: list[dict[str, Any]] = []
    if compaction is not None and str(compaction.get("summary") or "").strip():
        result.append({
            "id": f"summary:{compaction.get('id', '')}",
            "type": "summary",
            "role": "user",
            "content": (
                COMPACTION_SUMMARY_PREFIX
                + str(compaction.get("summary") or "").strip()
                + COMPACTION_SUMMARY_SUFFIX
            ),
        })
    pinned = _pinned_projection_entry(pinned_resources)
    if pinned is not None:
        result.append(pinned)
    result.extend(kept)
    return result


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


# --- Typed resource references (PRD-025 T01) ----------------------------

def _ref(kind: str, value: str, *, label: str = "", path: str = "",
         asset: str = "") -> dict[str, Any]:
    item: dict[str, Any] = {"id": f"{kind}:{value}", "kind": kind,
                            "label": label or value, "value": value}
    if path:
        item["path"] = path
    if asset:
        item["asset"] = asset
    return item


def _merge_ref(target: dict[str, Any], incoming: dict[str, Any],
               entry_id: str | None = None, compaction_id: str | None = None) -> None:
    if incoming.get("label") and not target.get("label"):
        target["label"] = incoming["label"]
    for key in ("path", "asset"):
        if incoming.get(key) and not target.get(key):
            target[key] = incoming[key]
    if entry_id:
        ids = target.setdefault("entry_ids", [])
        if entry_id not in ids:
            ids.append(entry_id)
    if compaction_id:
        ids = target.setdefault("compaction_ids", [])
        if compaction_id not in ids:
            ids.append(compaction_id)


def _refs_from_entry(entry: dict[str, Any]) -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    role = entry.get("role")
    if role == "user":
        for attachment in entry.get("attachments") or []:
            if isinstance(attachment, dict) and attachment.get("asset"):
                asset = str(attachment["asset"])
                label = str(attachment.get("label") or asset[:12])
                refs.append(_ref("asset", asset, label=label, asset=asset))
            elif isinstance(attachment, dict):
                # Generic future attachment kinds (csv/text/...) carry a path/label.
                path = str(attachment.get("path") or "")
                label = str(attachment.get("label") or path)
                kind = str(attachment.get("kind") or "file")
                if path:
                    refs.append(_ref(kind, path, label=label, path=path))
        return refs
    if role == "assistant":
        for call in entry.get("tool_calls") or []:
            if not isinstance(call, dict):
                continue
            function = call.get("function") if isinstance(call.get("function"), dict) else {}
            name = str(function.get("name") or call.get("name") or "")
            if name not in _FILE_TOOLS:
                continue
            raw_args = function.get("arguments", call.get("arguments", {}))
            if isinstance(raw_args, str):
                import json as _json
                try:
                    args = _json.loads(raw_args)
                except (ValueError, TypeError):
                    args = {}
            elif isinstance(raw_args, dict):
                args = raw_args
            else:
                args = {}
            path = str(args.get("path") or "").strip()
            if path:
                refs.append(_ref("file", path, label=path, path=path))
        return refs
    if role == "tool":
        text = str(entry.get("content") or "")
        for match in _SAVED_OUTPUT_RE.finditer(text):
            path = match.group(1).strip()
            tool = str(entry.get("tool_name") or "")
            refs.append(_ref("tool_output", path, label=path, path=path))
    return refs


def derive_resources(entries: list[Any], pinned_resources: list[Any] | None = None) -> list[dict[str, Any]]:
    """Derive typed resource references and their active/compacted/pinned state."""
    raw = [entry for entry in (entries or []) if isinstance(entry, dict)]
    active_ids = {str(entry.get("id") or "") for entry in active_entries(raw)}
    refs: dict[str, dict[str, Any]] = {}

    def add(incoming: dict[str, Any], *, entry_id: str | None = None,
            compaction_id: str | None = None) -> None:
        key = incoming["id"]
        if key not in refs:
            refs[key] = dict(incoming)
        _merge_ref(refs[key], incoming, entry_id=entry_id, compaction_id=compaction_id)

    compaction_positions = [
        (index, str(entry.get("id") or "")) for index, entry in enumerate(raw)
        if entry.get("type") == "compaction"
    ]
    for index, entry in enumerate(raw):
        if entry.get("type") == "compaction":
            continue
        entry_id = str(entry.get("id") or "")
        summarizing_id = None
        if entry_id not in active_ids:
            for comp_index, comp_id in compaction_positions:
                if comp_index > index:
                    summarizing_id = comp_id
                    break
        for ref in _refs_from_entry(entry):
            add(ref, entry_id=entry_id, compaction_id=summarizing_id)
    for entry in raw:
        if entry.get("type") != "compaction":
            continue
        comp_id = str(entry.get("id") or "")
        details = entry.get("details") if isinstance(entry.get("details"), dict) else {}
        for asset in details.get("image_assets") or []:
            if isinstance(asset, dict) and asset.get("asset"):
                asset_id = str(asset["asset"])
                add(_ref("asset", asset_id, label=str(asset.get("label") or asset_id[:12]),
                         asset=asset_id), compaction_id=comp_id)
        for path in list(details.get("read_files") or []) + list(details.get("modified_files") or []):
            path = str(path or "").strip()
            if path:
                add(_ref("file", path, label=path, path=path), compaction_id=comp_id)

    pinned_defs: list[dict[str, Any]] = []
    for item in pinned_resources or []:
        if not isinstance(item, dict):
            continue
        kind = str(item.get("kind") or "")
        value = str(item.get("value") or item.get("path") or item.get("asset") or item.get("id") or "")
        if not kind or not value:
            continue
        ref = _ref(kind, value, label=str(item.get("label") or ""),
                   path=str(item.get("path") or ""), asset=str(item.get("asset") or ""))
        pinned_defs.append(ref)
        add(ref)
        refs[ref["id"]]["pinned"] = True

    out: list[dict[str, Any]] = []
    for item in refs.values():
        entry_ids = list(item.get("entry_ids") or [])
        active = any(entry_id in active_ids for entry_id in entry_ids)
        item["active"] = bool(active)
        item["compacted"] = not active
        item["pinned"] = bool(item.get("pinned"))
        out.append(item)
    out.sort(key=lambda item: (str(item.get("kind") or ""), str(item.get("id") or "")))
    return out
