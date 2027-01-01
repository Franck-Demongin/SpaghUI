"""Deterministic no-network tool used to validate the tool-calling pipeline."""
from __future__ import annotations

from .registry import ToolError, ToolSpec

MAX_POC_TEXT_CHARS = 2000


def build_poc_tool() -> ToolSpec:
    """Return the ``poc_echo`` proof-of-concept tool (non-mutating, offline)."""

    def handler(args: dict) -> str:
        text = args.get("text")
        if not isinstance(text, str):
            raise ToolError("text is required and must be a string.")
        if len(text) > MAX_POC_TEXT_CHARS:
            raise ToolError(f"text is limited to {MAX_POC_TEXT_CHARS} characters.")
        return f"poc_echo: {text}"

    return ToolSpec(
        "poc_echo",
        "Proof-of-concept deterministic echo tool (no network, no files, no secrets).",
        {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Text echoed back by the PoC tool.",
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
        handler,
        mutating=False,
    )
