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

export const PACK_THEME_STORAGE_KEY = "spaghui.nex.theme";
export const PACK_THEMES = ["dark", "light"];

export function normalizePackTheme(value) {
  const theme = String(value ?? "").trim().toLowerCase();
  return PACK_THEMES.includes(theme) ? theme : null;
}

function defaultStorage() {
  try {
    return globalThis.localStorage || null;
  } catch {
    return null;
  }
}

export function readPackTheme({
  doc = typeof document !== "undefined" ? document : null,
  storage = defaultStorage(),
} = {}) {
  const fromDocument = normalizePackTheme(doc?.documentElement?.dataset?.theme);
  if (fromDocument) return fromDocument;
  try {
    return normalizePackTheme(storage?.getItem?.(PACK_THEME_STORAGE_KEY)) || "dark";
  } catch {
    return "dark";
  }
}

export function setPackTheme(value, {
  doc = typeof document !== "undefined" ? document : null,
  storage = defaultStorage(),
} = {}) {
  const theme = normalizePackTheme(value);
  if (!theme) throw new TypeError(`Invalid pack theme: ${value}`);
  if (doc?.documentElement?.dataset) doc.documentElement.dataset.theme = theme;
  try {
    storage?.setItem?.(PACK_THEME_STORAGE_KEY, theme);
  } catch {
    // Storage unavailable: the attribute alone still selects the theme.
  }
  return theme;
}
