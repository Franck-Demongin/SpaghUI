"""PI-style context compaction engine for nexAgent (PRD-024 T02).

Deterministic cut/serialization/file-tracking helpers + one bounded LLM
summarization call.  The caller injects the provider call so this module stays
testable without network or GPU.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from . import context as context_usage
from . import context_projection as projection
from . import prompts as prompt_usage
from .sessions import SessionStore
from .attachments import attachment_context_text


class CompactionError(RuntimeError):
    """Compaction could not produce a safe checkpoint summary."""


def _attach_image_chars(entry: dict[str, Any]) -> int:
    attachments = entry.get("attachments")
    if not isinstance(attachments, list):
        return 0
    total = len([item for item in attachments if isinstance(item, dict) and item.get("asset")]) * context_usage.ESTIMATED_IMAGE_CHARS
    for item in attachments:
        if isinstance(item, dict) and (item.get("store_key") or item.get("kind") == "text"):
            total += int(item.get("context_chars") or 0)
    return total


def estimate_entry_tokens(entry: Any) -> int:
    if not isinstance(entry, dict):
        return 0
    role = entry.get("role")
    message: dict[str, Any] = {"role": role, "content": str(entry.get("content") or "")}
    if entry.get("tool_calls"):
        message["tool_calls"] = entry["tool_calls"]
    chars = 0
    content = str(entry.get("content") or "")
    chars += len(content)
    if entry.get("tool_calls"):
        for call in entry["tool_calls"]:
            if isinstance(call, dict):
                function = call.get("function") if isinstance(call.get("function"), dict) else {}
                chars += len(str(function.get("name") or call.get("name") or ""))
                arguments = function.get("arguments", call.get("arguments"))
                if isinstance(arguments, str):
                    chars += len(arguments)
                elif arguments is not None:
                    chars += len(json.dumps(arguments, ensure_ascii=False, default=str))
    chars += _attach_image_chars(entry)
    return context_usage.estimate_chars_tokens(chars)


def estimate_projection_payload(messages: list[Any], *,
                                 system_prompt: str = "",
                                 tools: list[dict[str, Any]] | None = None) -> int:
    payload_messages = []
    if system_prompt:
        payload_messages.append({"role": "system", "content": system_prompt})
    for entry in messages or []:
        if not isinstance(entry, dict):
            continue
        payload = {"role": entry.get("role") or "user", "content": str(entry.get("content") or "")}
        if entry.get("tool_calls"):
            payload["tool_calls"] = entry["tool_calls"]
        attachments = entry.get("attachments")
        if isinstance(attachments, list) and attachments:
            payload["images"] = [1 for item in attachments
                                 if isinstance(item, dict) and item.get("asset")]
            text_chars = sum(
                int(item.get("context_chars") or 0) for item in attachments
                if isinstance(item, dict) and (item.get("store_key") or item.get("kind") == "text")
            )
            if text_chars:
                payload["attachments_chars"] = text_chars
                payload_messages.append({
                    "role": "user",
                    "content": "x" * min(text_chars, 200000),
                })
        payload_messages.append(payload)
    return context_usage.estimate_payload_tokens(payload_messages, tools=tools)


def estimate_context_tokens(record: dict[str, Any], *, system_prompt: str = "",
                            tools: list[dict[str, Any]] | None = None) -> int:
    return estimate_projection_payload(
        projection.projected_messages(record.get("entries", [])),
        system_prompt=system_prompt, tools=tools,
    )


# --- file / image / step tracking ---------------------------------------

_READ_TOOLS = {"read_text_file", "list_directory", "search_files"}
_WRITE_TOOLS = {"write_text_file"}
_EDIT_TOOLS = {"edit_text_file"}


def _tool_path(args: Any) -> str:
    if isinstance(args, dict):
        for key in ("path", "topic"):
            value = args.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def _extract_ops_from_entries(entries: list[Any], details: dict[str, Any]) -> dict[str, Any]:
    read_files = list(details.get("read_files") or [])
    modified_files = list(details.get("modified_files") or [])
    image_assets = [dict(item) for item in details.get("image_assets") or [] if isinstance(item, dict)]
    text_attachments = [dict(item) for item in details.get("text_attachments") or [] if isinstance(item, dict)]
    steps = [dict(item) for item in details.get("steps") or [] if isinstance(item, dict)]
    seen_steps = {(item.get("tool"), item.get("path")) for item in steps}
    seen_images = {(item.get("asset"), item.get("label")) for item in image_assets}
    seen_texts = {(item.get("path"), item.get("label")) for item in text_attachments}
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        role = entry.get("role")
        if role == "user":
            for attachment in entry.get("attachments") or []:
                if not isinstance(attachment, dict):
                    continue
                if attachment.get("asset"):
                    asset = str(attachment["asset"])
                    label = str(attachment.get("label") or "")
                    if (asset, label) not in seen_images:
                        seen_images.add((asset, label))
                        image_assets.append({"asset": asset, "label": label})
                elif attachment.get("store_key") or attachment.get("kind") == "text":
                    path = str(attachment.get("path") or f"data/files/{attachment.get('store_key') or ''}")
                    label = str(attachment.get("label") or "")
                    if path and (path, label) not in seen_texts:
                        seen_texts.add((path, label))
                        text_attachments.append({"path": path, "label": label})
            continue
        if role != "assistant":
            continue
        for call in entry.get("tool_calls") or []:
            if not isinstance(call, dict):
                continue
            function = call.get("function") if isinstance(call.get("function"), dict) else {}
            name = str(function.get("name") or call.get("name") or "")
            raw_args = function.get("arguments", call.get("arguments", {}))
            if isinstance(raw_args, str):
                try:
                    args = json.loads(raw_args)
                except (ValueError, TypeError):
                    args = {}
            elif isinstance(raw_args, dict):
                args = raw_args
            else:
                args = {}
            path = _tool_path(args)
            if name in _READ_TOOLS and path and path not in read_files:
                read_files.append(path)
            elif name in _WRITE_TOOLS and path and path not in modified_files:
                modified_files.append(path)
            elif name in _EDIT_TOOLS and path and path not in modified_files:
                modified_files.append(path)
            if name:
                step = {"tool": name, "path": path}
                key = (name, path)
                if key not in seen_steps and len(steps) < 200:
                    seen_steps.add(key)
                    steps.append(step)
    modified_set = set(modified_files)
    read_only = sorted(path for path in read_files if path not in modified_set)
    return {
        "read_files": read_only,
        "modified_files": sorted(modified_set),
        "image_assets": image_assets[-200:],
        "text_attachments": text_attachments[-200:],
        "steps": steps,
    }


def extract_details(messages: list[Any], previous_details: dict[str, Any] | None = None) -> dict[str, Any]:
    return _extract_ops_from_entries(messages, dict(previous_details or {}))


def format_details_blocks(details: dict[str, Any]) -> str:
    sections = []
    read_files = [str(item) for item in details.get("read_files") or []]
    modified_files = [str(item) for item in details.get("modified_files") or []]
    if read_files:
        sections.append("<read-files>\n" + "\n".join(read_files) + "\n</read-files>")
    if modified_files:
        sections.append("<modified-files>\n" + "\n".join(modified_files) + "\n</modified-files>")
    images = [item for item in details.get("image_assets") or [] if isinstance(item, dict)]
    if images:
        lines = [f"{item.get('label') or 'image'} | asset={item.get('asset')}" for item in images]
        sections.append("<image-assets>\n" + "\n".join(lines) + "\n</image-assets>")
    texts = [item for item in details.get("text_attachments") or [] if isinstance(item, dict)]
    if texts:
        lines = [f"{item.get('label') or 'file'} | {item.get('path')}" for item in texts]
        sections.append("<attached-files>\n" + "\n".join(lines) + "\n</attached-files>")
    steps = [item for item in details.get("steps") or [] if isinstance(item, dict)]
    if steps:
        lines = [f"{item.get('tool')} {item.get('path') or ''}".rstrip() for item in steps]
        sections.append("<steps>\n" + "\n".join(lines) + "\n</steps>")
    return ("\n\n" + "\n\n".join(sections)) if sections else ""


# --- serialization -------------------------------------------------------

def _truncate_for_summary(text: str) -> str:
    text = str(text or "")
    limit = context_usage.TOOL_RESULT_SUMMARY_MAX_CHARS
    if len(text) <= limit:
        return text
    return f"{text[:limit]}\n\n[... {len(text) - limit} more characters truncated]"


def serialize_conversation(entries: list[Any]) -> str:
    """Serialize raw message entries to linear text for summarization."""
    parts: list[str] = []
    for entry in entries or []:
        if not isinstance(entry, dict) or entry.get("type") == "compaction":
            continue
        role = entry.get("role")
        content = str(entry.get("content") or "")
        if role == "user":
            lines = []
            for attachment in entry.get("attachments") or []:
                if isinstance(attachment, dict) and attachment.get("asset"):
                    label = attachment.get("label") or "image"
                    lines.append(f"[Image: {label} (asset {attachment['asset']})]")
                elif isinstance(attachment, dict) and (attachment.get("store_key") or attachment.get("kind") == "text"):
                    lines.append(_truncate_for_summary(attachment_context_text(attachment)))
            if content:
                lines.append(content)
            if lines:
                parts.append("[User]: " + "\n".join(lines))
        elif role == "assistant":
            calls = []
            for call in entry.get("tool_calls") or []:
                if not isinstance(call, dict):
                    continue
                function = call.get("function") if isinstance(call.get("function"), dict) else {}
                name = function.get("name") or call.get("name") or ""
                args = function.get("arguments", call.get("arguments", {}))
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except (ValueError, TypeError):
                        args = args
                if isinstance(args, dict):
                    rendered = ", ".join(f"{key}={json.dumps(value, ensure_ascii=False)}"
                                         for key, value in args.items())
                else:
                    rendered = str(args or "")
                calls.append(f"{name}({rendered})")
            if content:
                parts.append(f"[Assistant]: {content}")
            if calls:
                parts.append("[Assistant tool calls]: " + "; ".join(calls))
        elif role == "tool":
            if content:
                parts.append(f"[Tool result]: {_truncate_for_summary(content)}")
    return "\n\n".join(parts)


# --- cut point -----------------------------------------------------------

def _is_cut_point(entry: dict[str, Any]) -> bool:
    return entry.get("role") in {"user", "assistant"}


def find_cut_point(entries: list[dict[str, Any]], keep_recent_tokens: int,
                   *, allow_manual_fallback: bool = False) -> dict[str, Any] | None:
    valid = [index for index, entry in enumerate(entries) if _is_cut_point(entry)]
    if not valid:
        return None
    accumulated = 0
    cut_index = valid[0]
    for index in range(len(entries) - 1, -1, -1):
        tokens = estimate_entry_tokens(entries[index])
        if tokens <= 0:
            continue
        accumulated += tokens
        if accumulated >= keep_recent_tokens:
            cut_index = next((candidate for candidate in valid if candidate >= index), valid[-1])
            break
    else:
        if allow_manual_fallback:
            candidates = [candidate for candidate in valid if candidate > 0]
            if candidates:
                cut_index = candidates[-1]
            elif len(valid) > 1:
                cut_index = valid[-1]
        elif accumulated < keep_recent_tokens:
            return None
    if cut_index == 0:
        # Keeping from index 0 would summarize nothing; cut at the next valid
        # boundary so the oldest entries can still be compacted.
        later = [candidate for candidate in valid if candidate > 0]
        if later:
            cut_index = later[0]
    cut_entry = entries[cut_index]
    if cut_entry.get("role") == "user":
        turn_start = cut_index
        is_split = False
    else:
        turn_start = -1
        for index in range(cut_index, -1, -1):
            if entries[index].get("role") == "user":
                turn_start = index
                break
        is_split = turn_start >= 0
    first_kept_entry_id = str(entries[cut_index].get("id") or "")
    history_end = turn_start if is_split else cut_index
    messages_to_summarize = entries[:history_end]
    turn_prefix = entries[turn_start:cut_index] if is_split else []
    if not messages_to_summarize and not turn_prefix:
        return None
    return {
        "first_kept_entry_id": first_kept_entry_id,
        "cut_index": cut_index,
        "turn_start_index": turn_start if is_split else -1,
        "is_split_turn": is_split,
        "messages_to_summarize": messages_to_summarize,
        "turn_prefix_messages": turn_prefix,
    }


def prepare_compaction(record: dict[str, Any], *, window: int,
                       reason: str = "threshold") -> dict[str, Any] | None:
    entries = record.get("entries") or []
    active = projection.active_entries(entries)
    compaction = projection.latest_compaction(entries)
    previous_summary = str(compaction.get("summary") or "") if compaction else ""
    previous_details = dict(compaction.get("details") or {}) if compaction else {}
    keep = context_usage.compaction_keep_recent_tokens(window)
    cut = find_cut_point(active, keep, allow_manual_fallback=reason in {"manual", "overflow"})
    if cut is None:
        return None
    details = extract_details(
        list(cut["messages_to_summarize"]) + list(cut["turn_prefix_messages"]),
        previous_details,
    )
    return {
        **cut,
        "previous_summary": previous_summary,
        "details": details,
        "keep_recent_tokens": keep,
    }


# --- prompts / summarization --------------------------------------------

def _task_text(task_id: str) -> str:
    return prompt_usage.default_store().get_task(task_id).text


def build_compaction_prompt(entries: list[Any], *, previous_summary: str = "",
                            instructions: str = "", turn_prefix: bool = False) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for one summarization call."""
    system_prompt = _task_text("compaction_system").strip()
    conversation = serialize_conversation(entries)
    focus = str(instructions or "").strip()
    if turn_prefix:
        base = _task_text("compaction_turn_prefix").strip()
        prompt = f"# Conversation\n{conversation}\n\n# Instructions\n{base}"
        if focus:
            prompt += f"\n\nAdditional focus: {focus}"
        return system_prompt, prompt
    base = _task_text("compaction_update" if previous_summary else "compaction_initial").strip()
    if previous_summary:
        prompt = (
            f"<conversation>\n{conversation}\n</conversation>\n\n"
            f"<previous-summary>\n{previous_summary}\n</previous-summary>\n\n{base}"
        )
    else:
        prompt = f"<conversation>\n{conversation}\n</conversation>\n\n{base}"
    if focus:
        prompt += f"\n\nAdditional focus: {focus}"
    return system_prompt, prompt


def _call_summary(caller: Callable[..., dict[str, Any]], *, system_prompt: str,
                  user_prompt: str, max_tokens: int) -> dict[str, Any]:
    response = caller(
        [{"role": "system", "content": system_prompt},
         {"role": "user", "content": user_prompt}],
        max_tokens=max_tokens,
    )
    if not isinstance(response, dict):
        raise CompactionError("Compaction failed: invalid summarization response.")
    stop_reason = str(response.get("stop_reason") or response.get("stopReason") or "stop")
    if stop_reason == "error":
        raise CompactionError(
            "Compaction failed: " + str(response.get("error") or "summarization error")
        )
    if stop_reason == "length":
        raise CompactionError(
            "Compaction failed: generation hit the token cap and the summary is incomplete"
        )
    if response.get("tool_calls") or response.get("toolCalls"):
        raise CompactionError("Compaction failed: summarization attempted to call a tool")
    text = str(response.get("text") or "").strip()
    if not text:
        raise CompactionError("Compaction failed: empty summary")
    usage = response.get("usage") if isinstance(response.get("usage"), dict) else None
    return {"text": text, "usage": usage}


def _combine_usage(first: dict[str, Any] | None, second: dict[str, Any] | None) -> dict[str, Any] | None:
    if first is None and second is None:
        return None
    total: dict[str, Any] = {}
    for key in ("prompt_tokens", "completion_tokens"):
        total[key] = sum(int((item or {}).get(key) or 0) for item in (first, second))
    return total


def generate_summary(entries: list[Any], *, caller: Callable[..., dict[str, Any]],
                     window: int, previous_summary: str = "",
                     instructions: str = "", turn_prefix: bool = False) -> dict[str, Any]:
    if not entries:
        raise CompactionError("Compaction failed: no messages to summarize")
    system_prompt, user_prompt = build_compaction_prompt(
        entries, previous_summary=previous_summary,
        instructions=instructions, turn_prefix=turn_prefix,
    )
    max_tokens = context_usage.summary_output_tokens(window)
    return _call_summary(caller, system_prompt=system_prompt,
                         user_prompt=user_prompt, max_tokens=max_tokens)


def compact_record(record: dict[str, Any], *, window: int,
                   system_prompt: str = "", tools: list[dict[str, Any]] | None = None,
                   caller: Callable[..., dict[str, Any]],
                   reason: str = "manual", instructions: str = "") -> dict[str, Any] | None:
    plan = prepare_compaction(record, window=window, reason=reason)
    if plan is None:
        return None
    tokens_before = estimate_context_tokens(
        record, system_prompt=system_prompt, tools=tools
    )
    history_messages = plan["messages_to_summarize"]
    prefix_messages = plan["turn_prefix_messages"]
    if plan["is_split_turn"] and prefix_messages:
        previous = plan["previous_summary"] or "No prior history."
        if history_messages:
            history_result = generate_summary(
                history_messages, caller=caller, window=window,
                previous_summary=plan["previous_summary"], instructions=instructions,
            )
            history_text = history_result["text"]
            history_usage = history_result["usage"]
        else:
            history_text = previous
            history_usage = None
        prefix_result = generate_summary(
            prefix_messages, caller=caller, window=window,
            turn_prefix=True, instructions=instructions,
        )
        summary = (
            history_text
            + "\n\n---\n\n**Turn Context (split turn):**\n\n"
            + prefix_result["text"]
        )
        usage = _combine_usage(history_usage, prefix_result["usage"])
    else:
        result = generate_summary(
            history_messages, caller=caller, window=window,
            previous_summary=plan["previous_summary"], instructions=instructions,
        )
        summary = result["text"]
        usage = result["usage"]
    details = plan["details"]
    summary += format_details_blocks(details)
    # Estimate after compaction on a temporary projection.
    temp_entries = list(record.get("entries") or [])
    temp_entry = {
        "id": "e_tmp_compaction", "type": "compaction", "summary": summary,
        "first_kept_entry_id": plan["first_kept_entry_id"],
    }
    temp_entries.append(temp_entry)
    tokens_after = estimate_projection_payload(
        projection.projected_messages(temp_entries),
        system_prompt=system_prompt, tools=tools,
    )
    reduction = (
        round(100.0 * (tokens_before - tokens_after) / tokens_before, 1)
        if tokens_before > 0 else 0.0
    )
    entry_id = SessionStore.append_compaction(
        record,
        summary=summary,
        first_kept_entry_id=plan["first_kept_entry_id"],
        tokens_before=tokens_before,
        usage=usage,
        details=details,
        reason=reason,
        instructions=instructions,
        tokens_after_est=tokens_after,
        reduction=reduction,
    )
    return {
        "ok": True,
        "entry_id": entry_id,
        "summary": summary,
        "first_kept_entry_id": plan["first_kept_entry_id"],
        "tokens_before": tokens_before,
        "tokens_after_est": tokens_after,
        "reduction": reduction,
        "usage": usage,
        "details": details,
        "reason": reason,
        "is_split_turn": bool(plan["is_split_turn"]),
    }
