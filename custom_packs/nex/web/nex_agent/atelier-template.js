// Shared atelier template (PRD-029 T08): capability-driven layout with
// collapsible sidebar, toolbar, conversation, composer, status/notifications
// and documented slots. Model content is always rendered via textContent by
// the consuming atelier module; this template builds only its own chrome.

import { createAutoScrollController } from "./shared/autoscroll.js";
import { createMessageNav } from "./shared/message-nav.js";
import { iconSvg } from "../shared/icons.js";
import { ensurePackStyles } from "../shared/styles.js";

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
  ensurePackStyles(document);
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
        <button type="button" class="nxa-btn nxa-sidebar-toggle" aria-label="${text.toggleSidebar}" aria-expanded="true" title="${text.toggleSidebar}"></button>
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
        <div class="nxa-msg-nav" role="group" aria-label="Message navigation" hidden>
          <button type="button" class="nxa-msg-nav-btn" data-action="first" aria-label="First user message" title="First user message"></button>
          <button type="button" class="nxa-msg-nav-btn" data-action="prev" aria-label="Previous user message" title="Previous user message"><span class="nxa-msg-nav-disc" aria-hidden="true"></span></button>
          <span class="nxa-msg-nav-center" aria-hidden="true"><span class="nxa-msg-nav-center-dot"></span></span>
          <button type="button" class="nxa-msg-nav-btn" data-action="next" aria-label="Next user message" title="Next user message"><span class="nxa-msg-nav-disc" aria-hidden="true"></span></button>
          <button type="button" class="nxa-msg-nav-btn" data-action="last" aria-label="Last message" title="Last message"></button>
        </div>
      </div>
      <div class="nxa-slot nxa-slot-message-extensions"></div>
      <div class="nxa-compose nxa-atelier-composer">
        <div class="nxa-compose-main nxa-composer-card">
          ${zones.attachments ? '<div class="nxa-atelier-attachments nxa-composer-attachments" aria-label="Attachments"></div>' : ""}
          <div class="nxa-composer-field">
            <div class="nxa-slot nxa-slot-composer-extra"></div>
            <textarea class="nxa-input nxa-atelier-input" rows="3" placeholder="${text.placeholder}"></textarea>
          </div>
        </div>
        <div class="nxa-slot nxa-slot-actions"></div>
        <button type="button" class="nxa-btn primary nxa-action nxa-atelier-action" title="${text.send}" aria-label="${text.send}"></button>
      </div>
      <div class="nxa-slot nxa-slot-notifications"></div>
      <div class="nxa-status nxa-atelier-status" role="status"></div>
    </div>`;
  container.replaceChildren(root);
  const sidebarToggle = root.querySelector(".nxa-sidebar-toggle");
  sidebarToggle?.prepend(iconSvg("chevron-left", { className: "nxa-sidebar-toggle-icon" }));
  for (const [action, iconName] of [["first", "chevron-up"], ["last", "chevron-down"]]) {
    const button = root.querySelector(`.nxa-msg-nav-btn[data-action="${action}"]`);
    if (button) button.appendChild(iconSvg(iconName));
  }
  const actionButton = root.querySelector(".nxa-atelier-action");
  const iconSend = iconSvg("send", { className: "nxa-icon nxa-icon-send" });
  const iconStop = iconSvg("stop", { className: "nxa-icon nxa-icon-stop" });
  iconStop.setAttribute("hidden", "");
  actionButton?.append(iconSend, iconStop);

  const elements = {
    root,
    sidebar: root.querySelector(".nxa-atelier-sidebar"),
    sidebarToggle: root.querySelector(".nxa-sidebar-toggle"),
    sidebarSections: root.querySelector(".nxa-sidebar-sections"),
    toolbar: root.querySelector(".nxa-pane-toolbar"),
    sidebarList: null,
    messages: root.querySelector(".nxa-atelier-messages"),
    jumpBottom: root.querySelector(".nxa-jump-bottom"),
    msgNav: root.querySelector(".nxa-msg-nav"),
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
  const messageNav = elements.msgNav ? createMessageNav({
    scroller: elements.messages,
    root: elements.msgNav,
    buttons: {
      first: elements.msgNav.querySelector('[data-action="first"]'),
      prev: elements.msgNav.querySelector('[data-action="prev"]'),
      next: elements.msgNav.querySelector('[data-action="next"]'),
      last: elements.msgNav.querySelector('[data-action="last"]'),
    },
    onNavigate: (action, { target }) => {
      const smooth = !prefersReducedMotion();
      if (action === "last") scroll.scrollToOffset(target, { stick: true, smooth });
      else scroll.scrollToOffset(target, { stick: false, smooth });
    },
  }) : null;
  let busy = false;
  let sidebarCollapsed = false;
  const sidebarSections = new Map();

  function syncSectionsExpandedState() {
    if (!elements.sidebarSections) return;
    const hasExpanded = [...sidebarSections.values()].some(section => section.isExpanded());
    elements.sidebarSections.classList.toggle("has-expanded-section", hasExpanded);
  }

  function addSidebarSection({ id, label, icon = null, open = true } = {}) {
    const key = String(id || "").trim();
    if (!key || sidebarSections.has(key)) throw new TypeError(`Invalid or duplicate sidebar section: ${key}`);
    if (!elements.sidebarSections) return null;
    const section = document.createElement("section");
    section.className = "nxa-sidebar-section";
    section.dataset.section = key;
    const header = document.createElement("div");
    header.className = "nxa-sidebar-section-header";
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
    head.append(iconEl, labelEl);
    const actions = document.createElement("div");
    actions.className = "nxa-sidebar-section-actions";
    header.append(head, actions, chevron);
    const content = document.createElement("div");
    content.className = "nxa-sidebar-section-content";
    const body = document.createElement("div");
    body.className = "nxa-sidebar-section-body nxa-atelier-sidebar-list";
    body.setAttribute("role", "list");
    content.appendChild(body);
    section.append(header, content);
    elements.sidebarSections.appendChild(section);
    let expanded = open !== false;
    function setExpanded(value, { exclusive = true, animate = true } = {}) {
      const next = Boolean(value);
      const changed = next !== expanded;
      expanded = next;
      section.classList.toggle("expanded", expanded);
      head.setAttribute("aria-expanded", expanded ? "true" : "false");
      content.hidden = !expanded;
      body.hidden = !expanded;
      chevron.textContent = expanded ? "▾" : "▸";
      if (expanded && exclusive) {
        for (const [otherKey, other] of sidebarSections) {
          if (otherKey !== key && other.isExpanded()) {
            other.setExpanded(false, { exclusive: false, animate: false });
          }
        }
      }
      syncSectionsExpandedState();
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
    function toggleFromHeader() {
      if (sidebarCollapsed) {
        setSidebarCollapsed(false);
        setExpanded(true);
        return;
      }
      setExpanded(!expanded);
    }
    head.addEventListener("click", toggleFromHeader);
    chevron.addEventListener("click", event => {
      event.stopPropagation();
      toggleFromHeader();
    });
    function addAction({ id: actionId = "", label: actionLabel = "", title: actionTitle = "",
                         icon: actionIcon = null, onClick = null, disabled = false } = {}) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "nxa-sidebar-section-action";
      if (actionId) button.dataset.action = String(actionId);
      const accessible = String(actionLabel || actionTitle || actionId || "Action");
      button.title = String(actionTitle || accessible);
      button.setAttribute("aria-label", accessible);
      button.disabled = Boolean(disabled);
      if (typeof actionIcon === "function") actionIcon(button);
      else if (actionIcon) button.textContent = String(actionIcon);
      if (typeof onClick === "function") {
        button.addEventListener("click", event => {
          event.stopPropagation();
          if (!button.disabled) onClick(event);
        });
      }
      actions.appendChild(button);
      return button;
    }
    const api = {
      id: key, label: String(label || key), root: section, header, head, icon: iconEl, content, body, actions,
      addAction,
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

  function syncToolbarVisibility() {
    const host = elements.toolbar;
    if (!host) return;
    const hasEntry = [...host.querySelectorAll(".nxa-slot-toolbar > *")].some(el => !el.hidden);
    host.hidden = !hasEntry;
  }

  return {
    id,
    capabilities: { ...capabilities },
    zones,
    elements,
    slots,
    scroll,
    messageNav,
    addSidebarSection,
    sidebarSections,
    setSidebarCollapsed,
    isSidebarCollapsed: () => sidebarCollapsed,
    setBusy,
    isBusy: () => busy,
    setInputDisabled,
    setStatus,
    autoGrow,
    mountSlots: contextFor => {
      const count = slots.mountAll(contextFor);
      syncToolbarVisibility();
      return count;
    },
    dispose: () => {
      messageNav?.dispose?.();
      scroll.dispose?.();
      root.remove();
    },
  };
}
