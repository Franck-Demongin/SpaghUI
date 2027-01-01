"""PRD-026 T01 tests: atelier-owned session configuration updates (no network)."""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import ProviderConfigError  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
"""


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


class SessionConfigTests(unittest.TestCase):
    def _runtime(self, folder: Path) -> AgentRuntime:
        settings = folder / "settings.toml"
        settings.write_text(SETTINGS, encoding="utf-8")

        def fetch(url, **kwargs):
            if url.endswith("/api/tags"):
                return {"models": [{
                    "name": "qwen3:8b",
                    "capabilities": ["completion", "tools", "thinking"],
                }]}
            return None

        return AgentRuntime(
            SessionStore(folder / "sessions"), env={},
            settings_path_fn=lambda: settings,
            factory_kwargs={"fetch_json": fetch},
        )

    def test_update_persists_immediately_and_returns_decorated_record(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record = rt.new_session(provider="ollama", model="qwen3:8b",
                                    thinking="off", prompt_profile="text", atelier="prompt")
            updated = rt.update_session_config(
                record["id"], atelier="prompt",
                provider="ollama", model="qwen3:8b", thinking="on",
                prompt_profile="fibo2_vgl",
            )
            self.assertEqual(updated["provider"], "ollama")
            self.assertEqual(updated["model"], "qwen3:8b")
            self.assertEqual(updated["thinking"], "on")
            self.assertEqual(updated["prompt_profile"], "fibo2_vgl")
            self.assertIn("messages", updated)
            self.assertIn("compactions", updated)
            self.assertIn("resources", updated)
            raw = json.loads(
                (root / "sessions" / "prompt" / f"{record['id']}.json").read_text(encoding="utf-8")
            )
            self.assertEqual(raw["thinking"], "on")
            self.assertEqual(raw["prompt_profile"], "fibo2_vgl")

    def test_update_route_persists_and_validates(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record = rt.new_session(provider="ollama", model="qwen3:8b",
                                    thinking="off", prompt_profile="text", atelier="prompt")
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, payload = _call_route(
                    "POST", "/api/nex_agent/prompt/session/config",
                    {"session_id": record["id"], "provider": "ollama",
                     "model": "qwen3:8b", "thinking": "on",
                     "prompt_profile": "fibo2_vgl"},
                )
                self.assertEqual(status, 200)
                self.assertEqual(payload["thinking"], "on")
                self.assertEqual(payload["prompt_profile"], "fibo2_vgl")
                status, error = _call_route(
                    "POST", "/api/nex_agent/prompt/session/config",
                    {"session_id": record["id"], "thinking": "nope"},
                )
                self.assertEqual(status, 400)
                self.assertIn("thinking", error["error"])
                status, error = _call_route(
                    "POST", "/api/nex_agent/prompt/session/config",
                    {"session_id": record["id"], "provider": "missing"},
                )
                self.assertEqual(status, 400)
                self.assertIn("provider inconnu", error["error"])
                status, error = _call_route(
                    "POST", "/api/nex_agent/prompt/session/config",
                    {"session_id": record["id"], "prompt_profile": "missing"},
                )
                self.assertEqual(status, 400)
                self.assertIn("Unknown prompt profile", error["error"])
            loaded = rt.get_session(record["id"], "prompt")
            self.assertEqual(loaded["thinking"], "on")
            self.assertEqual(loaded["prompt_profile"], "fibo2_vgl")

    def test_wrong_atelier_and_active_turn_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            prompt = rt.new_session(provider="ollama", model="qwen3:8b", atelier="prompt")
            code = rt.new_session(provider="ollama", model="qwen3:8b", atelier="code")
            with self.assertRaises(ValueError):
                rt.update_session_config(prompt["id"], atelier="code", thinking="on")
            with self.assertRaises(ValueError):
                rt.update_session_config(code["id"], atelier="prompt", thinking="on")
            rt._turns["t_active"] = {
                "session_id": prompt["id"], "atelier": "prompt", "status": "running",
            }
            with self.assertRaises(ValueError) as ctx:
                rt.update_session_config(prompt["id"], atelier="prompt", thinking="on")
            self.assertIn("turn is active", str(ctx.exception))
            self.assertEqual(rt.get_session(prompt["id"], "prompt")["thinking"], "")

    def test_new_session_validates_config_and_chat_requires_session(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            with self.assertRaises(ProviderConfigError):
                rt.new_session(provider="missing")
            with self.assertRaises(ProviderConfigError):
                rt.new_session(provider="ollama", model="qwen3:8b", thinking="nope")
            with self.assertRaises(ValueError):
                rt.new_session(provider="ollama", model="qwen3:8b", prompt_profile="nope")
            created = rt.new_session(provider="ollama", model="qwen3:8b",
                                     thinking="on", prompt_profile="fibo2_vgl")
            self.assertEqual(created["thinking"], "on")
            self.assertEqual(created["prompt_profile"], "fibo2_vgl")
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, error = _call_route(
                    "POST", "/api/nex_agent/prompt/chat", {"message": "hi"},
                )
                self.assertEqual(status, 400)
                self.assertIn("session_id is required", error["error"])

    def test_legacy_unscoped_session_routes_are_removed(self):
        for method, path in (
            ("POST", "/api/nex_agent/session/new"),
            ("GET", "/api/nex_agent/sessions"),
            ("GET", "/api/nex_agent/session"),
            ("POST", "/api/nex_agent/chat"),
            ("GET", "/api/nex_agent/poll"),
            ("POST", "/api/nex_agent/stop"),
            ("POST", "/api/nex_agent/compact"),
            ("POST", "/api/nex_agent/approval"),
        ):
            with self.subTest(path=path):
                self.assertIsNone(routes_module.ROUTES.match(method, path))
        for method, path in (
            ("POST", "/api/nex_agent/prompt/chat"),
            ("POST", "/api/nex_agent/code/chat"),
            ("POST", "/api/nex_agent/prompt/session/config"),
            ("POST", "/api/nex_agent/code/session/config"),
        ):
            with self.subTest(scoped=path):
                self.assertIsNotNone(routes_module.ROUTES.match(method, path))

    def test_commit_turn_never_overwrites_session_config(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = self._runtime(root)
            record = rt.new_session(provider="ollama", model="qwen3:8b",
                                    thinking="on", prompt_profile="fibo2_vgl", atelier="prompt")
            before = {key: record[key] for key in ("provider", "model", "thinking", "prompt_profile")}
            turn = {
                "provider": "other", "model": "other-model", "thinking": "off",
                "prompt_profile": "text", "atelier": "prompt",
                "status": "completed", "tool_events": [],
            }
            rt._commit_turn(record, "hi", turn)
            after = rt.get_session(record["id"], "prompt")
            self.assertEqual({key: after[key] for key in before}, before)
            with self.assertRaises(ValueError) as ctx:
                rt.start_turn(None, "hi")
            self.assertIn("session_id is required", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
