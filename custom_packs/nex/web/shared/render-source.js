// Shared detection and import of the active workflow preview (nex_agent + nex_loader).
// Detects the image currently shown by the editor tab preview/viewer and uploads
// its full-resolution bytes into the local asset store. No DOM helpers, no build step.

export function currentEditorTab() {
  try {
    if (typeof activeTab !== "undefined" && activeTab && typeof activeTab === "object") return activeTab;
  } catch {}
  return null;
}

function cachedPreviewUrl(tab, nodeId, preview) {
  const cacheId = tab?.root?.cacheId;
  if (!cacheId || !nodeId || preview?.cached !== true) return "";
  const nodePath = String(nodeId).split("/").map(encodeURIComponent).join("/");
  const query = new URLSearchParams();
  if (preview.batch) {
    const index = Number.isInteger(preview.batch.index) ? preview.batch.index : -1;
    query.set("index", String(index));
    if (preview.batch.revision) query.set("revision", preview.batch.revision);
  } else {
    query.set("index", "-1");
  }
  return `/api/previews/${encodeURIComponent(cacheId)}/${nodePath}/image?${query}`;
}

export function currentRender(context) {
  const tab = currentEditorTab();
  if (!tab?.root || !tab.previews) return null;
  if (context?.cacheId && tab.root.cacheId && tab.root.cacheId !== context.cacheId) return null;
  let snapshot = null;
  try { snapshot = context?.getGraphSnapshot?.(); } catch {}
  const ids = new Set((snapshot?.nodes || []).map(item => item.id));
  if (!ids.size) return null;
  const candidates = [];
  for (const [nodeId, preview] of tab.previews) {
    if (!ids.has(nodeId) || !preview || typeof preview.url !== "string" || !preview.url) continue;
    if (preview.comparison || preview.audio || preview.empty || "value" in preview) continue;
    // Cached preview entries point at a 1000px thumbnail blob; import the
    // original cached frame instead so assets keep the render dimensions.
    const url = cachedPreviewUrl(tab, nodeId, preview) || preview.url;
    candidates.push({ nodeId, url });
  }
  const viewer = tab.viewer;
  if (viewer?.image && typeof viewer.url === "string" && viewer.url) {
    const preferred = candidates.find(item => item.nodeId === viewer.node);
    if (preferred) return preferred;
    if (!viewer.node || ids.has(viewer.node)) return { nodeId: viewer.node || "", url: viewer.url };
  }
  return candidates.length ? candidates[candidates.length - 1] : null;
}

export async function fetchRenderBlob(render) {
  const url = typeof render === "string" ? render : render?.url;
  if (!url) throw new Error("Preview image indisponible.");
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) throw new Error(`Preview indisponible (HTTP ${response.status}).`);
  const blob = await response.blob();
  if (!blob.size) throw new Error("La preview image est vide.");
  if (blob.type && !blob.type.startsWith("image/")) {
    throw new Error("La preview sélectionnée n'est pas une image.");
  }
  return blob;
}

export async function uploadRenderAsset(render) {
  const blob = await fetchRenderBlob(render);
  const response = await fetch("/api/assets", {
    method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: blob,
  });
  let data = {};
  try { data = await response.json(); } catch {}
  if (!response.ok) throw new Error(data?.error || `HTTP ${response.status}`);
  if (!data.asset) throw new Error("Import de la preview impossible.");
  return data;
}
