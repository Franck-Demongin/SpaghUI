"""PRD-029 T08/T05 tests: sidebar sections, accordion and history icon."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
TEMPLATE = WEB / "atelier-template.js"
CHAT = WEB / "ateliers" / "chat.js"


class SidebarSectionsTests(unittest.TestCase):
    def test_template_exposes_sidebar_sections_with_accordion(self):
        source = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            'class="nxa-sidebar-sections"',
            "function addSidebarSection({ id, label, icon = null, open = true } = {})",
            'className = "nxa-sidebar-section"',
            'className = "nxa-sidebar-section-head"',
            'className = "nxa-sidebar-section-icon"',
            'className = "nxa-sidebar-section-label"',
            'className = "nxa-sidebar-section-chevron"',
            'className = "nxa-sidebar-section-body nxa-atelier-sidebar-list"',
            'head.setAttribute("aria-expanded"',
            'body.hidden = !expanded',
            'chevron.textContent = expanded ? "▾" : "▸"',
            'head.addEventListener("click", toggleFromHeader);',
            'chevron.addEventListener("click", event => {',
            "if (expanded && exclusive) {",
            'body.animate(',
            'transform: "translateY(-6px)"',
            'transform: "translateY(0)"',
            "!prefersReducedMotion()",
            "other.setExpanded(false, { exclusive: false, animate: false });",
            "if (sidebarCollapsed) {",
            "setSidebarCollapsed(false);",
            "setExpanded(true);",
            "addSidebarSection,",
            ".nxa-sidebar-section.expanded",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-sections { flex:0 0 auto; overflow:visible;",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section-head { justify-content:flex-start;",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section-label,",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section-body,",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section-content { display:none; }",
            ".nxa-atelier-sidebar .nxa-code-bar { justify-content:flex-end; }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source + "\n" + pack_css)
        # Footer stays the dedicated place for footer icons.
        footer_index = source.index('class="nxa-atelier-sidebar-footer"')
        sections_index = source.index('class="nxa-sidebar-sections"')
        self.assertLess(sections_index, footer_index)
        # Mock Providers/Models sidebar section was removed (PRD-032 T01).
        chat = CHAT.read_text(encoding="utf-8")
        self.assertNotIn('id: "providers"', chat)
        self.assertNotIn("mockSection", chat)
        self.assertNotIn("nxa-sidebar-mock-form", source + pack_css)
        self.assertNotIn("nxa-sidebar-mock-form", chat)
        self.assertIn('id: "sessions"', chat)

    def test_chat_registers_sessions_history_section_with_icon(self):
        source = CHAT.read_text(encoding="utf-8")
        for needle in (
            "template.addSidebarSection({",
            'id: "sessions"',
            'label: "Sessions"',
            "open: true",
            "icon: host => {",
            'host.appendChild(iconSvg("sessions"));',
            "els.sidebarList = sessionsSection?.body || null",
            "renderSidebar()",
            "const sessionsSection = template.addSidebarSection({",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotIn("nxa-atelier-sidebar-list\" role", source)
        self.assertNotIn("innerHTML", source)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        for path in (TEMPLATE, CHAT):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
