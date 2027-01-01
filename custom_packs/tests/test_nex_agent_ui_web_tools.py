"""PRD-030 T05 tests: Chat web tools status and notifications UI (static)."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
CHAT = WEB / "ateliers" / "chat.js"
TEMPLATE = WEB / "atelier-template.js"
INDEX = WEB / "index.js"


class ChatWebToolsUiTests(unittest.TestCase):
    def test_chat_registers_sidebar_extra_status_and_fetches_dedicated_route(self):
        source = CHAT.read_text(encoding="utf-8")
        for needle in (
            '"/api/nex_agent/web_tools"',
            'template.slots.register("sidebar-extra"',
            'className = "nxa-web-tools-status nxa-muted"',
            'setAttribute("role", "status")',
            'setAttribute("aria-live", "polite")',
            "function webToolsSummary(payload)",
            "function renderWebTools()",
            "async function refreshWebTools()",
            "Web tools: ready",
            "Web tools: not configured",
            "Web tools: missing API key",
            "Web tools: invalid configuration",
            "Web tools: unavailable",
            "key_present",
            "notify(\"warning\"",
            "notify(\"info\"",
            "turn.web_tool_warning",
            "refreshWebTools,",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertIn("textContent = summary.text", source)
        # No secret display and no legacy provider payload coupling.
        self.assertNotIn("state.providers?.web_tools", source)
        self.assertNotIn("innerHTML", source)

    def test_index_refreshes_web_tools_with_providers_and_css_is_scoped(self):
        index = INDEX.read_text(encoding="utf-8")
        self.assertIn("state.chatAtelier?.refreshWebTools?.();", index)
        template = TEMPLATE.read_text(encoding="utf-8")
        for needle in (
            ".nxa-web-tools-status { padding:6px 8px; font-size:10px;",
            ".nxa-web-tools-status.warn { color:#f2c879; }",
            ".nxa-web-tools-status.error { color:#fca5a5; }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, template)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        for path in (CHAT, TEMPLATE, INDEX):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
