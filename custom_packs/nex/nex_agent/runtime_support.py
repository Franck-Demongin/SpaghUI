"""Shared constants and helpers for nexAgent runtime (PRD-041)."""
from __future__ import annotations

import math
import re
from typing import Any

from . import context as context_usage
from .attachments import attachment_factory

MAX_MESSAGE_CHARS = 32768
SANDBOX_PROJECT_MARKER = ".nex_agent_sandbox.json"
_PROJECT_NAME = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}")
MAX_INPUT_CHARS = 65536
TURN_TTL_S = 300.0
RELEASE_CANCEL_TIMEOUT_S = 10.0


def serialize_stats(stats: Any) -> dict[str, Any] | None:
    """Normalize ChatStats into a JSON-safe dict for /poll and sessions."""
    if stats is None:
        return None
    tokens_per_s = stats.completion_tokens_per_s
    return {
        "duration_s": stats.total_s,
        "prompt_tokens": stats.prompt_tokens,
        "completion_tokens": stats.completion_tokens,
        "ttft_s": stats.ttft_s,
        "generation_s": stats.generation_s,
        "tokens_per_s": tokens_per_s if math.isfinite(tokens_per_s) else None,
        "completion_estimated": bool(getattr(stats, "completion_estimated", False)),
        "estimated_prompt_tokens": getattr(stats, "estimated_prompt_tokens", None),
    }


def context_call_record(stats: Any, *, step: int | None = None) -> dict[str, Any] | None:
    """Build one normalized per-call context record from ChatStats."""
    base = serialize_stats(stats)
    if base is None:
        return None
    return context_usage.build_context_call(
        provider_prompt_tokens=base.get("prompt_tokens"),
        estimated_prompt_tokens=base.get("estimated_prompt_tokens"),
        completion_tokens=base.get("completion_tokens"),
        completion_estimated=bool(base.get("completion_estimated")),
        duration_s=base.get("duration_s"),
        ttft_s=base.get("ttft_s"),
        generation_s=base.get("generation_s"),
        tokens_per_s=base.get("tokens_per_s"),
        step=step,
    )


def validate_attachments(value: Any) -> list[dict[str, Any]]:
    """Validate chat attachment descriptors (images or text files, max 4)."""
    return attachment_factory().validate_all(value)


def bounded_input(value: Any, name: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string.")
    if len(value) > MAX_INPUT_CHARS:
        raise ValueError(f"{name} is limited to {MAX_INPUT_CHARS} characters.")
    return value
