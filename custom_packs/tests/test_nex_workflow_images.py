"""PRD-015 T01 tests: workflow image inventory helper (static + node behavior)."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "custom_packs" / "nex" / "web" / "shared" / "workflow-images.js"
LOADER = ROOT / "custom_packs" / "nex" / "web" / "nex_loader" / "index.js"


class WorkflowImagesStaticTests(unittest.TestCase):
    def test_helper_exports_and_loader_import(self):
        helper = HELPER.read_text(encoding="utf-8")
        self.assertIn("export function collectWorkflowImages", helper)
        self.assertIn("export function sanitizeLabelPart", helper)
        self.assertIn('node.type === "source"', helper)
        self.assertIn('node.type === "nex_loader"', helper)
        self.assertIn('definition.editor === "preview"', helper)
        self.assertIn('"source"', helper)
        loader = LOADER.read_text(encoding="utf-8")
        self.assertIn('from "../shared/workflow-images.js"', loader)
        self.assertIn("collectWorkflowImages", loader)
        self.assertIn("nex-loader-gallery", loader)
        self.assertIn("Voir la galerie d'images", loader)
        self.assertIn("Galerie d'images", loader)


@unittest.skipUnless(shutil.which("node"), "node is required for workflow image inventory tests")
class WorkflowImagesBehaviorTests(unittest.TestCase):
    def test_inputs_and_previews_collection(self):
        script = r"""
import { collectWorkflowImages, sanitizeLabelPart } from __URL__;
const assert = (condition, message) => { if (!condition) throw new Error(message); };
const A = "a".repeat(64);
const definitions = {
  source: { name: "Load Image" },
  nex_loader: { name: "nexLoader" },
  output: { name: "Prévisualisation", editor: "preview" },
  auto_cached_preview: { name: "Auto", editor: "preview" },
  display: { editor: "display" },
  cluster: {},
};
const root = {
  cacheId: "w1",
  nodes: [
    { id: "in1", type: "source", params: { asset: A, label: "photo.png" } },
    { id: "in2", type: "nex_loader", params: { source: A, label: "" } },
    { id: "in3", type: "nex_loader", params: { source: "demo" } },
    { id: "in4", type: "source", params: { asset: "bad" } },
    { id: "in5", type: "source", params: { asset: null } },
    { id: "disp", type: "display", params: {} },
    { id: "cl", type: "cluster", graph: { nodes: [
      { id: "out1", type: "output", title: "Finale", params: {} },
      { id: "out2", type: "auto_cached_preview", params: {} },
      { id: "out3", type: "output", title: "Finale", params: {} },
      { id: "out4", type: "display", params: {} },
    ] } },
  ],
};
const inv = collectWorkflowImages(root, definitions, { cacheId: "w1" });
assert(inv.inputs.length === 2, "dedup inputs and skip invalid/null");
assert(inv.inputs[0].asset === A && inv.inputs[0].label === "photo.png", "first input label");
assert(inv.inputs[0].origins.length === 2, "duplicate origins merged");
assert(inv.inputs[0].origins[0].nodeType === "source" && inv.inputs[0].origins[1].nodeType === "nex_loader", "origins types");
assert(inv.inputs[1].demo === true && inv.inputs[1].label === "Sample image", "demo once with default label");
assert(inv.inputs[0].thumbnailUrl === `/api/assets/${A}/preview`, "asset preview URL");
assert(inv.inputs[1].thumbnailUrl === "/demo.png", "demo URL");
assert(inv.previews.length === 3, "only editor=preview nodes");
assert(inv.previews.map(p => p.nodeId).join(",") === "cl/out1,cl/out2,cl/out3", "qualified cluster ids");
assert(inv.previews.map(p => p.label).join(",") === "rendu-Finale.png,rendu-Auto.png,rendu-Finale-2.png", "preview labels dedup");
assert(inv.previews[0].thumbnailUrl === "/api/previews/w1/cl/out1/thumbnail?index=-1", "thumbnail URL");
assert(inv.previews[0].imageUrl === "/api/previews/w1/cl/out1/image?index=-1", "image URL");
const stamped = collectWorkflowImages(root, definitions, { cacheId: "w1", timestamp: 1234 });
assert(stamped.previews[0].thumbnailUrl.endsWith("&t=1234"), "cache bust query");
const noCache = collectWorkflowImages({ nodes: root.nodes }, definitions, {});
assert(noCache.previews.length === 0, "previews need a cache id");
assert(collectWorkflowImages(null, definitions).inputs.length === 0, "null root tolerated");
assert(sanitizeLabelPart(" a/b:c ") === "a_b_c", "sanitize label");
console.log("ok");
"""
        script = script.replace("__URL__", f'"{HELPER.as_uri()}"')
        result = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertIn("ok", result.stdout)


if __name__ == "__main__":
    unittest.main()
