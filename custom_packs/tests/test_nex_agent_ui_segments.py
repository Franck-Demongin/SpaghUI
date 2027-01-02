"""PRD-021 T02 tests: ordered segment timeline in Prompt and Code UI."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

TEST_SCRIPT = Path(__file__).with_name("nex_agent_segments.test.mjs")
WEB = ROOT / "custom_packs" / "nex" / "web"
SEGMENTS = WEB / "nex_agent" / "shared" / "segments.js"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"


class SegmentUiTests(unittest.TestCase):
    def test_node_segments_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for segment tests")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(
            result.returncode, 0,
            f"Segments JS tests failed:\n{result.stdout}\n{result.stderr}",
        )
        self.assertIn("segments helper tests OK", result.stdout)

    def test_shared_segments_helper_is_safe_and_dependency_free(self):
        source = SEGMENTS.read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", source)
        for needle in (
            "export function displaySegments",
            "export function hasExplicitSegments",
            "export function segmentThinkingKey",
            "export function lastContentIndex",
        ):
            self.assertIn(needle, source)

    def test_prompt_and_code_render_single_card_internal_segments(self):
        index = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        code = CODE.read_text(encoding="utf-8")
        self.assertIn('from "../shared/segments.js"', index)
        self.assertIn('from "../shared/segments.js"', code)
        for label, source in (("prompt", index), ("code", code)):
            with self.subTest(label=label):
                self.assertIn("displaySegments(", source)
                self.assertIn("hasExplicitSegments(", source)
                self.assertIn("segmentThinkingKey(", source)
                self.assertIn("lastContentIndex(", source)
                self.assertIn('timeline.className = "nxa-segments"', source)
                self.assertIn('contentDiv.className = "nxa-content-segment"', source)
                self.assertIn("renderAssistantMarkdown(md, segment.text", source)
                self.assertIn("function appendThinking", source)
                self.assertIn("nxa-segments", source)
                self.assertNotIn("renderAssistantMarkdown(md, message.content", source)
                self.assertNotIn("renderAssistantMarkdown(md, content, {", source)
        # Prompt carries Copier/Utiliser on the last content segment; Code keeps stats only.
        self.assertIn("function appendPromptFooter", index)
        self.assertIn("if (segmentIndex === lastContent)", index)
        self.assertIn('appendPromptFooter(contentDiv, state, message.content || "", buttonsDisabled)', index)
        self.assertIn("if (segmentIndex === lastContent && message.stats)", code)
        self.assertIn("const keepStats = segmentIndex === lastContent && state.turn.stats;", code)
        # Live timeline remains inside a single assistant card.
        self.assertIn('card.className = "nxa-msg assistant"', code)
        self.assertIn('timeline.className = "nxa-segments"', code)
        self.assertIn("createToolFlash(toolInfo, animateTool)", code)
        self.assertIn("updateToolFlash(state.liveFlashEl, toolInfo, animateTool)", code)
        self.assertIn("timeline.insertBefore(state.liveFlashEl, anchor)", code)
        self.assertNotIn("state.liveEl.replaceChildren()", code)
        self.assertNotIn("state.liveEl.replaceChildren()", index)
        self.assertIn("reconcileSegmentNodes(state.liveSegmentNodes, segments", index)
        self.assertIn("reconcileSegmentNodes(state.liveSegmentNodes, segments", code)
        self.assertIn("updateThinkingAccordion(entry.el, segment.text)", index)
        self.assertIn("updateThinkingAccordion(entry.el, segment.text)", code)
        # CSS for timeline and internal content bubbles.
        self.assertIn(".nxa-segments { display:grid;", index)
        self.assertIn(".nxa-content-segment {", index)
        self.assertIn("nxa-msg .nxa-cot { margin:0; padding:var(--nex-space-3);", index)

    def test_ui_segments_preserve_fallback_and_tool_error(self):
        code = CODE.read_text(encoding="utf-8")
        self.assertIn("displaySegments(message, {", code)
        self.assertIn('fallbackContent: String(message.content || "")', code)
        self.assertIn("displaySegments(state.turn, { fallbackContent: content })", code)
        self.assertIn("const keepStats = segmentIndex === lastContent && state.turn.stats;", code)
        self.assertIn("segmentIndex", code)
        self.assertIn("tool_call: ${info.name}${suffix}", code)
        self.assertIn("— erreur", code)
        self.assertIn("renderApproval", code)


if __name__ == "__main__":
    unittest.main()
