"""PRD-019 T02 tests: ephemeral Code tool line and hidden tool responses."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
CODE = WEB / "ateliers" / "code.js"
INDEX = WEB / "index.js"


class EphemeralToolFlashTests(unittest.TestCase):
    def test_code_hides_tool_messages_and_cards(self):
        source = CODE.read_text(encoding="utf-8")
        self.assertIn('if (!message || message.role === "tool") continue;', source)
        self.assertNotIn("appendToolCard", source)
        self.assertNotIn("nxa-tool-msg", source)
        self.assertNotIn("nxa-tool-card", source)
        self.assertNotIn("openTools", source)
        self.assertIn("state.session?.messages", source)

    def test_code_renders_single_ephemeral_tool_line_with_error_indicator(self):
        source = CODE.read_text(encoding="utf-8")
        self.assertIn("function ephemeralToolInfo", source)
        self.assertIn("function toolFlashText", source)
        self.assertIn("function updateToolFlash", source)
        self.assertIn("function createToolFlash", source)
        self.assertIn("tool_call: ${info.name}${suffix}", source)
        self.assertIn('if (info.status === "error") suffix = " — erreur";', source)
        self.assertIn('else if (info.status === "rejected") suffix = " — refusé";', source)
        self.assertIn('line.classList.toggle("error", info.status === "error")', source)
        self.assertIn('line.classList.add("nxa-tool-flash-anim")', source)
        self.assertIn("createToolFlash(toolInfo, animateTool)", source)
        self.assertIn("updateToolFlash(state.liveFlashEl, toolInfo, animateTool)", source)
        self.assertIn("timeline.insertBefore(state.liveFlashEl, anchor)", source)
        self.assertIn("timeline.appendChild(state.liveFlashEl)", source)
        self.assertIn('state.liveEl.className = "nxa-live"', source)
        # One ephemeral line, not an accumulation of tool cards.
        self.assertNotIn("for (const item of events)", source)

    def test_tool_flash_key_drives_animation_and_resets(self):
        source = CODE.read_text(encoding="utf-8")
        self.assertIn("toolFlashKey", source)
        self.assertIn("const animateTool = Boolean(toolCallKey) && toolCallKey !== state.toolFlashKey;", source)
        self.assertIn("state.toolFlashKey = toolCallKey;", source)
        self.assertIn('state.toolFlashKey = "";', source)
        self.assertIn("approval:${pending.approval_id || pending.tool}", source)
        self.assertIn("current:${current}", source)
        self.assertIn("event:${last.call_id || last.callId || events.length}:${name}", source)

    def test_hitl_approval_remains_separate_and_functional(self):
        source = CODE.read_text(encoding="utf-8")
        self.assertIn("function renderApproval()", source)
        self.assertIn("pending.options", source)
        self.assertIn("Accept", source.replace("Accepter", "Accept"))
        self.assertIn("Accepter ponctuellement", source)
        self.assertIn("Accepter et auto-valider pour la session", source)
        self.assertIn("Refuser", source)
        self.assertIn("awaiting_confirmation", source)
        self.assertIn("nxa-code-approval", source)

    def test_flash_css_animation_and_error_styles(self):
        source = INDEX.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        self.assertIn(".nxa-tool-flash {", source)
        self.assertIn(".nxa-tool-flash.error", source)
        self.assertIn(".nxa-tool-flash.rejected", source)
        self.assertIn("@keyframes nxa-tool-flash-in", source)
        self.assertIn("prefers-reduced-motion", source)
        self.assertNotIn(".nxa-tool-card", source)
        self.assertNotIn(".nxa-tool-body", source)


if __name__ == "__main__":
    unittest.main()
