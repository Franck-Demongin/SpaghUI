"""Chat atelier: general-purpose conversation workspace (v1)."""
from __future__ import annotations

from pathlib import Path

from .base import Atelier

CHAT_SYSTEM_PROMPT_FILE = Path(__file__).resolve().parents[1] / "prompts" / "ateliers" / "chat.md"
CHAT_TOOLS = ("read_resource", "poc_echo", "web_search", "web_fetch")


class ChatAtelier(Atelier):
    id = "chat"
    label = "Chat"
    description = "General-purpose assistant conversation with optional tools."
    tool_names = CHAT_TOOLS
    capabilities = {
        "sessions": True,
        "sidebar": True,
        "attachments.images": True,
        "attachments.text": True,
        "tools": True,
        "web.search": True,
        "web.fetch": True,
        "prompt_profiles": False,
        "sandbox": False,
        "hitl": False,
        "validation": False,
        "compaction": True,
        "outputs.finalize": False,
    }

    def system_prompt(self, *, profile: str = "text", instructions: str = "",
                      source_prompt: str = "") -> str:
        from .. import prompts
        from ..prompt_store import render_template

        try:
            base = CHAT_SYSTEM_PROMPT_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            base = "You are nexAgent in the Chat atelier."
        parts = [base]
        store = prompts.default_store()
        bundle = store.bundle()
        extra = str(instructions or "").strip()
        if extra:
            parts.append(render_template(
                bundle.templates["instructions"], {"instructions": extra}
            ))
        source = str(source_prompt or "").strip()
        if source:
            parts.append(render_template(
                bundle.templates["source_prompt"], {"source_prompt": source}
            ))
        return "\n\n".join(parts)
