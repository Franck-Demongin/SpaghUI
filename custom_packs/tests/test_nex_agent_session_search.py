"""PRD-033 T01 tests: session search, pagination and summary cache (no network)."""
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
from custom_packs.nex.nex_agent import sessions as sessions_module  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import MAX_SESSIONS, SessionStore  # noqa: E402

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


class SessionSearchTests(unittest.TestCase):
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

    def _seed(self, store: SessionStore, count: int, atelier: str = "chat") -> list[dict]:
        created = []
        base = time.time() - count
        for index in range(count):
            record = store.new_session(
                provider="ollama", model=f"m{index % 3}", atelier=atelier,
                title=f"Session numéro {index:02d}" if index % 2 == 0 else f"Other chat {index:02d}",
            )
            record["entries"] = [
                {"id": f"e{index}", "type": "message", "role": "user",
                 "content": f"contenu spécial {index}"},
                {"id": f"a{index}", "type": "message", "role": "assistant",
                 "content": f"réponse {index}"},
            ]
            record = store.save(record)
            record["updated_at"] = base + index
            record = store.save(record)
            created.append(record)
        return created

    def test_search_limited_to_title_case_accent_terms(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SessionStore(Path(folder) / "sessions")
            first = store.new_session(provider="ollama", model="qwen3:8b",
                                      atelier="chat", title="Éclair Lumineux")
            first["entries"] = [
                {"id": "e1", "type": "message", "role": "user",
                 "content": "Un aperçu de paysage"},
                {"id": "e2", "type": "message", "role": "assistant",
                 "content": "Voici le statut de la session"},
            ]
            store.save(first)
            second = store.new_session(provider="basalt", model="muse-stq30",
                                       atelier="chat", title="Autre chose")
            second["entries"] = [{"id": "e2", "type": "message", "role": "user",
                                  "content": "code python"}]
            store.save(second)
            self.assertEqual([s["id"] for s in store.list_page("chat", query="eclair lumineux")["sessions"]],
                             [first["id"]])
            self.assertEqual([s["id"] for s in store.list_page("chat", query="ECLAIR")["sessions"]],
                             [first["id"]])
            self.assertEqual([s["id"] for s in store.list_page("chat", query="eclair autre")["sessions"]], [])
            # Provider, model, preview and message content are not searched (PRD-049).
            for excluded in ("BASALT", "muse-stq30", "qwen3", "paysage", "statut", "python", "tu"):
                self.assertEqual(store.list_page("chat", query=excluded)["sessions"], [], excluded)
            # The hidden preview field was removed from session summaries.
            summary = store.list_page("chat")["sessions"][0]
            self.assertNotIn("preview", summary)
            self.assertEqual(store.list_page("chat", query="absent")["total"], 0)
            # Prompt/Code legacy list() shape is unchanged.
            self.assertEqual(len(store.list("chat")), 2)

    def test_pagination_total_has_more_and_cap_50(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SessionStore(Path(folder) / "sessions")
            self._seed(store, 55)
            self.assertEqual(len(store.list("chat")), MAX_SESSIONS)
            page1 = store.list_page("chat", limit=30, offset=0)
            self.assertEqual(len(page1["sessions"]), 30)
            self.assertEqual(page1["total"], 50)
            self.assertTrue(page1["has_more"])
            page2 = store.list_page("chat", limit=30, offset=30)
            self.assertEqual(len(page2["sessions"]), 20)
            self.assertEqual(page2["total"], 50)
            self.assertFalse(page2["has_more"])
            self.assertEqual(page2["offset"], 30)
            # No duplicate ids across pages; newest updated_at first.
            ids = [item["id"] for item in page1["sessions"] + page2["sessions"]]
            self.assertEqual(len(ids), len(set(ids)))
            updated = [item["updated_at"] for item in page1["sessions"]]
            self.assertEqual(updated, sorted(updated, reverse=True))
            # limit above cap is clamped to 50.
            self.assertEqual(store.list_page("chat", limit=999)["limit"], 50)
            self.assertEqual(len(store.list_page("chat", limit=999)["sessions"]), 50)

    def test_search_pagination_isolated_by_atelier_and_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SessionStore(Path(folder) / "sessions")
            for index in range(5):
                store.new_session(provider="ollama", model="m", atelier="chat",
                                  title=f"Chat match {index}")
                store.new_session(provider="ollama", model="m", atelier="prompt",
                                  title=f"Prompt match {index}")
            page = store.list_page("chat", query="match", limit=2, offset=2)
            self.assertEqual(page["total"], 5)
            self.assertEqual(len(page["sessions"]), 2)
            self.assertTrue(page["has_more"])
            self.assertTrue(all(item["atelier"] == "chat" for item in page["sessions"]))
            with self.assertRaises(ValueError):
                store.list_page("chat", limit=0)
            with self.assertRaises(ValueError):
                store.list_page("chat", limit="2")
            with self.assertRaises(ValueError):
                store.list_page("chat", offset=-1)
            with self.assertRaises(ValueError):
                store.list_page("chat", query=123)

    def test_summary_cache_reused_and_invalidated(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SessionStore(Path(folder) / "sessions")
            first = store.new_session(provider="ollama", model="m", atelier="chat",
                                      title="Cache initial")
            with mock.patch.object(sessions_module.json, "loads",
                                   wraps=json.loads) as loads:
                self.assertEqual(len(store.list_page("chat")["sessions"]), 1)
                self.assertEqual(loads.call_count, 1)
                store.list_page("chat", query="cache")
                self.assertEqual(loads.call_count, 1)
                # Rename/save invalidates the cached summary.
                record = store.require(first["id"], "chat")
                record["title"] = "Cache renommé"
                store.save(record)
                loads.reset_mock()
                page = store.list_page("chat", query="renomme")
                self.assertEqual(page["total"], 1)
                self.assertEqual(page["sessions"][0]["title"], "Cache renommé")
                self.assertEqual(loads.call_count, 1)
                # Delete invalidates/removes the entry.
                store.delete(first["id"], "chat")
                self.assertEqual(store.list_page("chat")["total"], 0)

    def test_route_search_pagination_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            rt = self._runtime(Path(folder))
            for index in range(4):
                rt.new_session(provider="ollama", model="qwen3:8b", atelier="chat",
                               title=f"Chat alpha {index}")
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, payload = _call_route("GET", "/api/nex_agent/chat/sessions")
                self.assertEqual(status, 200)
                self.assertEqual(len(payload["sessions"]), 4)
                self.assertEqual(payload["total"], 4)
                self.assertFalse(payload["has_more"])
                status, payload = _call_route(
                    "GET", "/api/nex_agent/chat/sessions?q=alpha&limit=2&offset=0",
                )
                self.assertEqual(status, 200)
                self.assertEqual(len(payload["sessions"]), 2)
                self.assertEqual(payload["total"], 4)
                self.assertTrue(payload["has_more"])
                self.assertEqual(payload["query"], "alpha")
                status, payload = _call_route(
                    "GET", "/api/nex_agent/chat/sessions?q=alpha&limit=2&offset=2",
                )
                self.assertFalse(payload["has_more"])
                status, error = _call_route(
                    "GET", "/api/nex_agent/chat/sessions?limit=abc",
                )
                self.assertEqual(status, 400)
                self.assertIn("positive integer", error["error"])
                status, error = _call_route(
                    "GET", "/api/nex_agent/chat/sessions?offset=-1",
                )
                self.assertEqual(status, 400)
                self.assertIn("non-negative", error["error"])


if __name__ == "__main__":
    unittest.main()
