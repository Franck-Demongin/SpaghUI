"""Unit tests for the local nex custom node pack."""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

import nodes.source as source_nodes  # noqa: E402
from custom_packs.nex import NODE, NODES, NODE_ID, process  # noqa: E402


class _Context:
    def __init__(self):
        self.ui = None

    def save(self, ui):
        self.ui = ui


def _png(width, height, color):
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="PNG")
    return buffer.getvalue()


class NexLoaderTests(unittest.TestCase):
    def test_demo_source(self):
        result = process({})
        self.assertEqual(result["out"].size, source_nodes.DEMO.size)
        self.assertEqual(result["out_width"], source_nodes.DEMO.width)
        self.assertEqual(result["out_height"], source_nodes.DEMO.height)
        self.assertIsInstance(result["out_width"], int)
        self.assertIsInstance(result["out_height"], int)

    def test_stored_asset_source(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(source_nodes, "ASSETS", Path(folder)):
                stored = source_nodes.store_asset(_png(320, 200, (12, 34, 56)))
                result = process({"source": stored["asset"]})
        self.assertEqual(result["out"].size, (320, 200))
        self.assertEqual((result["out_width"], result["out_height"]), (320, 200))
        self.assertEqual(result["out"].getpixel((0, 0)), (12, 34, 56))

    def test_missing_asset_rejected(self):
        with mock.patch.object(source_nodes, "ASSETS", Path(tempfile.gettempdir()) / "nex-missing"):
            with self.assertRaisesRegex(ValueError, "missing"):
                process({"source": "a" * 64})

    def test_invalid_source_rejected(self):
        for value in ("", "not-an-asset", "../secret.png", "/etc/passwd", "A" * 64):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "Source must be"):
                    process({"source": value})

    def test_non_text_source_rejected(self):
        with self.assertRaisesRegex(ValueError, "Source must be"):
            process({"source": 12})

    def test_node_context_saved(self):
        context = _Context()
        process({"source": "demo"}, node_context=context)
        self.assertEqual(context.ui, {"source": "demo",
                                      "width": source_nodes.DEMO.width,
                                      "height": source_nodes.DEMO.height})

    def test_pack_definition(self):
        self.assertIn(NODE_ID, NODES)
        definition = NODE.describe()
        self.assertEqual(definition["name"], "nexLoader")
        self.assertEqual(set(definition["fields"]), {"source", "label"})
        self.assertEqual(definition["fields"]["source"]["kind"], "text")
        self.assertEqual(definition["fields"]["source"]["default"], "demo")
        self.assertTrue(definition["fields"]["label"]["hidden"])
        self.assertEqual(set(definition["outputs"][i][0] for i in range(3)),
                         {"out", "out_width", "out_height"})
        self.assertEqual(definition["outputTypes"],
                         {"out": "image", "out_width": "number", "out_height": "number"})


if __name__ == "__main__":
    unittest.main()
