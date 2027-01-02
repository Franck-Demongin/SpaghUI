// Shared message attachments control (PRD-038): paperclip action with count
// badge and a fixed portal popover listing image thumbnails and document
// placeholders. The viewer displays images (fit/actual size) and text
// documents, with previous/next attachment navigation.

import { iconSvg } from "../../shared/icons.js";
import { ensurePackStyles } from "../../shared/styles.js";

let popoverSeq = 0;
let activePopover = null;
let activeViewer = null;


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

export function closeAttachmentViewer() {
  if (!activeViewer) return;
  activeViewer.close({ restoreFocus: false });
}

export function openAttachmentViewer(attachments = [], startIndex = 0, { trigger = null } = {}) {
  if (typeof document === "undefined") {
    throw new TypeError("openAttachmentViewer requires a DOM document.");
  }
  const items = normalizeAttachmentItems(attachments);
  if (!items.length) return null;
  ensurePackStyles();
  closeAttachmentViewer();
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
  document.body.appendChild(backdrop);

  let currentIndex = safeStart;
  let zoomed = false;
  let renderToken = 0;
  let controller = null;

  function updateZoomToggle() {
    stage.classList.toggle("zoomed", zoomed);
    const text = zoomed ? "Fit image" : "Actual size";
    toggle.title = text;
    toggle.setAttribute("aria-label", text);
    toggle.replaceChildren(iconSvg(zoomed ? "fit" : "actual-size"));
  }

  function toggleZoom() {
    if (!controller?.isImage) return;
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
    if (controller) {
      controller.isImage = isImage;
      controller.index = currentIndex;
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

  function close({ restoreFocus = false } = {}) {
    if (!backdrop.isConnected) return;
    document.removeEventListener("keydown", onKeydown, true);
    backdrop.remove();
    if (activeViewer === controller) activeViewer = null;
    if (restoreFocus) {
      const target = trigger?.isConnected ? trigger : null;
      target?.focus();
    }
  }

  function onKeydown(event) {
    if (!backdrop.isConnected) return;
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close({ restoreFocus: true });
      return;
    }
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      const delta = event.key === "ArrowLeft" ? -1 : 1;
      const next = Math.max(0, Math.min(items.length - 1, (controller?.index ?? 0) + delta));
      if (next !== controller?.index) {
        event.preventDefault();
        event.stopPropagation();
        goTo(next);
      }
      return;
    }
    if (event.key === "Tab") {
      const focusable = [navPrev, navNext, toggle, closeBtn]
        .filter(el => el && !el.disabled && !el.hidden);
      if (!focusable.length) { event.preventDefault(); return; }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !dialog.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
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
    close({ restoreFocus: true });
  });
  backdrop.addEventListener("click", event => {
    if (event.target === backdrop) close({ restoreFocus: true });
  });
  document.addEventListener("keydown", onKeydown, true);

  controller = {
    backdrop, dialog, stage, toggle, closeBtn, navPrev, navNext, countEl, nameEl,
    trigger: trigger || null, isImage: false, index: currentIndex,
    goTo, close,
    isOpen: () => backdrop.isConnected,
  };
  activeViewer = controller;
  renderCurrent();
  closeBtn.focus();
  return controller;
}

export function createAttachmentAction({ attachments = [], className = "", notify = null } = {}) {
  if (typeof document === "undefined") {
    throw new TypeError("createAttachmentAction requires a DOM document.");
  }
  const items = normalizeAttachmentItems(attachments);
  if (!items.length) return null;
  ensurePackStyles();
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
  let viewer = null;

  function openViewer(index, trigger) {
    viewer = openAttachmentViewer(items, index, { trigger });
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
    viewer?.close({ restoreFocus: false });
    viewer = null;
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
        if (activeViewer?.backdrop?.contains(event.target)) return;
        if (popover.contains(event.target) || button.contains(event.target)) return;
        close();
      },
      keydown: event => {
        if (!popover) return;
        if (activeViewer?.isOpen?.()) return;
        if (event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        close({ restoreFocus: true });
      },
      resize: () => position(),
      scroll: event => {
        if (!popover) return;
        if (activeViewer?.backdrop?.contains(event.target)) return;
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
