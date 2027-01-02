"""PRD-020 T01 tests: smart sticky auto-scroll + jump badge."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

TEST_SCRIPT = Path(__file__).with_name("nex_agent_autoscroll.test.mjs")
WEB = ROOT / "custom_packs" / "nex" / "web"
AUTOSCROLL = WEB / "nex_agent" / "shared" / "autoscroll.js"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"


class AutoscrollUiTests(unittest.TestCase):
    def test_node_autoscroll_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for autoscroll tests")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(
            result.returncode, 0,
            f"Autoscroll JS tests failed:\n{result.stdout}\n{result.stderr}",
        )
        self.assertIn("autoscroll helper tests OK", result.stdout)

    def test_shared_helper_is_vanilla_and_exposes_pure_logic(self):
        source = AUTOSCROLL.read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", source)
        for needle in (
            "export const DEFAULT_BOTTOM_THRESHOLD = 28",
            "export function distanceFromBottom",
            "export function isNearBottom",
            "export function shouldShowBadge",
            "export function createAutoScrollController",
        ):
            self.assertIn(needle, source)
        self.assertIn('listen(scroller, "scroll", handleScroll)', source)
        self.assertIn('listen(scroller, "wheel", handleWheel', source)
        self.assertIn('listen(scroller, "touchmove", handleTouchMove', source)
        self.assertIn("removeEventListener", source)

    def test_prompt_and_code_integrate_shared_autoscroll_and_badge(self):
        index = INDEX.read_text(encoding="utf-8") + PROMPT.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        code = CODE.read_text(encoding="utf-8")
        self.assertIn('from "./shared/autoscroll.js"', index)
        self.assertIn('from "../shared/autoscroll.js"', code)
        for label, source in (("prompt", index), ("code", code)):
            with self.subTest(label=label):
                self.assertIn("createAutoScrollController({ scroller: els.msgs, button: els.jumpBottom })", source)
                self.assertIn('class="nxa-msgs-wrap"', source)
                self.assertIn('class="nxa-jump-bottom"', source)
                self.assertIn("↓ Rejoindre le dernier message", source)
                self.assertIn("aria-label=\"Rejoindre le dernier message\"", source)
                self.assertIn("state.scroll?.capture()", source)
                self.assertIn("state.scroll.afterRender(scrollSnapshot)", source)
                self.assertIn("state.scroll?.reset()", source)
                self.assertIn("state.scroll?.dispose", source)
                self.assertIn("scrollSession", source)
        self.assertIn(".nxa-msgs-wrap { flex:1; min-height:0; position:relative;", index + pack_css)
        self.assertIn(".nxa-jump-bottom { position:absolute;", index + pack_css)
        self.assertIn(".nxa-jump-bottom[hidden] { display:none; }", index + pack_css)
        self.assertIn("resetScroll() { state.scroll?.reset(); }", code)
        self.assertIn("state.codeAtelier?.resetScroll?.()", index)
        # Independent controllers: Prompt modal + Code atelier each own their state.
        self.assertEqual(index.count("createAutoScrollController("), 1)
        self.assertEqual(code.count("createAutoScrollController("), 1)


if __name__ == "__main__":
    unittest.main()
