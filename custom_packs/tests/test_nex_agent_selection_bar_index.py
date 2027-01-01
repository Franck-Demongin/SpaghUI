"""Integration check: drafts keep user provider/model/thinking; loading a session restores its config."""
from __future__ import annotations
import os, shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).with_name("nex_agent_selection_bar_index_check.mjs")


class SelectionBarIndexTests(unittest.TestCase):
    def test_headless_when_playwright_is_available(self):
        node, npm = shutil.which("node"), shutil.which("npm")
        if not node or not npm:
            self.skipTest("Node.js/npm is required")
        global_root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True, timeout=20, check=False).stdout.strip()
        env = dict(os.environ)
        if global_root:
            env["NODE_PATH"] = os.pathsep.join(filter(None, [global_root, env.get("NODE_PATH")]))
        result = subprocess.run([node, "--no-warnings", str(SCRIPT)], cwd=str(ROOT), env=env,
                                capture_output=True, text=True, timeout=60, check=False)
        if result.returncode == 0 and result.stdout.startswith("SKIP:"):
            self.skipTest(result.stdout.strip())
        self.assertEqual(result.returncode, 0, f"Selection bar index check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Selection bar index check OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
