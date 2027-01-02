"""PRD-023 T07 tests: UI polling, stop, release and stale error robustness."""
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

WEB = ROOT / "custom_packs" / "nex" / "web"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"


class UiRobustnessTests(unittest.TestCase):
    def test_prompt_poll_retries_then_clears_stuck_turn(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        self.assertIn("pollErrors: 0, releasing: false", source)
        self.assertIn("state.pollErrors += 1;", source)
        self.assertIn("if (state.pollErrors <= 2)", source)
        self.assertIn('api.setStatus("Reconnexion…", true, true);', source)
        self.assertIn("state.pollErrors = 0;\n      state.polling = null;\n      state.turn = null;", source)
        # Terminal poll clears the turn before reloading session.
        self.assertIn("state.polling = null;\n      state.turn = null;\n      api.syncControls();\n      renderMessages(state);", source)

    def test_prompt_stop_uses_response_and_resumes_polling(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        self.assertIn("const turnId = state.turn.turn_id;", source)
        self.assertIn("state.turn = { ...state.turn, ...result };", source)
        self.assertIn("if (!state.polling) state.polling = setTimeout(() => pollTurn(state), 120);", source)
        self.assertIn("if (state.turn?.turn_id === turnId) state.turn = { ...state.turn, status: previous };", source)
        self.assertIn("if (!state.polling) state.polling = setTimeout(() => pollTurn(state), 200);", source)

    def test_release_button_has_inflight_guard_and_clears_stale_state(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        self.assertIn("if (state.releasing) return;", source)
        self.assertIn("state.releasing = true;", source)
        self.assertIn("state.releasing = false;", source)
        self.assertIn("els.releaseBtn.disabled = Boolean(state.releasing", source)
        self.assertIn("if (state.turn && !active) state.turn = null;", source)
        self.assertIn("state.polling = setTimeout(() => state.promptAtelier.pollTurn(), 120);", source)
        self.assertIn("state.notifier?.success(`Local models unloaded:", source)
        self.assertNotIn("Ollama unloaded:", source)
        self.assertNotIn("Unload local Ollama", source)

    def test_stale_error_cleared_on_provider_and_model_change(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        self.assertIn("function clearStaleError(state)", source)
        self.assertIn('if (els.status.classList.contains("error")) setModalStatus(state, "");', source)
        self.assertIn('handleSelectorChange(state, "provider")', source)
        self.assertIn('handleSelectorChange(state, "model")', source)
        handler = source[source.index("async function handleSelectorChange(state, kind, override = null)"):]
        self.assertIn("clearStaleError(state);", handler)

    def test_code_stop_is_robust(self):
        source = CODE.read_text(encoding="utf-8")
        self.assertIn("const previous = state.turn.status;", source)
        self.assertIn("if (state.turn?.turn_id === turnId) state.turn = { ...state.turn, status: previous };", source)
        self.assertIn("if (!state.polling) state.polling = setTimeout(pollTurn, POLL_MS);", source)
        self.assertIn("state.turn = null;\n        renderApproval();\n        renderMessages();", source)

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
