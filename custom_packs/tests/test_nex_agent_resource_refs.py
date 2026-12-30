"""PRD-025 T01: typed resource references and active/compacted classification."""
from __future__ import annotations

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

from custom_packs.nex.nex_agent import compaction as C  # noqa: E402
from custom_packs.nex.nex_agent import context_projection as PROJ  # noqa: E402
from custom_packs.nex.nex_agent import images as IMG  # noqa: E402
from custom_packs.nex.nex_agent.providers import ChatMessage, ChatSession  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402


def _asset(assets: Path, name: int) -> str:
    import hashlib
    import io
    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (name % 255, 20, 30)).save(buffer, format="PNG")
    raw = buffer.getvalue()
    asset = hashlib.sha256(raw).hexdigest()
    assets.mkdir(parents=True, exist_ok=True)
    (assets / (asset + ".png")).write_bytes(raw)
    return asset


def _entries():
    asset = "a" * 64
    return [
        {"id": "e1", "type": "message", "role": "user", "content": "look",
         "attachments": [{"asset": asset, "label": "photo.png"}]},
        {"id": "e2", "type": "message", "role": "assistant", "content": "read",
         "tool_calls": [{"id": "c1", "type": "function",
                         "function": {"name": "read_text_file",
                                      "arguments": '{"path":"data/table.csv"}'}}]},
        {"id": "e3", "type": "message", "role": "tool",
         "content": "[... 100 chars omitted — full output saved to "
                    "data/nex_agent/tool_outputs/tool_1.txt (tool read_text_file) ...]",
         "tool_name": "read_text_file", "tool_call_id": "c1"},
        {"id": "e4", "type": "message", "role": "user", "content": "next"},
        {"id": "e5", "type": "message", "role": "assistant", "content": "answer"},
    ], asset


class ResourceDerivationTests(unittest.TestCase):
    def test_typed_refs_active_then_compacted_and_pinned(self):
        entries, asset = _entries()
        resources = PROJ.derive_resources(entries)
        by_kind = {item["kind"]: item for item in resources}
        self.assertEqual(by_kind["asset"]["id"], f"asset:{asset}")
        self.assertEqual(by_kind["asset"]["label"], "photo.png")
        self.assertEqual(by_kind["file"]["id"], "file:data/table.csv")
        self.assertEqual(by_kind["tool_output"]["id"],
                         "tool_output:data/nex_agent/tool_outputs/tool_1.txt")
        self.assertTrue(all(item["active"] and not item["compacted"] for item in resources))

        entries.append({
            "id": "cmp1", "type": "compaction", "summary": "S",
            "first_kept_entry_id": "e4", "tokens_before": 1000,
            "details": {
                "image_assets": [{"asset": asset, "label": "photo.png"}],
                "read_files": ["data/table.csv"], "modified_files": [], "steps": [],
            },
        })
        compacted = PROJ.derive_resources(entries)
        for item in compacted:
            self.assertFalse(item["active"], item)
            self.assertTrue(item["compacted"], item)
            self.assertIn("cmp1", item.get("compaction_ids") or [])
        pinned = PROJ.derive_resources(entries, [{
            "id": f"asset:{asset}", "kind": "asset", "value": asset,
            "asset": asset, "label": "photo.png",
        }])
        asset_ref = next(item for item in pinned if item["kind"] == "asset")
        self.assertTrue(asset_ref["pinned"])

    def test_session_decorates_resources_and_pinned_additive(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SessionStore(Path(folder))
            record = store.new_session(provider="ollama", model="m")
            entries, asset = _entries()
            for entry in entries:
                store.append_entry(record, entry)
            record["pinned_resources"] = [{
                "id": f"asset:{asset}", "kind": "asset", "value": asset,
                "asset": asset, "label": "photo.png",
            }]
            saved = store.save(record)
            self.assertTrue(any(r["kind"] == "asset" and r["pinned"]
                                for r in saved["resources"]))
            raw = json.loads((Path(folder) / (record["id"] + ".json")).read_text(encoding="utf-8"))
            self.assertIn("pinned_resources", raw)
            self.assertNotIn("resources", raw)
            loaded = store.require(record["id"])
            self.assertEqual(len(loaded["pinned_resources"]), 1)
            self.assertTrue(any(r["pinned"] for r in loaded["resources"]))
            # PRD-024 session without pinned_resources stays readable (additif).
            old = store.new_session(provider="ollama", model="m")
            old_path = Path(folder) / (old["id"] + ".json")
            raw_old = json.loads(old_path.read_text(encoding="utf-8"))
            raw_old.pop("pinned_resources", None)
            old_path.write_text(json.dumps(raw_old), encoding="utf-8")
            loaded_old = store.require(old["id"])
            self.assertEqual(loaded_old["pinned_resources"], [])
            self.assertIn("resources", loaded_old)



if __name__ == "__main__":
    unittest.main()
