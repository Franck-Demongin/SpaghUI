"""nexAgent — minimal agentic assistant custom node (pack nex, local fork).

Chat multi-tour multi-providers, prompt profiles and editor injection live in
pack-local routes/UI; the node itself exposes the last message and history.
"""
from __future__ import annotations

import json

from nodes import Node

from .providers import ProviderConfigError
from .runtime import default_runtime
from .sessions import SESSION_ID

NODE_ID = "nex_agent"

PROFILES = (("text", "Text"), ("ideogram46_json", "Ideogram 4.6 JSON"))


def _field(kind: str, label: str, default: str, **extra) -> dict:
    return {"kind": kind, "label": label, "default": default, **extra}


def process(params, *, node_context=None):
    """Return the last assistant text and bounded history of the session."""
    session_id = str(params.get("session_id", "") or "").strip()
    if not session_id:
        return {"text": "", "messages_json": "[]"}
    if not SESSION_ID.fullmatch(session_id):
        raise ValueError("Invalid nexAgent session id.")
    try:
        record = default_runtime().get_session(session_id)
    except (ValueError, ProviderConfigError):
        return {"text": "", "messages_json": "[]"}
    messages = record.get("messages") or []
    text = ""
    for message in reversed(messages):
        if isinstance(message, dict) and message.get("role") == "assistant":
            text = str(message.get("content") or "")
            break
    if node_context is not None:
        node_context.save({"session_id": session_id, "messages": len(messages)})
    return {
        "text": text,
        "messages_json": json.dumps(messages, ensure_ascii=False, indent=2),
    }


NODE = Node(
    "nexAgent", "◉", "nex", process,
    ports=(),
    outputs=(("text", "Text"), ("messages_json", "Messages JSON")),
    output_types={"text": "text", "messages_json": "text"},
    fields={
        "session_id": _field("text", "Session", "", maximumLength=64),
        "provider": _field("text", "Provider", "", maximumLength=64),
        "model": _field("text", "Model", "", maximumLength=256),
        "thinking": _field("text", "Thinking", "", maximumLength=32),
        "prompt_profile": _field("select", "Prompt profile", "text",
                                 options=[list(item) for item in PROFILES]),
    },
    uses_node_context=True,
    description="Minimal agent chat node (pack nex): multi-turn chat through local or "
                "cloud providers, prompt profiles and injection. Configure providers in "
                "data/nex_agent/settings.toml. No workflow execution; chat lives in the "
                "node panel and routes.",
)
