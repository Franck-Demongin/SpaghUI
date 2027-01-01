"""PRD-029 T05 tests: common attachment pipeline and text adapters (offline)."""
from __future__ import annotations

import io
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

import media_files  # noqa: E402
from custom_packs.nex.nex_agent import attachments as ATT  # noqa: E402
from custom_packs.nex.nex_agent import context_projection as PROJ  # noqa: E402
from custom_packs.nex.nex_agent import images as IMG  # noqa: E402
from custom_packs.nex.nex_agent import compaction as COMP  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    StreamEvent,
    load_providers_config,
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


def _image_asset(assets: Path, size=(32, 24)) -> str:
    import hashlib
    buffer = io.BytesIO()
    Image.new("RGB", size, (10, 120, 200)).save(buffer, format="PNG")
    raw = buffer.getvalue()
    asset = hashlib.sha256(raw).hexdigest()
    assets.mkdir(parents=True, exist_ok=True)
    (assets / (asset + ".png")).write_bytes(raw)
    return asset


class RecordingFactory:
    def __init__(self, catalog, *, vision=False):
        self.catalog = catalog
        self.vision = vision
        self.calls = []

    def vision_capable(self, provider_id, model_id):
        return self.vision

    def resolve(self, *, provider=None, model=None):
        pid = provider or self.catalog.default
        spec = self.catalog.get(pid)
        return pid, (model or spec.default_model or "")

    def build_session(self, handle, *, provider=None, model=None, system_prompt=None,
                      max_history=20, thinking=None, max_tokens=None, tools=None, **kwargs):
        pid, mid = self.resolve(provider=provider, model=model)
        chat = ChatSession(url="http://fake/v1", model=mid, system_prompt=system_prompt,
                           max_history=max_history, thinking=thinking)
        chat.tools = list(tools or [])
        return chat

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        return None

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            self.calls.append({"history": list(chat_session.history),
                               "message": message, "images": list(images or [])})
            yield StreamEvent("content", "ok")
        return run


def _runtime(root: Path, *, vision=False):
    path = root / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    catalog = load_providers_config(path)
    fake = RecordingFactory(catalog, vision=vision)
    rt = AgentRuntime(SessionStore(root / "sessions"), project_root=root)
    rt.factory = lambda: fake
    return rt, fake


def _wait(rt, turn_id, atelier="chat"):
    for _ in range(300):
        state = rt.turn_state(turn_id, atelier)
        if state["status"] != "running":
            return state
        time.sleep(0.004)
    raise AssertionError("turn did not finish")


class AttachmentFactoryTests(unittest.TestCase):
    def test_text_formats_and_image_metadata_shape(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_uploads = media_files.UPLOADS
            old_assets = IMG.ASSETS
            media_files.UPLOADS = root / "files"
            IMG.ASSETS = root / "assets"
            try:
                media_files.UPLOADS.mkdir(parents=True)
                for ext in ATT.TEXT_EXTENSIONS:
                    raw = f"contenu {ext}".encode("utf-8")
                    key = media_files.save_upload(raw, "note" + ext)
                    adapted = ATT.attachment_factory().adapt_all([
                        {"store_key": key, "label": "note" + ext}
                    ])[0]
                    self.assertEqual(adapted.kind, "text")
                    self.assertIn("[Attached text file: note" + ext, adapted.context_text)
                    self.assertIn(f"contenu {ext}", adapted.context_text)
                    meta = adapted.metadata
                    self.assertEqual(meta["kind"], "text")
                    self.assertEqual(meta["store_key"], key)
                    self.assertEqual(meta["label"], "note" + ext)
                    self.assertEqual(meta["size"], len(raw))
                    self.assertEqual(meta["path"], f"data/files/{key}")
                    self.assertTrue(meta["mime"].startswith("text/") or meta["mime"] in {"application/json", "application/yaml", "application/xml"})
                    self.assertEqual(meta["context_chars"], len(adapted.context_text))
                    self.assertFalse(meta["truncated"])

                asset = _image_asset(IMG.ASSETS)
                image = ATT.attachment_factory().adapt_all([
                    {"asset": asset, "label": "photo.png"}
                ])[0]
                self.assertEqual(image.kind, "image")
                self.assertEqual(set(image.metadata), {"asset", "label", "width", "height", "mime"})
                self.assertEqual(image.metadata["asset"], asset)
                self.assertEqual(image.metadata["label"], "photo.png")
                self.assertEqual(ATT.attachment_factory().adapters(), ["image", "text"])
            finally:
                media_files.UPLOADS = old_uploads
                IMG.ASSETS = old_assets

    def test_rejects_unsupported_invalid_and_oversized_attachments(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_uploads = media_files.UPLOADS
            media_files.UPLOADS = root / "files"
            try:
                media_files.UPLOADS.mkdir(parents=True)
                pdf_key = media_files.save_upload(b"%PDF-1.4", "doc.pdf")
                with self.assertRaises(ValueError) as ctx:
                    ATT.attachment_factory().adapt_all([{"store_key": pdf_key, "label": "doc.pdf"}])
                self.assertIn("PDF attachments are not supported", str(ctx.exception))

                exe_key = media_files.save_upload(b"MZ", "tool.exe")
                with self.assertRaises(ValueError) as ctx:
                    ATT.attachment_factory().adapt_all([{"store_key": exe_key, "label": "tool.exe"}])
                self.assertIn("Unsupported text attachment format", str(ctx.exception))

                with self.assertRaises(ValueError) as ctx:
                    ATT.attachment_factory().adapt_all([{"store_key": "../escape.txt", "label": "x.txt"}])
                self.assertIn("Invalid file store key", str(ctx.exception))

                binary_key = media_files.save_upload(b"abc\x00def", "bin.txt")
                with self.assertRaises(ValueError) as ctx:
                    ATT.attachment_factory().adapt_all([{"store_key": binary_key, "label": "bin.txt"}])
                self.assertIn("Binary file refused", str(ctx.exception))

                utf8_key = media_files.save_upload(b"\xff\xfe", "bad.txt")
                with self.assertRaises(ValueError) as ctx:
                    ATT.attachment_factory().adapt_all([{"store_key": utf8_key, "label": "bad.txt"}])
                self.assertIn("valid UTF-8", str(ctx.exception))

                big_key = media_files.save_upload(b"a" * (ATT.MAX_TEXT_ATTACHMENT_BYTES + 1), "big.txt")
                with self.assertRaises(ValueError) as ctx:
                    ATT.attachment_factory().adapt_all([{"store_key": big_key, "label": "big.txt"}])
                self.assertIn("too large", str(ctx.exception))

                ok_key = media_files.save_upload(b"ok", "ok.txt")
                with self.assertRaises(ValueError) as ctx:
                    ATT.attachment_factory().adapt_all([
                        {"store_key": ok_key, "label": f"f{i}.txt"} for i in range(5)
                    ])
                self.assertIn("At most 4", str(ctx.exception))

                missing_key = "f" * 64 + ".txt"
                with self.assertRaises(ValueError):
                    ATT.attachment_factory().adapt_all([
                        {"store_key": missing_key, "label": "missing.txt"}
                    ])
            finally:
                media_files.UPLOADS = old_uploads

    def test_truncates_adapted_text_with_explicit_notice(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_uploads = media_files.UPLOADS
            media_files.UPLOADS = root / "files"
            try:
                media_files.UPLOADS.mkdir(parents=True)
                raw = ("x" * (ATT.MAX_TEXT_CONTEXT_CHARS + 500)).encode("utf-8")
                key = media_files.save_upload(raw, "long.txt")
                adapted = ATT.attachment_factory().adapt_all([
                    {"store_key": key, "label": "long.txt"}
                ])[0]
                self.assertTrue(adapted.metadata["truncated"])
                self.assertIn("500 more characters truncated", adapted.context_text)
                self.assertLessEqual(len(adapted.context_text),
                                     ATT.MAX_TEXT_CONTEXT_CHARS + 200)
            finally:
                media_files.UPLOADS = old_uploads


class AttachmentRuntimeTests(unittest.TestCase):
    def test_text_attachment_context_history_metadata_and_non_vision(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_uploads = media_files.UPLOADS
            media_files.UPLOADS = root / "files"
            try:
                media_files.UPLOADS.mkdir(parents=True)
                body = "alpha line\nbeta line"
                key = media_files.save_upload(body.encode("utf-8"), "notes.md")
                rt, fake = _runtime(root, vision=False)
                record = rt.new_session(provider="ollama", model="qwen3:8b")
                started = rt.start_turn(record["id"], "Summarize this", attachments=[
                    {"store_key": key, "label": "notes.md"}
                ])
                state = _wait(rt, started["turn_id"], "chat")
                self.assertEqual(state["status"], "completed", state.get("error"))
                # Text-only attachments are accepted on a non-vision model.
                self.assertEqual(len(fake.calls[0]["images"]), 0)
                self.assertIn("[Attached text file: notes.md", fake.calls[0]["message"])
                self.assertIn(body, fake.calls[0]["message"])
                session = rt.get_session(record["id"], "chat")
                user = session["messages"][0]
                self.assertEqual(user["content"], "Summarize this")
                meta = user["attachments"][0]
                self.assertEqual(meta["kind"], "text")
                self.assertEqual(meta["store_key"], key)
                self.assertEqual(meta["label"], "notes.md")
                self.assertEqual(meta["path"], f"data/files/{key}")
                self.assertGreater(meta["context_chars"], len(body))
                raw_session = (root / "sessions" / "chat" / f"{record['id']}.json").read_text(encoding="utf-8")
                self.assertNotIn(body, raw_session)
                # Resource reference is derived like images (active typed ref).
                refs = [item for item in session["resources"] if item["kind"] == "text"]
                self.assertEqual(len(refs), 1)
                self.assertEqual(refs[0]["path"], f"data/files/{key}")
                self.assertTrue(refs[0]["active"])
                # Second turn replays the attached text in history.
                second = rt.start_turn(record["id"], "Again")
                _wait(rt, second["turn_id"], "chat")
                history = fake.calls[1]["history"]
                self.assertIn("[Attached text file: notes.md", history[0].content)
                self.assertIn(body, history[0].content)
                # Compaction keeps the typed ref and includes the text in summaries.
                entries = rt.get_session(record["id"], "chat")["entries"]
                details = COMP.extract_details(entries)
                self.assertEqual(details["text_attachments"][0]["path"], f"data/files/{key}")
                self.assertIn(body, COMP.serialize_conversation(entries))
                self.assertIn(f"notes.md | data/files/{key}", COMP.format_details_blocks(details))
                compacted = list(entries) + [{
                    "id": "cmp1", "type": "compaction", "summary": "S",
                    "first_kept_entry_id": "missing", "tokens_before": 1000,
                    "details": details,
                }]
                compacted_refs = [item for item in PROJ.derive_resources(compacted)
                                  if item["kind"] == "text"]
                self.assertEqual(len(compacted_refs), 1)
                self.assertTrue(compacted_refs[0]["compacted"])
            finally:
                media_files.UPLOADS = old_uploads

    def test_mixed_image_and_text_attachments_keep_image_shape(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old_uploads = media_files.UPLOADS
            old_assets = IMG.ASSETS
            media_files.UPLOADS = root / "files"
            IMG.ASSETS = root / "assets"
            try:
                media_files.UPLOADS.mkdir(parents=True)
                asset = _image_asset(IMG.ASSETS)
                key = media_files.save_upload(b"hello", "note.txt")
                rt, fake = _runtime(root, vision=True)
                record = rt.new_session(provider="ollama", model="qwen3:8b")
                started = rt.start_turn(record["id"], "Look", attachments=[
                    {"asset": asset, "label": "photo.png"},
                    {"store_key": key, "label": "note.txt"},
                ])
                state = _wait(rt, started["turn_id"], "chat")
                self.assertEqual(state["status"], "completed", state.get("error"))
                self.assertEqual(len(fake.calls[0]["images"]), 1)
                self.assertTrue(fake.calls[0]["images"][0].startswith("data:image/"))
                self.assertIn("[Attached text file: note.txt", fake.calls[0]["message"])
                user = rt.get_session(record["id"], "chat")["messages"][0]
                image_meta, text_meta = user["attachments"]
                self.assertEqual(set(image_meta), {"asset", "label", "width", "height", "mime"})
                self.assertEqual(text_meta["kind"], "text")
                self.assertEqual(user["content"], "Look")
            finally:
                media_files.UPLOADS = old_uploads
                IMG.ASSETS = old_assets


if __name__ == "__main__":
    unittest.main()
