"""PRD-029 T03 tests: active_atelier default and compatibility."""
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

from custom_packs.nex.nex_agent import NODE  # noqa: E402

WEB = ROOT / "custom_packs" / "nex" / "web"
INDEX = WEB / "nex_agent" / "index.js"
HELPER = WEB / "nex_agent" / "shared" / "active-atelier.js"
TEST_SCRIPT = Path(__file__).with_name("nex_agent_active_atelier.test.mjs")


class ActiveAtelierUiTests(unittest.TestCase):
    def test_node_defaults_to_chat_with_chat_first_options(self):
        fields = NODE.describe()["fields"]
        self.assertEqual(fields["active_atelier"]["default"], "chat")
        self.assertEqual(
            list(fields["active_atelier"]["options"]),
            [("chat", "Chat"), ("prompt", "Prompt"), ("code", "Code")],
        )

    def test_ui_normalizes_from_payload_without_overwriting_on_fallback(self):
        source = INDEX.read_text(encoding="utf-8")
        self.assertIn('from "./shared/active-atelier.js"', source)
        self.assertIn("normalizeActiveAtelier", source)
        self.assertIn("export function atelierIds", HELPER.read_text(encoding="utf-8"))
        self.assertNotIn('["prompt", "code"].includes', source)
        self.assertIn("setParams(state, { active_atelier: target })", source)
        self.assertIn('querySelector(`.nxa-pane[data-atelier="${target}"]`)', source)
        self.assertIn("persist = true", source)

    def test_active_atelier_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0,
                         f"Active atelier helper tests failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("active atelier helper tests OK", result.stdout)
        check = subprocess.run([node, "--check", str(HELPER)], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)


if __name__ == "__main__":
    unittest.main()
