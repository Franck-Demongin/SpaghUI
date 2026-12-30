"""Ollama native /api/chat transport (NDJSON) normalized to StreamEvent.

Adapted from AI Studio core/ollama_native.py (MIT, same author).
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
)
from .http import derive_url

_LEVELS = ("minimal", "low", "medium", "high", "xhigh", "max")


def native_chat_url(base_url: str) -> str:
    url = derive_url(base_url, "/api/chat")
    if not url:
        raise ChatError(f"URL Ollama invalide : {base_url!r}")
    return url


def native_think(session: ChatSession) -> bool | str | None:
    value: Any = session.thinking
    if value is None and session.think is not None:
        value = session.think
    if value is None and session.reasoning_effort is not None:
        value = session.reasoning_effort
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    key = str(value).strip().lower()
    if key in ("off", "none", "false", "disabled", "0"):
        return False
    if key in ("on", "true", "enabled", "1"):
        return True
    return key if key in _LEVELS else None


def _extract_content(content: Any) -> tuple[str, list[str]]:
    if isinstance(content, str):
        return content, []
    if not isinstance(content, list):
        return "", []
    texts: list[str] = []
    images: list[str] = []
    for part in content:
        if not isinstance(part, dict):
            continue
        kind = part.get("type")
        if kind == "text" and isinstance(part.get("text"), str):
            texts.append(part["text"])
        elif kind == "image_url":
            image_url = part.get("image_url")
            url = image_url.get("url") if isinstance(image_url, dict) else None
            if isinstance(url, str) and ";base64," in url:
                images.append(url.split(";base64,", 1)[1])
    return "\n".join(texts), images


def _native_tool_call(call: dict[str, Any]) -> dict[str, Any]:
    function = call.get("function")
    function = function if isinstance(function, dict) else {}
    name = function.get("name")
    raw_arguments = function.get("arguments", "{}")
    if isinstance(raw_arguments, str):
        try:
            parsed = json.loads(raw_arguments)
            arguments = parsed if isinstance(parsed, dict) else {}
        except (json.JSONDecodeError, TypeError):
            arguments = {}
    elif isinstance(raw_arguments, dict):
        arguments = raw_arguments
    else:
        arguments = {}
    return {"function": {"name": name if isinstance(name, str) else "", "arguments": arguments}}


def convert_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    converted: list[dict[str, Any]] = []
    names_by_id: dict[str, str] = {}
    for message in messages:
        role = message.get("role")
        if role == "tool":
            converted.append({
                "role": "tool",
                "content": str(message.get("content") or ""),
                "tool_name": names_by_id.get(str(message.get("tool_call_id") or ""), ""),
            })
            continue
        text, images = _extract_content(message.get("content"))
        entry: dict[str, Any] = {"role": role, "content": text}
        if images:
            entry["images"] = images
        calls = message.get("tool_calls")
        if isinstance(calls, list) and calls and role == "assistant":
            native_calls = [_native_tool_call(call) for call in calls if isinstance(call, dict)]
            if native_calls:
                entry["tool_calls"] = native_calls
                for original, native in zip(calls, native_calls):
                    if isinstance(original, dict) and isinstance(original.get("id"), str):
                        names_by_id[original["id"]] = native["function"]["name"]
        converted.append(entry)
    return converted


def build_native_payload(
    session: ChatSession, *, messages: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": session.model,
        "messages": convert_messages(messages if messages is not None else session.messages_payload()),
        "stream": True,
    }
    think = native_think(session)
    if think is not None:
        payload["think"] = think
    options: dict[str, Any] = {}
    if session.temperature is not None:
        options["temperature"] = session.temperature
    if session.seed is not None:
        options["seed"] = session.seed
    if session.max_tokens is not None:
        options["num_predict"] = session.max_tokens
    if options:
        payload["options"] = options
    if session.tools:
        payload["tools"] = session.tools
    return payload


def _native_tool_fragments(raw_calls: Any, offset: int = 0) -> list[dict[str, Any]]:
    if not isinstance(raw_calls, list):
        return []
    fragments: list[dict[str, Any]] = []
    for index, call in enumerate(raw_calls):
        if not isinstance(call, dict):
            continue
        function = call.get("function")
        function = function if isinstance(function, dict) else {}
        arguments = function.get("arguments")
        if isinstance(arguments, dict):
            arguments = json.dumps(arguments, ensure_ascii=False)
        fragments.append({
            "index": offset + index,
            "id": call.get("id"),
            "name": function.get("name"),
            "arguments": arguments if isinstance(arguments, str) else "",
        })
    return fragments


def stream_ollama_native(
    chat_url: str,
    session: ChatSession,
    user_text: str | None = None,
    *,
    images: list[Any] | None = None,
) -> Generator[StreamEvent, None, None]:
    """Send one turn through Ollama native POST /api/chat (NDJSON streaming)."""
    session.last_tool_calls = []
    session.last_finish_reason = None
    session.last_reasoning = ""
    if user_text is not None:
        session.history.append(ChatMessage("user", user_text, images=list(images or [])))
    payload = build_native_payload(session)
    estimated_prompt_tokens = estimate_payload_tokens(
        payload.get("messages") or [], tools=payload.get("tools")
    )
    headers = {"Content-Type": "application/json"}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    import urllib.error
    import urllib.request

    from .contracts import USER_AGENT

    headers["User-Agent"] = USER_AGENT
    headers.update(session.extra_headers)
    if session.token:
        headers["Authorization"] = f"Bearer {session.token}"
    request = urllib.request.Request(chat_url, data=body, headers=headers, method="POST")
    accumulator = ToolCallAccumulator()
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    finish_reason: str | None = None
    done_seen = False
    chunks = 0
    started = time.perf_counter()
    first_token_at: float | None = None
    try:
        with urllib.request.urlopen(request, timeout=session.timeout) as response:
            for raw in response:
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(chunk, dict):
                    continue
                error = chunk.get("error")
                if isinstance(error, str) and error:
                    raise ChatError(f"Erreur Ollama : {error}")
                message = chunk.get("message")
                if isinstance(message, dict):
                    thinking = message.get("thinking")
                    content = message.get("content")
                    raw_calls = message.get("tool_calls")
                    if isinstance(thinking, str) and thinking:
                        reasoning_parts.append(thinking)
                        chunks += 1
                        first_token_at = first_token_at or time.perf_counter()
                        yield StreamEvent("reasoning", thinking)
                    fragments = _native_tool_fragments(
                        raw_calls, offset=len(accumulator.completed())
                    )
                    if fragments:
                        accumulator.add(fragments)
                        first_token_at = first_token_at or time.perf_counter()
                        for fragment in fragments:
                            arguments = fragment.get("arguments")
                            if arguments:
                                yield StreamEvent(
                                    "tool_call", str(arguments),
                                    name=str(fragment.get("name") or ""),
                                )
                    if isinstance(content, str) and content:
                        content_parts.append(content)
                        chunks += 1
                        first_token_at = first_token_at or time.perf_counter()
                        yield StreamEvent("content", content)
                if chunk.get("done") is True:
                    done_seen = True
                    prompt_eval = chunk.get("prompt_eval_count")
                    completion_eval = chunk.get("eval_count")
                    if isinstance(prompt_eval, int) and not isinstance(prompt_eval, bool):
                        prompt_tokens = prompt_eval
                    if isinstance(completion_eval, int) and not isinstance(completion_eval, bool):
                        completion_tokens = completion_eval
                    raw_reason = chunk.get("done_reason")
                    candidate = raw_reason if isinstance(raw_reason, str) else "stop"
                    finish_reason = (
                        "tool_calls"
                        if accumulator.completed() and candidate != "length"
                        else candidate
                    )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise ChatError(f"Erreur HTTP {exc.code} : {detail}") from exc
    except urllib.error.URLError as exc:
        raise ChatError(f"Serveur injoignable ({chat_url}) : {exc.reason}") from exc
    finally:
        session.last_reasoning = "".join(reasoning_parts)

    text = "".join(content_parts)
    tool_calls = accumulator.completed()
    if finish_reason is None:
        finish_reason = "tool_calls" if tool_calls else "stop"
    session.last_tool_calls = tool_calls
    session.last_finish_reason = finish_reason
    if not text and not tool_calls and not done_seen and not session.last_reasoning:
        raise ChatError("Le serveur n'a renvoyé aucun token.")
    session.history.append(ChatMessage("assistant", text, tool_calls=tool_calls or None))
    session.trim_history()
    finished = time.perf_counter()
    completion_count = completion_tokens if completion_tokens is not None else (chunks or None)
    stats = ChatStats(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_count,
        ttft_s=(first_token_at - started) if first_token_at is not None else None,
        total_s=finished - started,
        completion_estimated=completion_tokens is None and chunks > 0,
        estimated_prompt_tokens=estimated_prompt_tokens,
    )
    session.last_stats = stats
    session.call_stats.append(stats)
