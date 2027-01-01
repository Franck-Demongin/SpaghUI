"""PRD-029 T02 tests: legacy sessions migration and core invisibility."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.ateliers import list_ateliers_payload  # noqa: E402
from custom_packs.nex.nex_agent.legacy_sessions import (  # noqa: E402
    migrate_legacy_sessions,
)
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402


class LegacyMigrationTests(unittest.TestCase):
    def test_moves_all_sessions_outside_core_store_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "sessions"
            destination = root / "legacy" / "sessions"
            (source / "code").mkdir(parents=True)
            legacy_record = {
                "id": "s_root", "provider": "ollama", "model": "m",
                "messages": [{"role": "assistant", "content": "old"}],
            }
            (source / "s_root.json").write_text(json.dumps(legacy_record), encoding="utf-8")
            (source / "prompt").mkdir()
            (source / "prompt" / "s_prompt.json").write_text(
                json.dumps({"id": "s_prompt", "atelier": "prompt", "entries": []}),
                encoding="utf-8",
            )
            (source / "code" / "s_code.json").write_text(
                json.dumps({"id": "s_code", "atelier": "code", "entries": []}),
                encoding="utf-8",
            )

            report = migrate_legacy_sessions(source, destination)
            self.assertEqual(sorted(report["moved"]),
                             ["code/s_code.json", "prompt/s_prompt.json", "s_root.json"])
            self.assertEqual(report["collisions"], [])
            self.assertEqual(report["errors"], [])
            self.assertEqual(list(source.rglob("*.json")), [])
            self.assertTrue((destination / "code" / "s_code.json").is_file())
            self.assertTrue((destination / "prompt" / "s_prompt.json").is_file())
            self.assertEqual(
                json.loads((destination / "s_root.json").read_text(encoding="utf-8")),
                legacy_record,
            )

            store = SessionStore(source)
            self.assertEqual(store.list(), [])
            self.assertEqual(store.list("prompt"), [])
            self.assertEqual(store.list("chat"), [])
            self.assertIsNone(store.get("s_root"))
            self.assertNotIn("legacy", [item["id"] for item in list_ateliers_payload()])

            second = migrate_legacy_sessions(source, destination)
            self.assertEqual(second["moved"], [])
            self.assertEqual(second["collisions"], [])
            self.assertTrue((destination / "code" / "s_code.json").is_file())

    def test_collision_never_overwrites_destination_or_deletes_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "sessions"
            destination = root / "legacy" / "sessions"
            (source / "chat").mkdir(parents=True)
            (destination / "chat").mkdir(parents=True)
            source_file = source / "chat" / "s_dup.json"
            dest_file = destination / "chat" / "s_dup.json"
            source_file.write_text('{"id": "s_dup", "entries": ["new"]}', encoding="utf-8")
            dest_file.write_text('{"id": "s_dup", "entries": ["old"]}', encoding="utf-8")

            report = migrate_legacy_sessions(source, destination)
            self.assertEqual(report["moved"], [])
            self.assertEqual(report["collisions"], ["chat/s_dup.json"])
            self.assertEqual(dest_file.read_text(encoding="utf-8"),
                             '{"id": "s_dup", "entries": ["old"]}')
            self.assertTrue(source_file.is_file())

    def test_restored_legacy_file_is_readable_by_core_store(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "sessions"
            destination = root / "legacy" / "sessions"
            (source / "prompt").mkdir(parents=True)
            record = {
                "id": "s_restore", "atelier": "prompt", "provider": "ollama",
                "model": "m", "entries": [], "messages": [],
            }
            (source / "prompt" / "s_restore.json").write_text(
                json.dumps(record), encoding="utf-8")
            migrate_legacy_sessions(source, destination)
            store = SessionStore(source)
            self.assertEqual(store.list("prompt"), [])
            restored = source / "prompt" / "s_restore.json"
            restored.parent.mkdir(parents=True, exist_ok=True)
            restored.write_bytes((destination / "prompt" / "s_restore.json").read_bytes())
            self.assertEqual(store.require("s_restore", "prompt")["id"], "s_restore")


if __name__ == "__main__":
    unittest.main()
