"""PRD-017 T02 tests: file tools, blacklist, tool loop, HITL and audit."""
import asyncio
import json
import sys
import tempfile
import threading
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
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    InventoryResult,
    ModelDescriptor,
    StreamEvent,
    load_providers_config,
    resolve_capabilities,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402
from custom_packs.nex.nex_agent.tools import (  # noqa: E402
    FilesystemTools,
    ToolError,
    build_filesystem_registry,
)

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
"""


class FakeRuntime:
    def stop(self):
        pass


def _catalog(folder: Path):
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    return load_providers_config(path)


class ScriptedFactory:
    """Provider stub that scripts tool calls (one tool round then a final answer)."""

    def __init__(self, catalog, *, call_for=None, always_call=False):
        self.catalog = catalog
        self.call_for = call_for
        self.always_call = always_call

    def token_present(self, provider_id):
        return True

    def inventory_models(self, provider_id):
        spec = self.catalog.get(provider_id)
        model = spec.default_model or "m"
        caps = resolve_capabilities(spec, model)
        return InventoryResult([ModelDescriptor(
            id=model, name=model, capabilities=caps,
            thinking=caps.thinking or __import__(
                "custom_packs.nex.nex_agent.providers", fromlist=["ThinkingSpec"]
            ).ThinkingSpec(),
            local=False, eligible_agent=True,
        )])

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

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            if self.always_call or message is not None:
                call = self.call_for(chat_session, message or "next") if self.call_for else None
                if call:
                    function = call["function"]
                    yield StreamEvent("tool_call", function["arguments"], name=function["name"])
                    chat_session.last_tool_calls = [call]
                    return
            chat_session.last_tool_calls = []
            yield StreamEvent("content", "done")

        return run

    def runtime(self, provider_id):
        return FakeRuntime()

    def stop(self):
        pass


class MultiStepContentFactory(ScriptedFactory):
    def __init__(self, catalog):
        super().__init__(catalog)
        self.calls = 0

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls += 1
            if self.calls == 1:
                call = _tool_call("read_text_file", {"path": "notes.txt"})
                yield StreamEvent("content", "I will inspect the notes.")
                yield StreamEvent("tool_call", call["function"]["arguments"], name="read_text_file")
                chat_session.last_tool_calls = [call]
            else:
                chat_session.last_tool_calls = []
                yield StreamEvent("content", "Here is the final answer.")
        return run


class GateFactory(ScriptedFactory):
    """Wait on a gate before emitting one sandbox write tool call."""

    def __init__(self, catalog, gate):
        super().__init__(catalog)
        self.gate = gate
        self.calls = 0

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls += 1
            self.gate.wait(2)
            if self.calls == 1:
                call = _tool_call("write_text_file", {
                    "path": "data/custom_nodes/nex_agent_sandbox/gate.txt",
                    "content": "x",
                })
                yield StreamEvent("tool_call", call["function"]["arguments"], name="write_text_file")
                chat_session.last_tool_calls = [call]
            else:
                chat_session.last_tool_calls = []
                yield StreamEvent("content", "done")
        return run


class BudgetFactory(ScriptedFactory):
    def __init__(self, catalog):
        super().__init__(catalog)
        self.max_history_seen = None
        self.saw_no_tools = False

    def build_session(self, handle, **kwargs):
        self.max_history_seen = kwargs.get("max_history")
        return super().build_session(handle, **kwargs)

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            if chat_session.tools:
                call = _tool_call("read_text_file", {"path": "notes.txt"})
                yield StreamEvent("tool_call", call["function"]["arguments"], name="read_text_file")
                chat_session.last_tool_calls = [call]
            else:
                self.saw_no_tools = True
                chat_session.last_tool_calls = []
                yield StreamEvent("content", "final answer")
        return run


def _tool_call(name, args, call_id="call_1"):
    return {
        "id": call_id, "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }


def _runtime(folder: Path, factory):
    store = SessionStore(folder / "sessions")
    rt = AgentRuntime(store, project_root=folder, env={},
                      settings_path_fn=lambda: folder / "settings.toml")
    rt.factory = lambda: factory
    return rt


def _wait(rt, turn_id, atelier="code", statuses=None):
    terminal = statuses or {"completed", "error", "stopped"}
    for _ in range(500):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] in terminal:
            return state
        time.sleep(0.004)
    raise AssertionError(f"turn stayed {state['status']}")


def _call_route(method, path, body=None):
    path_only = path.split("?", 1)[0]
    found = routes_module.ROUTES.match(method, path_only)
    if found is None:
        raise AssertionError(f"route not found: {method} {path}")
    callback, info = found
    raw = json.dumps(body).encode("utf-8") if body is not None else b""
    request = Request(path, raw, info, headers={})
    result = callback(request)
    if asyncio.iscoroutine(result):
        result = asyncio.run(result)
    return result.status, json.loads(result.body.decode("utf-8"))


class FilesystemToolTests(unittest.TestCase):
    def _tree(self, folder: Path) -> Path:
        root = folder / "project"
        (root / "notes").mkdir(parents=True)
        (root / "notes" / "a.txt").write_text("alpha\nbeta\n", encoding="utf-8")
        (root / "workflow").mkdir()
        (root / "workflow" / "w.json").write_text('{"ok": true}\n', encoding="utf-8")
        (root / ".env").write_text("SECRET=1\n", encoding="utf-8")
        (root / ".env.example").write_text("SECRET=\n", encoding="utf-8")
        (root / ".git").mkdir()
        (root / ".git" / "config").write_text("secret", encoding="utf-8")
        (root / "models").mkdir()
        (root / "models" / "x.bin").write_bytes(b"\x00\x01")
        (root / "bin.dat").write_bytes(b"\x00binary")
        return root

    def test_read_list_search_blacklist_and_extension(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self._tree(Path(folder))
            tools = FilesystemTools(root)
            listed = tools.list_directory({"depth": 2})
            self.assertIn("notes/a.txt", listed.replace("[file] ", ""))
            self.assertIn(".env.example", listed)
            self.assertNotIn("models/", listed)
            self.assertNotIn(".git/", listed)
            self.assertNotIn(".env ", listed)

            read = tools.read_text_file({"path": "notes/a.txt"})
            self.assertEqual(read, "1: alpha\n2: beta")
            self.assertEqual(tools.read_text_file({"path": "notes/a.txt", "start_line": 2, "max_lines": 1}),
                             "2: beta")
            self.assertEqual(tools.read_text_file({"path": ".env.example"}), "1: SECRET=")
            for blocked in (".env", ".git/config", "models/x.bin"):
                with self.subTest(blocked=blocked):
                    with self.assertRaises(ToolError):
                        tools.read_text_file({"path": blocked})
            with self.assertRaises(ToolError):
                tools.read_text_file({"path": "bin.dat"})

            search = tools.search_files({"query": "alpha"})
            self.assertIn("notes/a.txt:1: alpha", search)
            names = tools.search_files({"query": "w.json", "mode": "name"})
            self.assertIn("workflow/w.json", names)
            with self.assertRaises(ToolError):
                tools.search_files({"query": "SECRET", "path": ".git"})

            blacklist = root / "data" / "nex_agent" / "tools.toml"
            blacklist.parent.mkdir(parents=True)
            blacklist.write_text('read_deny = ["notes/a.txt"]\n', encoding="utf-8")
            extended = FilesystemTools(root)
            with self.assertRaises(ToolError):
                extended.read_text_file({"path": "notes/a.txt"})
            self.assertNotIn("notes/a.txt", extended.list_directory({"path": "notes"}))

    def test_write_edit_atomic_and_code_write_deny(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self._tree(Path(folder))
            registry, _fs = build_filesystem_registry(root, write_deny_prefixes=("custom_packs",))
            self.assertEqual(registry.names(), [
                "list_directory", "read_text_file", "search_files",
                "write_text_file", "edit_text_file",
            ])
            self.assertEqual(registry.execute("write_text_file", {
                "path": "data/custom_nodes/nex_agent_sandbox/projects/p/__init__.py",
                "content": "VALUE = 1\n",
            }), "Wrote 10 bytes to data/custom_nodes/nex_agent_sandbox/projects/p/__init__.py.")
            self.assertIn("1 replacement", registry.execute("edit_text_file", {
                "path": "data/custom_nodes/nex_agent_sandbox/projects/p/__init__.py",
                "old_text": "1", "new_text": "2",
            }))
            self.assertEqual((root / "data/custom_nodes/nex_agent_sandbox/projects/p/__init__.py")
                             .read_text(encoding="utf-8"), "VALUE = 2\n")
            with self.assertRaises(ToolError) as ctx:
                registry.execute("write_text_file", {
                    "path": "custom_packs/nex/x.py", "content": "x",
                })
            self.assertIn("custom_packs", str(ctx.exception))
            with self.assertRaises(ToolError) as ctx:
                registry.execute("edit_text_file", {
                    "path": "notes/a.txt", "old_text": "missing", "new_text": "x",
                })
            self.assertIn("not found", str(ctx.exception))


class ToolLoopTests(unittest.TestCase):
    def test_write_requires_hitl_once_then_commits_tool_and_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sandbox = root / "data" / "custom_nodes" / "nex_agent_sandbox"
            sandbox.mkdir(parents=True)
            catalog = _catalog(root)
            factory = ScriptedFactory(catalog, call_for=lambda chat, msg: _tool_call(
                "write_text_file",
                {"path": "data/custom_nodes/nex_agent_sandbox/projects/demo/__init__.py",
                 "content": "NODE = None\n"},
            ))
            rt = _runtime(root, factory)
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "crée le brouillon", atelier="code")
            turn_id = started["turn_id"]
            state = _wait(rt, turn_id, statuses={"awaiting_confirmation"})
            pending = state["pending_approval"]
            self.assertEqual(pending["options"], ["once", "session", "reject"])
            self.assertTrue(pending["owned"])
            self.assertEqual(pending["preview"]["operation"], "create")
            target = root / "data/custom_nodes/nex_agent_sandbox/projects/demo/__init__.py"
            self.assertFalse(target.exists())
            rt.approve_turn(turn_id, pending["approval_id"], "once")
            state = _wait(rt, turn_id)
            self.assertEqual(state["status"], "completed")
            self.assertTrue(target.exists())
            self.assertEqual(state["content"], "done")
            session = rt.get_session(started["session_id"], "code")
            self.assertEqual([m["role"] for m in session["messages"]],
                             ["user", "tool", "assistant"])
            self.assertEqual(session["messages"][1]["tool_name"], "write_text_file")
            self.assertIn("Wrote", session["messages"][1]["content"])
            self.assertIn(str(target.resolve()), session["owned_paths"])
            self.assertFalse(session["auto_approve_owned"])
            kinds = [event["kind"] for event in session["audit"]]
            self.assertIn("tool_call", kinds)
            self.assertIn("approval", kinds)
            self.assertIn("tool_result", kinds)
            self.assertIn("turn", kinds)
            approval = [e for e in session["audit"] if e["kind"] == "approval"][0]
            self.assertEqual(approval["decision"], "once")

    def test_reject_returns_to_model_without_writing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sandbox = root / "data" / "custom_nodes" / "nex_agent_sandbox"
            sandbox.mkdir(parents=True)
            factory = ScriptedFactory(_catalog(root), call_for=lambda chat, msg: _tool_call(
                "write_text_file",
                {"path": "data/custom_nodes/nex_agent_sandbox/a.txt", "content": "x"},
            ))
            rt = _runtime(root, factory)
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "write", atelier="code")
            state = _wait(rt, started["turn_id"], statuses={"awaiting_confirmation"})
            rt.approve_turn(started["turn_id"], state["pending_approval"]["approval_id"], "reject")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            self.assertFalse((sandbox / "a.txt").exists())
            session = rt.get_session(started["session_id"], "code")
            self.assertIn("Rejected by user", session["messages"][1]["content"])
            self.assertEqual(session["messages"][1]["status"], "rejected")

    def test_session_auto_approval_only_covers_owned_sandbox_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data" / "custom_nodes" / "nex_agent_sandbox").mkdir(parents=True)
            calls = []

            def call_for(chat, msg):
                if "outside" in msg:
                    return _tool_call("write_text_file", {"path": "workflow/outside.txt", "content": "o"})
                name = f"data/custom_nodes/nex_agent_sandbox/{len(calls)}.txt"
                calls.append(name)
                return _tool_call("write_text_file", {"path": name, "content": msg})

            factory = ScriptedFactory(_catalog(root), call_for=call_for)
            rt = _runtime(root, factory)
            first = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "first", atelier="code")
            state = _wait(rt, first["turn_id"], statuses={"awaiting_confirmation"})
            rt.approve_turn(first["turn_id"], state["pending_approval"]["approval_id"], "session")
            _wait(rt, first["turn_id"])
            session = rt.get_session(first["session_id"], "code")
            self.assertTrue(session["auto_approve_owned"])
            # Next sandbox mutation in the same session is auto-approved.
            second = rt.start_turn(first["session_id"], "second", atelier="code")
            state = _wait(rt, second["turn_id"])
            self.assertEqual(state["status"], "completed")
            self.assertTrue((root / "data/custom_nodes/nex_agent_sandbox/1.txt").exists())
            auto = [e for e in rt.get_session(first["session_id"], "code")["audit"]
                    if e["kind"] == "approval" and e["decision"] == "auto"]
            self.assertTrue(auto)
            # Outside the sandbox still asks, even with session auto enabled.
            third = rt.start_turn(first["session_id"], "outside", atelier="code")
            state = _wait(rt, third["turn_id"], statuses={"awaiting_confirmation"})
            self.assertEqual(state["pending_approval"]["options"], ["once", "reject"])
            with self.assertRaises(ValueError):
                rt.approve_turn(third["turn_id"], state["pending_approval"]["approval_id"], "session")
            rt.approve_turn(third["turn_id"], state["pending_approval"]["approval_id"], "once")
            _wait(rt, third["turn_id"])
            self.assertTrue((root / "workflow" / "outside.txt").exists())

    def test_stop_while_awaiting_confirmation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data" / "custom_nodes" / "nex_agent_sandbox").mkdir(parents=True)
            factory = ScriptedFactory(_catalog(root), call_for=lambda chat, msg: _tool_call(
                "write_text_file", {"path": "data/custom_nodes/nex_agent_sandbox/stop.txt", "content": "x"},
            ))
            rt = _runtime(root, factory)
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "write", atelier="code")
            _wait(rt, started["turn_id"], statuses={"awaiting_confirmation"})
            rt.stop_turn(turn_id=started["turn_id"], atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "stopped")
            self.assertIsNone(state["pending_approval"])
            self.assertFalse((root / "data/custom_nodes/nex_agent_sandbox/stop.txt").exists())

    def test_tool_loop_limit_and_blacklisted_read_error_returns_to_model(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".env").write_text("SECRET=1\n", encoding="utf-8")
            factory = ScriptedFactory(_catalog(root), call_for=lambda chat, msg: _tool_call(
                "read_text_file", {"path": ".env"},
            ))
            rt = _runtime(root, factory)
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "read secret", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            session = rt.get_session(started["session_id"], "code")
            tool = [m for m in session["messages"] if m["role"] == "tool"][0]
            self.assertIn("read blacklist", tool["content"])
            self.assertIn("Hint:", tool["content"])
            self.assertIn('read_guide("policies")', tool["content"])
            self.assertEqual(tool.get("status"), "error")
            # Endless tool calls stop at the configured loop limit.
            looping = ScriptedFactory(_catalog(root), call_for=lambda chat, msg: _tool_call(
                "read_text_file", {"path": "notes.txt"},
            ), always_call=True)
            rt2 = _runtime(root, looping)
            limited = rt2.start_turn(rt2.new_session(provider="ollama", atelier="code")["id"], "loop", atelier="code")
            state = _wait(rt2, limited["turn_id"])
            self.assertEqual(state["status"], "error")
            self.assertIn("NEX_AGENT_TOOL_LIMIT", state["error"])
            self.assertEqual(rt2._threads, {})
            self.assertEqual(rt2._cancel, {})
            self.assertEqual(rt2._active_local, {})
            session = rt2.get_session(limited["session_id"], "code")
            self.assertTrue(all(m.get("content") for m in session["messages"] if m["role"] == "assistant"))

    def test_tool_budget_is_injected_and_final_answer_gets_no_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "notes.txt").write_text("hello\n", encoding="utf-8")
            factory = BudgetFactory(_catalog(root))
            rt = _runtime(root, factory)
            with mock.patch("custom_packs.nex.nex_agent.ateliers.code.CodeAtelier.max_tool_rounds", 2):
                started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "read notes", atelier="code")
                state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["content"], "final answer")
            self.assertEqual(factory.max_history_seen, 0)
            self.assertTrue(factory.saw_no_tools)
            session = rt.get_session(started["session_id"], "code")
            tool_messages = [m["content"] for m in session["messages"] if m["role"] == "tool"]
            self.assertEqual(len(tool_messages), 2)
            self.assertIn("[tool budget: used 1/2 tool rounds, 1 remaining]", tool_messages[0])
            self.assertIn("[tool budget: used 2/2 tool rounds, 0 remaining]", tool_messages[1])
            self.assertIn("tool budget exhausted", tool_messages[1])
            self.assertEqual(session["messages"][0]["role"], "user")
            self.assertEqual(session["messages"][-1]["content"], "final answer")

    def test_hitl_switch_applies_to_active_turn_and_survives_commit(self):
        for enabled in (True, False):
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / "data" / "custom_nodes" / "nex_agent_sandbox").mkdir(parents=True)
                gate = threading.Event()
                rt = _runtime(root, GateFactory(_catalog(root), gate))
                session = rt.new_session(provider="ollama", model="m", atelier="code")
                if not enabled:
                    rt.set_auto_approve_owned(session["id"], True, atelier="code")
                started = rt.start_turn(session["id"], "gate", atelier="code")
                # Toggle the HITL state while the turn is still active (blocked in stream).
                rt.set_auto_approve_owned(started["session_id"], enabled, atelier="code")
                gate.set()
                if enabled:
                    state = _wait(rt, started["turn_id"])
                    self.assertEqual(state["status"], "completed")
                    self.assertTrue((root / "data/custom_nodes/nex_agent_sandbox/gate.txt").exists())
                else:
                    state = _wait(rt, started["turn_id"], statuses={"awaiting_confirmation"})
                    self.assertEqual(state["status"], "awaiting_confirmation")
                    rt.approve_turn(started["turn_id"], state["pending_approval"]["approval_id"], "reject")
                    state = _wait(rt, started["turn_id"])
                    self.assertEqual(state["status"], "completed")
                    self.assertFalse((root / "data/custom_nodes/nex_agent_sandbox/gate.txt").exists())
                saved = rt.get_session(session["id"], "code")
                self.assertIs(saved["auto_approve_owned"], enabled)
                modes = [e for e in saved["audit"] if e["kind"] == "approval_mode"]
                self.assertEqual(modes[-1]["mode"], "auto_session" if enabled else "strict")
                self.assertEqual(rt._turn_records, {})

    def test_session_store_preserves_all_raw_entries_with_many_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SessionStore(Path(folder))
            record = store.new_session(provider="ollama", model="m", atelier="code")
            store.append_message(record, "user", "initial request")
            for index in range(10):
                store.append_message(record, "tool", f"result-{index}",
                                     tool_name="read_text_file", tool_call_id=f"c{index}")
            store.append_message(record, "assistant", "final answer")
            saved = store.save(record)
            roles = [m["role"] for m in saved["messages"]]
            self.assertEqual(saved["messages"][0]["content"], "initial request")
            self.assertEqual(saved["messages"][-1]["content"], "final answer")
            # PRD-024 T01: no destructive count cap; every raw entry is kept.
            self.assertEqual(roles.count("tool"), 10)
            self.assertEqual(saved["messages"][1]["content"], "result-0")
            store.append_message(record, "user", "second request")
            store.append_message(record, "assistant", "second answer")
            saved = store.save(record)
            conversations = [m["content"] for m in saved["messages"] if m["role"] != "tool"]
            self.assertEqual(len(conversations), 4)
            self.assertEqual(conversations[-2:], ["second request", "second answer"])
            self.assertEqual(len(saved["entries"]), 14)

    def test_assistant_content_is_paragraph_separated_across_tool_steps(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "notes.txt").write_text("hello\n", encoding="utf-8")
            factory = MultiStepContentFactory(_catalog(root))
            rt = _runtime(root, factory)
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "inspect", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["content"],
                             "I will inspect the notes.\n\nHere is the final answer.")
            session = rt.get_session(started["session_id"], "code")
            assistant = [m for m in session["messages"] if m["role"] == "assistant"][-1]
            self.assertEqual(assistant["content"], state["content"])
            self.assertEqual(assistant["segments"], state["segments"])
            self.assertEqual(assistant["segments"], [
                {"type": "content", "text": "I will inspect the notes."},
                {"type": "content", "text": "Here is the final answer."},
            ])

    def test_segments_preserve_reasoning_and_content_order_across_steps(self):
        class SegmentFactory(ScriptedFactory):
            def __init__(self, catalog):
                super().__init__(catalog)
                self.calls = 0

            def stream_fn(self, provider_id):
                def run(chat_session, message, images=None):
                    self.calls += 1
                    if self.calls == 1:
                        call = _tool_call("read_text_file", {"path": "notes.txt"})
                        yield StreamEvent("reasoning", "think A")
                        yield StreamEvent("content", "partial A")
                        yield StreamEvent("tool_call", call["function"]["arguments"], name="read_text_file")
                        chat_session.last_tool_calls = [call]
                    else:
                        chat_session.last_tool_calls = []
                        yield StreamEvent("reasoning", "think B")
                        yield StreamEvent("reasoning", " more B")
                        yield StreamEvent("content", "final B")
                return run

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "notes.txt").write_text("hello\n", encoding="utf-8")
            rt = _runtime(root, SegmentFactory(_catalog(root)))
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "inspect", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            expected = [
                {"type": "reasoning", "text": "think A"},
                {"type": "content", "text": "partial A"},
                {"type": "reasoning", "text": "think B more B"},
                {"type": "content", "text": "final B"},
            ]
            self.assertEqual(state["segments"], expected)
            self.assertEqual(state["reasoning"], "think A\n\nthink B more B")
            self.assertEqual(state["content"], "partial A\n\nfinal B")
            # The live tool line is anchored after the two segments emitted before the call.
            self.assertEqual([event["segment_index"] for event in state["tool_events"]], [2])
            session = rt.get_session(started["session_id"], "code")
            assistant = [m for m in session["messages"] if m["role"] == "assistant"][-1]
            self.assertEqual(assistant["segments"], expected)
            self.assertEqual(assistant["reasoning"], state["reasoning"])
            self.assertEqual(assistant["content"], state["content"])
            self.assertFalse(any(seg["type"] == "tool" for seg in assistant["segments"]))

    def test_segments_force_tool_boundary_between_consecutive_reasoning(self):
        class ReasoningOnlyFactory(ScriptedFactory):
            def __init__(self, catalog):
                super().__init__(catalog)
                self.calls = 0

            def stream_fn(self, provider_id):
                def run(chat_session, message, images=None):
                    self.calls += 1
                    if self.calls == 1:
                        call = _tool_call("read_text_file", {"path": "notes.txt"})
                        yield StreamEvent("reasoning", "before tool")
                        yield StreamEvent("tool_call", call["function"]["arguments"], name="read_text_file")
                        chat_session.last_tool_calls = [call]
                    else:
                        chat_session.last_tool_calls = []
                        yield StreamEvent("reasoning", "after tool")
                        yield StreamEvent("reasoning", " again")
                return run

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "notes.txt").write_text("hello\n", encoding="utf-8")
            rt = _runtime(root, ReasoningOnlyFactory(_catalog(root)))
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "inspect", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["segments"], [
                {"type": "reasoning", "text": "before tool"},
                {"type": "reasoning", "text": "after tool again"},
            ])
            self.assertEqual(state["reasoning"], "before tool\n\nafter tool again")
            session = rt.get_session(started["session_id"], "code")
            assistant = [m for m in session["messages"] if m["role"] == "assistant"][-1]
            self.assertEqual(assistant["segments"], state["segments"])

    def test_session_store_persists_segments_and_keeps_legacy_sessions(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SessionStore(Path(folder))
            record = store.new_session(provider="ollama", model="m", atelier="code")
            store.append_message(
                record, "assistant", "final", reasoning="think",
                segments=[
                    {"type": "reasoning", "text": "think"},
                    {"type": "tool", "text": "ignored"},
                    {"type": "content", "text": ""},
                    {"type": "content", "text": "final"},
                ],
            )
            saved = store.save(record)
            self.assertEqual(saved["messages"][0]["segments"], [
                {"type": "reasoning", "text": "think"},
                {"type": "content", "text": "final"},
            ])
            # Legacy session files (messages only, no entries) are readable as-is.
            import json
            legacy = store.new_session(provider="ollama", model="m", atelier="prompt")
            legacy_path = Path(folder) / "prompt" / (legacy["id"] + ".json")
            legacy_path.write_text(json.dumps({
                "id": legacy["id"], "atelier": "prompt", "provider": "ollama", "model": "m",
                "messages": [{"role": "assistant", "content": "old", "reasoning": "old think"}],
            }), encoding="utf-8")
            loaded = store.require(legacy["id"], "prompt")
            self.assertNotIn("segments", loaded["messages"][0])
            self.assertEqual(loaded["messages"][0]["content"], "old")

    def test_code_route_approval_flow_is_scoped(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data" / "custom_nodes" / "nex_agent_sandbox").mkdir(parents=True)
            factory = ScriptedFactory(_catalog(root), call_for=lambda chat, msg: _tool_call(
                "write_text_file", {"path": "data/custom_nodes/nex_agent_sandbox/route.txt", "content": "ok"},
            ))
            rt = _runtime(root, factory)
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, session = _call_route("POST", "/api/nex_agent/code/session/new", {
                    "provider": "ollama", "model": "qwen3:8b",
                })
                self.assertEqual(status, 200)
                status, started = _call_route("POST", "/api/nex_agent/code/chat", {
                    "session_id": session["id"], "message": "write",
                })
                self.assertEqual(status, 200)
                turn_id = started["turn_id"]
                for _ in range(300):
                    status, state = _call_route("GET", f"/api/nex_agent/code/poll?turn_id={turn_id}")
                    if state["status"] == "awaiting_confirmation":
                        break
                    time.sleep(0.005)
                self.assertEqual(state["status"], "awaiting_confirmation")
                pending = state["pending_approval"]
                # Wrong atelier cannot approve the request.
                status, error = _call_route("POST", "/api/nex_agent/prompt/approval", {
                    "turn_id": turn_id, "approval_id": pending["approval_id"], "decision": "once",
                })
                self.assertEqual(status, 400)
                status, _ = _call_route("POST", "/api/nex_agent/code/approval", {
                    "turn_id": turn_id, "approval_id": pending["approval_id"], "decision": "once",
                })
                self.assertEqual(status, 200)
                for _ in range(300):
                    status, state = _call_route("GET", f"/api/nex_agent/code/poll?turn_id={turn_id}")
                    if state["status"] != "running" and state["status"] != "awaiting_confirmation":
                        break
                    time.sleep(0.005)
                self.assertEqual(state["status"], "completed")
                self.assertTrue((root / "data/custom_nodes/nex_agent_sandbox/route.txt").exists())


if __name__ == "__main__":
    unittest.main()
