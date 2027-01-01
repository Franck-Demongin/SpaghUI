"""PRD-031 T03 tests: deferred Chat session lifecycle (local draft -> first message)."""
from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHAT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "chat.js"
SCRIPT = Path(__file__).with_name("nex_agent_chat_draft_check.mjs")


class ChatDraftLifecycleTests(unittest.TestCase):
    def test_draft_lifecycle_source_contract(self):
        source = CHAT.read_text(encoding="utf-8")
        for needle in (
            "function titleFromMessage(text, maxChars = 60)",
            'return normalized.slice(0, maxChars - 1).trimEnd() + "…";',
            'return normalized or "New session".replace',
            "state.draft = true;",
            "const wasDraft = !state.sessionId;",
            "let createdSessionId = \"\";",
            "await ensureSession(text);",
            "createdSessionId = session.id;",
            "state.sessionId = \"\";",
            "state.session = null;",
            "setActiveSession(nodeId, \"chat\", \"\");",
            "if (state.draft) return;",
            "if (!state.draft && !state.sessionId && state.sessions.length) {",
            "await postJSON(\"/api/nex_agent/chat/session/delete\", { session_id: createdSessionId })",
            "state.draft = false;",
            "async function createSession(title = \"\")",
            "title,",
        ):
            if needle == 'return normalized or "New session".replace':
                # normalized empty fallback is checked via explicit line below
                self.assertIn('if (!normalized) return "New session";', source)
                continue
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        # New session handler must not call createSession/backend synchronously.
        new_block = source.split("async function newSession()", 1)[1].split("async function deleteSession", 1)[0]
        self.assertNotIn("createSession(", new_block)
        self.assertNotIn("postJSON(", new_block)

    def test_headless_draft_lifecycle_when_playwright_is_available(self):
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
                         f"Chat draft lifecycle check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat draft lifecycle check OK", result.stdout)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        result = subprocess.run([node, "--check", str(CHAT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
