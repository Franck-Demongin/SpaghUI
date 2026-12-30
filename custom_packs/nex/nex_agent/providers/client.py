"""OpenAI-compatible SSE transport with normalized stream events.

Adapted from AI Studio core/client.py (MIT, same author).
"""
from __future__ import annotations

import json
import time
from collections.abc import Generator
from typing import Any

from ..context import estimate_payload_tokens
from .contracts import (
    ChatError,
    ChatMessage,
    ChatSession,
    ChatStats,
    StreamEvent,
    ToolCallAccumulator,
    extract_delta,
    extract_reasoning,
    extract_tool_calls,
    extract_usage,
    post_stream,
    sse_chunks,
)


def send_events(
    session: ChatSession,
    user_text: str | None = None,
    *,
    images: list[Any] | None = None,
) -> Generator[StreamEvent, None, None]:
    """Run one chat/completions turn and yield normalized events."""
    session.last_tool_calls = []
    session.last_finish_reason = None
    session.last_reasoning = ""
    if user_text is not None:
        session.history.append(ChatMessage("user", user_text, images=list(images or [])))
    payload = session.request_payload(stream=True)
    estimated_prompt_tokens = estimate_payload_tokens(
        payload.get("messages") or [], tools=payload.get("tools")
    )
    started = time.perf_counter()
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    accumulator = ToolCallAccumulator()
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    finish_reason: str | None = None
    first_token_at: float | None = None
    chunks = 0
    try:
        with post_stream(
            session.url, payload, token=session.token, timeout=session.timeout,
            extra_headers=session.extra_headers,
        ) as response:
            for chunk in sse_chunks(response):
                prompt, completion = extract_usage(chunk)
                if prompt is not None:
                    prompt_tokens = prompt
                if completion is not None:
                    completion_tokens = completion
                reasoning = extract_reasoning(chunk)
                fragments = extract_tool_calls(chunk)
                delta = extract_delta(chunk)
                if reasoning:
                    reasoning_parts.append(reasoning)
                    first_token_at = first_token_at or time.perf_counter()
                    yield StreamEvent("reasoning", reasoning)
                if fragments:
                    accumulator.add(fragments)
                    first_token_at = first_token_at or time.perf_counter()
                    for fragment in fragments:
                        name = fragment.get("name")
                        arguments = fragment.get("arguments")
                        has_name = isinstance(name, str) and bool(name)
                        has_arguments = isinstance(arguments, str) and bool(arguments)
                        # OpenAI-compatible servers may send the tool name in a
                        # chunk whose arguments are empty; surface it as its own
                        # event instead of dropping it.
                        if not (has_name or has_arguments):
                            continue
                        yield StreamEvent(
                            "tool_call", arguments if has_arguments else "",
                            name=str(name or ""),
                        )
                if delta:
                    content_parts.append(delta)
                    chunks += 1
                    first_token_at = first_token_at or time.perf_counter()
                    yield StreamEvent("content", delta)
                choices = chunk.get("choices") or []
                if choices and isinstance(choices[0], dict):
                    reason = choices[0].get("finish_reason")
                    if isinstance(reason, str) and reason:
                        finish_reason = reason
    except ChatError:
        raise
    except (OSError, ValueError) as exc:
        raise ChatError(f"Flux de réponse illisible : {exc}") from exc

    finished = time.perf_counter()
    text = "".join(content_parts)
    session.last_reasoning = "".join(reasoning_parts)
    tool_calls = accumulator.completed()
    session.last_tool_calls = tool_calls
    if finish_reason is None:
        finish_reason = "tool_calls" if tool_calls else "stop"
    if tool_calls and finish_reason != "length":
        finish_reason = "tool_calls"
    session.last_finish_reason = finish_reason
    if not text and not tool_calls and not session.last_reasoning:
        raise ChatError("Le serveur n'a renvoyé aucun token.")
    session.history.append(ChatMessage("assistant", text, tool_calls=tool_calls or None))
    session.trim_history()
    reported_completion = completion_tokens
    completion_count = reported_completion if reported_completion is not None else (chunks or None)
    stats = ChatStats(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_count,
        ttft_s=(first_token_at - started) if first_token_at is not None else None,
        total_s=finished - started,
        completion_estimated=reported_completion is None and chunks > 0,
        estimated_prompt_tokens=estimated_prompt_tokens,
    )
    session.last_stats = stats
    session.call_stats.append(stats)
