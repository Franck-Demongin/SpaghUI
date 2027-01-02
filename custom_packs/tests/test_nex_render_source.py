"""PRD-014 T01 tests: shared workflow render source module (static + node behavior)."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / "custom_packs" / "nex" / "web" / "shared" / "render-source.js"
NEX_AGENT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"


class RenderSourceStaticTests(unittest.TestCase):
    def test_module_exports_and_nex_agent_import(self):
        shared = SHARED.read_text(encoding="utf-8")
        self.assertIn("export function currentEditorTab", shared)
        self.assertIn("export function currentRender(context)", shared)
        self.assertIn("export async function fetchRenderBlob", shared)
        self.assertIn("export async function uploadRenderAsset", shared)
        self.assertIn("tab.previews", shared)
        self.assertIn("tab.viewer", shared)
        self.assertIn("preview.comparison", shared)
        self.assertIn("preview.audio", shared)
        self.assertIn("preview.empty", shared)
        self.assertIn('"value" in preview', shared)
        self.assertIn("cachedPreviewUrl", shared)
        self.assertIn('/image?', shared)
        self.assertIn("preview.batch.revision", shared)
        self.assertIn('fetch("/api/assets"', shared)
        self.assertIn("cache: \"no-store\"", shared)
        agent = NEX_AGENT.read_text(encoding="utf-8") + PROMPT.read_text(encoding="utf-8")
        self.assertIn('from "../shared/render-source.js"', agent)
        self.assertIn("currentRender(state.context)", agent)
        self.assertIn("uploadRenderAsset(render)", agent)
        self.assertNotIn("function currentEditorTab", agent)
        self.assertNotIn("function currentRender", agent)


@unittest.skipUnless(shutil.which("node"), "node is required for shared render source behavior tests")
class RenderSourceBehaviorTests(unittest.TestCase):
    def test_current_render_rules_and_upload_in_node(self):
        script = r"""
import { currentRender, fetchRenderBlob, uploadRenderAsset } from __URL__;
const assert = (condition, message) => { if (!condition) throw new Error(message); };
const context = (cacheId = "w1") => ({
  cacheId,
  getGraphSnapshot: () => ({ nodes: [{ id: "n1" }, { id: "n2" }] }),
});

globalThis.activeTab = undefined;
assert(currentRender(context()) === null, "no active tab must yield null");

globalThis.activeTab = {
  root: { cacheId: "w1" },
  previews: new Map([["n1", { url: "/p1" }]]),
};
assert(currentRender(context("other")) === null, "cacheId mismatch must yield null");

globalThis.activeTab = {
  root: { cacheId: "w1" },
  previews: new Map([
    ["n1", { url: "blob:thumb", cached: true }],
    ["n2", { url: "blob:batch", cached: true, batch: { index: 2, revision: "abc123", length: 3 } }],
  ]),
  viewer: null,
};
assert(JSON.stringify(currentRender(context())) === JSON.stringify({
    nodeId: "n2", url: "/api/previews/w1/n2/image?index=2&revision=abc123",
  }), "cached batch preview uses original full-resolution frame");
globalThis.activeTab.previews = new Map([["n1", { url: "blob:thumb", cached: true }]]);
assert(JSON.stringify(currentRender(context())) === JSON.stringify({
    nodeId: "n1", url: "/api/previews/w1/n1/image?index=-1",
  }), "cached single preview uses original full-resolution image");
globalThis.activeTab.viewer = { image: true, url: "blob:thumb", node: "n1" };
assert(JSON.stringify(currentRender(context())) === JSON.stringify({
    nodeId: "n1", url: "/api/previews/w1/n1/image?index=-1",
  }), "viewer matching a cached preview keeps the full-resolution URL");
globalThis.activeTab.viewer = null;

globalThis.activeTab = {
  root: { cacheId: "w1" },
  previews: new Map([
    ["n1", { url: "/p1" }],
    ["n2", { url: "/p2" }],
    ["n3", { comparison: ["/a", "/b"] }],
    ["n4", { audio: true, url: "/a" }],
    ["n5", { empty: true, url: "/e" }],
    ["n6", { value: "text" }],
  ]),
  viewer: null,
};
assert(JSON.stringify(currentRender(context())) === JSON.stringify({ nodeId: "n2", url: "/p2" }),
  "last image preview chosen and non-image entries filtered");

globalThis.activeTab.viewer = { image: true, url: "/v2", node: "n2" };
assert(JSON.stringify(currentRender(context())) === JSON.stringify({ nodeId: "n2", url: "/p2" }),
  "viewer prefers matching preview entry");
assert(JSON.stringify(currentRender(context())) === JSON.stringify({ nodeId: "n2", url: "/p2" }));

globalThis.activeTab.previews = new Map([["n1", { url: "/p1" }]]);
globalThis.activeTab.viewer = { image: true, url: "/v2", node: "n2" };
assert(JSON.stringify(currentRender(context())) === JSON.stringify({ nodeId: "n2", url: "/v2" }),
  "viewer image fallback when node not in previews but in graph");

globalThis.activeTab.viewer = { image: true, url: "/vx", node: "gone" };
assert(JSON.stringify(currentRender(context())) === JSON.stringify({ nodeId: "n1", url: "/p1" }),
  "viewer node outside graph ignored, last preview used");

const calls = [];
globalThis.fetch = async (url, options = {}) => {
  calls.push({ url, options });
  if (String(url) === "/render") {
    return { ok: true, blob: async () => new Blob([Uint8Array.from([1, 2, 3])], { type: "image/png" }) };
  }
  if (String(url) === "/api/assets") {
    return { ok: true, json: async () => ({ asset: "a".repeat(64), width: 4, height: 5 }) };
  }
  if (String(url) === "/empty") return { ok: true, blob: async () => new Blob([]) };
  if (String(url) === "/text") {
    return { ok: true, blob: async () => new Blob(["hello"], { type: "text/plain" }) };
  }
  if (String(url) === "/missing") return { ok: false, status: 404 };
  throw new Error("unexpected fetch " + url);
};
const data = await uploadRenderAsset({ url: "/render" });
assert(data.asset === "a".repeat(64) && data.width === 4 && data.height === 5, "upload result returned");
assert(calls.length === 2 && calls[0].url === "/render", "render fetched then uploaded");
assert(calls[0].options.cache === "no-store", "render fetch bypasses cache");
assert(calls[1].url === "/api/assets", "asset upload endpoint");
assert(calls[1].options.method === "POST", "asset upload is POST");
assert(calls[1].options.headers["Content-Type"] === "application/octet-stream", "octet-stream upload");
assert(calls[1].options.body instanceof Blob, "blob body uploaded");

const rejects = async (url, needle) => {
  try { await fetchRenderBlob(url); } catch (error) {
    assert(String(error.message).includes(needle), `expected ${needle}, got ${error.message}`);
    return;
  }
  throw new Error(`expected rejection for ${url}`);
};
await rejects("/empty", "vide");
await rejects("/text", "pas une image");
await rejects("/missing", "indisponible");
console.log("ok");
"""
        script = script.replace("__URL__", f'"{SHARED.as_uri()}"')
        result = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertIn("ok", result.stdout)


if __name__ == "__main__":
    unittest.main()
