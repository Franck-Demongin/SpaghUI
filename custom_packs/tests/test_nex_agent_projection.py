"""PRD-024 T01: session v2 entries, compaction projection and raw retention."""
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

from custom_packs.nex.nex_agent import context_projection as PROJ  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatMessage,
    ChatSession,
    ChatStats,
    StreamEvent,
    load_providers_config,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402


def _entries():
    return [
        {"id": "e1", "type": "message", "role": "user", "content": "Premier"},
        {"id": "e2", "type": "message", "role": "assistant", "content": "Je lis",
         "tool_calls": [{"id": "c1", "type": "function",
                         "function": {"name": "read_text_file", "arguments": "{}"}}]},
        {"id": "e3", "type": "message", "role": "tool", "content": "contenu",
         "tool_call_id": "c1", "tool_name": "read_text_file"},
        {"id": "e4", "type": "message", "role": "assistant", "content": "Fini",
         "stats": {"prompt_tokens": 10}, "context": {"window": 32768}},
        {"id": "e5", "type": "message", "role": "user", "content": "Deuxième"},
        {"id": "e6", "type": "message", "role": "assistant", "content": "Réponse 2"},
    ]


class ProjectionTests(unittest.TestCase):
    def test_without_compaction_all_raw_entries_projected(self):
        entries = _entries()
        kept = PROJ.active_entries(entries)
        self.assertEqual([e["id"] for e in kept], ["e1", "e2", "e3", "e4", "e5", "e6"])
        projected = PROJ.projected_messages(entries)
        self.assertEqual(projected, kept)
        # Tool call / tool result pair preserved.
        self.assertEqual(projected[1]["role"], "assistant")
        self.assertEqual(projected[1]["tool_calls"][0]["id"], "c1")
        self.assertEqual(projected[2]["role"], "tool")
        self.assertEqual(projected[2]["tool_call_id"], "c1")

    def test_compaction_projects_summary_plus_kept_entries(self):
        entries = _entries()
        entries.append({
            "id": "c1", "type": "compaction", "summary": "Résumé précédent",
            "first_kept_entry_id": "e4", "tokens_before": 9000,
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
            "details": {"read_files": ["a.txt"], "modified_files": []},
            "reason": "threshold",
        })
        projected = PROJ.projected_messages(entries)
        self.assertEqual(len(projected), 4)  # summary + e4, e5, e6
        self.assertEqual(projected[0]["role"], "user")
        self.assertIn("Résumé précédent", projected[0]["content"])
        self.assertIn(PROJ.COMPACTION_SUMMARY_PREFIX.strip()[:20], projected[0]["content"])
        self.assertEqual([item["id"] for item in projected[1:]], ["e4", "e5", "e6"])
        # Raw entries (including summarized ones and compaction) remain intact.
        self.assertEqual(len(entries), 7)
        self.assertEqual(len(PROJ.derive_compactions(entries)), 1)

    def test_repeated_compaction_uses_latest_boundary(self):
        entries = _entries()
        entries.append({"id": "c1", "type": "compaction", "summary": "S1",
                        "first_kept_entry_id": "e4", "tokens_before": 5000})
        entries.append({"id": "c2", "type": "compaction", "summary": "S2",
                        "first_kept_entry_id": "e6", "tokens_before": 4000})
        projected = PROJ.projected_messages(entries)
        self.assertEqual(len(projected), 2)  # summary c2 + e6
        self.assertIn("S2", projected[0]["content"])
        self.assertNotIn("S1", projected[0]["content"])
        self.assertEqual(projected[1]["id"], "e6")

    def test_retain_none_compaction_keeps_only_following_entries(self):
        entries = _entries()
        entries.append({"id": "c1", "type": "compaction", "summary": "Tout résumé",
                        "first_kept_entry_id": "c1", "tokens_before": 5000})
        self.assertEqual(PROJ.active_entries(entries), [])
        entries.append({"id": "e7", "type": "message", "role": "user", "content": "Après"})
        kept = PROJ.active_entries(entries)
        self.assertEqual([e["id"] for e in kept], ["e7"])

    def test_cut_never_used_tool_result_and_boundary_pair_kept(self):
        entries = _entries()
        entries.append({"id": "c1", "type": "compaction", "summary": "S",
                        "first_kept_entry_id": "e3", "tokens_before": 5000})
        # Even if a boundary targets a tool entry, projection keeps it and its call
        # is still available when the boundary is at the assistant level.
        projected = PROJ.projected_messages(entries)
        self.assertEqual([e["id"] for e in projected[1:]], ["e3", "e4", "e5", "e6"])

    def test_derived_display_messages_group_tools_and_assistant_steps(self):
        entries = _entries()
        entries.append({"id": "c1", "type": "compaction", "summary": "S",
                        "first_kept_entry_id": "e5", "tokens_before": 1})
        messages = PROJ.derive_display_messages(entries)
        # Compaction entries are not UI messages; raw turn aggregated as before.
        self.assertEqual([m["role"] for m in messages],
                         ["user", "tool", "assistant", "user", "assistant"])
        self.assertEqual(messages[1]["tool_name"], "read_text_file")
        self.assertEqual(messages[2]["content"], "Je lis\n\nFini")
        self.assertEqual(messages[2]["stats"], {"prompt_tokens": 10})
        self.assertEqual(messages[2]["context"], {"window": 32768})
        self.assertEqual(messages[3]["content"], "Deuxième")


class _FakeRuntime:
    def stop(self):
        pass


class _ReplayFactory:
    """Scripted provider that records the history projected for each call."""

    def __init__(self, catalog):
        self.catalog = catalog
        self.calls = []
        self.calls_count = 0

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

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls.append((message, [
                {"role": m.role, "content": m.content,
                 "tool_calls": m.tool_calls, "tool_call_id": m.tool_call_id}
                for m in chat_session.history
            ]))
            self.calls_count += 1
            if self.calls_count == 1:
                call = {"id": "call_1", "type": "function",
                        "function": {"name": "list_directory", "arguments": '{"path":"data"}'}}
                chat_session.last_tool_calls = [call]
                chat_session.last_stats = ChatStats(prompt_tokens=100, completion_tokens=5, total_s=0.1)
                yield StreamEvent("tool_call", call["function"]["arguments"], name="list_directory")
            else:
                chat_session.last_tool_calls = []
                chat_session.last_stats = ChatStats(prompt_tokens=200, completion_tokens=4, total_s=0.1)
                yield StreamEvent("content", "ok")
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


class RuntimeV2Tests(unittest.TestCase):
    def test_raw_entries_persist_and_tool_pairs_replay_next_turn(self):
        settings = ('[providers]\ndefault="ollama"\n[providers.ollama]\n'
                    'kind="ollama-native"\ndefault_model="m"\n')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "settings.toml"
            path.write_text(settings, encoding="utf-8")
            (root / "data").mkdir()
            catalog = load_providers_config(path)
            factory = _ReplayFactory(catalog)
            store = SessionStore(root / "sessions")
            rt = AgentRuntime(store, project_root=root, env={},
                              settings_path_fn=lambda: path)
            rt.factory = lambda: factory
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="code")["id"], "go", atelier="code")
            for _ in range(500):
                state = rt.turn_state(started["turn_id"], "code")
                if state["status"] in {"completed", "error", "stopped"}:
                    break
                time.sleep(0.004)
            self.assertEqual(state["status"], "completed")
            session = rt.get_session(started["session_id"], "code")
            raw_roles = [(e.get("role"), e.get("type")) for e in session["entries"]]
            self.assertEqual(raw_roles, [
                ("user", "message"), ("assistant", "message"),
                ("tool", "message"), ("assistant", "message"),
            ])
            self.assertEqual([m["role"] for m in session["messages"]],
                             ["user", "tool", "assistant"])
            # Second turn replays raw assistant tool_calls + tool result pair.
            started2 = rt.start_turn(started["session_id"], "encore", atelier="code")
            for _ in range(500):
                state2 = rt.turn_state(started2["turn_id"], "code")
                if state2["status"] in {"completed", "error", "stopped"}:
                    break
                time.sleep(0.004)
            self.assertEqual(state2["status"], "completed")
            history = factory.calls[-1][1]
            self.assertEqual([m["role"] for m in history],
                             ["user", "assistant", "tool", "assistant"])
            self.assertEqual(history[1]["tool_calls"][0]["id"], "call_1")
            self.assertEqual(history[2]["tool_call_id"], "call_1")
            self.assertEqual(factory.seen_max_history, 0)
            # Persisted JSON is canonical (entries only, derived views on load).
            raw_json = json.loads((root / "sessions" / "code" / (started["session_id"] + ".json"))
                                  .read_text(encoding="utf-8"))
            self.assertIn("entries", raw_json)
            self.assertNotIn("messages", raw_json)
            self.assertEqual(len(raw_json["entries"]), 6)


if __name__ == "__main__":
    unittest.main()
