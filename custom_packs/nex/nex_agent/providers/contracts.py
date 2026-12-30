"""Conversation contracts and SSE helpers for the nexAgent provider layer.

Adapted from AI Studio (MIT, same author — see LICENSE-AI_Studio.txt).
Standard library only: urllib, json, dataclasses.
"""
from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.request
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

USER_AGENT = "nexAgent/0.1 (SpaghUI custom node)"
DEFAULT_TIMEOUT_S = 120.0
DEFAULT_MAX_HISTORY = 20


class ChatError(Exception):
    """Provider transport or protocol error."""


@dataclass
class ChatMessage:
    role: str
    content: str
    images: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] | None = None
    tool_call_id: str | None = None

    def to_payload(self) -> dict[str, Any]:
        content: Any = self.content
        if self.images:
            content = [{"type": "text", "text": self.content}]
            for url in self.images:
                content.append({"type": "image_url", "image_url": {"url": url}})
        payload: dict[str, Any] = {"role": self.role, "content": content}
        if self.tool_calls:
            payload["tool_calls"] = self.tool_calls
        if self.tool_call_id:
            payload["tool_call_id"] = self.tool_call_id
        return payload


@dataclass
class ChatStats:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    ttft_s: float | None = None
    total_s: float | None = None
    completion_estimated: bool = False
    estimated_prompt_tokens: int | None = None

    @property
    def generation_s(self) -> float | None:
        """Generation window after the first token (falls back to total_s)."""
        if self.total_s is None or self.total_s <= 0:
            return None
        if self.ttft_s is not None:
            span = self.total_s - self.ttft_s
            if span > 0:
                return span
        return self.total_s

    @property
    def completion_tokens_per_s(self) -> float:
        if not self.completion_tokens:
            return math.nan
        span = self.generation_s
        if span and span > 0:
            return self.completion_tokens / span
        return math.nan


@dataclass(frozen=True)
class StreamEvent:
    """Normalized stream event: phase reasoning | content | tool_call."""

    phase: str
    text: str
    name: str | None = None


def sse_chunks(response: Iterable[bytes]) -> Iterator[dict[str, Any]]:
    for raw in response:
        line = raw.decode("utf-8", "replace").strip()
        if not line or not line.startswith("data:"):
            continue
        data = line[len("data:"):].strip()
        if data == "[DONE]":
            return
        try:
            chunk = json.loads(data)
        except json.JSONDecodeError:
            continue
        if isinstance(chunk, dict):
            yield chunk


def extract_delta(chunk: dict[str, Any]) -> str | None:
    choices = chunk.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return None
    choice = choices[0]
    delta = choice.get("delta")
    if isinstance(delta, dict):
        content = delta.get("content")
        if isinstance(content, str):
            return content
    text = choice.get("text")
    return text if isinstance(text, str) else None


def extract_reasoning(chunk: dict[str, Any]) -> str | None:
    choices = chunk.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return None
    delta = choices[0].get("delta")
    if not isinstance(delta, dict):
        return None
    for key in ("reasoning_content", "reasoning"):
        value = delta.get(key)
        if isinstance(value, str) and value:
            return value
    details = delta.get("reasoning_details")
    if isinstance(details, str):
        return details
    if isinstance(details, list):
        parts = []
        for item in details:
            if isinstance(item, dict):
                text = item.get("text") or item.get("summary")
                if isinstance(text, str):
                    parts.append(text)
            elif isinstance(item, str):
                parts.append(item)
        return "".join(parts) if parts else None
    return None


def extract_tool_calls(chunk: dict[str, Any]) -> list[dict[str, Any]] | None:
    choices = chunk.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return None
    delta = choices[0].get("delta")
    if not isinstance(delta, dict):
        return None
    raw = delta.get("tool_calls")
    if not isinstance(raw, list):
        return None
    fragments: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        function = item.get("function")
        function = function if isinstance(function, dict) else {}
        fragments.append({
            "index": item.get("index", 0),
            "id": item.get("id"),
            "name": function.get("name"),
            "arguments": function.get("arguments"),
        })
    return fragments or None


class ToolCallAccumulator:
    """Assemble streaming tool_call fragments into complete OpenAI calls."""

    def __init__(self) -> None:
        self._calls: dict[int, dict[str, Any]] = {}

    def add(self, fragments: list[dict[str, Any]]) -> None:
        for fragment in fragments:
            index = fragment.get("index", 0)
            if not isinstance(index, int):
                index = 0
            call = self._calls.setdefault(index, {
                "id": "", "type": "function",
                "function": {"name": "", "arguments": ""},
            })
            if isinstance(fragment.get("id"), str) and fragment["id"]:
                call["id"] = fragment["id"]
            name = fragment.get("name")
            if isinstance(name, str) and name:
                call["function"]["name"] += name
            arguments = fragment.get("arguments")
            if isinstance(arguments, str):
                call["function"]["arguments"] += arguments
            elif isinstance(arguments, dict):
                call["function"]["arguments"] += json.dumps(arguments, ensure_ascii=False)

    def completed(self) -> list[dict[str, Any]]:
        return [self._calls[index] for index in sorted(self._calls)]


def extract_usage(chunk: dict[str, Any]) -> tuple[int | None, int | None]:
    usage = chunk.get("usage")
    if not isinstance(usage, dict):
        return None, None
    prompt = usage.get("prompt_tokens")
    completion = usage.get("completion_tokens")
    return (
        prompt if isinstance(prompt, int) and not isinstance(prompt, bool) else None,
        completion if isinstance(completion, int) and not isinstance(completion, bool) else None,
    )


def extract_message(data: dict[str, Any]) -> str | None:
    choices = data.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return None
    message = choices[0].get("message")
    if isinstance(message, dict):
        content = message.get("content")
        if isinstance(content, str):
            return content
    return None


@dataclass
class ChatSession:
    url: str = ""
    model: str = ""
    token: str | None = None
    system_prompt: str | None = None
    max_history: int = DEFAULT_MAX_HISTORY
    temperature: float | None = None
    seed: int | None = None
    max_tokens: int | None = None
    reasoning_effort: str | None = None
    think: bool | str | None = None
    thinking: str | None = None
    thinking_control: dict[str, Any] | None = None
    timeout: float = DEFAULT_TIMEOUT_S
    tools: list[dict[str, Any]] = field(default_factory=list)
    history: list[ChatMessage] = field(default_factory=list)
    last_stats: ChatStats | None = None
    call_stats: list[ChatStats] = field(default_factory=list)
    last_tool_calls: list[dict[str, Any]] = field(default_factory=list)
    last_finish_reason: str | None = None
    last_reasoning: str = ""
    extra_headers: dict[str, str] = field(default_factory=dict)

    def reset(self) -> None:
        self.history.clear()
        self.call_stats.clear()
        self.last_stats = None

    def trimmed_history(self) -> list[ChatMessage]:
        if self.max_history <= 0:
            return list(self.history)
        start = max(0, len(self.history) - self.max_history)
        while start > 0 and self.history[start].role == "tool":
            start -= 1
        return self.history[start:]

    def messages_payload(self) -> list[dict[str, Any]]:
        payload: list[dict[str, Any]] = []
        if self.system_prompt:
            payload.append(ChatMessage("system", self.system_prompt).to_payload())
        payload.extend(message.to_payload() for message in self.trimmed_history())
        return payload

    def request_payload(self, *, stream: bool) -> dict[str, Any]:
        payload: dict[str, Any] = {"messages": self.messages_payload(), "stream": stream}
        if self.model:
            payload["model"] = self.model
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        if self.seed is not None:
            payload["seed"] = self.seed
        if self.max_tokens is not None:
            payload["max_tokens"] = self.max_tokens
        if self.reasoning_effort is not None:
            payload["reasoning_effort"] = self.reasoning_effort
        if self.think is not None:
            payload["think"] = self.think
        if self.thinking_control is not None:
            payload["thinking"] = self.thinking_control
        if self.tools:
            payload["tools"] = self.tools
            payload["tool_choice"] = "auto"
        if stream:
            payload["stream_options"] = {"include_usage": True}
        return payload

    def trim_history(self) -> None:
        if self.max_history > 0 and len(self.history) > self.max_history:
            start = len(self.history) - self.max_history
            while start > 0 and self.history[start].role == "tool":
                start -= 1
            self.history = self.history[start:]


def post_stream(
    url: str,
    payload: dict[str, Any],
    *,
    token: str | None,
    timeout: float,
    extra_headers: dict[str, str] | None = None,
):
    """Open a POST request and return the streaming response context manager."""
    headers = {
        "Content-Type": "application/json",
        "User-Agent": USER_AGENT,
        **(extra_headers or {}),
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise ChatError(f"Erreur HTTP {exc.code} : {detail}") from exc
    except urllib.error.URLError as exc:
        raise ChatError(f"Serveur injoignable ({url}) : {exc.reason}") from exc
