"""Static architecture/dead-code gates for the nexAgent runtime (PRD-041)."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "custom_packs" / "nex" / "nex_agent"
WEB = ROOT / "custom_packs" / "nex" / "web"


class RuntimeStructureTests(unittest.TestCase):
    def test_runtime_is_thin_facade(self):
        runtime = (PKG / "runtime.py").read_text(encoding="utf-8")
        self.assertLessEqual(len(runtime.splitlines()), 700)
        self.assertIn("class AgentRuntime(", runtime)
        self.assertIn("SandboxMixin", runtime)
        self.assertIn("ProviderStateMixin", runtime)
        self.assertIn("ToolsHitlMixin", runtime)
        self.assertIn("SessionOpsMixin", runtime)
        self.assertIn("TurnRunnerMixin", runtime)
        self.assertIn("ProviderLifecycleMixin", runtime)
        self.assertIn("PromptRepairMixin", runtime)
        self.assertNotIn("def _run_turn(", runtime)
        self.assertNotIn("def release(", runtime)
        self.assertNotIn("def edit_user_message(", runtime)

    def test_expected_modules_exist(self):
        for rel in (
            "runtime_support.py", "sandbox.py", "session_ops.py", "turn_runner.py",
            "prompt_repair.py", "providers/state.py", "providers/lifecycle.py",
            "tools/runner.py",
        ):
            self.assertTrue((PKG / rel).is_file(), rel)

    def test_mixins_do_not_import_runtime_facade(self):
        for rel in (
            "sandbox.py", "session_ops.py", "turn_runner.py", "prompt_repair.py",
            "providers/state.py", "providers/lifecycle.py", "tools/runner.py",
        ):
            source = (PKG / rel).read_text(encoding="utf-8")
            self.assertNotRegex(source, r"from \.+(?:runtime)\b import", rel)
            self.assertNotRegex(source, r"^\s*import\s+runtime\b", rel)

    def test_dead_symbols_removed(self):
        for rel in ("runtime.py", "sandbox.py", "session_ops.py", "turn_runner.py",
                    "prompt_repair.py", "routes.py", "images.py",
                    "providers/state.py", "providers/lifecycle.py", "providers/contracts.py",
                    "tools/runner.py"):
            source = (PKG / rel).read_text(encoding="utf-8")
            for symbol in ("_record_step", "_approval_pending", "_request_atelier",
                           "asset_digest", "extract_message"):
                self.assertNotRegex(source, rf"\bdef {re.escape(symbol)}\b", f"{symbol} in {rel}")
        web_shared = (WEB / "nex_agent" / "shared" / "segments.js").read_text(encoding="utf-8")
        registry = (WEB / "nex_agent" / "ateliers" / "registry.js").read_text(encoding="utf-8")
        self.assertNotIn("segmentsSignature", web_shared)
        self.assertNotIn("unregisterAtelier", registry)

    def test_run_turn_is_split_into_steps(self):
        turn_runner = (PKG / "turn_runner.py").read_text(encoding="utf-8")
        for helper in ("_prepare_turn_context", "_maybe_threshold_compact", "_call_provider_step",
                       "_record_step_and_tools", "_execute_tool_batch", "_finalize_turn",
                       "_prepare_start_turn", "_build_turn"):
            self.assertIn(f"def {helper}(", turn_runner)
        lines = turn_runner.splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith("    def _run_turn("))
        end = next((i for i in range(start + 1, len(lines))
                    if re.match(r"    (?:@|def )", lines[i])), len(lines))
        self.assertLessEqual(end - start, 100, "_run_turn must stay a short step orchestrator")


if __name__ == "__main__":
    unittest.main()
