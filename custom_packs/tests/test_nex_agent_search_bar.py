"""PRD-047 T01 tests: shared search bar component."""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "search-bar.js"
SCRIPT = Path(__file__).with_name("nex_agent_search_bar_check.mjs")


class SearchBarComponentTests(unittest.TestCase):
    def test_module_contract(self):
        source = MODULE.read_text(encoding="utf-8")
        for needle in (
            "export function createSearchBar",
            "onInput = null",
            "onClear = null",
            "onEscapeEmpty = null",
            "onIconClick = null",
            "iconLabel = \"Search\"",
            "nxa-search-bar-icon-button",
            "if (onIconClick) icon.addEventListener(\"click\", onIconClickHandler);",
            "if (onIconClick) icon.removeEventListener(\"click\", onIconClickHandler);",
            "debounceMs = 0",
            "cancelTimer()",
            "syncClear()",
            "if (focus && input.isConnected && input.getClientRects().length) input.focus();",
            "input.addEventListener(\"input\", onInputEvent);",
            "input.addEventListener(\"keydown\", onKeydown);",
            "clearButton.addEventListener(\"click\", onClearClick);",
            "dispose: () => {",
            "input.removeEventListener(\"input\", onInputEvent);",
            "input.removeEventListener(\"keydown\", onKeydown);",
            "clearButton.removeEventListener(\"click\", onClearClick);",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)

    def test_headless_search_bar_when_playwright_is_available(self):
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
                         f"Search bar check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Search bar check OK", result.stdout)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run([node, "--check", str(MODULE)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
