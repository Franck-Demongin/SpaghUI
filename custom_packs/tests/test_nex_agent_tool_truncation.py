"""PRD-024 T04: source-tool truncation with marker and full output file."""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import context as CTX  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    ChatStats,
    StreamEvent,
    load_providers_config,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402
from custom_packs.nex.nex_agent.tools import FilesystemTools  # noqa: E402
from custom_packs.nex.nex_agent.tools import truncation as TR  # noqa: E402
from custom_packs.nex.nex_agent.tools.registry import ToolRegistry, ToolSpec  # noqa: E402


class TruncationHelperTests(unittest.TestCase):
    def test_small_output_unchanged_large_saved_with_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(TR.truncate_tool_result("short", project_root=root,
                                                     max_chars=100), "short")
            full = "A" * 500
            result = TR.truncate_tool_result(full, tool_name="read_text_file",
                                             project_root=root, max_chars=100)
            self.assertTrue(result.startswith("A" * 100))
            self.assertIn("[... 400 chars omitted", result)
            self.assertIn("full output saved to data/nex_agent/tool_outputs/", result)
            rel = result.split("full output saved to ", 1)[1].split(" ", 1)[0]
            saved = root / rel
            self.assertTrue(saved.is_file())
            self.assertEqual(saved.read_text(encoding="utf-8"), full)
            # Saved output stays readable by the read tool (outside blacklist).
            tools = FilesystemTools(root)
            read_back = tools.read_text_file({"path": rel, "max_lines": 500})
            self.assertIn("A" * 100, read_back)

    def test_save_failure_graceful_marker(self):
        result = TR.truncate_tool_result("B" * 500, project_root=None, max_chars=100)
        self.assertTrue(result.startswith("B" * 100))
        self.assertIn("could not be saved", result)
        self.assertIn("[... 400 chars omitted", result)

    def test_cleanup_bounds_count_and_age(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            folder_out = root / CTX.TOOL_OUTPUT_SAVE_DIR
            folder_out.mkdir(parents=True)
            old = folder_out / "tool_old.txt"
            old.write_text("old", encoding="utf-8")
            old_time = time.time() - CTX.TOOL_OUTPUT_MAX_AGE_S - 100
            os.utime(old, (old_time, old_time))
            for index in range(CTX.TOOL_OUTPUT_MAX_FILES + 5):
                path = folder_out / f"tool_{index:04d}.txt"
                path.write_text(str(index), encoding="utf-8")
                os.utime(path, (time.time() - index, time.time() - index))
            TR.cleanup_tool_outputs(root)
            remaining = list(folder_out.glob("tool_*.txt"))
            self.assertFalse(old.exists())
            self.assertEqual(len(remaining), CTX.TOOL_OUTPUT_MAX_FILES)


class RegistryTruncationTests(unittest.TestCase):
    def test_registry_execute_truncates_and_saves(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            registry = ToolRegistry([
                ToolSpec("echo_long", "long output", {"type": "object"},
                         lambda args: "Z" * 5000),
            ], project_root=root)
            # window 1024 -> inline cap min 2000 chars
            result = registry.execute("echo_long", {}, window=1024)
            self.assertLessEqual(len(result), 2000 + 300)
            self.assertIn("[... 3000 chars omitted", result)
            self.assertIn("data/nex_agent/tool_outputs/", result)
            files = list((root / CTX.TOOL_OUTPUT_SAVE_DIR).glob("tool_*.txt"))
            self.assertEqual(len(files), 1)
            self.assertEqual(len(files[0].read_text(encoding="utf-8")), 5000)
            # Default window 32768 -> cap ~13104 chars (no truncation here).
            registry2 = ToolRegistry([
                ToolSpec("echo_mid", "mid output", {"type": "object"},
                         lambda args: "Y" * 5000),
            ], project_root=root)
            self.assertEqual(registry2.execute("echo_mid", {}), "Y" * 5000)


class _FakeRuntime:
    def stop(self):
        pass


class _ToolFactory:
    def __init__(self, catalog):
        self.catalog = catalog
        self.calls = 0

    def token_present(self, provider_id):
        return True

    def resolve(self, *, provider=None, model=None):
        pid = provider or self.catalog.default
        spec = self.catalog.get(pid)
        return pid, (model or "").strip() or spec.default_model or ""

    def build_session(self, handle, *, provider=None, model=None, system_prompt=None,
                      max_history=20, thinking=None, max_tokens=None, tools=None, **kwargs):
        pid, mid = self.resolve(provider=provider, model=model)
        spec = self.catalog.get(pid)
        chat = ChatSession(url=spec.chat_url, model=mid, system_prompt=system_prompt,
                           max_history=max_history, thinking=thinking, max_tokens=max_tokens)
        chat.tools = list(tools or [])
        return chat

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        pass

    def resolve_context_capacity(self, provider_id, model_id):
        return {"window": 32768, "architecture_context": 32768,
                "provider_context": None, "source": "config"}

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls += 1
            if self.calls == 1:
                call = {"id": "call_1", "type": "function",
                        "function": {"name": "read_text_file",
                                     "arguments": '{"path":"data/big.txt"}'}}
                chat_session.last_tool_calls = [call]
                chat_session.last_finish_reason = "tool_calls"
                chat_session.last_stats = ChatStats(prompt_tokens=120, completion_tokens=5, total_s=0.1)
                yield StreamEvent("tool_call", call["function"]["arguments"], name="read_text_file")
            else:
                chat_session.last_tool_calls = []
                chat_session.last_finish_reason = "stop"
                chat_session.last_stats = ChatStats(prompt_tokens=300, completion_tokens=5, total_s=0.1)
                yield StreamEvent("content", "done")
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


class RuntimeToolTruncationTests(unittest.TestCase):
    def test_code_turn_tool_result_truncated_and_saved(self):
        settings = ('[providers]\ndefault="ollama"\n[providers.ollama]\n'
                    'kind="ollama-native"\ndefault_model="m"\n')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "settings.toml"
            path.write_text(settings, encoding="utf-8")
            (root / "data").mkdir()
            # 200 lines of 150 chars (~30k chars) exceed the 32k-window inline cap.
            big = "\n".join(f"{i:03d} " + ("L" * 146) for i in range(200))
            (root / "data" / "big.txt").write_text(big, encoding="utf-8")
            catalog = load_providers_config(path)
            factory = _ToolFactory(catalog)
            store = SessionStore(root / "sessions")
            rt = AgentRuntime(store, project_root=root, env={},
                              settings_path_fn=lambda: path)
            rt.factory = lambda: factory
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "lis big.txt", atelier="code")
            for _ in range(500):
                state = rt.turn_state(started["turn_id"], "code")
                if state["status"] in {"completed", "error", "stopped"}:
                    break
                time.sleep(0.004)
            self.assertEqual(state["status"], "completed", state.get("error"))
            tool_event = state["tool_events"][0]
            result = tool_event["result"]
            self.assertIn("chars omitted", result)
            self.assertIn("data/nex_agent/tool_outputs/", result)
            rel = result.split("full output saved to ", 1)[1].split(" ", 1)[0]
            saved = root / rel
            self.assertTrue(saved.is_file())
            expected_full = FilesystemTools(root).read_text_file(
                {"path": "data/big.txt", "max_lines": 500}
            )
            self.assertEqual(saved.read_text(encoding="utf-8"), expected_full)
            session = rt.get_session(started["session_id"], "code")
            tool_msg = [m for m in session["messages"] if m["role"] == "tool"][-1]
            self.assertIn("full output saved to", tool_msg["content"])


if __name__ == "__main__":
    unittest.main()
