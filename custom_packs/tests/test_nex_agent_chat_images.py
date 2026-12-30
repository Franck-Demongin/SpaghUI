"""PRD-010 T03 tests: chat attachments, session persistence and history replay."""
import asyncio
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import images as IMG  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    ModelDescriptor,
    ProviderFactory,
    StreamEvent,
    ThinkingSpec,
    load_providers_config,
    resolve_capabilities,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime, validate_attachments  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[providers.ollama.capabilities]
vision = true
"""


def _asset(assets: Path, size=(64, 48), fmt="PNG") -> str:
    import hashlib
    import io
    buffer = io.BytesIO()
    Image.new("RGB", size, (120, 40, 200)).save(buffer, format=fmt)
    raw = buffer.getvalue()
    asset = hashlib.sha256(raw).hexdigest()
    assets.mkdir(parents=True, exist_ok=True)
    (assets / (asset + ".png")).write_bytes(raw)
    return asset


class ImageFakeFactory:
    def __init__(self, catalog, *, vision=True):
        self.catalog = catalog
        self.vision = vision
        self.calls = []
        self.session = None

    def vision_capable(self, provider_id, model_id):
        return self.vision

    def resolve(self, *, provider=None, model=None):
        pid = provider or self.catalog.default
        spec = self.catalog.get(pid)
        return pid, (model or spec.default_model or "")

    def build_session(self, handle, *, provider=None, model=None, system_prompt=None,
                      max_history=20, thinking=None, max_tokens=None, **kwargs):
        pid, mid = self.resolve(provider=provider, model=model)
        return ChatSession(url="http://fake/v1", model=mid, system_prompt=system_prompt,
                           max_history=max_history, thinking=thinking)

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        return None

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls.append({"history": list(chat_session.history), "message": message,
                               "images": list(images or [])})
            self.session = chat_session
            yield StreamEvent("content", "ok")
        return run


def _runtime(folder: Path, *, vision=True):
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    catalog = load_providers_config(path)
    fake = ImageFakeFactory(catalog, vision=vision)
    store = SessionStore(folder / "sessions")
    rt = AgentRuntime(store)
    rt.factory = lambda: fake
    return rt, fake


def _wait(rt, turn_id):
    for _ in range(200):
        state = rt.turn_state(turn_id)
        if state["status"] != "running":
            return state
        time.sleep(0.005)
    raise AssertionError("turn did not finish")


class AttachmentRuntimeTests(unittest.TestCase):
    def test_attachments_persist_metadata_and_replay_images(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / "assets"
            old_assets = IMG.ASSETS
            IMG.ASSETS = assets
            try:
                asset = _asset(assets)
                rt, fake = _runtime(root)
                started = rt.start_turn(
                    None, "Inspire-toi de cette image", provider="ollama",
                    attachments=[{"asset": asset, "label": "source.png"}],
                )
                state = _wait(rt, started["turn_id"])
                self.assertEqual(state["status"], "completed")
                self.assertEqual(len(fake.calls[0]["images"]), 1)
                self.assertTrue(fake.calls[0]["images"][0].startswith("data:image/jpeg;base64,"))
                session = rt.get_session(started["session_id"])
                user = session["messages"][0]
                self.assertEqual(user["content"], "Inspire-toi de cette image")
                self.assertEqual(user["attachments"][0]["asset"], asset)
                self.assertEqual(user["attachments"][0]["label"], "source.png")
                self.assertEqual(user["attachments"][0]["width"], 64)
                self.assertEqual(user["attachments"][0]["height"], 48)
                raw_session = (root / "sessions" / f"{started['session_id']}.json").read_text(encoding="utf-8")
                self.assertNotIn("base64", raw_session)
                # Next turn replays the historical image and keeps the history.
                second = rt.start_turn(started["session_id"], "Change le fond")
                _wait(rt, second["turn_id"])
                history = fake.calls[1]["history"]
                self.assertEqual(len(history), 2)
                self.assertEqual(history[0].role, "user")
                self.assertEqual(len(history[0].images), 1)
                self.assertTrue(history[0].images[0].startswith("data:image/jpeg;base64,"))
                self.assertEqual(fake.calls[1]["images"], [])
            finally:
                IMG.ASSETS = old_assets

    def test_multiple_images_up_to_four_and_error_cases(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_assets = IMG.ASSETS
            IMG.ASSETS = root / "assets"
            try:
                assets = [_asset(IMG.ASSETS, size=(10 + i, 10)) for i in range(5)]
                rt, fake = _runtime(root)
                # Four images accepted.
                started = rt.start_turn(
                    None, "Quatre", provider="ollama",
                    attachments=[{"asset": assets[i]} for i in range(4)],
                )
                _wait(rt, started["turn_id"])
                self.assertEqual(len(fake.calls[0]["images"]), 4)
                # Five rejected.
                with self.assertRaises(ValueError) as ctx:
                    rt.start_turn(None, "Cinq", provider="ollama",
                                  attachments=[{"asset": a} for a in assets])
                self.assertIn("At most 4", str(ctx.exception))
                with self.assertRaises(ValueError):
                    rt.start_turn(None, "Bad id", provider="ollama",
                                  attachments=[{"asset": "../escape"}])
                with self.assertRaises(ValueError) as ctx:
                    rt.start_turn(None, "Missing", provider="ollama",
                                  attachments=[{"asset": "c" * 64}])
                self.assertIn("missing from the local asset store", str(ctx.exception))
                self.assertEqual(validate_attachments(None), [])
            finally:
                IMG.ASSETS = old_assets

    def test_non_vision_model_rejected_before_creating_session(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_assets = IMG.ASSETS
            IMG.ASSETS = root / "assets"
            try:
                asset = _asset(IMG.ASSETS)
                rt, _fake = _runtime(root, vision=False)
                with self.assertRaises(ValueError) as ctx:
                    rt.start_turn(None, "Image", provider="ollama",
                                  attachments=[{"asset": asset}])
                self.assertIn("does not support vision", str(ctx.exception))
                self.assertEqual(rt.list_sessions(), [])
            finally:
                IMG.ASSETS = old_assets

    def test_non_vision_model_uses_placeholder_for_history_images(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_assets = IMG.ASSETS
            IMG.ASSETS = root / "assets"
            try:
                asset = _asset(IMG.ASSETS)
                rt, fake = _runtime(root)
                started = rt.start_turn(None, "Image", provider="ollama",
                                        attachments=[{"asset": asset, "label": "photo.png"}])
                _wait(rt, started["turn_id"])
                fake.vision = False
                second = rt.start_turn(started["session_id"], "Suite texte")
                state = _wait(rt, second["turn_id"])
                self.assertEqual(state["status"], "completed")
                self.assertIn("placeholder", str(state.get("image_placeholder_warning") or ""))
                history = fake.calls[1]["history"]
                self.assertEqual(history[0].role, "user")
                self.assertIn("[image — asset photo.png]", history[0].content)
                self.assertEqual(history[0].images, [])
                # Raw session entry keeps its attachment metadata.
                session = rt.get_session(started["session_id"])
                self.assertEqual(session["messages"][0]["attachments"][0]["asset"], asset)
                # Switching back to a vision-capable model restores real images.
                fake.vision = True
                third = rt.start_turn(started["session_id"], "Retour vision")
                state3 = _wait(rt, third["turn_id"])
                self.assertEqual(state3["status"], "completed")
                history3 = fake.calls[2]["history"]
                self.assertEqual(len(history3[0].images), 1)
                self.assertNotIn("[image — asset", history3[0].content)
                self.assertIsNone(state3.get("image_placeholder_warning"))
                # New attachments are still refused on a non-vision model.
                fake.vision = False
                with self.assertRaises(ValueError) as ctx:
                    rt.start_turn(started["session_id"], "Nouvelle image", provider="ollama",
                                  attachments=[{"asset": asset}])
                self.assertIn("does not support vision", str(ctx.exception))
            finally:
                IMG.ASSETS = old_assets

    def test_missing_historical_asset_fails_explicitly(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_assets = IMG.ASSETS
            IMG.ASSETS = root / "assets"
            try:
                asset = _asset(IMG.ASSETS)
                rt, _fake = _runtime(root)
                started = rt.start_turn(None, "Image", provider="ollama",
                                        attachments=[{"asset": asset}])
                _wait(rt, started["turn_id"])
                (IMG.ASSETS / (asset + ".png")).unlink()
                with self.assertRaises(ValueError) as ctx:
                    rt.start_turn(started["session_id"], "Suite")
                self.assertIn("missing from the local asset store", str(ctx.exception))
            finally:
                IMG.ASSETS = old_assets


class ChatRouteImageTests(unittest.TestCase):
    def _call(self, body):
        found = routes_module.ROUTES.match("POST", "/api/nex_agent/chat")
        callback, info = found
        request = Request("/api/nex_agent/chat", json.dumps(body).encode("utf-8"), info, headers={})
        result = callback(request)
        if asyncio.iscoroutine(result):
            result = asyncio.run(result)
        return result.status, json.loads(result.body.decode("utf-8"))

    def test_chat_route_forwards_attachments_and_rejects_non_vision(self):
        stub = mock.Mock()
        stub.start_turn.return_value = {"turn_id": "t1", "session_id": "s1", "status": "running"}
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "message": "hi", "provider": "ollama", "model": "qwen3:8b",
                "attachments": [{"asset": "a" * 64, "label": "img.png"}],
            })
        self.assertEqual(status, 200)
        kwargs = stub.start_turn.call_args.kwargs
        self.assertEqual(kwargs["attachments"], [{"asset": "a" * 64, "label": "img.png"}])
        stub.start_turn.side_effect = ValueError("Model ollama/qwen3:8b does not support vision; select a vision-capable model or remove the images.")
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({"message": "hi", "attachments": [{"asset": "a" * 64}]})
        self.assertEqual(status, 400)
        self.assertIn("does not support vision", payload["error"])


if __name__ == "__main__":
    unittest.main()


class ImageCompactionReferenceTests(unittest.TestCase):
    def test_compaction_summary_references_assets_and_raw_attachment_survives(self):
        import sys
        sys.path.insert(0, str(ROOT))
        from custom_packs.nex.nex_agent import compaction as C
        from custom_packs.nex.nex_agent import context_projection as PROJ
        asset = "a" * 64
        record = {"id": "s_img", "atelier": "prompt", "entries": [
            {"id": "e1", "type": "message", "role": "user", "content": "look",
             "attachments": [{"asset": asset, "label": "photo.png"}]},
            {"id": "e2", "type": "message", "role": "assistant", "content": "seen " + "x" * 3000},
            {"id": "e3", "type": "message", "role": "user", "content": "next " + "y" * 3000},
            {"id": "e4", "type": "message", "role": "assistant", "content": "done " + "z" * 3000},
        ]}
        def caller(messages, *, max_tokens):
            return {"text": "## Goal\nLook at image", "stop_reason": "stop",
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
        result = C.compact_record(record, window=8192, caller=caller, reason="manual")
        self.assertIsNotNone(result)
        self.assertIn("<image-assets>", result["summary"])
        self.assertIn("photo.png", result["summary"])
        self.assertIn(asset, result["summary"])
        self.assertEqual(result["details"]["image_assets"], [{"asset": asset, "label": "photo.png"}])
        # Projection no longer replays the summarized image entry, but raw entry keeps it.
        projected = PROJ.projected_messages(record["entries"])
        self.assertFalse(any(item.get("id") == "e1" for item in projected))
        self.assertEqual(record["entries"][0]["attachments"][0]["asset"], asset)
        self.assertEqual(len(PROJ.derive_compactions(record["entries"])), 1)
