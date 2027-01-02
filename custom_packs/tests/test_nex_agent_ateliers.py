"""PRD-017 T01 tests: atelier contract, isolated sessions/turns and scoped routes."""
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
from custom_packs.nex.nex_agent.ateliers import get_atelier, list_ateliers_payload, normalize_atelier  # noqa: E402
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


class FakeFactory:
    def __init__(self, catalog):
        self.catalog = catalog
        self.ensured = []
        self.calls = []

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
        chat = ChatSession(
            url=spec.chat_url, model=mid, system_prompt=system_prompt,
            max_history=max_history, thinking=thinking, max_tokens=max_tokens,
        )
        chat.tools = list(tools or [])
        return chat

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        self.ensured.append((list(provider_ids), dict(models_by_provider or {})))

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls.append((chat_session, message, list(images or [])))
            yield StreamEvent("content", f"ok:{message or ''}")
        return run

    def runtime(self, provider_id):
        return FakeRuntime()

    def stop(self):
        pass


def _runtime(folder: Path):
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    catalog = load_providers_config(path)
    fake = FakeFactory(catalog)
    store = SessionStore(folder / "sessions")
    rt = AgentRuntime(store, project_root=folder, env={},
                      settings_path_fn=lambda: path)
    rt.factory = lambda: fake
    return rt, fake


def _wait(rt, turn_id, atelier=None):
    for _ in range(300):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] not in {"running", "stopping"}:
            return state
        time.sleep(0.005)
    raise AssertionError("turn did not finish")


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


class AtelierRegistryTests(unittest.TestCase):
    def test_chat_prompt_and_code_registry_capabilities_and_prompts(self):
        self.assertEqual([item["id"] for item in list_ateliers_payload()],
                         ["chat", "prompt", "code"])
        payloads = {item["id"]: item for item in list_ateliers_payload()}
        self.assertIs(payloads["code"]["hitl"], True)
        self.assertIs(payloads["prompt"]["hitl"], False)
        self.assertIs(payloads["chat"]["hitl"], False)
        self.assertEqual(normalize_atelier(""), "chat")
        self.assertEqual(get_atelier("code").id, "code")
        self.assertEqual(get_atelier("chat").id, "chat")
        self.assertIn("Chat", get_atelier("chat").system_prompt())
        self.assertIn("Code", get_atelier("code").system_prompt())
        self.assertIn("custom_nodes", get_atelier("code").system_prompt())
        expected_capabilities = {
            "sessions", "sidebar", "attachments.images", "attachments.text",
            "tools", "web.search", "web.fetch", "prompt_profiles", "sandbox",
            "hitl", "validation", "compaction", "outputs.finalize",
        }
        for payload in payloads.values():
            self.assertEqual(set(payload["capabilities"]), expected_capabilities)
        chat_caps = payloads["chat"]["capabilities"]
        self.assertIs(chat_caps["sidebar"], True)
        self.assertIs(chat_caps["attachments.text"], True)
        self.assertIs(chat_caps["tools"], True)
        self.assertIs(chat_caps["web.search"], True)
        self.assertIs(chat_caps["web.fetch"], True)
        self.assertIs(chat_caps["prompt_profiles"], False)
        self.assertIs(chat_caps["hitl"], False)
        self.assertIs(chat_caps["validation"], False)
        self.assertIs(payloads["code"]["capabilities"]["sandbox"], True)
        self.assertIs(payloads["prompt"]["capabilities"]["outputs.finalize"], True)
        with self.assertRaises(ValueError):
            normalize_atelier("workflow")


class HitlSwitchRouteTests(unittest.TestCase):
    def test_hitl_switch_route_persists_and_validates_atelier(self):
        with tempfile.TemporaryDirectory() as folder:
            rt, _fake = _runtime(Path(folder))
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                rt, _fake = _runtime(Path(folder))
                code = rt.new_session(provider="ollama", model="m", atelier="code")
                status, payload = _call_route("POST", "/api/nex_agent/code/session/hitl", {
                    "session_id": code["id"], "auto_approve_owned": True,
                })
                self.assertEqual(status, 200)
                self.assertTrue(payload["auto_approve_owned"])
                saved = rt.get_session(code["id"], "code")
                self.assertTrue(saved["auto_approve_owned"])
                mode = [e for e in saved["audit"] if e["kind"] == "approval_mode"][-1]
                self.assertEqual(mode["mode"], "auto_session")
                self.assertEqual(mode["atelier"], "code")

                status, payload = _call_route("POST", "/api/nex_agent/code/session/hitl", {
                    "session_id": code["id"], "auto_approve_owned": False,
                })
                self.assertEqual(status, 200)
                self.assertFalse(payload["auto_approve_owned"])
                saved = rt.get_session(code["id"], "code")
                self.assertFalse(saved["auto_approve_owned"])
                mode = [e for e in saved["audit"] if e["kind"] == "approval_mode"][-1]
                self.assertEqual(mode["mode"], "strict")

                # Prompt has no HITL capability and cannot use the switch.
                prompt = rt.new_session(provider="ollama", model="m", atelier="prompt")
                status, error = _call_route("POST", "/api/nex_agent/prompt/session/hitl", {
                    "session_id": prompt["id"], "auto_approve_owned": True,
                })
                self.assertEqual(status, 400)
                self.assertIn("HITL", error["error"])
                self.assertFalse(rt.get_session(prompt["id"], "prompt")["auto_approve_owned"])
                # Cross-atelier and malformed requests are rejected.
                status, error = _call_route("POST", "/api/nex_agent/code/session/hitl", {
                    "session_id": prompt["id"], "auto_approve_owned": True,
                })
                self.assertEqual(status, 400)
                status, error = _call_route("POST", "/api/nex_agent/code/session/hitl", {
                    "session_id": code["id"], "auto_approve_owned": "yes",
                })
                self.assertEqual(status, 400)
                status, error = _call_route("POST", "/api/nex_agent/code/session/hitl", {
                    "session_id": "s_missing", "auto_approve_owned": True,
                })
                self.assertEqual(status, 400)


class SessionIsolationTests(unittest.TestCase):
    def test_sessions_are_namespaced_per_atelier(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            store = SessionStore(root / "sessions")
            session = store.new_session(provider="ollama", model="m")
            prompt = store.new_session(provider="ollama", model="m", atelier="prompt")
            code = store.new_session(provider="ollama", model="m", atelier="code")
            self.assertEqual(session["atelier"], "chat")
            self.assertTrue((root / "sessions" / "chat" / f"{session['id']}.json").is_file())
            self.assertTrue((root / "sessions" / "prompt" / f"{prompt['id']}.json").is_file())
            self.assertTrue((root / "sessions" / "code" / f"{code['id']}.json").is_file())
            self.assertEqual([s["id"] for s in store.list("prompt")], [prompt["id"]])
            self.assertEqual([s["id"] for s in store.list("chat")], [session["id"]])
            self.assertEqual([s["id"] for s in store.list("code")], [code["id"]])
            self.assertIsNone(store.get(code["id"], "prompt"))
            self.assertIsNone(store.get(prompt["id"], "code"))
            self.assertIsNone(store.get(session["id"], "prompt"))


class RuntimeIsolationTests(unittest.TestCase):
    def test_turn_and_session_are_scoped_by_atelier(self):
        with tempfile.TemporaryDirectory() as folder:
            rt, fake = _runtime(Path(folder))
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "hello", atelier="code")
            self.assertEqual(started["atelier"], "code")
            state = _wait(rt, started["turn_id"], "code")
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["atelier"], "code")
            self.assertIn("Code", fake.calls[0][0].system_prompt)
            code_session = rt.get_session(started["session_id"], "code")
            self.assertEqual(code_session["atelier"], "code")
            self.assertTrue(code_session["audit"])
            self.assertEqual(rt.list_sessions("prompt"), [])
            self.assertEqual(len(rt.list_sessions("code")), 1)
            with self.assertRaises(ValueError):
                rt.get_session(started["session_id"], "prompt")
            with self.assertRaises(ValueError):
                rt.start_turn(started["session_id"], "wrong atelier", atelier="prompt")
            with self.assertRaises(ValueError):
                rt.turn_state(started["turn_id"], "prompt")
            with self.assertRaises(ValueError):
                rt.stop_turn(turn_id=started["turn_id"], atelier="prompt")

    def test_prompt_system_prompt_is_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            rt, fake = _runtime(Path(folder))
            started = rt.start_turn(
                rt.new_session(provider="ollama", atelier="prompt")["id"],
                "hello", atelier="prompt",
            )
            _wait(rt, started["turn_id"], "prompt")
            from custom_packs.nex.nex_agent.prompts import compose_system_prompt
            self.assertEqual(fake.calls[0][0].system_prompt, compose_system_prompt("text"))
            self.assertEqual(rt.get_session(started["session_id"], "prompt")["atelier"], "prompt")


class ScopedRouteTests(unittest.TestCase):
    def test_scoped_sessions_chat_and_poll(self):
        with tempfile.TemporaryDirectory() as folder:
            rt, _fake = _runtime(Path(folder))
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, code_new = _call_route("POST", "/api/nex_agent/code/session/new",
                                               {"provider": "ollama", "model": "qwen3:8b"})
                self.assertEqual(status, 200)
                self.assertEqual(code_new["atelier"], "code")
                status, prompt_new = _call_route("POST", "/api/nex_agent/prompt/session/new",
                                                 {"provider": "ollama", "model": "qwen3:8b"})
                self.assertEqual(status, 200)
                self.assertEqual(prompt_new["atelier"], "prompt")
                status, chat_new = _call_route("POST", "/api/nex_agent/chat/session/new",
                                               {"provider": "ollama", "model": "qwen3:8b"})
                self.assertEqual(status, 200)
                self.assertEqual(chat_new["atelier"], "chat")
                status, code_list = _call_route("GET", "/api/nex_agent/code/sessions")
                self.assertEqual([s["id"] for s in code_list["sessions"]], [code_new["id"]])
                status, prompt_list = _call_route("GET", "/api/nex_agent/prompt/sessions")
                self.assertEqual([s["id"] for s in prompt_list["sessions"]], [prompt_new["id"]])
                status, chat_list = _call_route("GET", "/api/nex_agent/chat/sessions")
                self.assertEqual([s["id"] for s in chat_list["sessions"]], [chat_new["id"]])
                status, cross = _call_route(
                    "GET", f"/api/nex_agent/prompt/session?id={chat_new['id']}")
                self.assertEqual(status, 404)
                status, started = _call_route("POST", "/api/nex_agent/code/chat",
                                              {"session_id": code_new["id"], "message": "hi"})
                self.assertEqual(status, 200)
                turn_id = started["turn_id"]
                for _ in range(200):
                    status, state = _call_route("GET", f"/api/nex_agent/code/poll?turn_id={turn_id}")
                    if state["status"] != "running":
                        break
                    time.sleep(0.005)
                self.assertEqual(state["status"], "completed")
                # A code turn/session cannot be read through the prompt scope.
                status, wrong = _call_route("GET", f"/api/nex_agent/prompt/poll?turn_id={turn_id}")
                self.assertEqual(status, 404)
                status, wrong_session = _call_route(
                    "GET", f"/api/nex_agent/prompt/session?id={code_new['id']}")
                self.assertEqual(status, 404)
                status, providers = _call_route("GET", "/api/nex_agent/providers")
                self.assertEqual([a["id"] for a in providers["ateliers"]],
                                 ["chat", "prompt", "code"])
                from custom_packs.nex.nex_agent.version import VERSION
                self.assertEqual(providers["version"], VERSION)


if __name__ == "__main__":
    unittest.main()
