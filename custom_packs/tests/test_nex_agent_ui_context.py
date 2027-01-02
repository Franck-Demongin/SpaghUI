"""PRD-023 T04 tests: read-only context stats display in Prompt and Code UI."""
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

TEST_SCRIPT = Path(__file__).with_name("nex_agent_context_stats.test.mjs")
WEB = ROOT / "custom_packs" / "nex" / "web"
CONTEXT_STATS = WEB / "nex_agent" / "shared" / "context-stats.js"
INDEX = WEB / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"


class ContextStatsUiTests(unittest.TestCase):
    def test_context_stats_helper_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for context stats tests")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(
            result.returncode, 0,
            f"Context stats JS tests failed:\n{result.stdout}\n{result.stderr}",
        )
        self.assertIn("context stats helper tests OK", result.stdout)

    def test_shared_context_stats_helper_is_pure_and_read_only(self):
        source = CONTEXT_STATS.read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", source)
        self.assertNotIn("addEventListener", source)
        self.assertNotIn("<button", source)
        self.assertIn("export function contextStatsLine", source)
        self.assertIn("max par défaut", source)
        self.assertIn("estimé", source)

    def test_prompt_and_code_stats_lines_include_context(self):
        index = PROMPT.read_text(encoding="utf-8") + PROMPT.read_text(encoding="utf-8")
        code = CODE.read_text(encoding="utf-8")
        self.assertIn('from "../shared/context-stats.js"', index)
        self.assertIn('from "../shared/context-stats.js"', code)
        format_src = (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "format.js").read_text(encoding="utf-8")
        for source in (index, code):
            self.assertIn("function statsLine(stats)", source)
            self.assertIn("contextLine: contextStatsLine", source)
            self.assertIn("if (contextLine) parts.push(contextLine);", format_src)
            self.assertNotIn("contextSlider", source)
            self.assertNotIn("setContextWindow", source)

    def test_prompt_live_stats_are_rendered_like_history(self):
        index = PROMPT.read_text(encoding="utf-8") + PROMPT.read_text(encoding="utf-8")
        self.assertIn("const keepStats = segmentIndex === lastLiveContent && state.turn.stats;", index)
        self.assertIn("entry.statsEl.textContent = line;", index)
        self.assertIn("appendMessageNode", index)
        self.assertIn("stats.textContent = statsLine(message.stats);", index)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for syntax checks")
        for path in (CONTEXT_STATS, INDEX, CODE):
            with self.subTest(path=path.name):
                result = subprocess.run(
                    [node, "--check", str(path)], cwd=str(ROOT),
                    capture_output=True, text=True, timeout=30, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
