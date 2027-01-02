// Shared message attachments control (PRD-038): paperclip action with count
// badge and a fixed portal popover listing image thumbnails and document
// placeholders. Reusable across nexAgent ateliers.

import { iconSvg } from "../../shared/icons.js";

const STYLE_ID = "nxa-message-attachments-style";
let popoverSeq = 0;
let activePopover = null;

function ensureMessageAttachmentsStyle(doc = typeof document !== "undefined" ? document : null) {
  if (!doc?.head || doc.getElementById?.(STYLE_ID)) return;
  const style = doc.createElement("style");
  style.id = STYLE_ID;
  style.textContent = `
.nxa-msg-action-attachments { position:relative; }
.nxa-msg-attachment-badge { position:absolute; top:0; right:0; min-width:14px; height:14px;
  padding:0 3px; border-radius:999px; background:var(--accent,#84efd5); color:#0f1620;
  font-size:9px; font-weight:700; line-height:14px; text-align:center; box-sizing:border-box;
  pointer-events:none; }
.nxa-msg-attachments-popover { position:fixed; z-index:9400; width:min(320px, calc(100vw - 16px));
  max-height:min(340px, calc(100vh - 16px)); display:flex; flex-direction:column;
  background:#192331; color:#e2e8f2; border:1px solid #3c4d63; border-radius:8px;
  box-shadow:0 12px 32px rgba(0,0,0,.45); overflow:hidden; }
.nxa-msg-attachments-head { padding:7px 10px; font-size:11px; font-weight:600; color:#b9c7d6;
  border-bottom:1px solid #2a3849; }
.nxa-msg-attachments-list { list-style:none; margin:0; padding:6px; display:grid; gap:6px;
  overflow:auto; min-height:0; }
.nxa-msg-attachment-item { display:flex; align-items:center; gap:8px; min-width:0; padding:4px;
  border-radius:6px; background:#141c27; }
.nxa-msg-attachment-thumb { flex:0 0 auto; width:56px; height:44px; padding:0;
  border:1px solid #2e3e52; border-radius:4px; background:#0f1620; overflow:hidden;
  display:flex; align-items:center; justify-content:center; box-sizing:border-box; }
button.nxa-msg-attachment-thumb { cursor:zoom-in; }
.nxa-msg-attachment-thumb:hover, .nxa-msg-attachment-thumb:focus-visible {
  background:#0f1620; border-color:var(--accent,#84efd5); }
.nxa-msg-attachment-thumb:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-msg-attachment-thumb img { width:100%; height:100%; object-fit:cover; display:block; }
.nxa-msg-attachment-thumb img[hidden] { display:none; }
.nxa-msg-attachment-doc-placeholder { display:block; width:32px; height:24px;
  background:#ffffff; border-radius:1px; }
.nxa-msg-attachment-meta { min-width:0; display:grid; gap:2px; }
.nxa-msg-attachment-name { min-width:0; font-size:11px; color:#dce6f2; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.nxa-msg-attachment-sub { min-width:0; font-size:10px; color:#7f90a3; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
@media (prefers-reduced-motion:reduce) { .nxa-msg-attachment-thumb { transition:none; } }
`;
  doc.head.appendChild(style);
}

export function normalizeAttachmentItems(attachments) {
  if (!Array.isArray(attachments)) return [];
  return attachments.filter(item => item && typeof item === "object"
    && (item.asset || item.store_key || item.kind === "text"));
}

export function attachmentCount(attachments) {
  return normalizeAttachmentItems(attachments).length;
}

function formatBytes(value) {
  const bytes = Number(value);
  if (!Number.isFinite(bytes) || bytes <= 0) return "";
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  if (bytes >= 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${bytes} B`;
}

function attachmentLabel(item) {
  if (item.label) return String(item.label);
  if (item.asset) return String(item.asset).slice(0, 12);
  if (item.store_key) return String(item.store_key).split(".")[0].slice(0, 12);
  return "file";
}

function attachmentMeta(item) {
  if (item.asset) {
    const parts = ["Image"];
    if (Number(item.width) > 0 && Number(item.height) > 0) {
      parts.push(`${Number(item.width)} × ${Number(item.height)}`);
    }
    return parts.join(" · ");
  }
  const label = attachmentLabel(item);
  const suffix = label.includes(".") ? label.split(".").pop().toUpperCase() : "";
  const parts = [];
  if (suffix) parts.push(suffix);
  const size = formatBytes(item.size);
  if (size) parts.push(size);
  return parts.join(" · ") || "Document";
}

function buildPopoverItem(item) {
  const li = document.createElement("li");
  li.className = "nxa-msg-attachment-item";
  const label = attachmentLabel(item);
  if (item.asset) {
    const thumb = document.createElement("button");
    thumb.type = "button";
    thumb.className = "nxa-msg-attachment-thumb nxa-msg-attachment-thumb-image";
    thumb.title = label;
    thumb.setAttribute("aria-label", `Preview ${label}`);
    const img = document.createElement("img");
    img.src = `/api/assets/${encodeURIComponent(item.asset)}/preview`;
    img.alt = label;
    img.loading = "lazy";
    const fallback = document.createElement("span");
    fallback.className = "nxa-msg-attachment-doc-placeholder";
    fallback.hidden = true;
    img.addEventListener("error", () => {
      img.hidden = true;
      fallback.hidden = false;
      thumb.classList.add("broken");
      thumb.disabled = true;
    });
    thumb.append(img, fallback);
    li.appendChild(thumb);
  } else {
    const thumb = document.createElement("div");
    thumb.className = "nxa-msg-attachment-thumb nxa-msg-attachment-thumb-doc";
    thumb.setAttribute("aria-hidden", "true");
    const placeholder = document.createElement("span");
    placeholder.className = "nxa-msg-attachment-doc-placeholder";
    thumb.appendChild(placeholder);
    li.appendChild(thumb);
  }
  const meta = document.createElement("div");
  meta.className = "nxa-msg-attachment-meta";
  const name = document.createElement("span");
  name.className = "nxa-msg-attachment-name";
  name.textContent = label;
  name.title = item.label || item.store_key || item.asset || label;
  const sub = document.createElement("span");
  sub.className = "nxa-msg-attachment-sub";
  sub.textContent = attachmentMeta(item);
  meta.append(name, sub);
  li.appendChild(meta);
  return li;
}

export function closeAttachmentPopover() {
  if (!activePopover) return;
  const current = activePopover;
  activePopover = null;
  current.close();
}

export function createAttachmentAction({ attachments = [], className = "", notify = null } = {}) {
  if (typeof document === "undefined") {
    throw new TypeError("createAttachmentAction requires a DOM document.");
  }
  const items = normalizeAttachmentItems(attachments);
  if (!items.length) return null;
  ensureMessageAttachmentsStyle();
  const button = document.createElement("button");
  button.type = "button";
  button.className = ["nxa-msg-action", "nxa-msg-action-attachments", String(className || "").trim()]
    .filter(Boolean).join(" ");
  button.dataset.action = "attachments";
  button.setAttribute("aria-haspopup", "dialog");
  button.setAttribute("aria-expanded", "false");
  const tooltip = `Show attachments (${items.length})`;
  button.title = tooltip;
  button.setAttribute("aria-label", tooltip);
  button.appendChild(iconSvg("paperclip"));
  const badge = document.createElement("span");
  badge.className = "nxa-msg-attachment-badge";
  badge.setAttribute("aria-hidden", "true");
  badge.textContent = String(items.length);
  button.appendChild(badge);

  let popover = null;
  let listeners = null;

  function position() {
    if (!popover) return;
    const margin = 8;
    const gap = 6;
    const rect = button.getBoundingClientRect();
    const box = popover.getBoundingClientRect();
    const maxLeft = Math.max(margin, window.innerWidth - box.width - margin);
    const left = Math.min(Math.max(rect.left, margin), maxLeft);
    let top = rect.bottom + gap;
    if (top + box.height > window.innerHeight - margin) {
      top = rect.top - box.height - gap;
    }
    top = Math.min(Math.max(top, margin), Math.max(margin, window.innerHeight - box.height - margin));
    popover.style.left = `${Math.round(left)}px`;
    popover.style.top = `${Math.round(top)}px`;
  }

  function removeListeners() {
    if (!listeners) return;
    document.removeEventListener("pointerdown", listeners.pointerdown, true);
    document.removeEventListener("keydown", listeners.keydown, true);
    window.removeEventListener("resize", listeners.resize);
    window.removeEventListener("scroll", listeners.scroll, true);
    listeners = null;
  }

  function close({ restoreFocus = false } = {}) {
    if (!popover) return;
    removeListeners();
    popover.remove();
    popover = null;
    button.setAttribute("aria-expanded", "false");
    button.removeAttribute("aria-controls");
    if (activePopover === action) activePopover = null;
    if (restoreFocus && button.isConnected) button.focus();
  }

  function open() {
    if (popover) return;
    closeAttachmentPopover();
    popover = document.createElement("div");
    popover.className = "nxa-msg-attachments-popover";
    popover.id = `nxa-attachments-popover-${++popoverSeq}`;
    popover.setAttribute("role", "dialog");
    popover.setAttribute("aria-label", "Attachments");
    popover.tabIndex = -1;
    const head = document.createElement("div");
    head.className = "nxa-msg-attachments-head";
    head.textContent = `Attachments (${items.length})`;
    const list = document.createElement("ul");
    list.className = "nxa-msg-attachments-list";
    list.setAttribute("role", "list");
    for (const item of items) list.appendChild(buildPopoverItem(item));
    popover.append(head, list);
    document.body.appendChild(popover);
    button.setAttribute("aria-controls", popover.id);
    button.setAttribute("aria-expanded", "true");
    activePopover = action;
    position();
    listeners = {
      pointerdown: event => {
        if (!popover) return;
        if (popover.contains(event.target) || button.contains(event.target)) return;
        close();
      },
      keydown: event => {
        if (!popover || event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        close({ restoreFocus: true });
      },
      resize: () => position(),
      scroll: event => {
        if (!popover) return;
        if (event.target instanceof Node && popover.contains(event.target)) return;
        close();
      },
    };
    document.addEventListener("pointerdown", listeners.pointerdown, true);
    document.addEventListener("keydown", listeners.keydown, true);
    window.addEventListener("resize", listeners.resize);
    window.addEventListener("scroll", listeners.scroll, true);
  }

  function toggle() {
    if (popover) close();
    else open();
  }

  button.addEventListener("click", event => {
    event.stopPropagation();
    toggle();
  });

  const action = {
    button,
    badge,
    open,
    close,
    toggle,
    isOpen: () => Boolean(popover),
    dispose() {
      close();
      if (activePopover === action) activePopover = null;
    },
  };
  return action;
}
