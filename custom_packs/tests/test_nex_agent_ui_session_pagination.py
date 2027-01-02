"""PRD-033 T03 tests: Chat session pagination, load more, sentinel and counter."""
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
SCRIPT = Path(__file__).with_name("nex_agent_chat_pagination_check.mjs")


class ChatSessionPaginationUiTests(unittest.TestCase):
    def test_pagination_load_more_sentinel_and_counter_contracts(self):
        chat = CHAT.read_text(encoding="utf-8")
        template = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            "const SESSION_PAGE_SIZE = 30;",
            "async function loadMoreSessions()",
            "state.sessionsHasMore",
            "state.sessionsLoadingMore",
            "state.sessionsTotal",
            "const seen = new Set(state.sessions.map(item => item.id));",
            "state.sessions = state.sessions.concat(additions);",
            "if (state.sessionsLoading || state.sessionsLoadingMore || !state.sessionsHasMore) return;",
            "const offset = state.sessions.length;",
            "const scrollTop = els.sidebarList?.scrollTop || 0;",
            "els.sidebarList.scrollTop = scrollTop;",
            'chatApi.sessions({ limit: SESSION_PAGE_SIZE, offset, q: query });',
            'loadMore.textContent = state.sessionsLoadingMore ? "Loading…" : "Load more";',
            'loadMore.setAttribute("aria-label", "Load more sessions");',
            'meta.textContent = `Showing ${sessions.length} of ${total}`;',
            'className = "nxa-session-load-more"',
            'className = "nxa-session-sentinel"',
            "sessionObserver = new IntersectionObserver(entries => {",
            'root: els.sidebarList, rootMargin: "60px"',
            "sessionObserver.observe(sentinel)",
            "function observeSessionSentinel()",
            "sessionObserver.disconnect()",
            "state.sessionsTotal = Math.max(0, state.sessionsTotal - 1);",
            "if (sessionObserver) { sessionObserver.disconnect(); sessionObserver = null; }",
            "await refreshSessions({ query: state.sessionsQuery }).catch(() => {});",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        for needle in (
            ".nxa-session-list-meta {",
            ".nxa-session-load-more {",
            ".nxa-session-sentinel {",
            'text-align:center;',
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, template + "\n" + pack_css)

    def test_headless_pagination_when_playwright_is_available(self):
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
                         f"Chat pagination check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat session pagination check OK", result.stdout)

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
