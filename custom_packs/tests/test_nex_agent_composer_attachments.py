"""PRD-044 T01 tests: single-picker classification helper and Chat wiring."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST_SCRIPT = Path(__file__).with_name("nex_agent_composer_attachments.test.mjs")
MODULE = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "composer-attachments.js"


class ComposerAttachmentHelperTests(unittest.TestCase):
    def test_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0,
                         f"Composer attachment tests failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("composer attachments helper tests OK", result.stdout)
        check = subprocess.run([node, "--check", str(MODULE)], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_module_is_shared_nex_agent_only_and_no_literal_colors(self):
        source = MODULE.read_text(encoding="utf-8")
        for needle in (
            "MAX_ATTACHMENTS = 4",
            "IMAGE_TYPES",
            "IMAGE_EXTENSIONS",
            "TEXT_EXTENSIONS",
            "ATTACHMENT_ACCEPT",
            "classifyAttachmentFile",
            "classifyAttachmentFiles",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotRegex(source, r"#[0-9a-fA-F]{3,8}\b|rgba?\(")


if __name__ == "__main__":
    unittest.main()
