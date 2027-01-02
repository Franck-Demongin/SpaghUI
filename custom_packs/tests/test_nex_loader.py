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
from custom_packs.nex import NODES, WEB_MODULES  # noqa: E402
from custom_packs.nex.nex_loader import NODE, NODE_ID, process  # noqa: E402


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

    def test_mask_from_alpha_channel(self):
        buffer = io.BytesIO()
        Image.new("RGBA", (40, 30), (10, 20, 30, 128)).save(buffer, format="PNG")
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(source_nodes, "ASSETS", Path(folder)):
                stored = source_nodes.store_asset(buffer.getvalue())
                result = process({"source": stored["asset"]})
        mask = result["out_mask"]
        self.assertEqual(mask.mode, "L")
        self.assertEqual(mask.size, (40, 30))
        self.assertEqual(mask.getextrema(), (128, 128))

    def test_mask_opaque_image(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(source_nodes, "ASSETS", Path(folder)):
                stored = source_nodes.store_asset(_png(24, 16, (5, 6, 7)))
                result = process({"source": stored["asset"]})
        self.assertEqual(result["out_mask"].mode, "L")
        self.assertEqual(result["out_mask"].getextrema(), (255, 255))
        demo = process({})["out_mask"]
        self.assertEqual(demo.size, source_nodes.DEMO.size)
        self.assertEqual(demo.mode, "L")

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
        self.assertEqual(NODE.preview_provider, True)
        self.assertEqual(WEB_MODULES, {
            "nex_loader": "nex_loader/index.js",
            "nex_agent": "nex_agent/index.js",
        })
        self.assertEqual(set(definition["fields"]), {"source", "label"})
        self.assertEqual(definition["fields"]["source"]["kind"], "text")
        self.assertEqual(definition["fields"]["source"]["default"], "demo")
        self.assertTrue(definition["fields"]["label"]["hidden"])
        self.assertEqual({key for key, _ in definition["outputs"]},
                         {"out", "out_mask", "out_width", "out_height"})
        self.assertEqual(definition["outputTypes"],
                         {"out": "image", "out_mask": "image",
                          "out_width": "number", "out_height": "number"})


class NexLoaderWebStaticTests(unittest.TestCase):
    def test_native_file_input_replaces_tkinter_picker(self):
        js = ROOT / "custom_packs" / "nex" / "web" / "nex_loader" / "index.js"
        source = js.read_text(encoding="utf-8")
        self.assertIn('fileInput.type = "file"', source)
        self.assertIn('fileInput.accept = "image/*"', source)
        self.assertIn("fileInput.hidden = true", source)
        self.assertIn("fileInput.click()", source)
        self.assertIn('fileInput.addEventListener("change"', source)
        self.assertIn('fileInput.value = ""', source)
        self.assertIn('request("/api/assets"', source)
        self.assertIn("context.setParams({ source: asset, label: basename(file.name) })", source)
        self.assertIn("upload(event.dataTransfer.files[0])", source)
        self.assertNotIn("/api/assets/pick", source)
        self.assertNotIn("Waiting for the file dialog", source)
        self.assertNotIn("preview.disabled = true", source)

    def test_last_render_button_and_shared_helper(self):
        js = ROOT / "custom_packs" / "nex" / "web" / "nex_loader" / "index.js"
        source = js.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        source = source + "\n" + pack_css
        self.assertIn('from "../shared/render-source.js"', source)
        self.assertIn("currentRender(context)", source)
        self.assertIn("uploadRenderAsset(render)", source)
        self.assertIn("nex-loader-render", source)
        self.assertIn("nex-loader-upload", source)
        self.assertIn("nex-loader-gallery", source)
        self.assertIn("Choisir une image depuis le navigateur", source)
        self.assertIn("Voir la galerie d'images", source)
        self.assertIn("Galerie d'images", source)
        self.assertIn("collectWorkflowImages", source)
        self.assertIn('from "./workflow-images.js"', source)
        helper = (ROOT / "custom_packs" / "nex" / "web" / "nex_loader" / "workflow-images.js").read_text(encoding="utf-8")
        self.assertIn("thumbnail?index=-1", helper)
        self.assertIn("image?index=-1", helper)
        self.assertIn("X-Series-Length", source)
        self.assertIn("uploadRenderAsset(entry.imageUrl)", source)
        self.assertIn("context.setParams({ source: entry.demo ? \"demo\" : entry.asset, label: entry.label || \"\" })", source)
        self.assertIn("context.setParams({ source: data.asset, label: entry.label })", source)
        self.assertIn("URL.revokeObjectURL", source)
        self.assertIn("closeGallery", source)
        self.assertIn("gallerySignature", source)
        self.assertIn("flex-wrap:wrap", source)
        self.assertIn("align-content:flex-start", source)
        self.assertIn("align-items:flex-start", source)
        self.assertIn("--nex-gallery-card-width", source)
        self.assertIn("layoutGalleryGrids", source)
        self.assertIn("ResizeObserver", source)
        self.assertIn("const minRows = 2", source)
        self.assertIn("const maxRows = 3", source)
        self.assertIn("gallery.body.style.minHeight", source)
        self.assertIn("gallery.body.style.maxHeight", source)
        self.assertIn("card.getBoundingClientRect().height", source)
        self.assertIn("nex-gallery-kind", source)
        self.assertIn("gallery.grid.append", source)
        self.assertNotIn("nex-gallery-sections", source)
        self.assertNotIn("nex-gallery-section-title", source)
        self.assertNotIn("repeat(auto-fill,minmax(120px", source)
        self.assertIn("Charger la preview active du workflow actif", source)
        self.assertIn("Aucune preview image disponible — lancez le workflow", source)
        self.assertIn('"upload"', source)
        self.assertIn('"gallery"', source)
        self.assertIn('"preview"', source)
        self.assertIn("iconSvg(", source)
        self.assertNotIn('renderButton.textContent = "Dernier rendu"', source)
        self.assertNotIn('uploadButton.textContent = ""', source)
        self.assertNotIn('renderButton.textContent = ""', source)
        self.assertIn("iconButton(", source)
        self.assertIn("Importing preview…", source)
        self.assertIn("Cette preview est déjà chargée.", source)
        self.assertIn('context.setParams({ source: data.asset, label: "preview.png" })', source)
        self.assertIn("updateRenderButton", source)
        self.assertIn("setInterval", source)
        self.assertIn("clearInterval", source)
        self.assertIn("renderTimer", source)
        self.assertIn("context.onDispose", source)


if __name__ == "__main__":
    unittest.main()
