"""PRD-029 T08 tests: shared atelier template and slots."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "atelier-template.js"
TEST_SCRIPT = Path(__file__).with_name("nex_agent_atelier_template.test.mjs")


class AtelierTemplateTests(unittest.TestCase):
    def test_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0,
                         f"Template helper tests failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("atelier template helper tests OK", result.stdout)
        check = subprocess.run([node, "--check", str(MODULE)], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_template_zones_slots_and_safety(self):
        source = MODULE.read_text(encoding="utf-8")
        for needle in (
            "export function atelierZones",
            "export function createSlotRegistry",
            "export function createAtelierTemplate",
            "ATELIER_SLOT_NAMES",
            'zones.sidebar ?',
            'zones.attachments',
            "nxa-atelier-sidebar",
            "nxa-sidebar-toggle",
            "nxa-atelier-sidebar-footer",
            "nxa-atelier-messages",
            "nxa-atelier-composer",
            "nxa-composer-field",
            "nxa-atelier-attachments",
            "nxa-slot-composer-extra",
            "nxa-atelier-status",
            "slots.attachHost(slot, host)",
            "role=\"status\"",
            "aria-expanded",
            "textContent",
            "createAutoScrollController",
            "dispose: () =>",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotIn("innerHTML = message", source)
        self.assertNotIn("innerHTML = content", source)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run([node, "--check", str(MODULE)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
