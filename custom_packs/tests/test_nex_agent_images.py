"""PRD-010 T02 tests: image normalization and multimodal provider payloads."""
import base64
import io
import json
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import images as IMG  # noqa: E402
from custom_packs.nex.nex_agent import providers as P  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[providers."local-openai"]
kind = "openai-chat"
base_url = "http://127.0.0.1:9000/v1"
default_model = "local-model"
"""


def _image_bytes(size=(64, 48), mode="RGB", fmt="PNG", color=(200, 30, 30)):
    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, format=fmt)
    return buffer.getvalue()


class ImageNormalizationTests(unittest.TestCase):
    def test_no_ratio_constraint_landscape_portrait_and_max_side(self):
        wide = IMG.normalize_image_bytes(_image_bytes((2500, 1000)))
        self.assertLessEqual(max(wide.width, wide.height), IMG.MAX_IMAGE_SIDE)
        self.assertGreater(wide.width, wide.height)
        tall = IMG.normalize_image_bytes(_image_bytes((900, 2400)))
        self.assertLessEqual(max(tall.width, tall.height), IMG.MAX_IMAGE_SIDE)
        self.assertGreater(tall.height, tall.width)
        square = IMG.normalize_image_bytes(_image_bytes((1200, 1200)))
        self.assertEqual((square.width, square.height), (1200, 1200))
        self.assertEqual(square.mime, "image/jpeg")
        self.assertTrue(square.data_uri.startswith("data:image/jpeg;base64,"))
        self.assertLessEqual(square.encoded_bytes, IMG.MAX_IMAGE_BYTES)

    def test_alpha_becomes_png_and_opaque_becomes_jpeg(self):
        with_alpha = IMG.normalize_image_bytes(_image_bytes((80, 60), mode="RGBA", color=(10, 20, 30, 128)))
        self.assertEqual(with_alpha.mime, "image/png")
        self.assertTrue(with_alpha.data_uri.startswith("data:image/png;base64,"))
        webp = IMG.normalize_image_bytes(_image_bytes((80, 60), fmt="WEBP"))
        self.assertEqual(webp.mime, "image/jpeg")
        self.assertLessEqual(webp.encoded_bytes, IMG.MAX_IMAGE_BYTES)

    def test_unsupported_or_invalid_rejected(self):
        for fmt in ("BMP", "GIF"):
            with self.assertRaises(ValueError) as ctx:
                IMG.normalize_image_bytes(_image_bytes((20, 20), fmt=fmt))
            self.assertIn("Unsupported image format", str(ctx.exception))
        with self.assertRaises(ValueError):
            IMG.normalize_image_bytes(b"not an image")
        with self.assertRaises(ValueError):
            IMG.validate_asset_id("../bad")

    def test_asset_loading_and_normalization(self):
        with tempfile.TemporaryDirectory() as folder:
            assets = Path(folder)
            asset_id = "a" * 64
            (assets / (asset_id + ".png")).write_bytes(_image_bytes((128, 96)))
            old = IMG.ASSETS
            IMG.ASSETS = assets
            try:
                normalized = IMG.normalize_asset(asset_id, label="souvenir.png")
            finally:
                IMG.ASSETS = old
        self.assertEqual(normalized.asset, asset_id)
        self.assertEqual(normalized.label, "souvenir.png")
        self.assertEqual((normalized.width, normalized.height), (128, 96))
        self.assertTrue(normalized.data_uri.startswith("data:image/jpeg;base64,"))
        with tempfile.TemporaryDirectory() as folder:
            old = IMG.ASSETS
            IMG.ASSETS = Path(folder)
            try:
                with self.assertRaises(ValueError) as ctx:
                    IMG.normalize_asset("b" * 64)
            finally:
                IMG.ASSETS = old
        self.assertIn("missing from the local asset store", str(ctx.exception))


class MultimodalPayloadTests(unittest.TestCase):
    def _catalog(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.toml"
            path.write_text(SETTINGS, encoding="utf-8")
            return P.load_providers_config(path)

    def test_chat_message_multimodal_payload(self):
        uri = "data:image/png;base64,AAAA"
        message = P.ChatMessage("user", "Describe this", images=[uri])
        payload = message.to_payload()
        self.assertEqual(payload["role"], "user")
        self.assertEqual(payload["content"], [
            {"type": "text", "text": "Describe this"},
            {"type": "image_url", "image_url": {"url": uri}},
        ])
        plain = P.ChatMessage("assistant", "ok").to_payload()
        self.assertEqual(plain["content"], "ok")

    def test_openai_send_events_includes_image_url_content(self):
        factory = P.ProviderFactory(self._catalog(), env={}, probe_thinking_enabled=False)
        session = factory.build_session("t", provider="local-openai")
        chunks = [
            {"choices": [{"delta": {"content": "A cat"}}]},
            {"choices": [{"delta": {}, "finish_reason": "stop"}]},
        ]
        body = io.BytesIO(b"".join(b"data: " + json.dumps(c).encode() + b"\n\n" for c in chunks)
                          + b"data: [DONE]\n\n")
        captured = {}

        @contextmanager
        def fake_post_stream(url, payload, **kwargs):
            captured["payload"] = payload
            yield body

        uri = "data:image/png;base64,AAAA"
        with mock.patch.object(P.client, "post_stream", fake_post_stream):
            list(factory.stream_fn("local-openai")(session, "Look", images=[uri]))
        content = captured["payload"]["messages"][-1]["content"]
        self.assertEqual(content[0], {"type": "text", "text": "Look"})
        self.assertEqual(content[1], {"type": "image_url", "image_url": {"url": uri}})
        # Replayed history keeps the multimodal user message.
        replay = session.messages_payload()[-2]
        self.assertEqual(replay["content"], content)

    def test_ollama_native_send_includes_images_base64(self):
        factory = P.ProviderFactory(self._catalog(), env={}, probe_thinking_enabled=False)
        session = factory.build_session("t", provider="ollama", thinking="off")
        lines = [
            {"message": {"content": "Vu"}},
            {"message": {"content": ""}, "done": True, "prompt_eval_count": 5, "eval_count": 1,
             "done_reason": "stop"},
        ]
        body = io.BytesIO(b"\n".join(json.dumps(x).encode() for x in lines) + b"\n")
        captured = {}
        with mock.patch("urllib.request.urlopen") as send:
            send.return_value = body
            list(factory.stream_fn("ollama")(session, "Regarde", images=["data:image/png;base64,QUJD"]))
            captured["payload"] = json.loads(send.call_args.args[0].data.decode())
        last = captured["payload"]["messages"][-1]
        self.assertEqual(last["role"], "user")
        self.assertEqual(last["content"], "Regarde")
        self.assertEqual(last["images"], ["QUJD"])
        replay = session.messages_payload()[-2]
        self.assertEqual(replay["content"][1]["type"], "image_url")


if __name__ == "__main__":
    unittest.main()
