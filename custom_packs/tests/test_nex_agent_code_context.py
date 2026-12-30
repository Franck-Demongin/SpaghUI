"""PRD-023: Code atelier context accounting across multiple tool rounds."""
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

from custom_packs.nex.nex_agent import context as context_usage  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatMessage,
    ChatSession,
    ChatStats,
    InventoryResult,
    ModelDescriptor,
    StreamEvent,
    ThinkingSpec,
    load_providers_config,
    resolve_capabilities,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "gemma4:e4b"
"""


def _tool_call(name: str, args: dict, call_id: str) -> dict:
    return {
        "id": call_id, "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }


class _FakeRuntime:
    def stop(self):
        pass


class _CodeToolFactory:
    """Scripted Code provider: 3 tool calls then a final answer."""

    CAPACITY = {
        "window": 32768,
        "architecture_context": 131072,
        "provider_context": 32768,
        "source": "probe",
    }

    def __init__(self, catalog, steps):
        self.catalog = catalog
        self.steps = list(steps)
        self.call_index = 0
        self.estimates = []
        self.provider_tokens = []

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
        return dict(self.CAPACITY)

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            if message is not None:
                chat_session.history.append(ChatMessage("user", message))
            # Estimate the actual payload about to be sent (messages + tools).
            estimate = context_usage.estimate_payload_tokens(
                chat_session.messages_payload(), tools=chat_session.tools
            )
            self.estimates.append(estimate)
            self.call_index += 1
            provider_tokens = 400 + self.call_index * 350
            self.provider_tokens.append(provider_tokens)
            if self.call_index <= len(self.steps):
                name, args = self.steps[self.call_index - 1]
                call = _tool_call(name, args, f"call_{self.call_index}")
                chat_session.last_tool_calls = [call]
                chat_session.last_stats = ChatStats(
                    prompt_tokens=provider_tokens,
                    completion_tokens=18,
                    total_s=0.05 * self.call_index,
                    estimated_prompt_tokens=estimate,
                )
                yield StreamEvent("tool_call", call["function"]["arguments"], name=name)
                chat_session.history.append(ChatMessage("assistant", "", tool_calls=[call]))
            else:
                chat_session.last_tool_calls = []
                chat_session.last_stats = ChatStats(
                    prompt_tokens=provider_tokens,
                    completion_tokens=24,
                    total_s=0.20,
                    estimated_prompt_tokens=estimate,
                )
                yield StreamEvent("content", "Sandbox inspected and validated.")
                chat_session.history.append(ChatMessage("assistant", "Sandbox inspected and validated."))
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


def _setup(folder: Path, steps):
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    sandbox = folder / "data" / "custom_nodes" / "nex_agent_sandbox"
    sandbox.mkdir(parents=True, exist_ok=True)
    (sandbox / "notes.txt").write_text("alpha\nbeta\ngamma\n", encoding="utf-8")
    catalog = load_providers_config(path)
    factory = _CodeToolFactory(catalog, steps)
    store = SessionStore(folder / "sessions")
    rt = AgentRuntime(store, project_root=folder, env={},
                      settings_path_fn=lambda: path)
    rt.factory = lambda: factory
    return rt, factory


def _wait(rt: AgentRuntime, turn_id: str) -> dict:
    for _ in range(500):
        state = rt.turn_state(turn_id, "code")
        if state["status"] in {"completed", "error", "stopped"}:
            return state
        time.sleep(0.004)
    raise AssertionError(f"turn stayed {state['status']}")


class CodeContextAccountingTests(unittest.TestCase):
    def test_multi_tool_turn_records_every_call_capacity_and_persists(self):
        steps = [
            ("list_directory", {"path": "data/custom_nodes/nex_agent_sandbox", "depth": 1}),
            ("read_guide", {"topic": "standards"}),
            ("read_text_file", {"path": "data/custom_nodes/nex_agent_sandbox/notes.txt"}),
        ]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, factory = _setup(root, steps)
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "Inspecte le sandbox", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed", state.get("error"))
            self.assertEqual(state["content"], "Sandbox inspected and validated.")

            # 3 tool rounds produce 4 provider calls, all recorded.
            calls = state["stats"]["calls"]
            self.assertEqual(len(calls), 4)
            self.assertEqual([call["step"] for call in calls], [0, 1, 2, 3])
            self.assertEqual([call["provider_prompt_tokens"] for call in calls], factory.provider_tokens)
            self.assertEqual([call["estimated_prompt_tokens"] for call in calls], factory.estimates)
            self.assertTrue(all(call["prompt_tokens_source"] == "provider" for call in calls))
            self.assertTrue(all(call["estimated_prompt_tokens"] > 0 for call in calls))
            # Context sent grows as tool results accumulate.
            self.assertGreater(calls[-1]["estimated_prompt_tokens"], calls[0]["estimated_prompt_tokens"])
            self.assertEqual(len(state["tool_events"]), 3)
            self.assertEqual([event["name"] for event in state["tool_events"]],
                             ["list_directory", "read_guide", "read_text_file"])

            # Capacity resolved and exposed with the turn + persisted stats.
            self.assertEqual(state["context"], factory.CAPACITY)
            self.assertEqual(state["stats"]["context"], factory.CAPACITY)
            session = rt.get_session(started["session_id"], "code")
            assistant = [m for m in session["messages"] if m["role"] == "assistant"][-1]
            self.assertEqual(len(assistant["stats"]["calls"]), 4)
            self.assertEqual(assistant["stats"]["context"], factory.CAPACITY)
            self.assertEqual(assistant["stats"]["calls"][0]["step"], 0)
            self.assertEqual(assistant["stats"]["calls"][-1]["provider_prompt_tokens"],
                             factory.provider_tokens[-1])

            # Reload via a fresh runtime/store: session stats are readable as-is.
            reloaded = AgentRuntime(SessionStore(root / "sessions"), project_root=root, env={},
                                    settings_path_fn=lambda: root / "settings.toml")
            saved = reloaded.get_session(started["session_id"], "code")
            assistant_saved = [m for m in saved["messages"] if m["role"] == "assistant"][-1]
            self.assertEqual(assistant_saved["stats"]["calls"], assistant["stats"]["calls"])
            self.assertEqual(assistant_saved["stats"]["context"], factory.CAPACITY)

    def test_single_call_capacity_line_values(self):
        # Single final call without provider usage: estimated source + capacity line data.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, factory = _setup(root, [])
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "Bonjour", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            call = state["stats"]["calls"][-1]
            self.assertEqual(call["provider_prompt_tokens"], factory.provider_tokens[-1])
            self.assertEqual(len(state["stats"]["calls"]), 1)
            self.assertEqual(state["stats"]["context"]["window"], 32768)
            self.assertTrue(state["stats"]["calls"][0]["estimated_prompt_tokens"] > 0)


if __name__ == "__main__":
    unittest.main()
