// Headless unit check for pack stylesheet loader and theme helpers (PRD-039).
import assert from "node:assert/strict";
import {
  ensurePackStyles,
  normalizePackTheme,
  packStylesheetUrls,
  PACK_THEME_STORAGE_KEY,
  readPackTheme,
  setPackTheme,
} from "../nex/web/shared/styles.js";

const urls = packStylesheetUrls();
assert.equal(urls.length, 2);
assert.ok(urls[0].endsWith("/assets/tokens.css"), urls[0]);
assert.ok(urls[1].endsWith("/assets/nex-ui.css"), urls[1]);

// Fake document: ensurePackStyles injects both links once, tolerates absent DOM.
assert.equal(ensurePackStyles(null), null);
const created = [];
const head = { children: [], appendChild(node) { this.children.push(node); created.push(node); return node; } };
const doc = {
  head,
  documentElement: { dataset: {} },
  getElementById(id) { return head.children.find(node => node.id === id) || null; },
  createElement(tag) { return { tagName: tag.toUpperCase(), id: "", rel: "", href: "" }; },
};
const first = ensurePackStyles(doc);
assert.equal(first.id, "nex-tokens-style");
assert.equal(head.children.length, 2);
assert.equal(head.children[0].rel, "stylesheet");
assert.ok(head.children[1].href.endsWith("/assets/nex-ui.css"));
assert.equal(ensurePackStyles(doc), null);
assert.equal(head.children.length, 2);

// Theme helpers: default dark, explicit attribute/preference, persisted writes.
assert.equal(normalizePackTheme("light"), "light");
assert.equal(normalizePackTheme("DARK"), "dark");
assert.equal(normalizePackTheme("blue"), null);
assert.equal(PACK_THEME_STORAGE_KEY, "spaghui.nex.theme");
const store = new Map();
const storage = { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) };
assert.equal(readPackTheme({ doc, storage }), "dark");
assert.equal(setPackTheme("light", { doc, storage }), "light");
assert.equal(doc.documentElement.dataset.theme, "light");
assert.equal(store.get(PACK_THEME_STORAGE_KEY), "light");
assert.equal(readPackTheme({ doc, storage }), "light");
doc.documentElement.dataset.theme = "";
assert.equal(readPackTheme({ doc, storage }), "light");
assert.equal(setPackTheme("dark", { doc, storage }), "dark");
assert.throws(() => setPackTheme("sepia", { doc, storage }), TypeError);
console.log("Design tokens check OK");
