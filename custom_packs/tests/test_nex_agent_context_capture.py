"""PRD-023 T02: per-call context capture, persistence and /poll."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import providers as P  # noqa: E402
from custom_packs.nex.nex_agent import context as context_usage  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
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
default_model = "qwen3:8b"

[providers."local-openai"]
kind = "openai-chat"
base_url = "http://127.0.0.1:9000/v1"
default_model = "local-model"
"""


def _tool_call(name: str, args: dict, call_id: str = "call_1") -> dict:
    return {
        "id": call_id, "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }


class _FakeRuntime:
    def stop(self):
        pass


class _CaptureFactory:
    """Provider stub that scripts two calls and records stats for each."""

    def __init__(self, catalog, *, provider_tokens: bool = True):
        self.catalog = catalog
        self.provider_tokens = provider_tokens
        self.calls = 0

    def token_present(self, provider_id):
        return True

    def inventory_models(self, provider_id):
        spec = self.catalog.get(provider_id)
        model = spec.default_model or "m"
        caps = resolve_capabilities(spec, model)
        return InventoryResult([ModelDescriptor(
            id=model, name=model, capabilities=caps,
            thinking=caps.thinking or ThinkingSpec(),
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
            self.calls += 1
            if self.calls == 1:
                call = _tool_call("read_text_file", {"path": "notes.txt"})
                yield StreamEvent("content", "inspect")
                chat_session.last_tool_calls = [call]
                chat_session.last_stats = ChatStats(
                    prompt_tokens=120 if self.provider_tokens else None,
                    completion_tokens=8,
                    total_s=0.10,
                    estimated_prompt_tokens=150,
                )
            else:
                chat_session.last_tool_calls = []
                yield StreamEvent("content", "final answer")
                chat_session.last_stats = ChatStats(
                    prompt_tokens=260 if self.provider_tokens else None,
                    completion_tokens=5,
                    total_s=0.20,
                    estimated_prompt_tokens=280,
                )
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


def _runtime(folder: Path, factory) -> AgentRuntime:
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    catalog = load_providers_config(path)
    factory.catalog = catalog
    store = SessionStore(folder / "sessions")
    rt = AgentRuntime(store, project_root=folder, env={},
                      settings_path_fn=lambda: folder / "settings.toml")
    rt.factory = lambda: factory
    return rt


def _wait(rt: AgentRuntime, turn_id: str, atelier: str = "code") -> dict:
    for _ in range(500):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] in {"completed", "error", "stopped"}:
            return state
        time.sleep(0.004)
    raise AssertionError(f"turn stayed {state['status']}")


class RuntimeContextCaptureTests(unittest.TestCase):
    def test_multi_step_turn_keeps_every_call_stats(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "notes.txt").write_text("hello\n", encoding="utf-8")
            rt = _runtime(root, _CaptureFactory(None, provider_tokens=True))
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "inspect", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            stats = state["stats"]
            self.assertEqual(stats["prompt_tokens"], 260)
            self.assertEqual(stats["completion_tokens"], 5)
            self.assertEqual(len(stats["calls"]), 2)
            first, second = stats["calls"]
            self.assertEqual(first["step"], 0)
            self.assertEqual(first["provider_prompt_tokens"], 120)
            self.assertEqual(first["estimated_prompt_tokens"], 150)
            self.assertEqual(first["prompt_tokens_source"], "provider")
            self.assertEqual(second["step"], 1)
            self.assertEqual(second["provider_prompt_tokens"], 260)
            self.assertEqual(second["estimated_prompt_tokens"], 280)

            session = rt.get_session(started["session_id"], "code")
            assistant = [m for m in session["messages"] if m["role"] == "assistant"][-1]
            self.assertEqual(len(assistant["stats"]["calls"]), 2)
            self.assertEqual(assistant["stats"]["calls"][0]["provider_prompt_tokens"], 120)

    def test_missing_provider_usage_marks_estimate_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "notes.txt").write_text("hello\n", encoding="utf-8")
            rt = _runtime(root, _CaptureFactory(None, provider_tokens=False))
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "inspect", atelier="code")
            state = _wait(rt, started["turn_id"])
            self.assertEqual(state["status"], "completed")
            calls = state["stats"]["calls"]
            self.assertEqual(len(calls), 2)
            self.assertIsNone(calls[0]["provider_prompt_tokens"])
            self.assertEqual(calls[0]["estimated_prompt_tokens"], 150)
            self.assertEqual(calls[0]["prompt_tokens_source"], "estimated")
            self.assertEqual(context_usage.effective_prompt_tokens(calls[1]), (280, "estimated"))


class TransportContextCaptureTests(unittest.TestCase):
    def _factory(self):
        folder = tempfile.mkdtemp()
        path = Path(folder) / "settings.toml"
        path.write_text(SETTINGS, encoding="utf-8")
        catalog = load_providers_config(path)
        return P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False), folder

    def test_openai_sse_records_call_stats_and_keeps_payload_unchanged(self):
        factory, _ = self._factory()
        session = factory.build_session("t", provider="local-openai")
        chunks = [
            {"choices": [{"delta": {"content": "Hello"}}]},
            {"choices": [{"delta": {}, "finish_reason": "stop"}],
             "usage": {"prompt_tokens": 5, "completion_tokens": 2}},
        ]
        body = io.BytesIO(
            b"".join(b"data: " + json.dumps(c).encode() + b"\n\n" for c in chunks)
            + b"data: [DONE]\n\n"
        )
        seen = {}

        @contextmanager
        def fake_post_stream(url, payload, **kwargs):
            seen["payload"] = payload
            yield body

        with mock.patch.object(P.client, "post_stream", fake_post_stream):
            list(factory.stream_fn("local-openai")(session, "Go"))
        self.assertEqual(len(session.call_stats), 1)
        stats = session.call_stats[0]
        self.assertEqual(stats.prompt_tokens, 5)
        self.assertEqual(stats.completion_tokens, 2)
        self.assertGreater(stats.estimated_prompt_tokens, 0)
        self.assertIs(session.last_stats, stats)
        self.assertNotIn("estimated_prompt_tokens", seen["payload"])
        self.assertEqual(set(seen["payload"]), {"messages", "stream", "model", "stream_options"})

    def test_ollama_native_records_call_stats_and_estimated_prompt(self):
        factory, _ = self._factory()
        session = factory.build_session("t", provider="ollama", thinking="off")
        lines = [
            {"message": {"content": "Bonjour"}},
            {"message": {"content": " !"}, "done": True,
             "prompt_eval_count": 10, "eval_count": 3, "done_reason": "stop"},
        ]
        body = io.BytesIO(b"\n".join(json.dumps(x).encode() for x in lines) + b"\n")
        with mock.patch("urllib.request.urlopen", return_value=body) as send:
            list(factory.stream_fn("ollama")(session, "Salut"))
            request = send.call_args.args[0]
        self.assertEqual(len(session.call_stats), 1)
        stats = session.call_stats[0]
        self.assertEqual(stats.prompt_tokens, 10)
        self.assertEqual(stats.completion_tokens, 3)
        self.assertGreater(stats.estimated_prompt_tokens, 0)
        payload = json.loads(request.data.decode())
        self.assertEqual(set(payload), {"model", "messages", "stream", "think"})
        self.assertNotIn("num_ctx", payload.get("options", {}))


if __name__ == "__main__":
    unittest.main()
