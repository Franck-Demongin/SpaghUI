// Shared nex SVG icon pack helper (PRD-036).
// Icons live in web/assets/icons/<name>.svg and can be used inline in JS via
// <svg><use> or in CSS via the .nxi/.nxi-<name> mask classes in icons.css.

const ICON_NAME = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const ICON_BASE = new URL("../assets/icons/", import.meta.url);
const SVG_NS = "http://www.w3.org/2000/svg";
const STYLE_LINK_ID = "nex-icons-style";

export function iconName(value) {
  const name = String(value || "").trim();
  if (!ICON_NAME.test(name)) throw new TypeError(`Invalid icon name: ${value}`);
  return name;
}

export function iconUrl(value) {
  return new URL(`${iconName(value)}.svg`, ICON_BASE).href;
}

export function iconStylesUrl() {
  return new URL("icons.css", ICON_BASE).href;
}

export function ensureIconStyles(doc = typeof document !== "undefined" ? document : null) {
  if (!doc) return null;
  const existing = doc.getElementById(STYLE_LINK_ID);
  if (existing) return existing;
  const link = doc.createElement("link");
  link.id = STYLE_LINK_ID;
  link.rel = "stylesheet";
  link.href = iconStylesUrl();
  doc.head.appendChild(link);
  return link;
}

function applyAccessibleLabel(node, label, ariaHidden) {
  const text = String(label || "").trim();
  if (ariaHidden || !text) {
    node.setAttribute("aria-hidden", "true");
    return;
  }
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", text);
}

export function iconSvg(value, { className = "", label = "", ariaHidden = true } = {}) {
  const name = iconName(value);
  ensureIconStyles();
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", ["nxi-svg", String(className || "").trim()].filter(Boolean).join(" "));
  applyAccessibleLabel(svg, label, ariaHidden);
  const use = document.createElementNS(SVG_NS, "use");
  use.setAttribute("href", `${iconUrl(name)}#icon-${name}`);
  svg.appendChild(use);
  return svg;
}

export function iconEl(value, { className = "", label = "", ariaHidden = true } = {}) {
  const name = iconName(value);
  ensureIconStyles();
  const span = document.createElement("span");
  span.className = ["nxi", `nxi-${name}`, String(className || "").trim()].filter(Boolean).join(" ");
  applyAccessibleLabel(span, label, ariaHidden);
  return span;
}
