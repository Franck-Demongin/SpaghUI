"""PRD-024 T03: runtime auto/manual/overflow compaction and audit."""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent import compaction as C  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatError,
    ChatMessage,
    ChatSession,
    ChatStats,
    StreamEvent,
    load_providers_config,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "m"
"""


def _msg(mid, role, content, **extra):
    return {"id": mid, "type": "message", "role": role, "content": content, **extra}


class _FakeRuntime:
    def stop(self):
        pass


class _CompactionFactory:
    def __init__(self, catalog, *, window=1500, script=None):
        self.catalog = catalog
        self.window = window
        self.script = list(script or [("content", "final answer")])
        self.provider_calls = []
        self.call_index = 0
        self.seen_max_history = None
        self.tools_seen = []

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
        self.seen_max_history = max_history
        chat = ChatSession(url=spec.chat_url, model=mid, system_prompt=system_prompt,
                           max_history=max_history, thinking=thinking, max_tokens=max_tokens)
        chat.tools = list(tools or [])
        return chat

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        pass

    def resolve_context_capacity(self, provider_id, model_id):
        return {"window": self.window, "architecture_context": None,
                "provider_context": self.window, "source": "config"}

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.call_index += 1
            self.provider_calls.append({
                "message": message,
                "history": [
                    {"role": m.role, "content": m.content,
                     "tool_calls": m.tool_calls, "tool_call_id": m.tool_call_id}
                    for m in chat_session.history
                ],
                "tools": list(chat_session.tools),
            })
            action = self.script[min(self.call_index - 1, len(self.script) - 1)]
            kind = action[0]
            if kind == "error":
                raise ChatError(action[1])
            if kind == "length":
                chat_session.last_finish_reason = "length"
                chat_session.last_tool_calls = []
                chat_session.last_stats = ChatStats(prompt_tokens=100, completion_tokens=5, total_s=0.1)
                yield StreamEvent("content", "partial")
                return
            if kind == "tool":
                name, args, result_event = action[1], action[2], action[3]
                chat_session.last_tool_calls = [result_event]
                chat_session.last_finish_reason = "tool_calls"
                chat_session.last_stats = ChatStats(
                    prompt_tokens=action[4] if len(action) > 4 else 100,
                    completion_tokens=5, total_s=0.1,
                )
                yield StreamEvent("tool_call", json.dumps(args), name=name)
                return
            chat_session.last_tool_calls = []
            chat_session.last_finish_reason = "stop"
            chat_session.last_stats = ChatStats(
                prompt_tokens=action[2] if len(action) > 2 else 200,
                completion_tokens=4, total_s=0.1,
            )
            yield StreamEvent("content", action[1])
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


def _setup(folder: Path, *, window=1500, script=None, compaction_caller=None):
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    (folder / "data").mkdir(exist_ok=True)
    (folder / "data" / "notes.txt").write_text("hello notes\n", encoding="utf-8")
    catalog = load_providers_config(path)
    factory = _CompactionFactory(catalog, window=window, script=script)
    store = SessionStore(folder / "sessions")
    rt = AgentRuntime(store, project_root=folder, env={},
                      settings_path_fn=lambda: path, compaction_caller=compaction_caller)
    rt.factory = lambda: factory
    return rt, factory, store


def _wait(rt, turn_id, atelier="prompt"):
    for _ in range(500):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] in {"completed", "error", "stopped"}:
            return state
        time.sleep(0.004)
    raise AssertionError(f"turn stayed {state['status']}")


def _caller(calls, summary="## Goal\nCompacted summary"):
    def caller(messages, *, max_tokens):
        calls.append({"messages": messages, "max_tokens": max_tokens})
        return {"text": summary, "stop_reason": "stop",
                "usage": {"prompt_tokens": 30, "completion_tokens": 12}}
    return caller


class AutoCompactionTests(unittest.TestCase):
    def _seed_session(self, rt, atelier="prompt"):
        record = rt.new_session(provider="ollama", model="m", atelier=atelier)
        store = rt.store
        for role, idx in (("user", 1), ("assistant", 2), ("user", 3), ("assistant", 4)):
            store.append_message(record, role, f"{role}-{idx} " + ("x" * 1600))
        store.save(record)
        return record

    def test_auto_threshold_compacts_before_provider_call(self):
        calls = []
        with tempfile.TemporaryDirectory() as folder:
            rt, factory, _ = _setup(Path(folder), window=1500, compaction_caller=_caller(calls))
            record = self._seed_session(rt)
            started = rt.start_turn(record["id"], "nouvelle demande", atelier="prompt")
            state = _wait(rt, started["turn_id"], "prompt")
            self.assertEqual(state["status"], "completed")
            self.assertTrue(calls, "compaction caller was not invoked")
            self.assertEqual(state["compaction"]["status"], "done")
            self.assertEqual(state["compaction"]["reason"], "threshold")
            self.assertGreater(state["compaction"]["tokens_before"], state["compaction"]["tokens_after_est"])
            # Provider request history now starts from the compacted summary.
            first_history = factory.provider_calls[0]["history"]
            self.assertTrue(any("Compacted summary" in str(m.get("content") or "")
                                for m in first_history))
            session = rt.get_session(record["id"])
            self.assertEqual(len(session["compactions"]), 1)
            comp = session["compactions"][0]
            self.assertEqual(comp["reason"], "threshold")
            # Split-turn compaction merges two summary calls -> combined usage.
            self.assertEqual(comp["usage"], {"prompt_tokens": 60, "completion_tokens": 24})
            self.assertTrue(any(e.get("kind") == "compaction" and e.get("reason") == "threshold"
                                for e in session["audit"]))
            # Raw entries stay intact (old + new + compaction entry).
            self.assertGreaterEqual(len(session["entries"]), 6)

    def test_auto_compaction_between_tool_batches_in_code_turn(self):
        calls = []
        script = [
            ("tool", "list_directory", {"path": "data"},
             {"id": "call_1", "type": "function",
              "function": {"name": "list_directory", "arguments": '{"path":"data"}'}}, 1000),
            ("content", "done after tool", 120),
        ]
        with tempfile.TemporaryDirectory() as folder:
            rt, factory, _ = _setup(Path(folder), window=500, script=script,
                                    compaction_caller=_caller(calls))
            record = rt.new_session(provider="ollama", model="m", atelier="code")
            self.rt_ctx = record
            # Make the tool result/message big enough to exceed threshold after step 0.
            started = rt.start_turn(record["id"], "lis le dossier " + ("z" * 1200), atelier="code")
            state = _wait(rt, started["turn_id"], "code")
            self.assertEqual(state["status"], "completed", state.get("error"))
            self.assertTrue(calls, "compaction between tool rounds did not run")
            self.assertEqual(len(state["stats"]["calls"]), 2)
            session = rt.get_session(record["id"], "code")
            self.assertGreaterEqual(len(session["compactions"]), 1)
            self.assertTrue(all(m.get("prompt_tokens_source") == "provider"
                                for m in state["stats"]["calls"]))

    def test_auto_compaction_failure_is_clean_and_provider_continues(self):
        def failing_caller(messages, *, max_tokens):
            raise C.CompactionError("summary provider unavailable")
        with tempfile.TemporaryDirectory() as folder:
            rt, factory, _ = _setup(Path(folder), window=1500,
                                    compaction_caller=failing_caller)
            record = self._seed_session(rt)
            started = rt.start_turn(record["id"], "demande", atelier="prompt")
            state = _wait(rt, started["turn_id"], "prompt")
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["compaction"]["status"], "failed")
            session = rt.get_session(record["id"])
            self.assertEqual(session["compactions"], [])
            self.assertTrue(any(e.get("kind") == "compaction" and e.get("status") == "failed"
                                for e in session["audit"]))


class OverflowRecoveryTests(unittest.TestCase):
    def test_overflow_error_compacts_and_retries_once(self):
        calls = []
        script = [
            ("error", "context_length_exceeded: prompt is too long"),
            ("content", "recovered answer", 150),
        ]
        with tempfile.TemporaryDirectory() as folder:
            rt, factory, _ = _setup(Path(folder), window=32768, script=script,
                                    compaction_caller=_caller(calls))
            record = rt.new_session(provider="ollama", model="m", atelier="prompt")
            store = rt.store
            store.append_message(record, "user", "old question " + "q" * 800)
            store.append_message(record, "assistant", "old answer " + "a" * 800)
            store.save(record)
            started = rt.start_turn(record["id"], "new question", atelier="prompt")
            state = _wait(rt, started["turn_id"], "prompt")
            self.assertEqual(state["status"], "completed", state.get("error"))
            self.assertEqual(factory.call_index, 2)
            self.assertTrue(calls)
            session = rt.get_session(record["id"], "prompt")
            self.assertEqual(len(session["compactions"]), 1)
            self.assertEqual(session["compactions"][0]["reason"], "overflow")
            self.assertIn("recovered answer", state["content"])

    def test_length_stop_triggers_one_overflow_retry(self):
        calls = []
        script = [("length",), ("content", "after length", 150)]
        with tempfile.TemporaryDirectory() as folder:
            rt, factory, _ = _setup(Path(folder), window=32768, script=script,
                                    compaction_caller=_caller(calls))
            record = rt.new_session(provider="ollama", model="m", atelier="prompt")
            store = rt.store
            store.append_message(record, "user", "old question " + "q" * 800)
            store.append_message(record, "assistant", "old answer " + "a" * 800)
            store.save(record)
            started = rt.start_turn(record["id"], "new question", atelier="prompt")
            state = _wait(rt, started["turn_id"], "prompt")
            self.assertEqual(state["status"], "completed", state.get("error"))
            self.assertEqual(factory.call_index, 2)
            self.assertEqual(state["content"], "after length")
            self.assertEqual(len(rt.get_session(record["id"], "prompt")["compactions"]), 1)

    def test_second_overflow_error_fails_without_second_compaction(self):
        calls = []
        script = [
            ("error", "context_length_exceeded"),
            ("error", "context_length_exceeded"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            rt, factory, _ = _setup(Path(folder), window=32768, script=script,
                                    compaction_caller=_caller(calls))
            record = rt.new_session(provider="ollama", model="m", atelier="prompt")
            store = rt.store
            store.append_message(record, "user", "old question " + "q" * 800)
            store.append_message(record, "assistant", "old answer " + "a" * 800)
            store.save(record)
            started = rt.start_turn(record["id"], "new question", atelier="prompt")
            state = _wait(rt, started["turn_id"], "prompt")
            self.assertEqual(state["status"], "error")
            self.assertEqual(factory.call_index, 2)
            self.assertEqual(len(rt.get_session(record["id"], "prompt")["compactions"]), 1)


class ManualCompactionRouteTests(unittest.TestCase):
    def _call(self, path, body):
        found = routes_module.ROUTES.match("POST", path)
        self.assertIsNotNone(found)
        callback, info = found
        request = Request(path, json.dumps(body).encode("utf-8"), info, headers={})
        result = callback(request)
        if asyncio.iscoroutine(result):
            result = asyncio.run(result)
        return result.status, json.loads(result.body.decode("utf-8"))

    def test_manual_compact_route_and_active_turn_refusal(self):
        calls = []
        with tempfile.TemporaryDirectory() as folder:
            rt, factory, store = _setup(Path(folder), window=32768,
                                        compaction_caller=_caller(calls, "## Goal\nManual summary"))
            record = rt.new_session(provider="ollama", model="m", atelier="code")
            store.append_message(record, "user", "question " + "q" * 800)
            store.append_message(record, "assistant", "answer " + "a" * 800)
            store.append_message(record, "user", "question2 " + "q" * 800)
            store.append_message(record, "assistant", "answer2 " + "a" * 800)
            store.save(record)
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, payload = self._call("/api/nex_agent/code/compact", {
                    "session_id": record["id"], "instructions": "focus on files",
                })
            self.assertEqual(status, 200)
            self.assertTrue(payload["ok"])
            self.assertGreater(payload["tokens_before"], payload["tokens_after_est"])
            self.assertGreater(payload["reduction"], 0)
            self.assertIn("Manual summary",
                          rt.get_session(record["id"], "code")["compactions"][0]["summary"])
            self.assertIn("Additional focus: focus on files", calls[0]["messages"][1]["content"])
            # Nothing left to compact in that window -> explicit error, no crash.
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, again = self._call("/api/nex_agent/code/compact", {"session_id": record["id"]})
            self.assertEqual(status, 400)
            self.assertIn("Nothing to compact", again["error"])
            # Active turn refusal.
            rt._turns["t_active"] = {"session_id": record["id"], "atelier": "code",
                                     "status": "running", "updated_at": time.time()}
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, active = self._call("/api/nex_agent/code/compact", {"session_id": record["id"]})
            self.assertEqual(status, 400)
            self.assertIn("active", active["error"])


if __name__ == "__main__":
    unittest.main()
