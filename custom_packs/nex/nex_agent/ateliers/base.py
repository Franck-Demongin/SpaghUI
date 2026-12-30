"""Shared atelier contract for nexAgent.

An atelier owns its role prompt, tool allowlist, policy and UI workspace.  The
provider/session/tool-loop machinery is shared code, while sessions and turn
state remain isolated per atelier.
"""
from __future__ import annotations

from typing import Any


class Atelier:
    """Immutable metadata and runtime policy for one agent atelier."""

    id: str
    label: str
    description: str
    tool_names: tuple[str, ...] = ()
    max_tool_rounds: int = 8
    uses_prompt_profiles: bool = False
    sandbox_workspace: bool = False
    hitl: bool = False
    write_deny_prefixes: tuple[str, ...] = ()

    def system_prompt(self, *, profile: str = "text", instructions: str = "",
                      source_prompt: str = "") -> str:
        raise NotImplementedError

    def payload(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "tools": list(self.tool_names),
            "uses_prompt_profiles": self.uses_prompt_profiles,
            "sandbox_workspace": self.sandbox_workspace,
            "hitl": self.hitl,
        }
