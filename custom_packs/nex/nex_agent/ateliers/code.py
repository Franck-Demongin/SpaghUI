"""Code atelier: custom-node authoring workspace backed by a harmless sandbox."""
from __future__ import annotations

from pathlib import Path

from .base import Atelier

CODE_SYSTEM_PROMPT_FILE = Path(__file__).resolve().parents[1] / "prompts" / "ateliers" / "code.md"
CODE_TOOLS = (
    "read_guide",
    "list_directory",
    "read_text_file",
    "search_files",
    "write_text_file",
    "edit_text_file",
    "validate_sandbox_node",
    "read_resource",
)


class CodeAtelier(Atelier):
    id = "code"
    label = "Code"
    description = "Author and validate SpaghUI custom nodes in the agent sandbox."
    tool_names = CODE_TOOLS
    sandbox_workspace = True
    hitl = True
    write_deny_prefixes = ("custom_packs",)
    max_tool_rounds = 64
    capabilities = {
        "sessions": True,
        "sidebar": False,
        "attachments.images": False,
        "attachments.text": False,
        "tools": True,
        "web.search": False,
        "web.fetch": False,
        "prompt_profiles": False,
        "sandbox": True,
        "hitl": True,
        "validation": True,
        "compaction": True,
        "outputs.finalize": False,
    }

    def system_prompt(self, *, profile: str = "text", instructions: str = "",
                      source_prompt: str = "") -> str:
        from .. import prompts
        from ..prompt_store import render_template

        try:
            base = CODE_SYSTEM_PROMPT_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            base = "You are nexAgent in Code atelier."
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
