"""PRD-019 T01 tests: shared collapsible Thinking accordion."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

TEST_SCRIPT = Path(__file__).with_name("nex_agent_thinking.test.mjs")
WEB = ROOT / "custom_packs" / "nex" / "web"
THINKING = WEB / "nex_agent" / "shared" / "thinking.js"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"


class ThinkingAccordionTests(unittest.TestCase):
    def test_node_thinking_accordion_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for Thinking accordion tests")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(
            result.returncode, 0,
            f"Thinking accordion JS tests failed:\n{result.stdout}\n{result.stderr}",
        )
        self.assertIn("thinking accordion tests OK", result.stdout)

    def test_shared_helper_is_safe_and_dependency_free(self):
        source = THINKING.read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", source)
        self.assertIn("export function createThinkingAccordion", source)
        self.assertIn("export function updateThinkingAccordion", source)
        self.assertIn("textContent", source)
        self.assertIn("nxa-cot", source)

    def test_prompt_and_code_use_shared_thinking_accordion(self):
        index = PROMPT.read_text(encoding="utf-8") + PROMPT.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        code = CODE.read_text(encoding="utf-8")
        self.assertIn('from "../shared/thinking.js"', index)
        self.assertIn('from "../shared/thinking.js"', code)
        for source in (index, code):
            with self.subTest(target=source[:20]):
                self.assertIn("createThinkingAccordion", source)
                self.assertIn("updateThinkingAccordion", source)
                self.assertIn("openThinking", source)
                self.assertIn("appendThinking(", source)
                self.assertNotIn("function appendReasoning", source)
                self.assertNotIn('className = "nxa-reason"', source)
                self.assertNotIn(".nxa-reason {", source)
        self.assertIn("history:${state.session?.id || \"\"}:${index}", index)
        self.assertIn("history:${state.session?.id || \"\"}:${index}", code)
        self.assertIn("live:${turnId}", index)
        self.assertIn("live:${turnId}", code)
        self.assertIn(".nxa-cot > summary", index + pack_css)
        self.assertIn("max-height:168px", index + pack_css)


if __name__ == "__main__":
    unittest.main()
