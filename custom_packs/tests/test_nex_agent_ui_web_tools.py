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
            'className = "nxa-web-tools-icon inactive"',
            'setAttribute("role", "img")',
            'iconSvg("globe")',
            'iconSvg(iconName)',
            "Web tools: checking…",
            "function webToolsSummary(payload)",
            "function renderWebTools()",
            "async function refreshWebTools()",
            "Web tools: ready",
            "Web tools: not configured",
            "Web tools: missing API key",
            "Web tools: invalid configuration",
            "Web tools: unavailable",
            "key_present",
            "const tooltip = `search: ${search} · fetch: ${fetchProvider}`;",
            'el.classList.toggle("active", active)',
            'el.classList.toggle("inactive", !active)',
            'el.setAttribute("aria-label", tooltip)',
            "el.title = tooltip",
            'notify("warning"',
            'notify("info"',
            "turn.web_tool_warning",
            "refreshWebTools,",
            'state.settingsFooterIcon = buildFooterIcon(',
            '"nxa-footer-icon inactive"',
            '"Settings (coming soon)"',
            '"settings"',
            'footerIcon.setAttribute("aria-disabled", "true")',
            "const buildFooterIcon = (className, label, iconName) => {",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotIn("providerFooterIcon", source)
        self.assertNotIn("Provider / model (coming soon)", source)
        self.assertNotIn("textContent = summary.text", source)
        # No secret display and no legacy provider payload coupling.
        self.assertNotIn("state.providers?.web_tools", source)
        self.assertNotIn("innerHTML", source)

    def test_index_refreshes_web_tools_with_providers_and_css_is_scoped(self):
        index = INDEX.read_text(encoding="utf-8")
        self.assertIn("state.chatAtelier?.refreshWebTools?.();", index)
        template = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            'class="nxa-atelier-sidebar-footer"',
            ".nxa-atelier-sidebar-footer { display:flex; flex-direction:row; align-items:center;",
            "padding:var(--nex-space-6) var(--nex-space-10);",
            "margin-top:auto; flex-shrink:0;",
            ".nxa-atelier-sidebar.collapsed .nxa-atelier-sidebar-footer { flex-direction:column; align-items:flex-start;",
            ".nxa-sidebar-toggle { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:24px;",
            ".nxa-web-tools-icon, .nxa-footer-icon { display:inline-flex; align-items:center; justify-content:center;",
            ".nxa-web-tools-icon.active, .nxa-footer-icon.active { color:var(--nex-color-accent-ok); }",
            ".nxa-web-tools-icon.inactive, .nxa-footer-icon.inactive { color:var(--nex-color-text-faint); }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, template + "\n" + pack_css)
        self.assertNotIn(".nxa-web-tools-status", template + pack_css)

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
