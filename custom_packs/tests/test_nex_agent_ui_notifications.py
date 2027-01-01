"""PRD-029 T04 tests: notification service, toasts and notice fallback."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "notifications.js"
CORE = ROOT / "spaghui_app" / "web" / "app.js"
TEST_SCRIPT = Path(__file__).with_name("nex_agent_notifications.test.mjs")


class NotificationUiTests(unittest.TestCase):
    def test_service_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0,
                         f"Notification tests failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("notification service tests OK", result.stdout)
        check = subprocess.run([node, "--check", str(MODULE)], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_dom_adapter_accessibility_and_core_untouched(self):
        source = MODULE.read_text(encoding="utf-8")
        for needle in (
            "NOTIFICATION_LEVELS",
            'element.setAttribute("role", isError ? "alert" : "status")',
            'element.setAttribute("aria-live", isError ? "assertive" : "polite")',
            'close.setAttribute("aria-label", "Dismiss notification")',
            "text.textContent = item.text",
            "windowRef?.notice",
            "autoDismissMs",
            "destroy:",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotIn("innerHTML", source)
        core = CORE.read_text(encoding="utf-8")
        self.assertIn("function notice(text, error = false)", core)


if __name__ == "__main__":
    unittest.main()
