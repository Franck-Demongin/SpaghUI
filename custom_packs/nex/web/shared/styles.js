// Shared pack stylesheet loader (PRD-039).
// All pack CSS lives in web/assets/tokens.css and web/assets/nex-ui.css;
// this helper injects them once (idempotent) via <link> elements.

const ASSET_BASE = new URL("../assets/", import.meta.url);
const LINKS = [
  ["nex-tokens-style", "tokens.css"],
  ["nex-ui-style", "nex-ui.css"],
];

export function packStylesheetUrls() {
  return LINKS.map(([, file]) => new URL(file, ASSET_BASE).href);
}

export function ensurePackStyles(doc = typeof document !== "undefined" ? document : null) {
  if (!doc?.head || typeof doc.createElement !== "function") return null;
  let first = null;
  for (const [id, file] of LINKS) {
    if (doc.getElementById?.(id)) continue;
    const link = doc.createElement("link");
    link.id = id;
    link.rel = "stylesheet";
    link.href = new URL(file, ASSET_BASE).href;
    doc.head.appendChild(link);
    first = first || link;
  }
  return first;
}
