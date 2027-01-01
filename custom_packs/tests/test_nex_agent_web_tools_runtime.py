"""PRD-030 T02 tests: web_search/web_fetch tools, security and Chat exposure."""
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
from custom_packs.nex.nex_agent.tools.web import (  # noqa: E402
    WebToolContext,
    build_web_fetch_tool,
    build_web_search_tool,
)
from custom_packs.nex.nex_agent.web_tools import (  # noqa: E402
    WebToolAdapter,
    WebToolAdapterFactory,
    WebToolError,
    load_web_tools_config,
)
from custom_packs.nex.nex_agent.web_tools.security import validate_public_url  # noqa: E402

SETTINGS = '''
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[web_tools]
default_search = "ollama"
default_fetch = "ollama"

[web_tools.ollama]
kind = "ollama"
api_key_env = "WEB_TEST_KEY"
[web_tools.ollama.capabilities]
search = true
fetch = true
'''


class FakeWebAdapter(WebToolAdapter):
    kind = "ollama"

    def __init__(self, *, http_post=None, fail=None):
        super().__init__(http_post=http_post)
        self.calls = []
        self.fail = fail

    def search(self, spec, query, *, max_results, token=None):
        self.calls.append(("search", query, max_results, token))
        if self.fail:
            raise WebToolError(self.fail, "simulated failure")
        return [
            {"title": "Title", "url": "https://example.com/a", "content": "Snippet A"},
            {"title": "Two", "url": "https://example.com/b", "content": "Snippet B"},
        ][:max_results]

    def fetch(self, spec, url, *, max_chars, token=None):
        self.calls.append(("fetch", url, max_chars, token))
        if self.fail:
            raise WebToolError(self.fail, "simulated failure")
        return {"url": url, "title": "Example", "content": "X" * (max_chars + 10)}


def _public_resolver(host, port):
    if host in {"example.com", "www.example.com"}:
        return [(2, 1, 6, "", ("93.184.216.34", port))]
    if host in {"private.example", "127.0.0.1.nip.io"}:
        return [(2, 1, 6, "", ("10.0.0.5", port))]
    if host == "loopback.example":
        return [(2, 1, 6, "", ("127.0.0.1", port))]
    raise OSError("unknown host")


def _write_settings(root: Path, text=SETTINGS) -> Path:
    path = root / "settings.toml"
    path.write_text(text, encoding="utf-8")
    return path


class WebToolsSecurityTests(unittest.TestCase):
    def test_validate_public_url_blocks_private_and_invalid_targets(self):
        allowed = ["https://example.com/a?x=1", "http://www.example.com"]
        for url in allowed:
            with self.subTest(url=url):
                self.assertTrue(validate_public_url(url, resolver=_public_resolver).startswith("http"))

        blocked = [
            ("ftp://example.com/file", "invalid_url"),
            ("file:///etc/passwd", "invalid_url"),
            ("https://user:pass@example.com/", "invalid_url"),
            ("http://localhost/", "blocked_target"),
            ("http://127.0.0.1/", "blocked_target"),
            ("http://10.0.0.5/", "blocked_target"),
            ("http://169.254.169.254/latest/meta-data", "blocked_target"),
            ("http://[::1]/", "blocked_target"),
            ("http://[fd00::1]/", "blocked_target"),
            ("http://0.0.0.0/", "blocked_target"),
            ("https://private.example/", "blocked_target"),
            ("https://loopback.example/", "blocked_target"),
            ("https://unknown.example/", "invalid_url"),
            ("", "invalid_url"),
            ("https://example.com/bad url", "invalid_url"),
        ]
        for url, code in blocked:
            with self.subTest(url=url):
                with self.assertRaises(WebToolError) as ctx:
                    validate_public_url(url, resolver=_public_resolver)
                self.assertEqual(ctx.exception.code, code)


class WebToolsSpecTests(unittest.TestCase):
    def _context(self, root: Path, *, env=None, adapter=None, fail=None):
        catalog = load_web_tools_config(_write_settings(root))
        fake = adapter or FakeWebAdapter(fail=fail)
        factory = WebToolAdapterFactory()
        factory.register("ollama", lambda http_post=None: fake)
        context = WebToolContext(
            catalog, env=env if env is not None else {"WEB_TEST_KEY": "secret-token"},
            adapter_factory=factory, resolver=_public_resolver,
        )
        return context, fake

    def test_search_and_fetch_tools_execute_with_bounds(self):
        with tempfile.TemporaryDirectory() as folder:
            context, fake = self._context(Path(folder))
            search = build_web_search_tool(context)
            result = json.loads(search.handler({"query": "test query", "max_results": 1}))
            self.assertEqual(result["query"], "test query")
            self.assertEqual(len(result["results"]), 1)
            self.assertEqual(result["results"][0]["snippet"], "Snippet A")
            self.assertEqual(fake.calls[0][0:3], ("search", "test query", 1))
            self.assertEqual(fake.calls[0][3], "secret-token")

            for bad in ({"query": ""}, {"query": "x" * 1001}, {"query": "ok", "max_results": 0},
                        {"query": "ok", "max_results": 99}, {"query": "ok", "max_results": "3"},
                        {"query": "ok", "max_results": True}):
                with self.subTest(bad=bad):
                    with self.assertRaises(ToolError):
                        search.handler(bad)

            fetch = build_web_fetch_tool(context)
            fetched = json.loads(fetch.handler({"url": "https://example.com/page"}))
            self.assertEqual(fetched["url"], "https://example.com/page")
            self.assertIn("[... truncated ...]", fetched["content"])
            self.assertEqual(fake.calls[-1][0:2], ("fetch", "https://example.com/page"))
            with self.assertRaises(ToolError) as ctx:
                fetch.handler({"url": "http://127.0.0.1/admin"})
            self.assertIn("blocked_target", str(ctx.exception))
            with self.assertRaises(ToolError) as ctx:
                fetch.handler({"url": "not-a-url"})
            self.assertIn("invalid_url", str(ctx.exception))

    def test_tool_errors_do_not_leak_tokens(self):
        with tempfile.TemporaryDirectory() as folder:
            context, _fake = self._context(Path(folder), fail="rate_limited")
            search = build_web_search_tool(context)
            with self.assertRaises(ToolError) as ctx:
                search.handler({"query": "q"})
            self.assertIn("rate_limited", str(ctx.exception))
            self.assertNotIn("secret-token", str(ctx.exception))
            context2, _ = self._context(Path(folder), env={})
            with self.assertRaises(ToolError) as ctx:
                build_web_search_tool(context2).handler({"query": "q"})
            self.assertIn("missing_key", str(ctx.exception))
            self.assertIn("WEB_TEST_KEY", str(ctx.exception))

    def test_capability_states_unconfigured_missing_adapter_and_ready(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plain = _write_settings(root, '''
[providers]
default = "ollama"
[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
''')
            context = WebToolContext(
                load_web_tools_config(plain), env={}, adapter_factory=WebToolAdapterFactory(),
            )
            status = context.capability_status("search")
            self.assertEqual(status["state"], "unconfigured")
            self.assertFalse(status["available"])

            _write_settings(root)
            factory = WebToolAdapterFactory()  # no adapter registered
            context = WebToolContext(load_web_tools_config(_write_settings(root)),
                                     env={"WEB_TEST_KEY": "k"}, adapter_factory=factory)
            self.assertEqual(context.capability_status("search")["state"], "unavailable")


class LLMFactory:
    def __init__(self, catalog, *, script=None):
        self.catalog = catalog
        self.script = list(script or [("content", "done")])
        self.calls = []
        self.seen_tools = []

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
            item = self.script.pop(0) if self.script else ("content", "done")
            if item[0] == "tool":
                function = {"name": item[1], "arguments": json.dumps(item[2])}
                call = {"id": "call_1", "type": "function", "function": function}
                yield StreamEvent("tool_call", function["arguments"], name=item[1])
                chat_session.last_tool_calls = [call]
            else:
                chat_session.last_tool_calls = []
                yield StreamEvent("content", item[1])
        return run


def _wait(rt, turn_id, atelier="chat"):
    for _ in range(300):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] != "running":
            return state
        time.sleep(0.004)
    raise AssertionError("turn did not finish")


class WebToolsRuntimeTests(unittest.TestCase):
    def test_chat_registers_tools_only_when_available_and_prompt_code_never(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = _write_settings(root)
            catalog = load_providers_config(path)
            adapter = FakeWebAdapter()
            web_factory = WebToolAdapterFactory()
            web_factory.register("ollama", lambda http_post=None: adapter)
            rt = AgentRuntime(
                SessionStore(root / "sessions"), env={"WEB_TEST_KEY": "secret"},
                settings_path_fn=lambda: path,
                web_tool_adapter_factory=web_factory, web_tool_resolver=_public_resolver,
            )
            chat = rt.store.new_session(provider="ollama", model="qwen3:8b", atelier="chat")
            prompt = rt.store.new_session(provider="ollama", model="qwen3:8b", atelier="prompt")
            code = rt.store.new_session(provider="ollama", model="qwen3:8b", atelier="code")
            chat_registry, _ = rt._tools_for(get_atelier("chat"), record=chat)
            self.assertIsNotNone(chat_registry.get("web_search"))
            self.assertIsNotNone(chat_registry.get("web_fetch"))
            for atelier_id, record in (("prompt", prompt), ("code", code)):
                registry, _ = rt._tools_for(get_atelier(atelier_id), record=record)
                self.assertIsNone(registry.get("web_search"))
                self.assertIsNone(registry.get("web_fetch"))
            # Missing key: tools omitted but Chat keeps its other tools.
            rt_missing = AgentRuntime(
                SessionStore(root / "sessions2"), env={},
                settings_path_fn=lambda: path,
                web_tool_adapter_factory=web_factory, web_tool_resolver=_public_resolver,
            )
            chat2 = rt_missing.store.new_session(provider="ollama", model="qwen3:8b", atelier="chat")
            registry2, _ = rt_missing._tools_for(get_atelier("chat"), record=chat2)
            self.assertIsNone(registry2.get("web_search"))
            self.assertIsNotNone(registry2.get("poc_echo"))
            statuses = rt_missing._web_tool_statuses(get_atelier("chat"))
            self.assertEqual(statuses["search"]["state"], "missing_key")

    def test_chat_turn_executes_web_search_and_warns_when_unconfigured(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = _write_settings(root)
            catalog = load_providers_config(path)
            adapter = FakeWebAdapter()
            web_factory = WebToolAdapterFactory()
            web_factory.register("ollama", lambda http_post=None: adapter)
            fake = LLMFactory(catalog, script=[
                ("tool", "web_search", {"query": "hello"}),
                ("content", "final"),
            ])
            rt = AgentRuntime(
                SessionStore(root / "sessions"), env={"WEB_TEST_KEY": "secret"},
                settings_path_fn=lambda: path,
                web_tool_adapter_factory=web_factory, web_tool_resolver=_public_resolver,
            )
            rt.factory = lambda: fake
            record = rt.new_session(provider="ollama", model="qwen3:8b", atelier="chat")
            started = rt.start_turn(record["id"], "search please")
            state = _wait(rt, started["turn_id"], "chat")
            self.assertEqual(state["status"], "completed", state.get("error"))
            self.assertEqual(state["tool_events"][0]["name"], "web_search")
            self.assertIn("Snippet A", state["tool_events"][0]["result"])
            self.assertEqual(state["web_tools"]["search"]["state"], "ready")
            self.assertIsNone(state["web_tool_warning"])
            names = [item["function"]["name"] for item in fake.seen_tools[0]]
            self.assertIn("web_search", names)
            self.assertIn("web_fetch", names)
            self.assertEqual(adapter.calls[0][1], "hello")

            # Unconfigured web_tools: chat still works, tools omitted, warning present.
            path2 = root / "settings2.toml"
            path2.write_text('''
[providers]
default = "ollama"
[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
''', encoding="utf-8")
            catalog2 = load_providers_config(path2)
            fake2 = LLMFactory(catalog2, script=[("content", "simple")])
            rt2 = AgentRuntime(
                SessionStore(root / "sessions2"), env={},
                settings_path_fn=lambda: path2,
                web_tool_adapter_factory=web_factory,
            )
            rt2.factory = lambda: fake2
            rec2 = rt2.new_session(provider="ollama", model="qwen3:8b", atelier="chat")
            started2 = rt2.start_turn(rec2["id"], "hi")
            state2 = _wait(rt2, started2["turn_id"], "chat")
            self.assertEqual(state2["status"], "completed", state2.get("error"))
            self.assertEqual(state2["web_tools"]["search"]["state"], "unconfigured")
            self.assertIn("unavailable", state2["web_tool_warning"])
            names2 = [item["function"]["name"] for item in fake2.seen_tools[0]]
            self.assertNotIn("web_search", names2)
            self.assertIn("poc_echo", names2)
            self.assertEqual(state2["content"], "simple")


if __name__ == "__main__":
    unittest.main()
