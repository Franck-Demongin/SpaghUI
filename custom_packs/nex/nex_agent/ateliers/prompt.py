"""Prompt atelier: the existing prompt-improvement workspace."""
from __future__ import annotations

from .base import Atelier


class PromptAtelier(Atelier):
    id = "prompt"
    label = "Prompt"
    description = "Improve and validate prompts (Text, Ideogram 4.6 JSON, FIBO 2.0 VGL)."
    uses_prompt_profiles = True
    # Read-only resource retrieval only; Prompt has no filesystem/HITL tools.
    tool_names = ("read_resource",)
    capabilities = {
        "sessions": True,
        "sidebar": False,
        "attachments.images": True,
        "attachments.text": False,
        "tools": True,
        "web.search": False,
        "web.fetch": False,
        "prompt_profiles": True,
        "sandbox": False,
        "hitl": False,
        "validation": True,
        "compaction": True,
        "outputs.finalize": True,
    }

    def system_prompt(self, *, profile: str = "text", instructions: str = "",
                      source_prompt: str = "") -> str:
        from .. import prompts

        return prompts.compose_system_prompt(
            profile, instructions=instructions, source_prompt=source_prompt
        )
