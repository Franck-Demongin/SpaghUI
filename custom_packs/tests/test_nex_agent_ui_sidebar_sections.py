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
                self.assertIn(needle, source)
        # Footer stays the dedicated place for footer icons.
        footer_index = source.index('class="nxa-atelier-sidebar-footer"')
        sections_index = source.index('class="nxa-sidebar-sections"')
        self.assertLess(sections_index, footer_index)
        # Mock providers/models section is registered before Sessions in Chat.
        chat = CHAT.read_text(encoding="utf-8")
        self.assertLess(chat.index('id: "providers"'), chat.index('id: "sessions"'))
        for needle in (
            ".nxa-sidebar-mock-form { display:grid; gap:7px; padding:8px 10px; }",
            ".nxa-sidebar-mock-form .nxa-field select:disabled { opacity:.65; cursor:not-allowed; }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)

    def test_chat_registers_sessions_history_section_with_icon(self):
        source = CHAT.read_text(encoding="utf-8")
        for needle in (
            "template.addSidebarSection({",
            'id: "sessions"',
            'label: "Sessions"',
            "open: true",
            "icon: host => {",
            'document.createElementNS(ns, "path")',
            "M3.5 12a8.5 8.5 0 1 0 2.6-6.1L3 8.5",
            "M3 3.5v5h5",
            "M12 7v5l3 2",
            "els.sidebarList = sessionsSection?.body || null",
            "renderSidebar()",
            'id: "providers"',
            'label: "Providers / Models"',
            "const mockSection = template.addSidebarSection({",
            'mockSection.body.removeAttribute("role")',
            'form.className = "nxa-sidebar-mock-form"',
            "select.disabled = true",
            'hint.textContent = "Mock fields — provider/model controls will be wired later."',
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
