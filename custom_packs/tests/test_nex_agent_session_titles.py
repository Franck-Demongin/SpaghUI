"""PRD-031 T01 tests: session title storage and scoped rename (no network)."""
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
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import (  # noqa: E402
    AUTO_TITLE_CHARS,
    MAX_TITLE_CHARS,
    SessionStore,
    normalize_title,
    title_from_message,
)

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


class SessionTitleTests(unittest.TestCase):
    def _runtime(self, folder: Path) -> AgentRuntime:
        settings = folder / "settings.toml"
        settings.write_text(SETTINGS, encoding="utf-8")

        def fetch(url, **kwargs):
            if url.endswith("/api/tags"):
                return {"models": [{"name": "qwen3:8b", "capabilities": ["completion"]}]}
            return None

        return AgentRuntime(
            SessionStore(folder / "sessions"), env={},
            settings_path_fn=lambda: settings,
            factory_kwargs={"fetch_json": fetch},
        )

    def test_normalization_and_auto_title(self):
        self.assertEqual(normalize_title("  Hello\n  world\t!  "), "Hello world !")
        self.assertEqual(normalize_title(""), "")
        with self.assertRaises(ValueError):
            normalize_title("   ", allow_empty=False)
        with self.assertRaises(ValueError):
            normalize_title(123)
        long_title = normalize_title("x" * (MAX_TITLE_CHARS + 20))
        self.assertLessEqual(len(long_title), MAX_TITLE_CHARS)
        self.assertTrue(long_title.endswith("…"))
        auto = title_from_message("  Première\nligne de question  ")
        self.assertEqual(auto, "Première ligne de question")
        self.assertLessEqual(len(auto), AUTO_TITLE_CHARS)
        self.assertEqual(title_from_message("   "), "New session")

    def test_title_persisted_and_listed_without_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            rt = self._runtime(Path(folder))
            created = rt.new_session(provider="ollama", model="qwen3:8b",
                                     atelier="chat", title="  Mon   titre  ")
            self.assertEqual(created["title"], "Mon titre")
            loaded = rt.get_session(created["id"], "chat")
            self.assertEqual(loaded["title"], "Mon titre")
            listed = rt.list_sessions("chat")
            self.assertEqual(listed[0]["title"], "Mon titre")
            # Old records without title are not given a derived fallback.
            raw_path = Path(folder) / "sessions" / "chat" / f"{created['id']}.json"
            raw = json.loads(raw_path.read_text(encoding="utf-8"))
            raw.pop("title", None)
            raw_path.write_text(json.dumps(raw), encoding="utf-8")
            self.assertEqual(rt.list_sessions("chat")[0]["title"], "")

    def test_rename_route_scoped_and_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            rt = self._runtime(Path(folder))
            chat = rt.new_session(provider="ollama", model="qwen3:8b",
                                  atelier="chat", title="Initial")
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, renamed = _call_route(
                    "POST", "/api/nex_agent/chat/session/rename",
                    {"session_id": chat["id"], "title": "  Titre   final "},
                )
                self.assertEqual(status, 200)
                self.assertEqual(renamed["title"], "Titre final")
                status, error = _call_route(
                    "POST", "/api/nex_agent/chat/session/rename",
                    {"session_id": chat["id"], "title": "   "},
                )
                self.assertEqual(status, 400)
                self.assertIn("Title is required", error["error"])
                status, error = _call_route(
                    "POST", "/api/nex_agent/prompt/session/rename",
                    {"session_id": chat["id"], "title": "Autre atelier"},
                )
                self.assertEqual(status, 400)
                self.assertIn("Session not found", error["error"])
                status, error = _call_route(
                    "POST", "/api/nex_agent/chat/session/rename",
                    {"session_id": "s_missing", "title": "Nope"},
                )
                self.assertEqual(status, 400)
            self.assertEqual(rt.get_session(chat["id"], "chat")["title"], "Titre final")

    def test_rename_and_delete_refused_during_active_turn(self):
        with tempfile.TemporaryDirectory() as folder:
            rt = self._runtime(Path(folder))
            chat = rt.new_session(provider="ollama", model="qwen3:8b",
                                  atelier="chat", title="Initial")
            for status in ("running", "awaiting_confirmation"):
                rt._turns["t_active"] = {
                    "session_id": chat["id"], "atelier": "chat", "status": status,
                }
                with self.assertRaises(ValueError) as ctx:
                    rt.rename_session(chat["id"], "New title", atelier="chat")
                self.assertIn("turn is active", str(ctx.exception))
                with self.assertRaises(ValueError):
                    rt.delete_session(chat["id"], "chat")
            rt._turns.clear()
            updated = rt.rename_session(chat["id"], "New title", atelier="chat")
            self.assertEqual(updated["title"], "New title")


if __name__ == "__main__":
    unittest.main()
