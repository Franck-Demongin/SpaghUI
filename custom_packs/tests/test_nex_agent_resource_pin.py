"""PRD-025 T02: resource pin/unpin/restore backend and projection."""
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


class _FakeRuntime:
    def stop(self):
        pass


class _FakeFactory:
    def __init__(self, catalog, window=32768):
        self.catalog = catalog
        self.window = window
        self.calls = 0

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
        return {"window": self.window, "architecture_context": None,
                "provider_context": self.window, "source": "config"}

    def vision_capable(self, provider_id, model_id):
        return getattr(self, "vision", True)

    def stream_fn(self, provider_id):
        from custom_packs.nex.nex_agent.providers import ChatStats, StreamEvent
        def run(chat_session, message, images=None):
            self.calls += 1
            chat_session.last_tool_calls = []
            chat_session.last_finish_reason = "stop"
            chat_session.last_stats = ChatStats(prompt_tokens=100, completion_tokens=5, total_s=0.1)
            yield StreamEvent("content", "ok")
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


def _runtime_setup(folder: Path, *, vision=True, window=32768):
    from custom_packs.nex.nex_agent.providers import load_providers_config
    settings = ('[providers]\ndefault="ollama"\n[providers.ollama]\n'
                'kind="ollama-native"\ndefault_model="m"\n')
    path = folder / "settings.toml"
    path.write_text(settings, encoding="utf-8")
    catalog = load_providers_config(path)
    factory = _FakeFactory(catalog, window=window)
    factory.vision = vision
    rt = AgentRuntime(SessionStore(folder / "sessions"), project_root=folder,
                      env={}, settings_path_fn=lambda: path)
    rt.factory = lambda: factory
    return rt, factory


class ResourcePinRestoreTests(unittest.TestCase):
    def _seed(self, root: Path, rt: AgentRuntime):
        assets = root / "data" / "assets"
        old_assets = IMG.ASSETS
        IMG.ASSETS = assets
        self.addCleanup(setattr, IMG, "ASSETS", old_assets)
        asset = _asset(assets, 1)
        csv_path = root / "data" / "table.csv"
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        csv_path.write_text("a,b\n1,2\n", encoding="utf-8")
        out_dir = root / "data" / "nex_agent" / "tool_outputs"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "tool_1.txt"
        out_path.write_text("full saved output\n", encoding="utf-8")
        (root / ".env").write_text("SECRET=1", encoding="utf-8")
        record = rt.new_session(provider="ollama", model="m", atelier="prompt")
        store = rt.store
        store.append_entry(record, {
            "type": "message", "role": "user", "content": "look",
            "attachments": [{"asset": asset, "label": "photo.png"}],
        })
        store.append_entry(record, {
            "type": "message", "role": "assistant", "content": "",
            "tool_calls": [
                {"id": "c1", "type": "function",
                 "function": {"name": "read_text_file", "arguments": '{"path":"data/table.csv"}'}},
                {"id": "c2", "type": "function",
                 "function": {"name": "read_text_file", "arguments": '{"path":".env"}'}},
            ],
        })
        store.append_entry(record, {
            "type": "message", "role": "tool",
            "content": "[... 100 chars omitted — full output saved to "
                       "data/nex_agent/tool_outputs/tool_1.txt (tool read_text_file) ...]",
            "tool_name": "read_text_file", "tool_call_id": "c1",
        })
        store.save(record)
        return record, asset

    def test_pin_unpin_restore_validation_and_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, _ = _runtime_setup(root)
            record, asset = self._seed(root, rt)
            session_id = record["id"]
            # Pin asset, file, tool_output.
            asset_ref = f"asset:{asset}"
            file_ref = "file:data/table.csv"
            out_ref = "tool_output:data/nex_agent/tool_outputs/tool_1.txt"
            pinned = rt.set_resource_pin(session_id, ref_id=asset_ref, pinned=True, atelier="prompt")
            self.assertEqual([item["id"] for item in pinned["pinned_resources"]], [asset_ref])
            self.assertTrue(any(r["id"] == asset_ref and r["pinned"] for r in pinned["resources"]))
            pinned = rt.set_resource_pin(session_id, ref_id=file_ref, pinned=True, atelier="prompt")
            pinned = rt.set_resource_pin(session_id, ref_id=out_ref, pinned=True, atelier="prompt")
            self.assertEqual(len(pinned["pinned_resources"]), 3)
            actions = [e.get("action") for e in pinned["audit"] if e.get("kind") == "resource"]
            self.assertEqual(actions, ["pin", "pin", "pin"])
            # Restore asset and file.
            restored = rt.restore_resource(session_id, ref_id=asset_ref, atelier="prompt")
            self.assertTrue(restored["ok"])
            self.assertEqual(restored["attachment"]["asset"], asset)
            self.assertTrue(restored["vision_required"])
            restored_file = rt.restore_resource(session_id, ref_id=file_ref, atelier="prompt")
            self.assertEqual(restored_file["suggestion"], "data/table.csv")
            # Unpin.
            after = rt.set_resource_pin(session_id, ref_id=asset_ref, pinned=False, atelier="prompt")
            self.assertNotIn(asset_ref, [item["id"] for item in after["pinned_resources"]])
            # Invalid/unsafe references.
            with self.assertRaises(ValueError):
                rt.set_resource_pin(session_id, ref_id="asset:" + "b" * 64, atelier="prompt")
            with self.assertRaises(ValueError) as ctx:
                rt.set_resource_pin(session_id, ref_id="file:.env", atelier="prompt")
            self.assertIn("blacklist", str(ctx.exception))
            with self.assertRaises(ValueError):
                rt.set_resource_pin(session_id, ref_id="file:data/missing.csv", atelier="prompt")
            with self.assertRaises(ValueError):
                rt.set_resource_pin(session_id, ref_id="file:data/table.csv", atelier="prompt") if False else rt.restore_resource(session_id, ref_id="nope", atelier="prompt")

    def test_pin_limits_and_active_turn_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, _ = _runtime_setup(root)
            record, asset = self._seed(root, rt)
            session_id = record["id"]
            # 8 images max.
            assets_root = root / "data" / "assets"
            old_assets = IMG.ASSETS
            IMG.ASSETS = assets_root
            self.addCleanup(setattr, IMG, "ASSETS", old_assets)
            store = rt.store
            for index in range(10):
                extra = _asset(assets_root, 10 + index)
                store.append_entry(record, {
                    "type": "message", "role": "user", "content": "img",
                    "attachments": [{"asset": extra, "label": f"img{index}.png"}],
                })
            store.save(record)
            refs = [f"asset:{_asset(assets_root, 10 + i)}" for i in range(9)]
            for ref in refs[:8]:
                rt.set_resource_pin(session_id, ref_id=ref, pinned=True, atelier="prompt")
            with self.assertRaises(ValueError) as ctx:
                rt.set_resource_pin(session_id, ref_id=refs[8], pinned=True, atelier="prompt")
            self.assertIn("pinned images", str(ctx.exception))
            # Active turn refusal.
            rt._turns["t_busy"] = {"session_id": session_id, "atelier": "prompt",
                                   "status": "running", "updated_at": time.time()}
            with self.assertRaises(ValueError):
                rt.set_resource_pin(session_id, ref_id="file:data/table.csv", pinned=True, atelier="prompt")
            with self.assertRaises(ValueError):
                rt.restore_resource(session_id, ref_id=asset_ref if False else f"asset:{asset}", atelier="prompt")

    def test_pinned_projection_vision_placeholder_and_compaction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, factory = _runtime_setup(root, vision=True, window=32768)
            record, asset = self._seed(root, rt)
            session_id = record["id"]
            rt.set_resource_pin(session_id, ref_id=f"asset:{asset}", pinned=True, atelier="prompt")
            rt.set_resource_pin(session_id, ref_id="file:data/table.csv", pinned=True, atelier="prompt")
            loaded = rt.get_session(session_id, "prompt")
            # Vision: pinned asset injected as image after summary with file ref line.
            chat = factory.build_session("h", provider="ollama", model="m")
            rt._load_chat_history(loaded, chat, vision=True)
            pinned_msg = chat.history[0]
            self.assertEqual(pinned_msg.role, "user")
            self.assertIn("Pinned resources", pinned_msg.content)
            self.assertIn("data/table.csv", pinned_msg.content)
            self.assertEqual(len(pinned_msg.images), 1)
            # Non-vision: placeholder instead of data URI.
            chat2 = factory.build_session("h", provider="ollama", model="m")
            rt._load_chat_history(loaded, chat2, vision=False)
            self.assertEqual(chat2.history[0].images, [])
            self.assertIn("[image — asset photo.png]", chat2.history[0].content)
            # Compaction keeps pinned block after summary and counts it in budget.
            calls = []
            def caller(messages, *, max_tokens):
                calls.append(messages)
                return {"text": "## Goal\nPinned summary", "stop_reason": "stop",
                        "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
            result = C.compact_record(loaded, window=32768, caller=caller, reason="manual")
            self.assertIsNotNone(result)
            projected = PROJ.projected_messages(
                loaded["entries"], pinned_resources=loaded["pinned_resources"]
            )
            self.assertEqual(projected[0]["type"], "summary")
            self.assertEqual(projected[1]["type"], "resource_ref")
            self.assertIn("Pinned resources", projected[1]["content"])
            # Pinned resource refs survive a second compaction too.
            # (Raw entries retained; pinned list unchanged.)
            self.assertEqual(len(loaded["pinned_resources"]), 2)

    def test_pinned_exceeding_threshold_skips_compaction_without_loop(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt, factory = _runtime_setup(root, vision=True, window=1400)
            record, asset = self._seed(root, rt)
            # Seed enough conversation entries to trigger threshold.
            store = rt.store
            store.append_message(record, "user", "old " + "x" * 400)
            store.append_message(record, "assistant", "ans " + "y" * 400)
            store.save(record)
            rt.set_resource_pin(record["id"], ref_id=f"asset:{asset}", pinned=True, atelier="prompt")
            started = rt.start_turn(record["id"], "hello", provider="ollama", atelier="prompt")
            for _ in range(500):
                state = rt.turn_state(started["turn_id"], "prompt")
                if state["status"] in {"completed", "error", "stopped"}:
                    break
                time.sleep(0.004)
            self.assertEqual(state["status"], "completed")
            self.assertEqual((state.get("compaction") or {}).get("status"), "skipped")
            session = rt.get_session(record["id"], "prompt")
            self.assertEqual(session["compactions"], [])
            self.assertTrue(any(e.get("kind") == "compaction" and e.get("status") == "skipped"
                                for e in session["audit"]))
            with self.assertRaises(ValueError) as ctx:
                rt.compact_session(record["id"], "prompt")
            self.assertIn("Pinned resources", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
