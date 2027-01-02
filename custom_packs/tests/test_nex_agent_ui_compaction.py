"""PRD-024 T06/T01: compaction UI command, marker and display position."""
from __future__ import annotations

import json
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

from custom_packs.nex.nex_agent import context_projection as PROJ  # noqa: E402

WEB = ROOT / "custom_packs" / "nex" / "web"
HELPER = WEB / "nex_agent" / "shared" / "compaction.js"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"
TEST_SCRIPT = Path(__file__).with_name("nex_agent_compaction.test.mjs")


class CompactionUiTests(unittest.TestCase):
    def test_compaction_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for compaction UI tests")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0,
                         f"Compaction JS tests failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("compaction helper tests OK", result.stdout)

    def test_prompt_and_code_intercept_compact_command(self):
        index = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "message-view.js").read_text(encoding="utf-8")
        code = CODE.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "message-view.js").read_text(encoding="utf-8")
        self.assertIn('from "../shared/compaction.js"', index)
        self.assertIn('from "../shared/compaction.js"', code)
        for source in (index, code):
            self.assertIn("parseCompactCommand(text)", source)
            self.assertIn("compactionMarkerText(compaction)", source)
            self.assertIn("nxa-compaction-marker", source)
            self.assertIn("display_index", source)
            self.assertIn("state.compacting", source)
        self.assertIn("promptApi.compact({", index)
        self.assertIn("codeApi.compact({", code)
        self.assertIn("Contexte compacté :", index)
        self.assertIn("Contexte compacté :", code)
        # /compact is intercepted before any normal chat POST.
        index_send = index[index.index("async function sendMessage(state)"):]
        self.assertLess(index_send.index("parseCompactCommand(text)"),
                        index_send.index("promptApi.chat({"))
        code_send = code[code.index("async function send()"):]
        self.assertLess(code_send.index("parseCompactCommand(text)"),
                        code_send.index("codeApi.chat({"))

    def test_history_signatures_include_compactions(self):
        for path in (PROMPT, CODE):
            source = path.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "message-view.js").read_text(encoding="utf-8")
            self.assertIn("state.session?.compactions", source)
            self.assertIn('"cmp", compaction?.id', source)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for syntax checks")
        for path in (HELPER, INDEX, CODE):
            with self.subTest(path=path.name):
                result = subprocess.run(
                    [node, "--check", str(path)], cwd=str(ROOT),
                    capture_output=True, text=True, timeout=30, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


class CompactionDisplayIndexTests(unittest.TestCase):
    def test_display_index_counts_non_tool_messages_before_compaction(self):
        entries = [
            {"id": "e1", "type": "message", "role": "user", "content": "q1"},
            {"id": "e2", "type": "message", "role": "assistant", "content": "a1"},
            {"id": "e3", "type": "message", "role": "user", "content": "q2"},
            {"id": "e4", "type": "message", "role": "tool", "content": "t", "tool_call_id": "c"},
            {"id": "e5", "type": "message", "role": "assistant", "content": "a2"},
            {"id": "cmp", "type": "compaction", "summary": "S", "first_kept_entry_id": "e3",
             "tokens_before": 1000, "tokens_after_est": 300, "reduction": 70.0},
        ]
        compactions = PROJ.derive_compactions(entries)
        self.assertEqual(len(compactions), 1)
        # user(q1), assistant(a1), user(q2), assistant(a2) before compaction = 4 non-tool msgs
        self.assertEqual(compactions[0]["display_index"], 4)
        self.assertEqual(compactions[0]["reduction"], 70.0)


if __name__ == "__main__":
    unittest.main()
