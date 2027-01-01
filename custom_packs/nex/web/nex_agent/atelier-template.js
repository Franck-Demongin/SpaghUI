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
.nxa-atelier-template { display:flex; flex:1; min-height:0; min-width:0; }
.nxa-atelier-sidebar { flex:0 0 clamp(190px, 24%, 250px); width:clamp(190px, 24%, 250px);
  min-height:0; min-width:0; display:flex; flex-direction:column; background:#111a24;
  border-right:1px solid #2a3849; overflow:hidden;
  transition:flex-basis 180ms cubic-bezier(.2,.7,.2,1), width 180ms cubic-bezier(.2,.7,.2,1); }
.nxa-sidebar-measuring .nxa-atelier-sidebar { transition:none !important; }
.nxa-atelier-template.has-sidebar.sidebar-collapsed .nxa-atelier-sidebar {
  flex-basis:39px; width:39px; }
@media (prefers-reduced-motion:reduce) { .nxa-atelier-sidebar { transition:none; } }
.nxa-atelier-sidebar .nxa-code-bar { justify-content:flex-end; }
.nxa-atelier-template.sidebar-collapsed .nxa-atelier-sidebar .nxa-code-bar {
  justify-content:flex-start; padding:8px 7px; }
.nxa-sidebar-toggle { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:24px;
  padding:0; display:inline-flex; align-items:center; justify-content:center; line-height:1;
  flex:0 0 auto; font-size:12px; }
.nxa-sidebar-toggle-icon { width:16px; height:16px; display:block; transition:transform 180ms ease; }
.nxa-atelier-template.sidebar-collapsed .nxa-sidebar-toggle-icon { transform:rotate(180deg); }
.nxa-sidebar-sections { flex:1; min-height:0; display:flex; flex-direction:column; overflow:hidden;
  gap:0; }
.nxa-sidebar-section { display:flex; flex-direction:column; min-height:0; flex:0 0 auto; }
.nxa-sidebar-section.expanded { flex:1 1 0; }
.nxa-sidebar-section-head { box-sizing:border-box; width:100%; display:flex; align-items:center;
  gap:6px; padding:6px 10px; border:0; border-bottom:1px solid #2a3849; background:transparent;
  color:#dce6f2; cursor:pointer; font:inherit; font-size:11px; font-weight:600; text-align:left; }
.nxa-sidebar-section-head:hover { background:rgba(255,255,255,.04); }
.nxa-sidebar-section-head:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:-2px; }
.nxa-sidebar-section-icon { width:18px; height:18px; display:inline-flex; align-items:center;
  justify-content:center; color:#93a4b8; flex:0 0 auto; }
.nxa-sidebar-section-icon svg { width:16px; height:16px; display:block; }
.nxa-sidebar-section-label { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis;
  white-space:nowrap; }
.nxa-sidebar-section-chevron { color:#7f90a3; font-size:10px; flex:0 0 auto; }
.nxa-sidebar-section-body { flex:1; min-height:0; display:flex; flex-direction:column;
  overflow:hidden; }
.nxa-sidebar-section-body[hidden] { display:none; }
.nxa-atelier-sidebar-list { flex:1; min-height:0; overflow:auto; padding:5px 6px; display:grid;
  gap:3px; align-content:start; transition:opacity 120ms ease; }
.nxa-sidebar-mock-form { display:grid; gap:7px; padding:8px 10px; }
.nxa-sidebar-mock-form .nxa-field { display:grid; gap:3px; font-size:10px; color:#a8b8ca; }
.nxa-sidebar-mock-form .nxa-field select { background:#0f1620; color:#b9c7d6; border:1px solid #3c4d63;
  border-radius:4px; padding:4px 6px; font-size:11px; min-width:0; width:100%; }
.nxa-sidebar-mock-form .nxa-field select:disabled { opacity:.65; cursor:not-allowed; }
.nxa-sidebar-mock-hint { margin:0; font-size:10px; line-height:1.35; color:#7f90a3; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-sections { flex:0 0 auto; overflow:visible;
  align-items:center; padding-top:2px; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section { flex:0 0 auto; width:100%; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-head { justify-content:flex-start;
  padding:4px 10px; border-bottom:0; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-label,
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-chevron,
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-body { display:none; }
.nxa-atelier-sidebar-footer { display:flex; flex-direction:row; align-items:center; gap:6px;
  padding:6px 10px; border-top:1px solid #2a3849; min-width:0; flex-wrap:wrap;
  margin-top:auto; flex-shrink:0; }
.nxa-atelier-sidebar-footer .nxa-slot, .nxa-atelier-sidebar-footer .nxa-slot-entry { display:contents; }
.nxa-atelier-sidebar.collapsed .nxa-atelier-sidebar-footer { flex-direction:column; align-items:flex-start;
  padding:6px 10px; gap:4px; }
.nxa-atelier-session { text-align:left; }
.nxa-atelier-main { display:flex; flex-direction:column; min-width:0; min-height:0; position:relative; flex:1 1 auto; }
.nxa-atelier-attachments { display:contents; }
.nxa-slot-actions:empty { display:none; }
.nxa-attachments .nxa-slot, .nxa-attachments .nxa-slot-entry { display:contents; }
.nxa-pane-chat .nxa-compose { align-items:flex-start; }
.nxa-web-tools-icon, .nxa-footer-icon { display:inline-flex; align-items:center; justify-content:center;
  width:18px; height:18px; flex:0 0 auto; color:#5c6c7f; }
.nxa-web-tools-icon svg, .nxa-footer-icon svg { width:16px; height:16px; display:block; }
.nxa-web-tools-icon.active, .nxa-footer-icon.active { color:#7cc9ba; }
.nxa-web-tools-icon.inactive, .nxa-footer-icon.inactive { color:#5c6c7f; }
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
    toggleSidebar: labels.toggleSidebar || "Collapse sessions sidebar",
  };
  const root = document.createElement("div");
  root.className = `nxa-atelier-template${zones.sidebar ? " has-sidebar" : ""}`;
  root.dataset.atelier = id;
  root.innerHTML = `
    ${zones.sidebar ? `
    <aside class="nxa-atelier-sidebar" aria-label="${text.sessions}">
      <div class="nxa-code-bar">
        <button type="button" class="nxa-btn nxa-sidebar-toggle" aria-label="${text.toggleSidebar}" aria-expanded="true" title="${text.toggleSidebar}">
          <svg class="nxa-sidebar-toggle-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 6l-6 6 6 6"/></svg>
        </button>
      </div>
      <div class="nxa-sidebar-sections"></div>
      <div class="nxa-atelier-sidebar-footer">
        <div class="nxa-slot nxa-slot-sidebar-extra"></div>
      </div>
    </aside>` : ""}
    <div class="nxa-atelier-main">
      ${zones.toolbar ? '<div class="nxa-pane-toolbar nxa-slot nxa-slot-toolbar"></div>' : '<div class="nxa-slot nxa-slot-toolbar"></div>'}
      <div class="nxa-msgs-wrap">
        <div class="nxa-msgs nxa-atelier-messages" role="log" aria-live="polite"></div>
        <button type="button" class="nxa-jump-bottom" aria-label="${text.jumpBottom}" hidden>↓ ${text.jumpBottom}</button>
      </div>
      <div class="nxa-slot nxa-slot-message-extensions"></div>
      <div class="nxa-compose nxa-atelier-composer">
        <div class="nxa-compose-main">
          <textarea class="nxa-input nxa-atelier-input" rows="3" placeholder="${text.placeholder}"></textarea>
          ${zones.attachments
            ? '<div class="nxa-attachments"><div class="nxa-slot nxa-slot-composer-extra"></div><div class="nxa-atelier-attachments" aria-label="Attachments"></div></div>'
            : '<div class="nxa-slot nxa-slot-composer-extra"></div>'}
        </div>
        <div class="nxa-slot nxa-slot-actions"></div>
        <button type="button" class="nxa-btn primary nxa-action nxa-atelier-action" title="${text.send}" aria-label="${text.send}">
          <svg class="nxa-icon nxa-icon-send" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.4 20.4 22 12 3.4 3.6 3.4 10.2 16 12 3.4 13.8Z" fill="currentColor"/></svg>
          <svg class="nxa-icon nxa-icon-stop" viewBox="0 0 24 24" aria-hidden="true" hidden><rect x="5" y="5" width="14" height="14" rx="1.5" fill="currentColor"/></svg>
        </button>
      </div>
      <div class="nxa-slot nxa-slot-notifications"></div>
      <div class="nxa-status nxa-atelier-status" role="status"></div>
    </div>`;
  container.replaceChildren(root);

  const elements = {
    root,
    sidebar: root.querySelector(".nxa-atelier-sidebar"),
    sidebarToggle: root.querySelector(".nxa-sidebar-toggle"),
    sidebarSections: root.querySelector(".nxa-sidebar-sections"),
    sidebarList: null,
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
  const sidebarSections = new Map();

  function addSidebarSection({ id, label, icon = null, open = true } = {}) {
    const key = String(id || "").trim();
    if (!key || sidebarSections.has(key)) throw new TypeError(`Invalid or duplicate sidebar section: ${key}`);
    if (!elements.sidebarSections) return null;
    const section = document.createElement("section");
    section.className = "nxa-sidebar-section";
    section.dataset.section = key;
    const head = document.createElement("button");
    head.type = "button";
    head.className = "nxa-sidebar-section-head";
    head.title = String(label || key);
    head.setAttribute("aria-label", String(label || key));
    const iconEl = document.createElement("span");
    iconEl.className = "nxa-sidebar-section-icon";
    iconEl.setAttribute("aria-hidden", "true");
    if (typeof icon === "function") icon(iconEl);
    else if (icon) iconEl.appendChild(icon);
    const labelEl = document.createElement("span");
    labelEl.className = "nxa-sidebar-section-label";
    labelEl.textContent = String(label || key);
    const chevron = document.createElement("span");
    chevron.className = "nxa-sidebar-section-chevron";
    chevron.setAttribute("aria-hidden", "true");
    head.append(iconEl, labelEl, chevron);
    const body = document.createElement("div");
    body.className = "nxa-sidebar-section-body nxa-atelier-sidebar-list";
    body.setAttribute("role", "list");
    section.append(head, body);
    elements.sidebarSections.appendChild(section);
    let expanded = open !== false;
    function setExpanded(value, { exclusive = true, animate = true } = {}) {
      const next = Boolean(value);
      const changed = next !== expanded;
      expanded = next;
      section.classList.toggle("expanded", expanded);
      head.setAttribute("aria-expanded", expanded ? "true" : "false");
      body.hidden = !expanded;
      chevron.textContent = expanded ? "▾" : "▸";
      if (expanded && exclusive) {
        for (const [otherKey, other] of sidebarSections) {
          if (otherKey !== key && other.isExpanded()) {
            other.setExpanded(false, { exclusive: false, animate: false });
          }
        }
      }
      if (expanded && changed && animate && !sidebarCollapsed
          && !prefersReducedMotion() && typeof body.animate === "function") {
        body.animate(
          [
            { opacity: 0, transform: "translateY(-6px)" },
            { opacity: 1, transform: "translateY(0)" },
          ],
          { duration: 180, easing: "cubic-bezier(.2,.7,.2,1)" },
        );
      }
    }
    head.addEventListener("click", () => {
      if (sidebarCollapsed) {
        setSidebarCollapsed(false);
        setExpanded(true);
        return;
      }
      setExpanded(!expanded);
    });
    const api = {
      id: key, label: String(label || key), root: section, head, icon: iconEl, body,
      setExpanded: (value, options) => setExpanded(value, options),
      isExpanded: () => expanded,
      toggle: () => setExpanded(!expanded),
    };
    sidebarSections.set(key, api);
    if (!elements.sidebarList) elements.sidebarList = body;
    setExpanded(expanded, { animate: false });
    return api;
  }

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

  function applySidebarClasses(collapsed) {
    root.classList.toggle("sidebar-collapsed", collapsed);
    elements.sidebar?.classList.toggle("collapsed", collapsed);
  }

  function updateSidebarToggle(collapsed) {
    elements.sidebarToggle?.setAttribute("aria-expanded", collapsed ? "false" : "true");
    elements.sidebarToggle?.setAttribute("aria-label", collapsed ? "Expand sessions sidebar" : "Collapse sessions sidebar");
    elements.sidebarToggle?.setAttribute("title", collapsed ? "Expand sessions sidebar" : "Collapse sessions sidebar");
    elements.sidebarToggle?.classList.toggle("collapsed", collapsed);
  }

  function prefersReducedMotion() {
    return typeof window !== "undefined" && typeof window.matchMedia === "function"
      && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function setSidebarCollapsed(value) {
    const next = Boolean(value);
    if (next === sidebarCollapsed) return;
    if (!elements.sidebar) {
      sidebarCollapsed = next;
      return;
    }
    const items = [
      elements.sidebarToggle,
      ...root.querySelectorAll(
        ".nxa-atelier-sidebar-footer .nxa-web-tools-icon, " +
        ".nxa-atelier-sidebar-footer .nxa-footer-icon, " +
        ".nxa-sidebar-section-icon"
      ),
    ].filter(Boolean);
    if (prefersReducedMotion() || typeof items[0]?.animate !== "function") {
      sidebarCollapsed = next;
      applySidebarClasses(next);
      updateSidebarToggle(next);
      return;
    }
    const before = new Map(items.map(el => [el, el.getBoundingClientRect()]));
    // Measure final geometry without transitioning, restore the starting state
    // without transition, then toggle with CSS width transition + FLIP icons.
    root.classList.add("nxa-sidebar-measuring");
    applySidebarClasses(next);
    root.getBoundingClientRect();
    const after = new Map(items.map(el => [el, el.getBoundingClientRect()]));
    applySidebarClasses(!next);
    root.getBoundingClientRect();
    root.classList.remove("nxa-sidebar-measuring");
    root.getBoundingClientRect();
    sidebarCollapsed = next;
    applySidebarClasses(next);
    updateSidebarToggle(next);
    for (const el of items) {
      const from = before.get(el);
      const to = after.get(el);
      if (!from || !to) continue;
      if ((from.width === 0 && from.height === 0) || (to.width === 0 && to.height === 0)) continue;
      const dx = from.left - to.left;
      const dy = from.top - to.top;
      if (Math.hypot(dx, dy) < 0.5) continue;
      el.animate(
        [{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "translate(0, 0)" }],
        { duration: 180, easing: "cubic-bezier(.2,.7,.2,1)" },
      );
    }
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
    addSidebarSection,
    sidebarSections,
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
