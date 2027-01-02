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
        search_bar = (WEB / "shared" / "search-bar.js").read_text(encoding="utf-8")
        search_bar = (WEB / "shared" / "search-bar.js").read_text(encoding="utf-8")
        for needle in (
            "const SESSION_PAGE_SIZE = 30;",
            "const SESSION_SEARCH_DEBOUNCE_MS = 200;",
            "createSearchBar({",
            'placeholder: "Search sessions…",',
            'ariaLabel: "Search sessions",',
            'clearLabel: "Clear search",',
            'iconLabel: "Close session search",',
            'className: "nxa-session-search",',
            "debounceMs: SESSION_SEARCH_DEBOUNCE_MS,",
            "refreshSessions({ query })",
            "const seq = ++state.sessionsRequestSeq;",
            "if (seq !== state.sessionsRequestSeq) return;",
            'chatApi.sessions({ limit: SESSION_PAGE_SIZE, offset: 0, q: cleanQuery });',
            'state.emptyText',
            "No matching sessions.",
            'id: "search-sessions",',
            'label: "Search sessions",',
            'title: "Search sessions",',
            'host.appendChild(iconSvg("search"));',
            'state.sessionSearchToggle.setAttribute("aria-expanded", "false");',
            'state.sessionSearchToggle.setAttribute("aria-controls", "nxa-sidebar-session-search");',
            "function closeSessionSearch(restoreFocus = false) {",
            "if (sessionsSection && !sessionsSection.isExpanded()) sessionsSection.setExpanded(true);",
            "if (state.sessionSearchZone && !state.sessionSearchZone.hidden) closeSessionSearch(false);",
            "state.sessionSearch?.clear({ focus: false, emit: false });",
            'sessionsSection?.header.classList.remove("search-open");',
            "applySearchQuery(\"\");",
            "function toggleSessionSearch() {",
            'sessionsSection?.header.classList.add("search-open");',
            "state.sessionSearch?.focus();",
            'searchZone.className = "nxa-sidebar-section-search";',
            'searchZone.id = "nxa-sidebar-session-search";',
            "sessionsSection.header.insertBefore(searchZone, sessionsSection.actions);",
            "onClear: () => closeSessionSearch(true),",
            "onEscapeEmpty: () => closeSessionSearch(true),",
            "onIconClick: () => closeSessionSearch(true),",
            "template.isSidebarCollapsed()",
            "closeSessionSearch(false);",
            "state.sessionSearch?.syncClear();",
            "state.sessionSearch?.dispose();",
            "state.sessionsQuery = cleanQuery;",
            "if (!state.session || state.session.id !== state.sessionId) {",
            "if (state.draft) {",
        ):
            if needle == "state.emptyText":
                self.assertIn('empty.textContent = state.sessionsQuery ? "No matching sessions." : "No sessions yet.";', chat)
                continue
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        self.assertNotIn("sessionsSection.content.insertBefore(searchBar.root, sessionsSection.body);", chat)
        for needle in (
            "export function createSearchBar",
            'root.className = ["nxa-search-bar", String(className || "").trim()].filter(Boolean).join(" ");',
            'icon.className = onIconClick ? "nxa-search-bar-icon nxa-search-bar-icon-button" : "nxa-search-bar-icon";',
            'input.className = "nxa-search-bar-input";',
            'clearButton.className = "nxa-search-bar-clear";',
            "input.addEventListener(\"input\", onInputEvent);",
            "input.addEventListener(\"keydown\", onKeydown);",
            "clearButton.addEventListener(\"click\", onClearClick);",
            "if (onIconClick) icon.addEventListener(\"click\", onIconClickHandler);",
            "if (event.key !== \"Escape\") return;",
            "clearButton.removeEventListener(\"click\", onClearClick);",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, search_bar)
        for needle in (
            ".nxa-search-bar { position:relative; display:flex; align-items:center; gap:var(--nex-space-5);",
            ".nxa-search-bar-icon { position:absolute; left:16px; top:50%; transform:translateY(-50%); z-index:var(--nex-z-badge);",
            "width:13px; height:13px; display:inline-flex; align-items:center; justify-content:center;",
            ".nxa-search-bar .nxa-search-bar-input { flex:1; min-width:0; box-sizing:border-box;",
            "height:28px; min-height:0; padding:var(--nex-space-4) var(--nex-space-32) var(--nex-space-4) var(--nex-space-26); background:var(--nex-color-bg-input); border:1px solid var(--nex-color-border-strong);",
            ".nxa-search-bar-clear { position:absolute; right:10px; top:50%; transform:translateY(-50%); z-index:var(--nex-z-badge);",
            "box-sizing:border-box; width:18px; height:18px; min-height:0; padding:0; display:inline-flex;",
            "align-items:center; justify-content:center; border:0; border-radius:0; background:transparent;",
            ".nxa-search-bar-clear:hover { color:var(--nex-color-text); background:transparent; }",
            ".nxa-search-bar-clear[hidden] { display:none; }",
            ".nxa-search-bar .nxa-search-bar-input:focus-visible { outline:none; border-color:var(--nex-color-border-hover); }",
            ".nxa-sidebar-section-header.search-open { min-height:34px; }",
            ".nxa-sidebar-section-header.search-open > .nxa-sidebar-section-head { display:none; }",
            ".nxa-sidebar-section-header.search-open .nxa-sidebar-section-actions [data-action=\"search-sessions\"] { display:none; }",
            ".nxa-sidebar-section-search { flex:1 1 auto; min-width:0; min-height:34px; box-sizing:border-box; display:flex; align-items:center;",
            ".nxa-sidebar-section-search[hidden] { display:none; }",
            ".nxa-sidebar-section-header.search-open .nxa-sidebar-section-search { animation:nxa-model-search-expand var(--nex-duration-base) ease-out; }",
            ".nxa-sidebar-section-search .nxa-search-bar { flex:1 1 auto; min-width:0; padding:var(--nex-space-2) var(--nex-space-4); border-bottom:0; background:transparent; gap:0; }",
            ".nxa-sidebar-section-search .nxa-search-bar .nxa-search-bar-input { height:24px; min-height:0; padding:var(--nex-space-2) var(--nex-space-26) var(--nex-space-2) var(--nex-space-28); font-size:var(--nex-font-size-11); }",
            ".nxa-sidebar-section-search .nxa-search-bar-clear { right:var(--nex-space-8); }",
            ".nxa-sidebar-section-header.search-open .nxa-sidebar-section-search { animation:none; }",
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
        for path in (CHAT, TEMPLATE, WEB / "shared" / "search-bar.js"):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
