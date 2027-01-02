"""PRD-032 T01 tests: mutualized selection bar structure/CSS (badge/menus)."""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
MODULE = WEB / "selection-bar.js"
SHELL = WEB / "shell.js"
INDEX = WEB / "index.js"
SCRIPT = Path(__file__).with_name("nex_agent_selection_bar_check.mjs")


class SelectionBarUiTests(unittest.TestCase):
    def test_selection_bar_module_and_shell_contracts(self):
        source = MODULE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        shell = SHELL.read_text(encoding="utf-8")
        index = INDEX.read_text(encoding="utf-8") + CORE_SHARED
        for needle in (
            "export function createSelectionBar",
            'makeElement("button", "nxa-provider-badge nxa-selector-badge")',
            'makeElement("span", "nxa-provider-dot")',
            'makeElement("span", "nxa-provider-label", "No provider")',
            'makeElement("span", "nxa-selector-chevron", "▾")',
            'makeElement("button", "nxa-thinking-badge nxa-selector-badge")',
            'makeElement("span", "nxa-thinking-label", "Thinking: n/a")',
            'makeElement("button", "nxa-options-menu-btn")',
            'optionsGlyph = makeElement("span", "", "⋮")',
            "More options (coming soon)",
            'makeElement("div", "nxa-provider-menu")',
            'makeElement("div", "nxa-provider-menu-col nxa-provider-menu-providers")',
            'makeElement("div", "nxa-provider-menu-col nxa-provider-menu-models")',
            'makeElement("div", "nxa-thinking-menu")',
            "onSelectProviderModel",
            "onSelectThinking",
            "function makeHeading(label, iconName)",
            'makeHeading("Providers", "providers")',
            'makeHeading("Models", "models")',
            "iconSvg(",
            'from "./shared/search-bar.js"',
            "createSearchBar({",
            "function toggleModelSearch()",
            "function closeModelSearch(restoreFocus = false)",
            "function resetModelSearch({ close = true } = {})",
            "modelSearchToggle",
            "modelSearchZone",
            "searchQuery",
            "No models match “",
            'model.state !== "unknown"',
            'aria-controls", "nxa-model-search-zone"',
            "modelsHeading.insertBefore(modelSearchZone, modelSearchToggle);",
            "modelsHeading.classList.add(\"search-open\");",
            "modelsHeading.classList.remove(\"search-open\");",
            "event.target === searchBar.input",
            "menuFocusables(modelsList)[0]?.focus()",
            ".nxa-model-search-toggle {",
            ".nxa-model-search-zone[hidden] { display:none; }",
            "min-height:0; padding:0; flex:0 0 auto;",
            ".nxa-model-search-zone { flex:1 1 auto; min-width:0; display:flex; }",
            ".nxa-provider-menu-heading.search-open > .nxa-provider-menu-heading-icon,",
            ".nxa-provider-menu-heading.search-open > .nxa-provider-menu-heading-label { display:none; }",
            ".nxa-search-bar-icon-button {",
            "onIconClick: () => closeModelSearch(true)",
            "onClear: () => closeModelSearch(true),",
            'iconLabel: "Close model search"',
            ".nxa-provider-menu-heading.search-open > .nxa-model-search-toggle { display:none; }",
            ".nxa-model-search-zone .nxa-search-bar { flex:1 1 auto; min-width:0; padding:0; border-bottom:0; background:transparent; gap:0; }",
            ".nxa-model-search-zone .nxa-search-bar-icon { left:8px; width:14px; height:14px;",
            ".nxa-provider-menu-heading.search-open .nxa-model-search-zone { animation:nxa-model-search-expand var(--nex-duration-base) ease-out; }",
            "@keyframes nxa-model-search-expand",
            ".nxa-provider-menu-heading.search-open .nxa-model-search-zone { animation:none; }",
            ".nxa-search-bar .nxa-search-bar-input:focus-visible { outline:none; border-color:var(--nex-color-border-hover); }",
            ".nxa-provider-menu-heading { display:flex; align-items:center; gap:var(--nex-space-5); padding:var(--nex-space-8) var(--nex-space-10);",
            "min-height:39px; box-sizing:border-box; font-size:var(--nex-font-size-12);",
            ".nxa-provider-menu-heading-icon { width:14px; height:14px;",
            ".nxa-provider-menu-heading-icon svg { width:14px; height:14px; display:block; }",
            "function modelCapabilities(model)",
            "function modelMetaText(model)",
            "function formatContext(value)",
            "nxa-model-caps",
            "nxa-model-meta",
            "nxa-provider-menu-heading-icon",
            "export function selectionStatus",
            "provider.key_required && !provider.key_present",
            'provider.inventory_state === "degraded"',
            "localOrManaged",
            'provider.lifecycle === "managed"',
            'model.state === "loading"',
            'model.state === "unverified"',
            'model.error || model.state === "failed"',
            'makeElement("span", "nxa-provider-spinner")',
            "nxa-provider-spinner",
            "nxa-selection-spin",
            'providerBadge.dataset.pending = pending ? "true" : "false"',
            'providerBadge.setAttribute("aria-busy", pending ? "true" : "false")',
            "pending: next.pending !== undefined ? Boolean(next.pending) : data.pending",
            "closeMenus",
            "aria-haspopup",
            "aria-expanded",
            "width:min(560px, calc(100vw - 60px)); height:360px; max-height:min(360px, 68vh); overflow:hidden;",
            ".nxa-provider-menu-providers { flex:0 0 214px; width:214px;",
            ".nxa-provider-menu-models { flex:1 1 auto; min-width:0; }",
            '.nxa-model-option { display:grid; gap:var(--nex-space-2); min-height:38px;',
            '.nxa-model-caps { display:inline-flex; align-items:center; gap:var(--nex-space-3);',
            '.nxa-model-meta {',
            'nxa-provider-dot[data-state="active"] { background:var(--nex-color-accent-ok); }',
            'nxa-provider-dot[data-state="waiting"] { background:var(--nex-color-warning); }',
            'nxa-provider-dot[data-state="error"] { background:var(--nex-color-danger); }',
            "prefers-reduced-motion",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source + pack_css)
        for needle in (
            'class="nxa-tabs-bar"',
            'class="nxa-tabs-status"',
            "tabsStatus",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, shell)
        for needle in (
            'from "./selection-bar.js"',
            "createSelectionBar({",
            "selectionStatus",
            "function updateSelectionBar(state, config = null)",
            "updateSelectionBar(state, config);",
            "state.selectionBarDisabled = configDisabled;",
            "updateSelectionBar(state);",
            "shell.tabsStatus?.appendChild(selectionBar.root)",
            "state.selectionBar = selectionBar",
            "selectionBar.dispose()",
            ".nxa-config[hidden] { display:none; }",
            "onSelectProviderModel: selection => applySelectionBarConfig",
            "onSelectThinking: value => applySelectionBarConfig",
            "function applySelectionBarConfig",
            "handleSelectorChange(state, isThinkingOnly ? \"thinking\" : \"pair\", changes);",
            "kind === \"model\" || kind === \"pair\"",
            "function modelEntryForConfig",
            "state.selectionPending = true;",
            "state.selectionPendingConfig = { ...next };",
            "state.selectionPendingTitle = next.model",
            "const pending = Boolean(state.selectionPending && state.selectionPendingConfig);",
            "state.selectionBarConfig = {",
            "state.chatDraftConfig",
            "isDraft?.()",
            "meta?.draft && state.activeAtelier === \"chat\"",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, index + pack_css)
        chat = (WEB / "ateliers" / "chat.js").read_text(encoding="utf-8")
        self.assertIn("isDraft: () => state.draft", chat)
        self.assertIn("onSessionChange?.(null, { draft: true })", chat)
        self.assertIn('const loadingModel = turn.phase === "loading"', chat)
        self.assertNotIn("Providers / Models", chat)
        self.assertNotIn("nxa-sidebar-mock", chat)
        self.assertNotIn("providerFooterIcon", chat)
        self.assertNotIn("Provider / model (coming soon)", chat)
        self.assertIn("state.settingsFooterIcon = buildFooterIcon(", chat)

    def test_headless_selection_bar_when_playwright_is_available(self):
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
                         f"Selection bar check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Selection bar T01 check OK / wiring OK", result.stdout)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        for path in (MODULE, SHELL, INDEX):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
