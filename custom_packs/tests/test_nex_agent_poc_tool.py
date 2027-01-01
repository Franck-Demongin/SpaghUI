"""PRD-029 T06 tests: PoC tool, Chat allowlist and tools=false degradation."""
from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.ateliers import get_atelier  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    StreamEvent,
    load_providers_config,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402
from custom_packs.nex.nex_agent.tools import ToolError, ToolRegistry  # noqa: E402
from custom_packs.nex.nex_agent.tools.poc import build_poc_tool  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
"""


def _tool_call(name, args, call_id="call_1"):
    return {"id": call_id, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


class PocFactory:
    def __init__(self, catalog, *, tools_supported=True, script=None):
        self.catalog = catalog
        self.tools_supported = tools_supported
        self.script = script or []
        self.calls = []
        self.seen_tools = []

    def supports_tools(self, provider_id, model_id):
        return self.tools_supported

    def resolve(self, *, provider=None, model=None):
        pid = provider or self.catalog.default
        spec = self.catalog.get(pid)
        return pid, (model or spec.default_model or "")

    def build_session(self, handle, *, provider=None, model=None, system_prompt=None,
                      max_history=20, thinking=None, max_tokens=None, tools=None, **kwargs):
        pid, mid = self.resolve(provider=provider, model=model)
        self.seen_tools.append(list(tools or []))
        chat = ChatSession(url="http://fake/v1", model=mid, system_prompt=system_prompt,
                           max_history=max_history, thinking=thinking)
        chat.tools = list(tools or [])
        return chat

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        return None

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls.append(message)
            if self.script:
                item = self.script.pop(0)
            else:
                item = ("content", "done")
            if item[0] == "tool":
                call = _tool_call(item[1], item[2])
                yield StreamEvent("tool_call", call["function"]["arguments"], name=item[1])
                chat_session.last_tool_calls = [call]
            else:
                chat_session.last_tool_calls = []
                yield StreamEvent("content", item[1])
        return run


def _runtime(root: Path, factory_settings=SETTINGS, **factory_kwargs):
    path = root / "settings.toml"
    path.write_text(factory_settings, encoding="utf-8")
    catalog = load_providers_config(path)
    fake = PocFactory(catalog, **factory_kwargs)
    rt = AgentRuntime(SessionStore(root / "sessions"), project_root=root,
                      settings_path_fn=lambda: path)
    rt.factory = lambda: fake
    return rt, fake


def _wait(rt, turn_id, atelier="chat"):
    for _ in range(300):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] != "running":
            return state
        time.sleep(0.004)
    raise AssertionError("turn did not finish")


class PocToolTests(unittest.TestCase):
    def test_poc_echo_contract_and_chat_allowlist_only(self):
        tool = build_poc_tool()
        self.assertEqual(tool.name, "poc_echo")
        self.assertFalse(tool.mutating)
        self.assertEqual(tool.handler({"text": "hello"}), "poc_echo: hello")
        self.assertEqual(tool.parameters["required"], ["text"])
        with self.assertRaises(ToolError) as ctx:
            tool.handler({"text": 3})
        self.assertIn("text is required", str(ctx.exception))
        with self.assertRaises(ToolError) as ctx:
            tool.handler({"text": "x" * 2001})
        self.assertIn("limited to 2000", str(ctx.exception))
        self.assertIn("poc_echo", get_atelier("chat").tool_names)
        self.assertNotIn("poc_echo", get_atelier("prompt").tool_names)
        self.assertNotIn("poc_echo", get_atelier("code").tool_names)

    def test_poc_tool_refused_outside_chat_allowlist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, _fake = _runtime(root)
            record = rt.new_session(provider="ollama", model="qwen3:8b", atelier="prompt")
            registry, _fs = rt._tools_for(get_atelier("prompt"), record=record)
            self.assertIsNone(registry.get("poc_echo"))
            with self.assertRaises(ToolError) as ctx:
                registry.execute("poc_echo", {"text": "nope"})
            self.assertIn("not allowed in this atelier", str(ctx.exception))
            chat_record = rt.new_session(provider="ollama", model="qwen3:8b", atelier="chat")
            chat_registry, _fs = rt._tools_for(get_atelier("chat"), record=chat_record)
            self.assertIsNotNone(chat_registry.get("poc_echo"))
            self.assertIn("poc_echo", [item["function"]["name"] for item in chat_registry.schemas()])
            other = ToolRegistry([build_poc_tool()])
            self.assertEqual(other.execute("poc_echo", {"text": "x"}), "poc_echo: x")

    def test_tool_loop_runs_poc_echo_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, fake = _runtime(root, script=[
                ("tool", "poc_echo", {"text": "ping"}),
                ("content", "final answer"),
            ])
            record = rt.new_session(provider="ollama", model="qwen3:8b")
            started = rt.start_turn(record["id"], "call the poc tool")
            state = _wait(rt, started["turn_id"], "chat")
            self.assertEqual(state["status"], "completed", state.get("error"))
            self.assertTrue(state["tools_capable"])
            self.assertIsNone(state["tool_warning"])
            events = state["tool_events"]
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["name"], "poc_echo")
            self.assertEqual(events[0]["status"], "ok")
            self.assertIn("poc_echo: ping", events[0]["result"])
            self.assertEqual(len(fake.calls), 2)
            names = [item["function"]["name"] for item in fake.seen_tools[0]]
            self.assertEqual(names, ["read_resource", "poc_echo"])
            session = rt.get_session(record["id"], "chat")
            self.assertTrue(any(m.get("role") == "tool" and "poc_echo: ping" in m.get("content", "")
                                for m in session["messages"]))
            self.assertEqual(session["messages"][-1]["content"], "final answer")

    def test_model_without_tools_degrades_to_simple_chat(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, fake = _runtime(root, tools_supported=False, script=[
                ("content", "simple answer"),
            ])
            record = rt.new_session(provider="ollama", model="qwen3:8b")
            started = rt.start_turn(record["id"], "just chat")
            state = _wait(rt, started["turn_id"], "chat")
            self.assertEqual(state["status"], "completed", state.get("error"))
            self.assertFalse(state["tools_capable"])
            self.assertIn("does not support tools", state["tool_warning"])
            self.assertEqual(state["tool_events"], [])
            self.assertEqual(fake.seen_tools[0], [])
            self.assertEqual(state["content"], "simple answer")


if __name__ == "__main__":
    unittest.main()
