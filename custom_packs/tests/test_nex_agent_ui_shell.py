"""PRD-029 T07 tests: shared modal shell and frontend atelier registry."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
INDEX = WEB / "index.js"
SHELL = WEB / "shell.js"
REGISTRY = WEB / "ateliers" / "registry.js"


class ShellAndRegistryTests(unittest.TestCase):
    def test_shell_owns_modal_chrome_and_dynamic_tabs(self):
        shell = SHELL.read_text(encoding="utf-8")
        for needle in (
            "export function createModalShell()",
            'class="nxa-panel"',
            'class="nxa-head"',
            'class="nxa-version" hidden',
            "const version = backdrop.querySelector(\".nxa-version\");",
            '<div class="nxa-config" hidden>',
            'class="nxa-tabs-bar"',
            'class="nxa-tabs"',
            'class="nxa-tabs-status"',
            "tabsStatus",
            "paneHost",
            "nxa-busy-backdrop",
            "export function renderShellTabs(host, ateliers, activeId",
            "button.dataset.atelier = String(item.id)",
            'button.setAttribute("role", "tab")',
            'button.setAttribute("aria-selected"',
            "textContent = String(item.label || item.id)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, shell)
        self.assertNotIn("if (atelier", shell)
        self.assertNotIn("atelier ===", shell)
        self.assertNotIn("innerHTML", shell.split("renderShellTabs")[1])

    def test_registry_contract_and_slots(self):
        registry = REGISTRY.read_text(encoding="utf-8")
        for needle in (
            "export const ATELIER_SLOTS",
            '"toolbar"', '"sidebar-extra"', '"message-extensions"',
            '"composer-extra"', '"actions"',
            "export function registerAtelier",
            "export function getAtelierModule",
            "export function listAtelierModules",
            "Unknown atelier slot",
            "mount(container, api)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, registry)

    def test_index_uses_shell_registry_and_legacy_facades(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED
        for needle in (
            'from "./shell.js"',
            'from "./ateliers/registry.js"',
            "createModalShell()",
            "renderShellTabs",
            "registerAtelier({",
            "legacy: true",
            "const selectionBar = createSelectionBar({",
            "shell.tabsStatus?.appendChild(selectionBar.root);",
            "state.selectionBar = selectionBar;",
            "state.modal = { backdrop, els, shell, selectionBar };",
            'getAtelierModule("code")',
            'getAtelierModule("chat")',
            "syncModalTabs(state)",
            "updateVersion(state)",
            "state.providers?.version",
            "shell.paneHost.append(promptPane, codePane)",
            "shell.paneHost.append(chatPane)",
            "activeAtelierSession",
            "paintConfigFromActive(state)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)

    def test_pane_host_sizes_panes_and_keeps_their_scroll(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        self.assertIn(
            ".nxa-pane-host { position:relative; display:flex; flex-direction:column; flex:1 1 auto; min-height:0; min-width:0; overflow:hidden; }",
            source,
        )
        self.assertIn(
            ".nxa-pane { display:flex; flex-direction:column; flex:1; min-height:0; min-width:0; }",
            source,
        )

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        for path in (INDEX, SHELL, REGISTRY):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
