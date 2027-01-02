"""Chat footer spinner stays visible while the local model loads."""
from __future__ import annotations
import os, shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "chat.js"
SCRIPT = Path(__file__).with_name("nex_agent_chat_loading_spinner_check.mjs")


class ChatLoadingSpinnerTests(unittest.TestCase):
    def test_poll_sets_busy_only_while_loading_model(self):
        source = CHAT.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "format.js").read_text(encoding="utf-8")
        self.assertIn('const loadingModel = turn.phase === "loading" || turn.phase === "prefill"', source)
        self.assertIn('|| turn.compaction?.status === "running" || turn.status === "stopping";', source)
        self.assertIn('setFlowStatus(turnStatusText(turn, getConfig?.().local), loadingModel,', source)
        self.assertIn('startingServer: "Starting server…"', source)
        self.assertIn('loadingModel: "Loading model…"', source)
        self.assertIn('prefill: "Prefill…"', source)
        self.assertIn('const stage = String(turn.load_stage || "");', source)

    def test_headless_spinner_when_playwright_is_available(self):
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
        self.assertEqual(result.returncode, 0, f"Chat loading spinner check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat loading spinner check OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
