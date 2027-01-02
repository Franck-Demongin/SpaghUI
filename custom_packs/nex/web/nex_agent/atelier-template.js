// Shared atelier template (PRD-029 T08): capability-driven layout with
// collapsible sidebar, toolbar, conversation, composer, status/notifications
// and documented slots. Model content is always rendered via textContent by
// the consuming atelier module; this template builds only its own chrome.

import { createAutoScrollController } from "../shared/autoscroll.js";
import { createMessageNav } from "../shared/message-nav.js";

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
.nxa-sidebar-section + .nxa-sidebar-section { border-top:1px solid #3a4d63; }
.nxa-sidebar-section:last-child { border-bottom:1px solid #2a3849; }
.nxa-sidebar-sections.has-expanded-section .nxa-sidebar-section:last-child { border-bottom:0; }
.nxa-sidebar-section.expanded { flex:1 1 0; }
.nxa-sidebar-section-header { display:flex; align-items:center; min-width:0; padding-right:6px;
  background:#111a24; transition:background 120ms ease; }
.nxa-sidebar-section-header:hover { background:rgba(255,255,255,.045); }
.nxa-sidebar-section.expanded .nxa-sidebar-section-header { background:#0d151e; }
.nxa-sidebar-section.expanded .nxa-sidebar-section-header:hover { background:#16212e; }
.nxa-sidebar-section-head { box-sizing:border-box; flex:1 1 auto; min-width:0; display:flex; align-items:center;
  gap:7px; padding:8px 4px 8px 10px; border:0; background:transparent;
  color:#dce6f2; cursor:pointer; font:inherit; font-size:11px; font-weight:600; text-align:left; }
.nxa-sidebar-section-head:hover { background:transparent; }
.nxa-sidebar-section-head:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:-2px; }
.nxa-sidebar-section-actions { display:flex; align-items:center; gap:2px; padding-right:2px; flex:0 0 auto; }
.nxa-sidebar-section-actions:empty { display:none; }
.nxa-sidebar-section-action { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:24px;
  padding:0; display:inline-flex; align-items:center; justify-content:center; border:1px solid transparent;
  border-radius:4px; background:transparent; color:#93a4b8; cursor:pointer; font:inherit; line-height:1; }
.nxa-sidebar-section-action:hover { color:#e2e8f2; border-color:#3c4d63; background:rgba(255,255,255,.04); }
.nxa-sidebar-section-action:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:-2px; }
.nxa-sidebar-section-action:disabled { opacity:.4; cursor:default; }
.nxa-sidebar-section-action svg { width:15px; height:15px; display:block; }
.nxa-sidebar-section-icon { width:18px; height:18px; display:inline-flex; align-items:center;
  justify-content:center; color:#93a4b8; flex:0 0 auto; }
.nxa-sidebar-section-icon svg { width:16px; height:16px; display:block; }
.nxa-sidebar-section-label { flex:1; min-width:0; padding-right:4px; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.nxa-sidebar-section-chevron { color:#7f90a3; font-size:10px; flex:0 0 14px; width:14px;
  display:inline-flex; align-items:center; justify-content:center; cursor:pointer; line-height:1; }
.nxa-sidebar-section-content { display:flex; flex-direction:column; flex:1; min-height:0;
  overflow:hidden; border-top:1px solid #2a3849; }
.nxa-sidebar-section-content[hidden] { display:none; }
.nxa-sidebar-section-body { flex:1; min-height:0; display:flex; flex-direction:column;
  overflow:hidden; }
.nxa-sidebar-section-body[hidden] { display:none; }
.nxa-atelier-sidebar-list { flex:1; min-height:0; overflow:auto; padding:0; display:grid;
  gap:0; align-content:start; transition:opacity 120ms ease; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-sections { flex:0 0 auto; overflow:visible;
  align-items:center; padding-top:2px; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section { flex:0 0 auto; width:100%; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-header { justify-content:flex-start; border-bottom:0;
  padding-right:0; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-head { justify-content:flex-start; flex:0 0 auto;
  padding:4px 10px; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-actions { display:none; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section + .nxa-sidebar-section { border-top:0; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section:last-child { border-bottom:0; }
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-label,
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-chevron,
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-body,
.nxa-atelier-sidebar.collapsed .nxa-sidebar-section-content { display:none; }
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
.nxa-session-row { position:relative; display:flex; align-items:stretch; min-width:0; width:100%;
  box-sizing:border-box; border:0; background:#111a24; transition:background 120ms ease; }
.nxa-session-row + .nxa-session-row { border-top:1px solid #233244; }
.nxa-session-row:hover { background:#172230; }
.nxa-session-row:hover .nxa-session-open,
.nxa-session-row .nxa-session-open:hover { background:transparent; }
.nxa-session-row.active { background:#1b2a3a; }
.nxa-session-row.active .nxa-session-title { color:#f0f6fc; }
.nxa-session-open { flex:1 1 auto; min-width:0; display:grid; gap:2px; padding:7px 6px 7px 8px;
  border:0; background:transparent; color:inherit; cursor:pointer; font:inherit; text-align:left; }
.nxa-session-open:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-session-open:disabled { opacity:.55; cursor:default; }
.nxa-session-title { min-width:0; font-size:11px; font-weight:600; color:#dce6f2; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.nxa-session-meta { min-width:0; font-size:10px; color:#7f90a3; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.nxa-session-menu-btn { flex:0 0 24px; align-self:center; box-sizing:border-box; width:24px; height:24px;
  min-width:24px; min-height:24px; margin-right:4px; padding:0; display:inline-flex; align-items:center;
  justify-content:center; border:1px solid transparent; border-radius:4px; background:transparent;
  color:#7f90a3; cursor:pointer; font-size:16px; line-height:1; }
.nxa-session-menu-btn:hover, .nxa-session-menu-btn[aria-expanded="true"] { color:#e2e8f2;
  border-color:#3c4d63; background:rgba(255,255,255,.04); }
.nxa-session-menu-btn:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:-2px; }
.nxa-session-menu-btn:disabled { opacity:.4; cursor:default; }
.nxa-session-menu { position:absolute; z-index:5; top:100%; right:4px; min-width:118px; padding:4px;
  display:grid; gap:2px; background:#192331; border:1px solid #3c4d63; border-radius:6px;
  box-shadow:0 8px 20px rgba(0,0,0,.4); }
.nxa-session-menu[hidden] { display:none; }
.nxa-session-menu-item { width:100%; box-sizing:border-box; padding:5px 8px; border:0; border-radius:4px;
  background:transparent; color:#dce6f2; cursor:pointer; font:inherit; font-size:11px; text-align:left; }
.nxa-session-menu-item:hover { background:rgba(255,255,255,.06); }
.nxa-session-menu-item:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:-2px; }
.nxa-session-menu-item.danger { color:#fca5a5; }
.nxa-session-menu-item:disabled { opacity:.45; cursor:default; }
.nxa-session-modal-backdrop { position:fixed; inset:0; z-index:9200; display:flex; align-items:center;
  justify-content:center; padding:18px; background:rgba(4,8,14,.62); }
.nxa-session-modal { width:min(420px,92vw); box-sizing:border-box; display:grid; gap:10px;
  padding:14px 16px; background:#192331; color:#e2e8f2; border:1px solid #3c4d63;
  border-radius:8px; box-shadow:0 18px 48px rgba(0,0,0,.55); }
.nxa-session-modal h3 { margin:0; font-size:13px; font-weight:600; }
.nxa-session-modal p { margin:0; font-size:12px; line-height:1.4; color:#b9c7d6; overflow-wrap:anywhere; }
.nxa-session-modal input { width:100%; box-sizing:border-box; padding:6px 8px; border-radius:4px;
  border:1px solid #3c4d63; background:#0f1620; color:#e2e8f2; font:inherit; font-size:12px; }
.nxa-session-modal input:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:1px; }
.nxa-session-modal-error { margin:0; font-size:11px; color:#fca5a5; min-height:14px; }
.nxa-session-modal-actions { display:flex; justify-content:flex-end; gap:6px; }
.nxa-pane-toolbar[hidden] { display:none; }
.nxa-msg-nav { position:absolute; right:6px; top:50%; transform:translateY(-50%); z-index:3;
  display:flex; flex-direction:column; align-items:center; gap:4px; padding:0;
  background:transparent; border:0; opacity:.42; transition:opacity 120ms ease; }
.nxa-msgs-wrap:hover .nxa-msg-nav, .nxa-msg-nav:hover, .nxa-msg-nav:focus-within { opacity:1; }
.nxa-msg-nav[hidden] { display:none; }
.nxa-msg-nav-btn { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:0; padding:0;
  display:inline-flex; align-items:center; justify-content:center; border:0;
  border-radius:0; background:transparent; color:#93a4b8; cursor:pointer; font:inherit; line-height:1; }
.nxa-msg-nav-btn:hover,
.nxa-msg-nav-btn:focus-visible,
.nxa-msg-nav-btn:disabled { background:transparent; border:0; }
.nxa-msg-nav-btn:hover:not(:disabled) { color:#e2e8f2; }
.nxa-msg-nav-btn:disabled { opacity:.32; cursor:default; }
.nxa-msg-nav-btn:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-msg-nav-btn svg { width:14px; height:14px; display:block; }
.nxa-msg-nav-disc { width:8px; height:8px; border-radius:50%; background:currentColor;
  display:block; pointer-events:none; }
.nxa-msg-nav-center { display:inline-flex; align-items:center; justify-content:center;
  width:24px; height:24px; pointer-events:none; }
.nxa-msg-nav-center-dot { width:13px; height:13px; border-radius:50%;
  background:var(--accent,#84efd5); opacity:.72; display:block; }
@media (prefers-reduced-motion:reduce) { .nxa-msg-nav { transition:none; } }
.nxa-user-turn { display:grid; justify-items:end; gap:3px; min-width:0; }
.nxa-user-turn .nxa-msg.user { justify-self:end; }
.nxa-user-copy { justify-self:end; box-sizing:border-box; min-height:0; margin:0; padding:1px 6px;
  border:1px solid #2e3e52; border-radius:3px; background:transparent; color:#93a4b8;
  font:inherit; font-size:10px; line-height:1.3; cursor:pointer; }
.nxa-user-copy:hover { color:#e2e8f2; border-color:#3c4d63; background:rgba(255,255,255,.04); }
.nxa-user-copy:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-session-draft-hint { margin:2px 4px 6px; padding:6px 8px; border:1px dashed #3c4d63;
  border-radius:5px; font-size:10px; line-height:1.35; color:#93a4b8; }
.nxa-session-search { position:relative; display:flex; align-items:center; gap:5px; padding:6px 8px;
  border-bottom:1px solid #1f2c3b; background:#111a24; flex:0 0 auto; }
.nxa-session-search-icon { position:absolute; left:16px; top:50%; transform:translateY(-50%); z-index:2;
  width:13px; height:13px; display:inline-flex; align-items:center; justify-content:center;
  color:#7f90a3; pointer-events:none; }
.nxa-session-search-icon svg { width:13px; height:13px; display:block; }
.nxa-session-search .nxa-session-search-input { flex:1; min-width:0; box-sizing:border-box;
  height:28px; min-height:0; padding:4px 32px 4px 26px; background:#0f1620; border:1px solid #3c4d63;
  border-radius:4px; color:#dce6f2; font:inherit; font-size:11px; }
.nxa-session-search-input::placeholder { color:#7f90a3; }
.nxa-session-search-input:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:1px; }
.nxa-session-search-clear { position:absolute; right:10px; top:50%; transform:translateY(-50%); z-index:2;
  box-sizing:border-box; width:18px; height:18px; min-height:0; padding:0; display:inline-flex;
  align-items:center; justify-content:center; border:0; border-radius:0; background:transparent;
  color:#7f90a3; cursor:pointer; font:inherit; font-size:13px; line-height:1; }
.nxa-session-search-clear:hover { color:#e2e8f2; background:transparent; }
.nxa-session-search-clear:focus-visible { outline:2px solid #93a4b8; outline-offset:-1px; }
.nxa-session-search-clear[hidden] { display:none; }
.nxa-session-list-meta { padding:3px 8px 1px; font-size:10px; color:#7f90a3; text-align:center; }
.nxa-session-load-more { width:100%; box-sizing:border-box; margin-top:2px; padding:6px 8px;
  border:1px solid #40546c; border-radius:4px; background:#202b39; color:#dce6f2;
  cursor:pointer; font:inherit; font-size:11px; line-height:1.2; text-align:center; }
.nxa-session-load-more:hover { border-color:var(--accent,#84efd5); }
.nxa-session-load-more:focus-visible { outline:2px solid var(--accent,#84efd5); outline-offset:-2px; }
.nxa-session-load-more:disabled { opacity:.5; cursor:default; }
.nxa-session-sentinel { width:100%; height:1px; pointer-events:none; }
.nxa-session-row .nxa-session-open:focus-visible, .nxa-session-row .nxa-session-menu-btn:focus-visible { z-index:1; }
.nxa-empty.error { color:#fca5a5; }
.nxa-session-modal { max-height:calc(100vh - 36px); overflow:auto; }
.nxa-session-modal-actions .nxa-btn.danger { border-color:#7f4343; color:#fca5a5; }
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
        <div class="nxa-msg-nav" role="group" aria-label="Message navigation" hidden>
          <button type="button" class="nxa-msg-nav-btn" data-action="first" aria-label="First user message" title="First user message"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 14l5-5 5 5"/></svg></button>
          <button type="button" class="nxa-msg-nav-btn" data-action="prev" aria-label="Previous user message" title="Previous user message"><span class="nxa-msg-nav-disc" aria-hidden="true"></span></button>
          <span class="nxa-msg-nav-center" aria-hidden="true"><span class="nxa-msg-nav-center-dot"></span></span>
          <button type="button" class="nxa-msg-nav-btn" data-action="next" aria-label="Next user message" title="Next user message"><span class="nxa-msg-nav-disc" aria-hidden="true"></span></button>
          <button type="button" class="nxa-msg-nav-btn" data-action="last" aria-label="Last message" title="Last message"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 10l5 5 5-5"/></svg></button>
        </div>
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
