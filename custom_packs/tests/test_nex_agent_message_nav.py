"""PRD-034 T01 tests: shared message navigation helper and rail structure."""
from __future__ import annotations
import shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "custom_packs" / "nex" / "web" / "shared" / "message-nav.js"
TEMPLATE = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "atelier-template.js"
CHAT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "chat.js"
TEST_SCRIPT = Path(__file__).with_name("nex_agent_message_nav.test.mjs")


class MessageNavHelperTests(unittest.TestCase):
    def test_node_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run([node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
                                capture_output=True, text=True, timeout=30, check=False)
        self.assertEqual(result.returncode, 0, f"message nav helper tests failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("message nav helper tests OK", result.stdout)
        for path in (HELPER, TEMPLATE, CHAT):
            check = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stderr)

    def test_template_and_chat_contracts(self):
        template = TEMPLATE.read_text(encoding="utf-8")
        chat = CHAT.read_text(encoding="utf-8")
        helper = HELPER.read_text(encoding="utf-8")
        for needle in (
            "export const MESSAGE_ANCHOR_SELECTOR",
            "export function collectMessageAnchors",
            "export function messageNavState",
            "export function messageAnchorScrollTop",
            "export function messageBottomScrollTop",
            "export function createMessageNav",
            "firstDisabled", "prevDisabled", "nextDisabled", "lastDisabled",
            "ResizeObserver", "MutationObserver",
            'root.setAttribute("aria-hidden", state.visible ? "false" : "true")',
            "dispose: () =>",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, helper)
        for needle in (
            "createMessageNav",
            'class="nxa-msg-nav" role="group" aria-label="Message navigation" hidden',
            'data-action="first" aria-label="First user message" title="First user message"',
            'data-action="prev" aria-label="Previous user message" title="Previous user message"',
            'data-action="next" aria-label="Next user message" title="Next user message"',
            'data-action="last" aria-label="Last message" title="Last message"',
            ".nxa-msg-nav { position:absolute; right:6px; top:50%; transform:translateY(-50%); z-index:3;",
            ".nxa-msgs-wrap:hover .nxa-msg-nav, .nxa-msg-nav:hover, .nxa-msg-nav:focus-within { opacity:1; }",
            ".nxa-msg-nav[hidden] { display:none; }",
            ".nxa-msg-nav-btn { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:0;",
            "prefers-reduced-motion:reduce",
            "template.messageNav?.refresh?.()",
            "messageNav?.dispose?.()",
        ):
            with self.subTest(needle=needle):
                if needle == "template.messageNav?.refresh?.()":
                    self.assertIn(needle, chat)
                else:
                    self.assertIn(needle, template)


if __name__ == "__main__":
    unittest.main()
