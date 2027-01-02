// Shared message attachments control (PRD-038): paperclip action with count
// badge and a fixed portal popover listing image thumbnails and document
// placeholders. The viewer displays images (fit/actual size) and text
// documents, with previous/next attachment navigation.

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
.nxa-msg-attachment-badge { position:absolute; top:-3px; right:-4px; min-width:14px; height:14px;
  padding:0 3px; border-radius:999px; background:var(--accent,#84efd5); color:#0f1620;
  font-size:9px; font-weight:700; line-height:14px; text-align:center; box-sizing:border-box;
  pointer-events:none; box-shadow:0 0 0 1px rgba(15,22,32,.85); }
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
.nxa-msg-attachment-doc-placeholder[hidden] { display:none; }
.nxa-msg-attachment-meta { min-width:0; display:grid; gap:2px; }
.nxa-msg-attachment-name { min-width:0; font-size:11px; color:#dce6f2; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.nxa-msg-attachment-sub { min-width:0; font-size:10px; color:#7f90a3; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.nxa-attachment-zoom-backdrop { position:fixed; inset:0; z-index:9600; background:rgba(4,8,14,.82);
  display:flex; align-items:center; justify-content:center; padding:18px; }
.nxa-attachment-zoom { width:min(1100px,94vw); height:min(820px,90vh); display:flex;
  flex-direction:column; background:#141c27; color:#e2e8f2; border:1px solid #3c4d63;
  border-radius:10px; box-shadow:0 18px 48px rgba(0,0,0,.55); overflow:hidden; }
.nxa-attachment-zoom-bar { display:flex; align-items:center; gap:6px; padding:8px 10px;
  border-bottom:1px solid #2a3849; background:#192331; min-width:0; }
.nxa-attachment-zoom-nav { box-sizing:border-box; width:24px; height:24px; min-width:24px;
  min-height:0; padding:0; display:inline-flex; align-items:center; justify-content:center;
  border:0; border-radius:4px; background:transparent; color:#b9c7d6; cursor:pointer; line-height:1; }
.nxa-attachment-zoom-nav:hover:not(:disabled), .nxa-attachment-zoom-nav:focus-visible {
  background:transparent; border:0; color:#e2e8f2; }
.nxa-attachment-zoom-nav:disabled { opacity:.32; cursor:default; }
.nxa-attachment-zoom-nav:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-attachment-zoom-nav svg { width:14px; height:14px; display:block; }
.nxa-attachment-zoom-count { flex:0 0 auto; min-width:28px; text-align:center; font-size:10px;
  color:#7f90a3; }
.nxa-attachment-zoom-name { flex:1; min-width:0; font-size:12px; color:#dce6f2;
  overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.nxa-attachment-zoom-toggle, .nxa-attachment-zoom-close { box-sizing:border-box; width:24px;
  height:24px; min-width:24px; min-height:0; padding:0; display:inline-flex; align-items:center;
  justify-content:center; border:1px solid #3c4d63; border-radius:4px; background:#202b39;
  color:#dce6f2; cursor:pointer; font-size:14px; line-height:1; }
.nxa-attachment-zoom-toggle:hover:not(:disabled), .nxa-attachment-zoom-close:hover {
  border-color:var(--accent,#84efd5); background:#202b39; color:#e2e8f2; }
.nxa-attachment-zoom-toggle:disabled { opacity:.32; cursor:default; }
.nxa-attachment-zoom-toggle:focus-visible, .nxa-attachment-zoom-close:focus-visible {
  outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-attachment-zoom-toggle[hidden], .nxa-attachment-zoom-nav[hidden] { display:none; }
.nxa-attachment-zoom-toggle svg, .nxa-attachment-zoom-close svg { width:14px; height:14px; display:block; }
.nxa-attachment-zoom-stage { flex:1; min-height:0; overflow:auto; display:flex;
  align-items:center; justify-content:center; padding:12px; background:#0f1620; }
.nxa-attachment-zoom-img { display:block; max-width:100%; max-height:calc(min(820px,90vh) - 120px);
  object-fit:contain; cursor:zoom-in; }
.nxa-attachment-zoom-img[hidden] { display:none; }
.nxa-attachment-zoom-stage.zoomed { align-items:flex-start; justify-content:flex-start; }
.nxa-attachment-zoom-stage.zoomed .nxa-attachment-zoom-img { max-width:none; max-height:none;
  width:auto; height:auto; cursor:zoom-out; }
.nxa-attachment-zoom-stage.doc { align-items:flex-start; justify-content:center; }
.nxa-attachment-zoom-doc-page { width:min(760px,100%); min-height:100%; box-sizing:border-box;
  margin:0 auto; padding:18px 20px; background:#ffffff; color:#111827; border-radius:2px;
  box-shadow:0 2px 12px rgba(0,0,0,.3); font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  font-size:12px; line-height:1.5; white-space:pre-wrap; overflow-wrap:anywhere; }
.nxa-attachment-zoom-doc-page.error { color:#b91c1c; }
.nxa-attachment-zoom-error { font-size:12px; color:#b9c7d6; padding:16px; text-align:center; }
.nxa-attachment-zoom-error[hidden] { display:none; }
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

function buildPopoverItem(item, index, { onOpen = null } = {}) {
  const li = document.createElement("li");
  li.className = "nxa-msg-attachment-item";
  const label = attachmentLabel(item);
  const thumb = document.createElement("button");
  thumb.type = "button";
  thumb.title = label;
  thumb.setAttribute("aria-label", `Preview ${label}`);
  if (item.asset) {
    thumb.className = "nxa-msg-attachment-thumb nxa-msg-attachment-thumb-image";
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
  } else {
    thumb.className = "nxa-msg-attachment-thumb nxa-msg-attachment-thumb-doc";
    const placeholder = document.createElement("span");
    placeholder.className = "nxa-msg-attachment-doc-placeholder";
    thumb.appendChild(placeholder);
  }
  if (typeof onOpen === "function") {
    thumb.addEventListener("click", event => {
      event.stopPropagation();
      if (!thumb.disabled) onOpen(item, index, thumb);
    });
  }
  li.appendChild(thumb);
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
  let zoom = null;

  function closeZoom({ restoreFocus = false } = {}) {
    if (!zoom) return;
    const current = zoom;
    zoom = null;
    current.backdrop.remove();
    if (restoreFocus) {
      const target = current.trigger?.isConnected ? current.trigger
        : (button.isConnected ? button : null);
      target?.focus();
    }
  }

  function openViewer(startIndex, trigger) {
    closeZoom();
    const safeStart = Math.max(0, Math.min(items.length - 1, Number(startIndex) || 0));
    const backdrop = document.createElement("div");
    backdrop.className = "nxa-attachment-zoom-backdrop";
    const dialog = document.createElement("div");
    dialog.className = "nxa-attachment-zoom";
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    const bar = document.createElement("div");
    bar.className = "nxa-attachment-zoom-bar";
    const navPrev = document.createElement("button");
    navPrev.type = "button";
    navPrev.className = "nxa-attachment-zoom-nav";
    navPrev.dataset.action = "previous";
    navPrev.title = "Previous attachment";
    navPrev.setAttribute("aria-label", "Previous attachment");
    navPrev.appendChild(iconSvg("chevron-left"));
    const navNext = document.createElement("button");
    navNext.type = "button";
    navNext.className = "nxa-attachment-zoom-nav";
    navNext.dataset.action = "next";
    navNext.title = "Next attachment";
    navNext.setAttribute("aria-label", "Next attachment");
    navNext.appendChild(iconSvg("chevron-right"));
    const countEl = document.createElement("span");
    countEl.className = "nxa-attachment-zoom-count";
    const nameEl = document.createElement("span");
    nameEl.className = "nxa-attachment-zoom-name";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "nxa-attachment-zoom-toggle";
    toggle.title = "Actual size";
    toggle.setAttribute("aria-label", "Actual size");
    toggle.appendChild(iconSvg("actual-size"));
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "nxa-attachment-zoom-close";
    closeBtn.textContent = "×";
    closeBtn.title = "Close preview";
    closeBtn.setAttribute("aria-label", "Close preview");
    bar.append(nameEl, navPrev, countEl, navNext, toggle, closeBtn);
    const stage = document.createElement("div");
    stage.className = "nxa-attachment-zoom-stage";
    dialog.append(bar, stage);
    backdrop.appendChild(dialog);
    backdrop.addEventListener("click", event => {
      if (event.target === backdrop) closeZoom({ restoreFocus: true });
    });
    document.body.appendChild(backdrop);

    let currentIndex = safeStart;
    let zoomed = false;
    let renderToken = 0;

    function updateZoomToggle() {
      stage.classList.toggle("zoomed", zoomed);
      const text = zoomed ? "Fit image" : "Actual size";
      toggle.title = text;
      toggle.setAttribute("aria-label", text);
      toggle.replaceChildren(iconSvg(zoomed ? "fit" : "actual-size"));
    }

    function toggleZoom() {
      if (!zoom || !zoom.isImage) return;
      zoomed = !zoomed;
      updateZoomToggle();
    }

    function renderCurrent() {
      const item = items[currentIndex];
      if (!item) return;
      const isImage = Boolean(item.asset);
      const label = attachmentLabel(item);
      dialog.setAttribute("aria-label", `${isImage ? "Image" : "Document"} preview: ${label}`);
      nameEl.textContent = label;
      nameEl.title = label;
      countEl.textContent = `${currentIndex + 1} / ${items.length}`;
      navPrev.disabled = currentIndex <= 0;
      navNext.disabled = currentIndex >= items.length - 1;
      toggle.hidden = false;
      toggle.style.display = "";
      toggle.disabled = !isImage;
      zoomed = false;
      renderToken += 1;
      const token = renderToken;
      stage.className = `nxa-attachment-zoom-stage${isImage ? "" : " doc"}`;
      if (!isImage) {
        toggle.title = "Fit / actual size unavailable for documents";
        toggle.setAttribute("aria-label", "Fit / actual size unavailable for documents");
        toggle.replaceChildren(iconSvg("actual-size"));
      }
      stage.replaceChildren();
      if (zoom) {
        zoom.isImage = isImage;
        zoom.index = currentIndex;
      }
      if (isImage) {
        const img = document.createElement("img");
        img.className = "nxa-attachment-zoom-img";
        img.src = `/api/assets/${encodeURIComponent(item.asset)}/image`;
        img.alt = label;
        const error = document.createElement("span");
        error.className = "nxa-attachment-zoom-error";
        error.textContent = "Image unavailable.";
        error.hidden = true;
        img.addEventListener("error", () => {
          img.hidden = true;
          error.hidden = false;
          toggle.disabled = true;
          toggle.hidden = false;
          toggle.style.display = "";
        });
        img.addEventListener("click", event => {
          event.stopPropagation();
          toggleZoom();
        });
        stage.append(img, error);
        updateZoomToggle();
        return;
      }
      const page = document.createElement("pre");
      page.className = "nxa-attachment-zoom-doc-page";
      page.textContent = "Loading document…";
      stage.appendChild(page);
      const key = String(item.store_key || "");
      fetch(`/api/nex_agent/attachment?store_key=${encodeURIComponent(key)}`)
        .then(async response => {
          let data = {};
          try { data = await response.json(); } catch {}
          if (!response.ok || data.error) throw new Error(data.error || `HTTP ${response.status}`);
          return data;
        })
        .then(data => {
          if (!page.isConnected || token !== renderToken) return;
          page.textContent = String(data.content ?? "");
        })
        .catch(error => {
          if (!page.isConnected || token !== renderToken) return;
          page.classList.add("error");
          page.textContent = "Unable to load document.";
          page.title = error?.message || String(error);
        });
    }

    function goTo(index) {
      const next = Math.max(0, Math.min(items.length - 1, index));
      if (next === currentIndex) return;
      const active = document.activeElement;
      currentIndex = next;
      renderCurrent();
      const focusTargets = [navPrev, navNext, toggle, closeBtn].filter(el => !el.disabled && !el.hidden);
      if (active && focusTargets.includes(active) && active.disabled) {
        stage.closest(".nxa-attachment-zoom")?.querySelector(".nxa-attachment-zoom-nav:not(:disabled), .nxa-attachment-zoom-close")?.focus();
      }
    }

    navPrev.addEventListener("click", event => {
      event.stopPropagation();
      goTo(currentIndex - 1);
    });
    navNext.addEventListener("click", event => {
      event.stopPropagation();
      goTo(currentIndex + 1);
    });
    toggle.addEventListener("click", event => {
      event.stopPropagation();
      toggleZoom();
    });
    closeBtn.addEventListener("click", event => {
      event.stopPropagation();
      closeZoom({ restoreFocus: true });
    });

    zoom = {
      backdrop, dialog, stage, toggle, closeBtn, navPrev, navNext, countEl, nameEl,
      trigger: trigger || null, isImage: false, index: currentIndex,
      goTo,
    };
    renderCurrent();
    closeBtn.focus();
  }

  function handleZoomKeydown(event) {
    if (!zoom) return false;
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      closeZoom({ restoreFocus: true });
      return true;
    }
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      const delta = event.key === "ArrowLeft" ? -1 : 1;
      const next = Math.max(0, Math.min(items.length - 1, (zoom.index ?? 0) + delta));
      if (next !== zoom.index) {
        event.preventDefault();
        event.stopPropagation();
        zoom.goTo(next);
      }
      return true;
    }
    if (event.key === "Tab") {
      const focusable = [zoom.navPrev, zoom.navNext, zoom.toggle, zoom.closeBtn]
        .filter(el => el && !el.disabled && !el.hidden);
      if (!focusable.length) { event.preventDefault(); return true; }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || !zoom.dialog.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !zoom.dialog.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
      return true;
    }
    return false;
  }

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
    closeZoom();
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
    items.forEach((item, index) => {
      list.appendChild(buildPopoverItem(item, index, {
        onOpen: (entry, idx, thumb) => openViewer(idx, thumb),
      }));
    });
    popover.append(head, list);
    document.body.appendChild(popover);
    button.setAttribute("aria-controls", popover.id);
    button.setAttribute("aria-expanded", "true");
    activePopover = action;
    position();
    const firstFocusable = popover.querySelector("button:not(:disabled)");
    (firstFocusable || popover).focus();
    listeners = {
      pointerdown: event => {
        if (!popover) return;
        if (zoom?.backdrop?.contains(event.target)) return;
        if (popover.contains(event.target) || button.contains(event.target)) return;
        close();
      },
      keydown: event => {
        if (!popover) return;
        if (handleZoomKeydown(event)) return;
        if (event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        close({ restoreFocus: true });
      },
      resize: () => position(),
      scroll: event => {
        if (!popover) return;
        if (zoom?.backdrop?.contains(event.target)) return;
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
      closeZoom();
      close();
      if (activePopover === action) activePopover = null;
    },
  };
  return action;
}
