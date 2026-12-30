"""Context accounting defaults and local token estimation for nexAgent.

Single source of truth for context defaults shared by runtime, providers,
session persistence and UI payloads.  The estimator is deliberately a cheap
heuristic (``chars / 4`` plus a fixed image allowance) used as a complement or
fallback for provider-reported usage; it is never presented as exact.
"""
from __future__ import annotations

import json
import math
from collections.abc import Iterable, Mapping
from typing import Any

DEFAULT_CONTEXT_WINDOW = 32768
ESTIMATED_IMAGE_CHARS = 4800  # ~1200 tokens per image (reference: PI)
CHARS_PER_TOKEN = 4


def estimate_chars_tokens(chars: int) -> int:
    """Convert a character count to a conservative token estimate."""
    if chars <= 0:
        return 0
    return math.ceil(chars / CHARS_PER_TOKEN)


def _content_chars(content: Any) -> int:
    if isinstance(content, str):
        return len(content)
    if content is None:
        return 0
    if isinstance(content, list):
        chars = 0
        for part in content:
            if isinstance(part, str):
                chars += len(part)
                continue
            if not isinstance(part, Mapping):
                chars += len(str(part))
                continue
            kind = part.get("type")
            if kind == "text" and isinstance(part.get("text"), str):
                chars += len(part["text"])
            elif kind in {"image_url", "input_image", "image"}:
                chars += ESTIMATED_IMAGE_CHARS
            else:
                chars += len(json.dumps(part, ensure_ascii=False, default=str))
        return chars
    if isinstance(content, Mapping):
        text = content.get("text")
        if isinstance(text, str):
            return len(text)
        return len(json.dumps(content, ensure_ascii=False, default=str))
    return len(str(content))


def _tool_calls_chars(tool_calls: Any) -> int:
    if not isinstance(tool_calls, list):
        return 0
    chars = 0
    for call in tool_calls:
        if not isinstance(call, Mapping):
            chars += len(str(call))
            continue
        function = call.get("function")
        function = function if isinstance(function, Mapping) else {}
        name = function.get("name") or call.get("name") or ""
        arguments = function.get("arguments", call.get("arguments"))
        chars += len(str(name))
        if isinstance(arguments, str):
            chars += len(arguments)
        elif arguments is not None:
            chars += len(json.dumps(arguments, ensure_ascii=False, default=str))
    return chars


def _message_chars(message: Any) -> int:
    if hasattr(message, "to_payload") and callable(message.to_payload):
        message = message.to_payload()
    if not isinstance(message, Mapping):
        return _content_chars(str(message))
    chars = _content_chars(message.get("content"))
    images = message.get("images")
    if isinstance(images, list):
        chars += len(images) * ESTIMATED_IMAGE_CHARS
    chars += _tool_calls_chars(message.get("tool_calls"))
    return chars


def estimate_message_tokens(message: Any) -> int:
    """Estimate tokens for one ChatMessage or provider payload message."""
    return estimate_chars_tokens(_message_chars(message))


def estimate_messages_tokens(messages: Iterable[Any]) -> int:
    """Estimate tokens for a sequence of messages."""
    if not messages:
        return 0
    return sum(estimate_message_tokens(message) for message in messages)


def estimate_tools_tokens(tools: Iterable[Mapping[str, Any]] | None) -> int:
    """Estimate tokens spent on tool schemas serialized in the payload."""
    if not tools:
        return 0
    try:
        serialized = json.dumps(list(tools), ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        serialized = "".join(str(tool) for tool in tools)
    return estimate_chars_tokens(len(serialized))


def estimate_payload_tokens(messages: Iterable[Any] | None = None, *,
                            tools: Iterable[Mapping[str, Any]] | None = None) -> int:
    """Estimate tokens for the full payload sent to a provider."""
    return estimate_messages_tokens(messages or []) + estimate_tools_tokens(tools)


def build_context_call(*, provider_prompt_tokens: int | None,
                       estimated_prompt_tokens: int | None,
                       completion_tokens: int | None = None,
                       completion_estimated: bool = False,
                       duration_s: float | None = None,
                       ttft_s: float | None = None,
                       generation_s: float | None = None,
                       tokens_per_s: float | None = None,
                       step: int | None = None) -> dict[str, Any]:
    """Normalize one provider call's usage for turn/session/UI reporting."""
    if isinstance(provider_prompt_tokens, bool) or not isinstance(provider_prompt_tokens, int) or provider_prompt_tokens < 0:
        provider_prompt_tokens = None
    if isinstance(estimated_prompt_tokens, bool) or not isinstance(estimated_prompt_tokens, int) or estimated_prompt_tokens < 0:
        estimated_prompt_tokens = None
    if isinstance(completion_tokens, bool) or not isinstance(completion_tokens, int) or completion_tokens < 0:
        completion_tokens = None
    if provider_prompt_tokens is not None:
        source = "provider"
    elif estimated_prompt_tokens is not None:
        source = "estimated"
    else:
        source = "unavailable"
    record: dict[str, Any] = {
        "provider_prompt_tokens": provider_prompt_tokens,
        "estimated_prompt_tokens": estimated_prompt_tokens,
        "completion_tokens": completion_tokens,
        "completion_estimated": bool(completion_estimated),
        "prompt_tokens_source": source,
    }
    if duration_s is not None:
        record["duration_s"] = duration_s
    if ttft_s is not None:
        record["ttft_s"] = ttft_s
    if generation_s is not None:
        record["generation_s"] = generation_s
    if tokens_per_s is not None:
        record["tokens_per_s"] = tokens_per_s
    if step is not None:
        record["step"] = step
    return record


def effective_prompt_tokens(record: Mapping[str, Any] | None) -> tuple[int | None, str]:
    """Return (tokens, source) preferring provider usage over local estimate."""
    if not isinstance(record, Mapping):
        return None, "unavailable"
    provider = record.get("provider_prompt_tokens")
    if isinstance(provider, int) and not isinstance(provider, bool) and provider >= 0:
        return provider, "provider"
    estimated = record.get("estimated_prompt_tokens")
    if isinstance(estimated, int) and not isinstance(estimated, bool) and estimated >= 0:
        return estimated, "estimated"
    return None, "unavailable"


# --- Compaction defaults (PRD-024) ---------------------------------------
# Compaction module settings.  COMPACTION_KEEP_RECENT_RATIO is internal to the
# compaction module and is never exposed to the user.
COMPACTION_THRESHOLD_RATIO = 0.90  # trigger when context > 90% of the window
COMPACTION_KEEP_RECENT_RATIO = 0.20  # recent context kept un-summarized
TOOL_RESULT_SUMMARY_MAX_CHARS = 2000  # tool results truncated in summary text
SUMMARY_OUTPUT_MIN_TOKENS = 1024
SUMMARY_OUTPUT_MAX_TOKENS = 2048
SUMMARY_OUTPUT_WINDOW_RATIO = 0.12  # output cap <= 12% of the window
TOOL_OUTPUT_INLINE_RATIO = 0.10  # inline tool output <= 10% of the window (tokens)
TOOL_OUTPUT_SAVE_DIR = "data/nex_agent/tool_outputs"
TOOL_OUTPUT_MAX_FILES = 200
TOOL_OUTPUT_MAX_AGE_S = 7 * 24 * 3600
MAX_PINNED_RESOURCES = 16  # total pinned refs per session (PRD-025)
MAX_PINNED_IMAGES = 8  # pinned image assets per session


def compaction_keep_recent_tokens(window: int) -> int:
    """Internal recent-context budget kept by compaction (20% of window)."""
    window = int(window or DEFAULT_CONTEXT_WINDOW)
    return max(1, int(window * COMPACTION_KEEP_RECENT_RATIO))


def compaction_threshold_tokens(window: int) -> int:
    """Token threshold above which auto-compaction triggers (90% of window)."""
    window = int(window or DEFAULT_CONTEXT_WINDOW)
    return int(window * COMPACTION_THRESHOLD_RATIO)


def should_compact(context_tokens: int, window: int) -> bool:
    return context_tokens > compaction_threshold_tokens(window)


def summary_output_tokens(window: int) -> int:
    window = int(window or DEFAULT_CONTEXT_WINDOW)
    capped = int(window * SUMMARY_OUTPUT_WINDOW_RATIO)
    return max(SUMMARY_OUTPUT_MIN_TOKENS, min(SUMMARY_OUTPUT_MAX_TOKENS, capped))


def tool_inline_max_chars(window: int) -> int:
    window = int(window or DEFAULT_CONTEXT_WINDOW)
    # Inline budget in tokens converted to characters (chars/4 heuristic).
    return max(2000, int(window * TOOL_OUTPUT_INLINE_RATIO) * CHARS_PER_TOKEN)
