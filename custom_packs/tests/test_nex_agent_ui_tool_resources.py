"""PRD-025 revised: model-driven retrieval, no user pin/restore controls."""
from __future__ import annotations

import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

WEB = ROOT / "custom_packs" / "nex" / "web"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"


class ToolResourceUiTests(unittest.TestCase):
    def test_no_user_pin_or_restore_controls(self):
        index = INDEX.read_text(encoding="utf-8") + PROMPT.read_text(encoding="utf-8")
        code = CODE.read_text(encoding="utf-8")
        for source in (index, code):
            self.assertNotIn("session/resources/pin", source)
            self.assertNotIn("session/resources/restore", source)
            self.assertNotIn("nxa-pinned-resources", source)
            self.assertNotIn("Épingler", source)
            self.assertNotIn("Réinjecter", source)
        # Internal tool messages are not rendered as assistant cards in either atelier.
        self.assertIn('if (message?.role === "tool") continue;', index)
        self.assertIn('if (!message || message.role === "tool") continue;', code)
        self.assertIn('phase === "tool"', index + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "format.js").read_text(encoding="utf-8"))

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for syntax checks")
        for path in (INDEX, CODE):
            with self.subTest(path=path.name):
                result = subprocess.run(
                    [node, "--check", str(path)], cwd=str(ROOT),
                    capture_output=True, text=True, timeout=30, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
