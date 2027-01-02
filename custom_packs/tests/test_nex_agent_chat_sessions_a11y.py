"""PRD-031 T04 tests: states, accessibility, responsive and headless coverage."""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "chat.js"
TEMPLATE = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "atelier-template.js"
SCRIPT = Path(__file__).with_name("nex_agent_chat_sessions_a11y_check.mjs")


class ChatSessionsAccessibilityTests(unittest.TestCase):
    def test_states_accessibility_and_responsive_contracts(self):
        chat = CHAT.read_text(encoding="utf-8")
        template = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            'hint.textContent = "New session draft — send a message to save it."',
            'error.textContent = `Unable to load sessions: ${state.sessionsError}`',
            'loading.textContent = "Loading sessions…"',
            'error.setAttribute("role", "alert")',
            "state.sessionsLoading = true;",
            "state.sessionsError = error?.message || String(error);",
            "function sessionActionsBusy()",
            'button.disabled = busy;',
            'renameBtn.tabIndex = -1;',
            'deleteBtn.tabIndex = -1;',
            'menu.addEventListener("keydown", event => {',
            'event.key === "ArrowDown"',
            'event.key === "ArrowUp"',
            'event.key === "Home"',
            'event.key === "End"',
            'event.key === "Escape"',
            'menuBtn.focus();',
            "dialog.setAttribute(\"aria-modal\", \"true\")",
            'dialog.setAttribute("aria-describedby", messageId)',
            "const focusables = () =>",
            'event.key === "Tab"',
            "last.focus();",
            "first.focus();",
            "const previousFocus = document.activeElement;",
            "focusTarget.focus();",
            "else if (danger) cancelBtn.focus();",
            'closeSessionModal();\n      template.dispose();',
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        for needle in (
            ".nxa-session-draft-hint {",
            ".nxa-empty.error {",
            ".nxa-session-modal { max-height:calc(100vh - 36px); overflow:auto; }",
            ".nxa-sidebar-section-actions:empty { display:none; }",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section-actions { display:none; }",
            ".nxa-session-title { min-width:0; font-size:var(--nex-font-size-11); font-weight:var(--nex-font-weight-semibold); color:var(--nex-color-text-strong); overflow:hidden;",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, template + "\n" + pack_css)

    def test_headless_a11y_responsive_states_when_playwright_is_available(self):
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
                         f"Chat sessions a11y check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat sessions a11y check OK", result.stdout)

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
