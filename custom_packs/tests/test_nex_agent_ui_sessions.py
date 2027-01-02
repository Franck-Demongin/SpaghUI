"""PRD-031 T02/T04 tests: Chat sessions section UI (sidebar action, rows, menu, modals)."""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
CHAT = WEB / "ateliers" / "chat.js"
TEMPLATE = WEB / "atelier-template.js"
SCRIPT = Path(__file__).with_name("nex_agent_chat_sessions_check.mjs")


class ChatSessionsUiTests(unittest.TestCase):
    def test_sidebar_action_rows_menu_and_modals_present(self):
        chat = CHAT.read_text(encoding="utf-8")
        template = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            "sessionsSection.addAction({",
            'id: "new-session"',
            'label: "New session"',
            'title: "New session"',
            "function renderSidebar()",
            'className = "nxa-session-row"',
            'className = "nxa-session-open"',
            'className = "nxa-session-title"',
            'className = "nxa-session-meta"',
            'className = "nxa-session-menu-btn"',
            'menuBtn.textContent = "⋮"',
            'menuBtn.setAttribute("aria-haspopup", "menu")',
            'menuBtn.setAttribute("aria-expanded", "false")',
            'className = "nxa-session-menu"',
            'renameBtn.textContent = "Rename"',
            'deleteBtn.textContent = "Delete"',
            "openRenameModal(item)",
            "openDeleteModal(item)",
            'postJSON("/api/nex_agent/chat/session/rename"',
            "function openSessionModal(",
            'dialog.setAttribute("role", "dialog")',
            'dialog.setAttribute("aria-modal", "true")',
            'confirmLabel: "Delete"',
            "This cannot be undone.",
            "function formatSessionDate(",
            "message${count === 1 ? \"\" : \"s\"}",
            'open.setAttribute("aria-current", "true")',
            "closeSessionMenus()",
            'document.addEventListener("click", onDocumentClick)',
            "state.draft = true;",
            "state.sessions = state.sessions.filter(item => item.id !== targetId);",
            "onSessionChange?.(null);",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        for forbidden in ("state.deleteBtn", "nxa-chat-delete", "nxa-chat-new", 'newBtn.textContent = "New session"'):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, chat)
        for needle in (
            "function addAction(",
            'className = "nxa-sidebar-section-actions"',
            'className = "nxa-sidebar-section-action"',
            "button.title = String(actionTitle || accessible)",
            "button.disabled = Boolean(disabled)",
            "syncToolbarVisibility()",
            "host.hidden = !hasEntry",
            ".nxa-session-row {",
            ".nxa-atelier-sidebar-list { flex:1; min-height:0; overflow:auto; padding:0; display:grid;",
            "gap:0; align-content:start; transition:opacity var(--nex-duration-fast) var(--nex-ease-standard); }",
            ".nxa-session-row + .nxa-session-row { border-top:1px solid var(--nex-color-border-row); }",
            ".nxa-sidebar-section + .nxa-sidebar-section { border-top:1px solid var(--nex-color-border-side); }",
            ".nxa-sidebar-section-content { display:flex; flex-direction:column; flex:1; min-height:0;",
            "overflow:hidden; border-top:1px solid var(--nex-color-border); }",
            ".nxa-sidebar-section-content[hidden] { display:none; }",
            ".nxa-sidebar-section:last-child { border-bottom:1px solid var(--nex-color-border); }",
            ".nxa-sidebar-sections.has-expanded-section .nxa-sidebar-section:last-child { border-bottom:0; }",
            "padding:var(--nex-space-6) var(--nex-space-10); border-top:1px solid var(--nex-color-border); min-width:0; flex-wrap:wrap;",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section + .nxa-sidebar-section { border-top:0; }",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section:last-child { border-bottom:0; }",
            "background:var(--nex-color-bg-inset); transition:background var(--nex-duration-fast) var(--nex-ease-standard); }",
            ".nxa-sidebar-section-header:hover { background:var(--nex-color-tint-hover-alt); }",
            ".nxa-sidebar-section.expanded .nxa-sidebar-section-header { background:var(--nex-color-bg-header-expanded); }",
            ".nxa-sidebar-section.expanded .nxa-sidebar-section-header:hover { background:var(--nex-color-bg-header-expanded-hover); }",
            "box-sizing:border-box; border:0; background:var(--nex-color-bg-inset); transition:background var(--nex-duration-fast) var(--nex-ease-standard); }",
            ".nxa-session-row:hover { background:var(--nex-color-bg-selector-hover); }",
            ".nxa-session-row.active { background:var(--nex-color-bg-active-row); }",
            ".nxa-session-row.active .nxa-session-title { color:var(--nex-color-text-bright-hover); }",
            ".nxa-session-open:focus-visible { outline:2px solid var(--nex-color-text-muted); outline-offset:-2px; }",
            ".nxa-sidebar-section-head:hover { background:transparent; }",
            ".nxa-session-row:hover .nxa-session-open,",
            ".nxa-session-row .nxa-session-open:hover { background:transparent; }",
            ".nxa-sidebar-section-chevron {",
            "flex:0 0 24px;",
            ".nxa-session-title {",
            ".nxa-session-meta {",
            ".nxa-session-menu {",
            ".nxa-session-modal {",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, template + "\n" + pack_css)

    def test_headless_sessions_ui_when_playwright_is_available(self):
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
            [node, "--no-warnings", str(SCRIPT)], cwd=str(ROOT), env=env,
            capture_output=True, text=True, timeout=60, check=False,
        )
        if result.returncode == 0 and result.stdout.startswith("SKIP:"):
            self.skipTest(result.stdout.strip())
        self.assertEqual(result.returncode, 0,
                         f"Chat sessions UI check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat sessions UI check OK", result.stdout)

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
