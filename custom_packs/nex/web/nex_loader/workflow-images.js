// Collect the images referenced by the active workflow graph for the nexLoader
// gallery: input assets (Load Image / nex_loader) and preview nodes' cached
// renders. Client-only, no DOM helpers, no backend.

const ASSET_ID = /^[a-f0-9]{64}$/;

export function sanitizeLabelPart(value) {
  return String(value ?? "").trim()
    .replace(/[\\/:*?"<>|\u0000-\u001f]+/g, "_")
    .replace(/\s+/g, " ")
    .slice(0, 80);
}

function inputEntry(node, definition) {
  const param = node.type === "source" ? node.params?.asset : node.params?.source;
  const value = typeof param === "string" ? param.trim() : "";
  if (value !== "demo" && !ASSET_ID.test(value)) return null;
  const demo = value === "demo";
  const rawLabel = typeof node.params?.label === "string" ? node.params.label.trim() : "";
  const label = rawLabel || (demo ? "Sample image" : "Imported image");
  const origin = node.title || definition?.name || (node.type === "nex_loader" ? "nexLoader" : "Load Image");
  return {
    kind: "input",
    key: value,
    asset: value,
    demo,
    label,
    thumbnailUrl: demo ? "/demo.png" : `/api/assets/${value}/preview`,
    origins: [{ nodeId: node.__qualifiedId || node.id || "", nodeType: node.type, name: origin }],
  };
}

export function collectWorkflowImages(root, definitions = {}, options = {}) {
  const inputs = [];
  const inputByKey = new Map();
  const previews = [];
  if (!root || !Array.isArray(root.nodes)) return { inputs, previews };
  const cacheId = options.cacheId || root.cacheId || "";
  const timestamp = options.timestamp ?? null;
  const suffix = timestamp === null ? "" : `&t=${encodeURIComponent(timestamp)}`;
  const usedPreviewLabels = new Set();

  const visit = (graph, path) => {
    for (const node of graph?.nodes || []) {
      if (!node || typeof node !== "object") continue;
      const qualified = [...path, node.id].join("/");
      const definition = definitions?.[node.type] || {};
      if (node.type === "source" || node.type === "nex_loader") {
        const entry = inputEntry({ ...node, __qualifiedId: qualified }, definition);
        if (entry) {
          const existing = inputByKey.get(entry.key);
          if (existing) {
            if (entry.label && entry.label !== "Imported image" && existing.label === "Imported image") {
              existing.label = entry.label;
            }
            existing.origins.push(...entry.origins);
          } else {
            inputByKey.set(entry.key, entry);
            inputs.push(entry);
          }
        }
      }
      if (definition.editor === "preview" && cacheId) {
        const name = node.title || definition.name || node.type;
        const safe = sanitizeLabelPart(name) || "preview";
        let label = `rendu-${safe}.png`;
        let suffixIndex = 2;
        while (usedPreviewLabels.has(label)) {
          label = `rendu-${safe}-${suffixIndex}.png`;
          suffixIndex += 1;
        }
        usedPreviewLabels.add(label);
        const nodePath = qualified.split("/").map(encodeURIComponent).join("/");
        const base = `/api/previews/${encodeURIComponent(cacheId)}/${nodePath}/`;
        previews.push({
          kind: "preview",
          key: qualified,
          nodeId: qualified,
          nodeType: node.type,
          name,
          label,
          thumbnailUrl: `${base}thumbnail?index=-1${suffix}`,
          imageUrl: `${base}image?index=-1${suffix}`,
        });
      }
      if (node.type === "cluster" && node.graph) visit(node.graph, [...path, node.id]);
    }
  };

  visit(root, []);
  return { inputs, previews };
}
