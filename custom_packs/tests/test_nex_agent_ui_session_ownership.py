"""PRD-026 T02 tests: node data boundary and UI session ownership."""
from __future__ import annotations

import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import NODE  # noqa: E402

WEB = ROOT / "custom_packs" / "nex" / "web"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"
STATE = WEB / "nex_agent" / "shared" / "session-state.js"
SESSION_TURN = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "session-turn.js"
TEST_SCRIPT = Path(__file__).with_name("nex_agent_session_state.test.mjs")


class SessionOwnershipUiTests(unittest.TestCase):
    def test_node_fields_are_workflow_data_only(self):
        fields = NODE.describe()["fields"]
        self.assertEqual(set(fields), {"prompt", "source_prompt", "instructions", "active_atelier"})
        self.assertEqual(fields["active_atelier"]["default"], "chat")
        self.assertEqual(
            list(fields["active_atelier"]["options"]),
            [("chat", "Chat"), ("prompt", "Prompt"), ("code", "Code")],
        )

    def test_session_state_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for session state tests")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0,
                         f"Session state JS tests failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("session state helper tests OK", result.stdout)

    def test_prompt_ui_projects_session_config_and_updates_it_immediately(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8") + SESSION_TURN.read_text(encoding="utf-8")
        for needle in (
            'from "./shared/session-state.js"',
            'getActiveSession(nodeId, "prompt")',
            'active_atelier',
            'setActiveSession(state.nodeId, "prompt"',
            'createSessionApi("prompt")',
            '/api/nex_agent/${atelier}/session/config',
            '/api/nex_agent/${atelier}/session/new',
            '/api/nex_agent/${atelier}/sessions',
            '/api/nex_agent/${atelier}/session?id=',
            '/api/nex_agent/${atelier}/chat',
            '/api/nex_agent/${atelier}/compact',
            '/api/nex_agent/${atelier}/stop',
            '/api/nex_agent/${atelier}/poll?turn_id=',
            "function configFromSession(state, session)",
            "function defaultsForProvider(state",
            "function paintConfigFromActive(state)",
            "function handleSelectorChange(state, kind, override = null)",
            "state.configBusy = true;",
            "paintConfig(state, before);",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertIn('setParams(state, { active_atelier: target })', source)
        for forbidden in (
            'setParams(state, { provider',
            'setParams(state, { model',
            'setParams(state, { thinking',
            'setParams(state, { prompt_profile',
            'setParams(state, { session_id',
            "state.params.session_id",
            "state.params.provider",
            "state.params.model",
            "state.params.thinking",
            "state.params.prompt_profile",
            "getActiveAtelier",
            "setActiveAtelier",
            "spaghui.nex-agent.atelier.",
            '"/api/nex_agent/chat"',
            '"/api/nex_agent/sessions"',
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)
        chat_start = source.index('await promptApi.chat({')
        chat_block = source[chat_start:chat_start + 260]
        self.assertIn("session_id: session.id", chat_block)
        self.assertNotIn("provider", chat_block)
        self.assertNotIn("model", chat_block)
        self.assertNotIn("thinking", chat_block)
        self.assertNotIn("prompt_profile", chat_block)

    def test_code_ui_uses_atelier_session_ownership(self):
        source = CODE.read_text(encoding="utf-8") + SESSION_TURN.read_text(encoding="utf-8")
        for needle in (
            'from "../shared/session-state.js"',
            'getActiveSession(nodeId, "code")',
            'setActiveSession(nodeId, "code"',
            'createSessionApi("code")',
            '/api/nex_agent/${atelier}/session/config',
            "async function updateConfig(config)",
            "onSessionChange?.",
            "onBusyChange?.",
            "getSession() { return state.session; }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        for forbidden in (
            "STORAGE_PREFIX",
            "storageGet(",
            "storageSet(",
            "state.params",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)
        chat_start = source.index('await codeApi.chat({')
        chat_block = source[chat_start:chat_start + 260]
        self.assertIn("session_id: session.id", chat_block)
        self.assertNotIn("provider", chat_block)
        self.assertNotIn("model", chat_block)
        self.assertNotIn("thinking", chat_block)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for syntax checks")
        for path in (STATE, INDEX, CODE):
            with self.subTest(path=path.name):
                result = subprocess.run(
                    [node, "--check", str(path)], cwd=str(ROOT),
                    capture_output=True, text=True, timeout=30, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
