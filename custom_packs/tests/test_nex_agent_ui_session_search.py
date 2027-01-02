"""PRD-033 T02 tests: Chat session search UI (sidebar bar, server filtering)."""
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
SCRIPT = Path(__file__).with_name("nex_agent_chat_search_check.mjs")


class ChatSessionSearchUiTests(unittest.TestCase):
    def test_search_bar_and_server_query_contracts(self):
        chat = CHAT.read_text(encoding="utf-8")
        template = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            "const SESSION_PAGE_SIZE = 30;",
            "const SESSION_SEARCH_DEBOUNCE_MS = 200;",
            'search.className = "nxa-session-search";',
            'searchInput.placeholder = "Search sessions…";',
            'searchInput.setAttribute("aria-label", "Search sessions");',
            'searchClear.className = "nxa-session-search-clear";',
            'searchClear.title = "Clear search";',
            "state.sessionsSearchTimer = setTimeout(() => {",
            "refreshSessions({ query })",
            "const seq = ++state.sessionsRequestSeq;",
            "if (seq !== state.sessionsRequestSeq) return;",
            'if (cleanQuery) params.set("q", cleanQuery);',
            'new URLSearchParams({\n        limit: String(SESSION_PAGE_SIZE), offset: "0",',
            'state.emptyText',
            "No matching sessions.",
            'if (event.key !== "Escape") return;',
            "sessionsSection.content.insertBefore(search, sessionsSection.body);",
            "if (state.sessionsSearchTimer) { clearTimeout(state.sessionsSearchTimer); state.sessionsSearchTimer = null; }",
            "state.sessionsQuery = cleanQuery;",
            "if (!state.session || state.session.id !== state.sessionId) {",
            "if (state.draft) {",
            "clearTimeout(state.sessionsSearchTimer);",
        ):
            if needle == "state.emptyText":
                self.assertIn('empty.textContent = state.sessionsQuery ? "No matching sessions." : "No sessions yet.";', chat)
                continue
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        for needle in (
            ".nxa-session-search { position:relative; display:flex; align-items:center; gap:var(--nex-space-5);",
            ".nxa-session-search-icon { position:absolute; left:16px; top:50%; transform:translateY(-50%); z-index:var(--nex-z-badge);",
            "width:13px; height:13px; display:inline-flex; align-items:center; justify-content:center;",
            ".nxa-session-search .nxa-session-search-input { flex:1; min-width:0; box-sizing:border-box;",
            "height:28px; min-height:0; padding:var(--nex-space-4) var(--nex-space-32) var(--nex-space-4) var(--nex-space-26); background:var(--nex-color-bg-input); border:1px solid var(--nex-color-border-strong);",
            ".nxa-session-search-clear { position:absolute; right:10px; top:50%; transform:translateY(-50%); z-index:var(--nex-z-badge);",
            "box-sizing:border-box; width:18px; height:18px; min-height:0; padding:0; display:inline-flex;",
            "align-items:center; justify-content:center; border:0; border-radius:0; background:transparent;",
            ".nxa-session-search-clear:hover { color:var(--nex-color-text); background:transparent; }",
            ".nxa-session-search-clear[hidden] { display:none; }",
            ".nxa-sidebar-section-content { display:flex; flex-direction:column; flex:1; min-height:0;",
            ".nxa-sidebar-section-content[hidden] { display:none; }",
            ".nxa-atelier-sidebar.collapsed .nxa-sidebar-section-content { display:none; }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, template + "\n" + pack_css)

    def test_headless_search_when_playwright_is_available(self):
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
                         f"Chat search check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat session search check OK", result.stdout)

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
