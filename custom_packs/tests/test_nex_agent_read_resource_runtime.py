"""PRD-025: model-driven resource retrieval in Prompt/Code runtime."""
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

from custom_packs.nex.nex_agent import images as IMG  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    ChatStats,
    StreamEvent,
    load_providers_config,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = '[providers]\ndefault="ollama"\n[providers.ollama]\nkind="ollama-native"\ndefault_model="m"\n'


def _asset(assets: Path, seed: int = 1) -> str:
    import hashlib
    import io
    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (seed, 20, 30)).save(buffer, format="PNG")
    raw = buffer.getvalue()
    asset = hashlib.sha256(raw).hexdigest()
    assets.mkdir(parents=True, exist_ok=True)
    (assets / (asset + ".png")).write_bytes(raw)
    return asset


class _FakeRuntime:
    def stop(self):
        pass


class _ResourceFactory:
    def __init__(self, catalog, script, *, vision=True):
        self.catalog = catalog
        self.script = list(script)
        self.vision = vision
        self.calls = 0
        self.seen_histories = []
        self.seen_tools = []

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
        self.seen_tools.append([t.get("function", {}).get("name") for t in chat.tools])
        return chat

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        pass

    def resolve_context_capacity(self, provider_id, model_id):
        return {"window": 32768, "architecture_context": None,
                "provider_context": 32768, "source": "config"}

    def vision_capable(self, provider_id, model_id):
        return self.vision

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            index = self.calls
            self.calls += 1
            self.seen_histories.append([
                {"role": m.role, "content": m.content,
                 "images": len(m.images or []), "tool_call_id": m.tool_call_id}
                for m in chat_session.history
            ])
            action = self.script[min(index, len(self.script) - 1)]
            if action[0] == "tool":
                call = {"id": f"call_{index}", "type": "function",
                        "function": {"name": action[1],
                                     "arguments": json.dumps(action[2])}}
                chat_session.last_tool_calls = [call]
                chat_session.last_finish_reason = "tool_calls"
                chat_session.last_stats = ChatStats(prompt_tokens=100 + index * 50,
                                                    completion_tokens=5, total_s=0.1)
                yield StreamEvent("tool_call", call["function"]["arguments"], name=action[1])
            else:
                chat_session.last_tool_calls = []
                chat_session.last_finish_reason = "stop"
                chat_session.last_stats = ChatStats(prompt_tokens=200 + index * 50,
                                                    completion_tokens=4, total_s=0.1)
                yield StreamEvent("content", action[1])
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


def _setup(folder: Path, script, *, vision=True):
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    catalog = load_providers_config(path)
    factory = _ResourceFactory(catalog, script, vision=vision)
    store = SessionStore(folder / "sessions")
    rt = AgentRuntime(store, project_root=folder, env={},
                      settings_path_fn=lambda: path)
    rt.factory = lambda: factory
    return rt, factory


def _compact_image_record(rt, asset: str):
    record = rt.new_session(provider="ollama", model="m", atelier="prompt")
    store = rt.store
    store.append_entry(record, {
        "type": "message", "role": "user", "content": "image d'origine",
        "attachments": [{"asset": asset, "label": "photo.png"}],
    })
    store.append_entry(record, {"type": "message", "role": "user", "content": "suite"})
    store.append_entry(record, {"type": "message", "role": "assistant", "content": "ok"})
    store.append_compaction(
        record, summary="## Goal\nVoir photo.png", first_kept_entry_id="e_ignored",
        tokens_before=1000,
    )
    # Fix first_kept to the second user entry id so the image entry is compacted.
    entries = record["entries"]
    entries[-1]["first_kept_entry_id"] = entries[1]["id"]
    entries[-1]["details"] = {
        "image_assets": [{"asset": asset, "label": "photo.png"}],
        "read_files": [], "modified_files": [], "steps": [],
    }
    store.save(record)
    return record


def _wait(rt, turn_id, atelier="prompt"):
    for _ in range(500):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] in {"completed", "error", "stopped"}:
            return state
        time.sleep(0.004)
    raise AssertionError("turn timeout")


class ModelDrivenResourceTests(unittest.TestCase):
    def test_prompt_vision_model_requests_compacted_image_and_gets_attachment(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / "data" / "assets"
            old_assets = IMG.ASSETS
            IMG.ASSETS = assets
            try:
                asset = _asset(assets)
                script = [
                    ("tool", "read_resource", {"ref": f"asset:{asset}"}),
                    ("content", "J'ai revu l'image."),
                ]
                rt, factory = _setup(root, script, vision=True)
                record = _compact_image_record(rt, asset)
                started = rt.start_turn(record["id"], "Que montre l'image compactée ?",
                                        provider="ollama", atelier="prompt")
                state = _wait(rt, started["turn_id"], "prompt")
                self.assertEqual(state["status"], "completed", state.get("error"))
                self.assertEqual(factory.calls, 2)
                self.assertIn("read_resource", factory.seen_tools[0])
                self.assertEqual([t["name"] for t in state["tool_events"]], ["read_resource"])
                self.assertEqual(state["tool_events"][0]["status"], "ok")
                self.assertIn("attached as a separate user context message",
                              state["tool_events"][0]["result"])
                # Second provider call sees tool result + synthetic user image message.
                history = factory.seen_histories[1]
                self.assertTrue(any(m["role"] == "tool" and "read_resource" not in m["content"]
                                    or m["role"] == "tool" for m in history))
                user_images = [m for m in history if m["role"] == "user" and m["images"] == 1]
                self.assertEqual(len(user_images), 1)
                self.assertIn("Image demandée via read_resource : photo.png", user_images[0]["content"])
                session = rt.get_session(record["id"], "prompt")
                synthetic = [e for e in session["entries"]
                             if e.get("role") == "user" and e.get("content", "").startswith("Image demandée")]
                self.assertEqual(len(synthetic), 1)
                self.assertEqual(synthetic[0]["attachments"][0]["asset"], asset)
                self.assertEqual(len(state["stats"]["calls"]), 2)
                # Resource is now active in the projection again.
                asset_ref = next(r for r in session["resources"] if r["kind"] == "asset")
                self.assertTrue(asset_ref["active"])
            finally:
                IMG.ASSETS = old_assets

    def test_non_vision_model_gets_metadata_without_image_injection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / "data" / "assets"
            old_assets = IMG.ASSETS
            IMG.ASSETS = assets
            try:
                asset = _asset(assets, 2)
                script = [
                    ("tool", "read_resource", {"ref": f"asset:{asset}"}),
                    ("content", "Métadonnées seulement."),
                ]
                rt, factory = _setup(root, script, vision=False)
                record = _compact_image_record(rt, asset)
                started = rt.start_turn(record["id"], "Regarde l'image", provider="ollama",
                                        atelier="prompt")
                state = _wait(rt, started["turn_id"], "prompt")
                self.assertEqual(state["status"], "completed", state.get("error"))
                history = factory.seen_histories[1]
                user_images = [m for m in history if m["role"] == "user" and m["images"] == 1]
                self.assertEqual(user_images, [])
                session = rt.get_session(record["id"], "prompt")
                synthetic = [e for e in session["entries"]
                             if e.get("role") == "user" and e.get("content", "").startswith("Image demandée")]
                self.assertEqual(synthetic, [])
            finally:
                IMG.ASSETS = old_assets

    def test_second_request_for_same_active_asset_does_not_duplicate_context(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / "data" / "assets"
            old_assets = IMG.ASSETS
            IMG.ASSETS = assets
            try:
                asset = _asset(assets, 3)
                script = [
                    ("tool", "read_resource", {"ref": f"asset:{asset}"}),
                    ("tool", "read_resource", {"ref": f"asset:{asset}"}),
                    ("content", "Fini."),
                ]
                rt, factory = _setup(root, script, vision=True)
                record = _compact_image_record(rt, asset)
                started = rt.start_turn(record["id"], "Regarde puis revérifie", provider="ollama",
                                        atelier="prompt")
                state = _wait(rt, started["turn_id"], "prompt")
                self.assertEqual(state["status"], "completed", state.get("error"))
                self.assertEqual(factory.calls, 3)
                self.assertIn("already present in the active context",
                              state["tool_events"][1]["result"])
                session = rt.get_session(record["id"], "prompt")
                synthetic = [e for e in session["entries"]
                             if e.get("role") == "user" and e.get("content", "").startswith("Image demandée")]
                self.assertEqual(len(synthetic), 1)
            finally:
                IMG.ASSETS = old_assets


if __name__ == "__main__":
    unittest.main()
