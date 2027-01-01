// Shared atelier template (PRD-029 T08): capability-driven layout with
// collapsible sidebar, toolbar, conversation, composer, status/notifications
// and documented slots. Model content is always rendered via textContent by
// the consuming atelier module; this template builds only its own chrome.

import { createAutoScrollController } from "../shared/autoscroll.js";

export const ATELIER_SLOT_NAMES = [
  "toolbar",
  "sidebar-extra",
  "message-extensions",
  "composer-extra",
  "actions",
  "notifications",
];

export function atelierZones(capabilities = {}) {
  const caps = capabilities && typeof capabilities === "object" ? capabilities : {};
  const images = caps["attachments.images"] === true;
  const text = caps["attachments.text"] === true;
  return {
    sidebar: caps.sidebar === true,
    toolbar: caps.sessions !== false,
    attachments: images || text,
    attachmentsImages: images,
    attachmentsText: text,
    actions: true,
    notifications: true,
    compaction: caps.compaction !== false,
  };
}

export function createSlotRegistry(allowedSlots = ATELIER_SLOT_NAMES) {
  const allowed = new Set(allowedSlots);
  const entries = new Map(allowedSlots.map(slot => [slot, []]));
  let mounted = false;
  const hosts = new Map();
  const contexts = new Map();

  function register(slot, entry) {
    const name = String(slot || "");
    if (!allowed.has(name)) throw new TypeError(`Unknown atelier slot: ${name}`);
    if (typeof entry !== "function" && (!entry || typeof entry.render !== "function")) {
      throw new TypeError("Slot entry must be a function or an object with render(container, context).");
    }
    entries.get(name).push(entry);
    if (mounted && hosts.has(name)) renderOne(name, entry);
    return () => {
      const list = entries.get(name);
      const index = list.indexOf(entry);
      if (index >= 0) list.splice(index, 1);
    };
  }

  function renderOne(slot, entry) {
    const host = hosts.get(slot);
    if (!host) return;
    const element = document.createElement("div");
    element.className = `nxa-slot-entry nxa-slot-${slot}`;
    host.appendChild(element);
    const context = contexts.get(slot) || {};
    if (typeof entry === "function") entry(element, context);
    else entry.render(element, context);
  }

  function attachHost(slot, host) {
    const name = String(slot || "");
    if (!allowed.has(name)) throw new TypeError(`Unknown atelier slot: ${name}`);
    if (host) hosts.set(name, host);
    else hosts.delete(name);
  }

  function mountSlot(slot, context = {}) {
    const name = String(slot || "");
    if (!allowed.has(name)) throw new TypeError(`Unknown atelier slot: ${name}`);
    const host = hosts.get(name);
    if (!host) return [];
    contexts.set(name, context);
    host.replaceChildren();
    for (const entry of entries.get(name)) renderOne(name, entry);
    return entries.get(name).length;
  }

  function mountAll(contextFor = () => ({})) {
    mounted = true;
    for (const slot of allowed) {
      if (hosts.has(slot)) mountSlot(slot, contextFor(slot));
    }
  }

  function list(slot) {
    return [...(entries.get(String(slot || "")) || [])];
  }

  return { allowed: [...allowed], register, attachHost, mountSlot, mountAll, list };
}

function ensureTemplateStyle(documentRef = document) {
  if (!documentRef?.head || documentRef.getElementById?.("nxa-atelier-template-style")) return;
  const style = documentRef.createElement("style");
  style.id = "nxa-atelier-template-style";
  style.textContent = `
.nxa-atelier-template { display:flex; flex:1; min-height:0; gap:10px; }
.nxa-atelier-sidebar { width:230px; flex:0 0 230px; display:flex; flex-direction:column; gap:6px; border-right:1px solid #2b3a4e; padding-right:8px; min-height:0; }
.nxa-atelier-sidebar.collapsed { width:28px; flex-basis:28px; overflow:hidden; }
.nxa-atelier-sidebar.collapsed .nxa-atelier-sidebar-list,
.nxa-atelier-sidebar.collapsed .nxa-slot,
.nxa-atelier-sidebar.collapsed .nxa-sidebar-head strong { display:none; }
.nxa-sidebar-head { display:flex; align-items:center; justify-content:space-between; gap:6px; }
.nxa-atelier-sidebar-list { display:flex; flex-direction:column; gap:4px; overflow:auto; flex:1; }
.nxa-atelier-session { text-align:left; }
.nxa-atelier-session.active { border-color:#4f7fa8; background:#1c2b3c; }
.nxa-atelier-main { flex:1; min-width:0; display:flex; flex-direction:column; gap:6px; min-height:0; }
.nxa-atelier-toolbar { display:flex; flex-wrap:wrap; align-items:center; gap:6px; }
.nxa-atelier-attachments { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin-top:4px; }
.nxa-atelier-chip { display:inline-flex; align-items:center; gap:5px; border:1px solid #2b3a4e; border-radius:6px; padding:2px 6px; font-size:11px; }
.nxa-atelier-chip img { width:22px; height:22px; object-fit:cover; border-radius:3px; }
.nxa-atelier-chip button { border:0; background:transparent; color:#a9bacd; cursor:pointer; }
.nxa-atelier-composer { align-items:flex-start; }
.nxa-slot-actions { display:flex; gap:6px; }
.nxa-atelier-status { min-height:16px; }
`;
  documentRef.head.appendChild(style);
}

export function createAtelierTemplate({
  container,
  atelier = {},
  capabilities = {},
  labels = {},
  onSend = null,
  onStop = null,
} = {}) {
  if (!container || typeof document === "undefined") {
    throw new TypeError("createAtelierTemplate requires a container and a DOM document.");
  }
  ensureTemplateStyle(document);
  const id = String(atelier.id || "atelier");
  const zones = atelierZones(capabilities);
  const text = {
    sessions: labels.sessions || "Sessions",
    newSession: labels.newSession || "New session",
    deleteSession: labels.deleteSession || "Delete",
    placeholder: labels.placeholder || "Ask nexAgent… (Ctrl+Enter to send)",
    send: labels.send || "Send",
    stop: labels.stop || "Stop",
    jumpBottom: labels.jumpBottom || "Jump to latest message",
    toggleSidebar: labels.toggleSidebar || "Toggle sessions sidebar",
  };
  const root = document.createElement("div");
  root.className = "nxa-atelier-template";
  root.dataset.atelier = id;
  root.innerHTML = `
    ${zones.sidebar ? `
    <aside class="nxa-atelier-sidebar" aria-label="${text.sessions}">
      <div class="nxa-sidebar-head">
        <strong>${text.sessions}</strong>
        <button type="button" class="nxa-btn nxa-sidebar-toggle" aria-label="${text.toggleSidebar}" aria-expanded="true" title="${text.toggleSidebar}">⟨</button>
      </div>
      <div class="nxa-atelier-sidebar-list" role="list"></div>
      <div class="nxa-slot nxa-slot-sidebar-extra"></div>
    </aside>` : ""}
    <div class="nxa-atelier-main">
      <div class="nxa-atelier-toolbar nxa-slot nxa-slot-toolbar"></div>
      <div class="nxa-msgs-wrap">
        <div class="nxa-msgs nxa-atelier-messages" role="log" aria-live="polite"></div>
        <button type="button" class="nxa-jump-bottom" aria-label="${text.jumpBottom}" hidden>↓ ${text.jumpBottom}</button>
      </div>
      <div class="nxa-slot nxa-slot-message-extensions"></div>
      <div class="nxa-atelier-composer nxa-compose">
        <div class="nxa-compose-main">
          <textarea class="nxa-input nxa-atelier-input" rows="3" placeholder="${text.placeholder}"></textarea>
          ${zones.attachments ? '<div class="nxa-atelier-attachments" aria-label="Attachments"></div>' : ""}
          <div class="nxa-slot nxa-slot-composer-extra"></div>
        </div>
        <div class="nxa-slot nxa-slot-actions"></div>
        <button type="button" class="nxa-btn primary nxa-action nxa-atelier-action" title="${text.send}" aria-label="${text.send}">
          <svg class="nxa-icon nxa-icon-send" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.4 20.4 22 12 3.4 3.6 3.4 10.2 16 12 3.4 13.8Z" fill="currentColor"/></svg>
          <svg class="nxa-icon nxa-icon-stop" viewBox="0 0 24 24" aria-hidden="true" hidden><rect x="5" y="5" width="14" height="14" rx="1.5" fill="currentColor"/></svg>
        </button>
      </div>
      <div class="nxa-slot nxa-slot-notifications"></div>
      <div class="nxa-atelier-status nxa-status" role="status"></div>
    </div>`;
  container.replaceChildren(root);

  const elements = {
    root,
    sidebar: root.querySelector(".nxa-atelier-sidebar"),
    sidebarToggle: root.querySelector(".nxa-sidebar-toggle"),
    sidebarList: root.querySelector(".nxa-atelier-sidebar-list"),
    messages: root.querySelector(".nxa-atelier-messages"),
    jumpBottom: root.querySelector(".nxa-jump-bottom"),
    input: root.querySelector(".nxa-atelier-input"),
    attachments: root.querySelector(".nxa-atelier-attachments"),
    action: root.querySelector(".nxa-atelier-action"),
    iconSend: root.querySelector(".nxa-atelier-action .nxa-icon-send"),
    iconStop: root.querySelector(".nxa-atelier-action .nxa-icon-stop"),
    status: root.querySelector(".nxa-atelier-status"),
    slots: {},
  };
  const slotHosts = {
    toolbar: root.querySelector(".nxa-slot-toolbar"),
    "sidebar-extra": root.querySelector(".nxa-slot-sidebar-extra"),
    "message-extensions": root.querySelector(".nxa-slot-message-extensions"),
    "composer-extra": root.querySelector(".nxa-slot-composer-extra"),
    actions: root.querySelector(".nxa-slot-actions"),
    notifications: root.querySelector(".nxa-slot-notifications"),
  };
  const slots = createSlotRegistry(ATELIER_SLOT_NAMES);
  for (const [slot, host] of Object.entries(slotHosts)) {
    if (host) slots.attachHost(slot, host);
  }
  const scroll = createAutoScrollController({ scroller: elements.messages, button: elements.jumpBottom });
  let busy = false;
  let sidebarCollapsed = false;

  function autoGrow() {
    const input = elements.input;
    if (!input) return;
    input.style.height = "auto";
    const lineHeight = 20;
    const maxHeight = lineHeight * 10;
    const next = Math.min(Math.max(input.scrollHeight, lineHeight * 3), maxHeight);
    input.style.height = `${next}px`;
    input.style.overflowY = input.scrollHeight > maxHeight ? "auto" : "hidden";
  }

  function setSidebarCollapsed(value) {
    sidebarCollapsed = Boolean(value);
    if (!elements.sidebar) return;
    elements.sidebar.classList.toggle("collapsed", sidebarCollapsed);
    elements.sidebarToggle?.setAttribute("aria-expanded", sidebarCollapsed ? "false" : "true");
    elements.sidebarToggle?.setAttribute("aria-label", sidebarCollapsed ? "Expand sessions sidebar" : "Collapse sessions sidebar");
  }

  function setBusy(value) {
    busy = Boolean(value);
    elements.action.dataset.state = busy ? "stop" : "send";
    elements.iconSend?.toggleAttribute("hidden", busy);
    elements.iconStop?.toggleAttribute("hidden", !busy);
    elements.action.title = busy ? text.stop : text.send;
    elements.action.setAttribute("aria-label", busy ? text.stop : text.send);
    elements.action.classList.toggle("stopping", busy);
  }

  function setInputDisabled(value) {
    if (elements.input) elements.input.disabled = Boolean(value);
    elements.action.disabled = Boolean(value && busy);
  }

  function setStatus(value, error = false, isBusy = false) {
    const next = String(value || "");
    if (elements.status.textContent !== next) elements.status.textContent = next;
    elements.status.classList.toggle("error", Boolean(error));
    elements.status.classList.toggle("busy", Boolean(isBusy));
    elements.status.toggleAttribute("aria-busy", Boolean(isBusy));
  }

  elements.sidebarToggle?.addEventListener("click", () => setSidebarCollapsed(!sidebarCollapsed));
  elements.action.addEventListener("click", () => {
    if (busy) { if (typeof onStop === "function") onStop(); }
    else if (typeof onSend === "function") onSend();
  });
  elements.input.addEventListener("input", autoGrow);
  elements.input.addEventListener("keydown", event => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      if (!busy && typeof onSend === "function") onSend();
    }
  });
  autoGrow();
  setBusy(false);

  return {
    id,
    capabilities: { ...capabilities },
    zones,
    elements,
    slots,
    scroll,
    setSidebarCollapsed,
    isSidebarCollapsed: () => sidebarCollapsed,
    setBusy,
    isBusy: () => busy,
    setInputDisabled,
    setStatus,
    autoGrow,
    mountSlots: contextFor => slots.mountAll(contextFor),
    dispose: () => {
      scroll.dispose?.();
      root.remove();
    },
  };
}
