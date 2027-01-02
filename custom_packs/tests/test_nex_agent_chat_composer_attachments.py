"""PRD-044 T02 tests: Chat composer card, integrated picker and badge layout."""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web"
TEMPLATE = WEB / "nex_agent" / "atelier-template.js"
CHAT = WEB / "nex_agent" / "ateliers" / "chat.js"
CSS = WEB / "assets" / "nex-ui.css"
HEADLESS = Path(__file__).with_name("nex_agent_chat_composer_attachments_check.mjs")


class ChatComposerAttachmentsTests(unittest.TestCase):
    def test_template_places_badges_above_field_inside_card(self):
        template = TEMPLATE.read_text(encoding="utf-8")
        start = template.index('class="nxa-compose nxa-atelier-composer"')
        block = template[start:template.index('class="nxa-slot nxa-slot-notifications"', start)]
        self.assertIn('class="nxa-compose-main"', block)
        self.assertIn('class="nxa-atelier-attachments"', block)
        self.assertIn('class="nxa-composer-field"', block)
        self.assertIn('class="nxa-slot nxa-slot-composer-extra"', block)
        self.assertLess(block.index("nxa-atelier-attachments"), block.index("nxa-composer-field"))
        self.assertLess(block.index("nxa-composer-field"), block.index("nxa-atelier-input"))

    def test_css_is_scoped_to_chat_composer_and_uses_tokens(self):
        css = CSS.read_text(encoding="utf-8")
        for needle in (
            ".nxa-atelier-composer .nxa-compose-main { position:relative;",
            ".nxa-atelier-composer .nxa-atelier-attachments { display:flex;",
            "min-height:calc(var(--nex-space-24) + var(--nex-space-6));",
            "padding-left:var(--nex-space-40); }",
            ".nxa-atelier-composer .nxa-attachment { min-height:calc(var(--nex-space-24) + var(--nex-space-6)); box-sizing:border-box; }",
            ".nxa-atelier-composer .nxa-atelier-attachments:empty { display:none; }",
            ".nxa-atelier-composer .nxa-composer-field { min-width:0; }",
            ".nxa-atelier-composer .nxa-composer-field textarea { padding-left:var(--nex-space-40);",
            ".nxa-atelier-composer .nxa-composer-attach { position:absolute; top:calc(var(--nex-space-8) + var(--nex-space-2)); left:var(--nex-space-14);",
            ".nxa-atelier-composer .nxa-attachment-open { display:inline-flex; align-items:center;",
            "min-height:0; padding:0; border:0; border-radius:0;",
            ".nxa-atelier-composer .nxa-attachment-open:hover { background:transparent; }",
            ".nxa-atelier-composer .nxa-attachment-remove { min-height:0; }",
            "border-radius:var(--nex-radius-round);",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, css)

    def test_headless_composer_card_when_playwright_is_available(self):
        node = shutil.which("node")
        npm = shutil.which("npm")
        if not node or not npm:
            self.skipTest("Node.js/npm is required")
        global_root = subprocess.run(
            [npm, "root", "-g"], capture_output=True, text=True, timeout=20, check=False,
        ).stdout.strip()
        env = dict(os.environ)
        if global_root:
            env["NODE_PATH"] = os.pathsep.join(filter(None, [global_root, env.get("NODE_PATH")]))
        result = subprocess.run(
            [node, "--no-warnings", str(HEADLESS)], cwd=str(ROOT), env=env,
            capture_output=True, text=True, timeout=90, check=False,
        )
        if result.returncode == 0 and result.stdout.startswith("SKIP:"):
            self.skipTest(result.stdout.strip())
        self.assertEqual(result.returncode, 0,
                         f"Chat composer attachments check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat composer attachments check OK", result.stdout)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        for path in (CHAT, TEMPLATE):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
