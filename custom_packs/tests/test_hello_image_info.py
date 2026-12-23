"""Unit tests for the local Hello Image Info custom node pack."""
import json
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from custom_packs.hello_image_info import NODE, process  # noqa: E402


class HelloImageInfoTests(unittest.TestCase):
    def test_rgba_image_with_metadata(self):
        image = Image.new("RGBA", (1024, 512), (10, 20, 30, 128))
        image.info["dpi"] = (72, 72)
        image.info["note"] = b"abc"
        result = process({}, image, '{"camera": "test", "tags": [1, 2]}')
        info = json.loads(result["out"])
        self.assertEqual((info["width"], info["height"]), (1024, 512))
        self.assertEqual(info["pixels"], 1024 * 512)
        self.assertEqual(info["megapixels"], 0.52)
        self.assertEqual(info["aspect_ratio"], "2:1")
        self.assertEqual(info["mode"], "RGBA")
        self.assertEqual(info["bands"], 4)
        self.assertEqual(info["channels"], ["R", "G", "B", "A"])
        self.assertTrue(info["has_alpha"])
        self.assertEqual(info["alpha"], {"min": 128, "max": 128})
        self.assertEqual(info["pixel_stats"]["min"], [10, 20, 30, 128])
        self.assertEqual(info["pixel_stats"]["max"], [10, 20, 30, 128])
        self.assertEqual(info["pixel_stats"]["mean"], [10.0, 20.0, 30.0, 128.0])
        self.assertIsNone(info["icc_profile"])
        self.assertEqual(info["image_info"]["dpi"], [72, 72])
        self.assertEqual(len(info["image_info"]["note"]["sha256"]), 64)
        self.assertEqual(info["image_info"]["note"]["bytes"], 3)
        self.assertEqual(info["metadata"], {"camera": "test", "tags": [1, 2]})
        self.assertIsNone(info["metadata_error"])

    def test_l_image_without_metadata(self):
        image = Image.new("L", (300, 200), 50)
        info = json.loads(process({}, image)["out"])
        self.assertEqual(info["mode"], "L")
        self.assertEqual(info["bands"], 1)
        self.assertEqual(info["aspect_ratio"], "3:2")
        self.assertFalse(info["has_alpha"])
        self.assertIsNone(info["alpha"])
        self.assertIsNone(info["metadata"])
        self.assertIsNone(info["metadata_error"])

    def test_invalid_metadata_is_reported(self):
        image = Image.new("RGB", (10, 10), (1, 2, 3))
        info = json.loads(process({}, image, "{not json")["out"])
        self.assertIsNone(info["metadata"])
        self.assertTrue(info["metadata_error"])
        self.assertEqual(json.loads(json.dumps(info)), info)

    def test_non_image_is_rejected(self):
        with self.assertRaises(ValueError):
            process({}, None)
        with self.assertRaises(ValueError):
            process({}, "not an image")

    def test_node_definition(self):
        description = NODE.describe()
        self.assertEqual(description["name"], "Hello Image Info")
        self.assertEqual(description["category"], "Test")
        self.assertIn("image", dict(description["ports"]))
        self.assertIn("metadata", description["optionalPorts"])
        self.assertEqual(description["outputs"], (("out", "Info JSON"),))
        self.assertEqual(description["outputTypes"]["out"], "text")


if __name__ == "__main__":
    unittest.main()
