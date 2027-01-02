// nexAgent node panel + modal editor (vanilla JS, no build, no core changes).
//
// Lifecycle rules:
// - render(panel, context) only builds/updates the compact node card; it never
//   opens or re-opens the modal (redraws/moves/param commits keep it closed or
//   open exactly as the user left it).
// - The modal opens only on the "Open APP" click, or automatically once per
//   workflow run when: prompt is empty, the `prompt` output is wired downstream
//   and the run failed with our NEX_AGENT_EMPTY_PROMPT marker.
import { currentRender, uploadRenderAsset } from "../shared/render-source.js";
import { mountCodeAtelier } from "./ateliers/code.js";
import { mountPromptAtelier } from "./ateliers/prompt.js";
import { createModalShell, collectModalEls, renderShellTabs } from "./shell.js";
import { createSelectionBar } from "./selection-bar.js";
import { fetchJSON as httpFetchJSON, postJSON as httpPostJSON } from "./shared/http.js";
import { getAtelierModule, listAtelierModules, registerAtelier } from "./ateliers/registry.js";
import { createNotifier } from "./notifications.js";
import "./ateliers/chat.js";

registerAtelier({
  id: "prompt", label: "Prompt", order: 1, legacy: true,
  capabilities: { sessions: true, sidebar: false, "attachments.images": true, "attachments.text": false,
    tools: true, "web.search": false, "web.fetch": false, prompt_profiles: true, sandbox: false,
    hitl: false, validation: true, compaction: true, "outputs.finalize": true },
  mount: (container, api) => mountPromptAtelier(container, api),
});
registerAtelier({
  id: "code", label: "Code", order: 2, legacy: true,
  capabilities: { sessions: true, sidebar: false, "attachments.images": false, "attachments.text": false,
    tools: true, "web.search": false, "web.fetch": false, prompt_profiles: false, sandbox: true,
    hitl: true, validation: true, compaction: true, "outputs.finalize": false },
  mount: (container, api) => mountCodeAtelier(container, api),
});
import { normalizeActiveAtelier } from "./shared/active-atelier.js";
import { createAutoScrollController } from "./shared/autoscroll.js";
import { getActiveSession, setActiveSession } from "./shared/session-state.js";
import { ensurePackStyles } from "../shared/styles.js";
import { createSessionApi } from "./shared/session-turn.js";
import * as providerConfig from "./shared/provider-config.js";
import { mountModalAteliers } from "./shared/atelier-mounts.js";
import * as modalControls from "./shared/modal-controls.js";
import {
  handleSelectorChange as selectionHandleSelectorChange,
  applySelectionBarConfig as selectionApplySelectionBarConfig,
} from "./shared/selection-actions.js";

const promptSessionApi = createSessionApi("prompt");
import {
  esc as escapeHtml,
  formatDuration as sharedFormatDuration,
  statsLine as sharedStatsLine,
  turnStatusText as sharedTurnStatusText,
  FR_STATS_LABELS,
  FR_PROMPT_TURN_LABELS,
} from "./shared/format.js";

export const replaceFields = true;

const NODE_STATES = new Map();
const EMPTY_MARKER = "NEX_AGENT_EMPTY_PROMPT";
const POLL_MS = 700;


function defaultProfileId(state) { return providerConfig.defaultProfileId(state); }
function modelBlockReason(state) { return providerConfig.modelBlockReason(state); }
function updateSelectionBar(state, config = null) { return providerConfig.updateSelectionBar(state, config); }
function paintConfigFromActive(state) { return providerConfig.paintConfigFromActive(state); }
function readConfigFromControls(state) { return providerConfig.readConfigFromControls(state); }
function isLocalModel(state) { return providerConfig.isLocalModel(state); }
function updateMini(state) { return providerConfig.updateMini(state); }
function setModalStatus(state, text, error = false, busy = false) { return modalControls.setModalStatus(state, text, error, busy); }
function turnStatusText(state) { return modalControls.turnStatusText(state); }
function setBusyStatus(state) { return modalControls.setBusyStatus(state); }
function setValidationErrors(state, text) { return modalControls.setValidationErrors(state, text); }
function showBusy(state, profile) { return modalControls.showBusy(state, profile); }
function hideBusy(state) { return modalControls.hideBusy(state); }
function modelSupportsVision(state) { return modalControls.modelSupportsVision(state); }
function sessionHasImages(state) { return modalControls.sessionHasImages(state); }
function syncControls(state) { return modalControls.syncControls(state); }
function handleSelectorChange(state, kind, override = null) { return selectionHandleSelectorChange(state, kind, override); }
function applySelectionBarConfig(state, changes) { return selectionApplySelectionBarConfig(state, changes); }

// One-time compatibility migration for sessions saved with the old nexAgent
// outputs (`text` / `messages_json`) before the single `prompt` output. Runs
// at module import, which core does before restoring the browser session.
function migrateLegacySessions() {
  for (const [storageName, key] of [["localStorage", "spaghui.workflow-session"],
      ["sessionStorage", "spaghui.restart-session"]]) {
    try {
      const storage = window[storageName];
      const raw = storage?.getItem(key);
      if (!raw) continue;
      const data = JSON.parse(raw);
      if (!Array.isArray(data?.tabs)) continue;
      let changed = false;
      const visit = graph => {
        if (!graph || !Array.isArray(graph.nodes)) return;
        const nexIds = new Set();
        for (const node of graph.nodes) {
          if (!node || typeof node !== "object") continue;
          if (node.type === "nex_agent") nexIds.add(node.id);
          if (node.type === "cluster") visit(node.graph);
        }
        if (!nexIds.size) return;
        for (const node of graph.nodes) {
          if (!node || typeof node !== "object" || !node.inputs || typeof node.inputs !== "object") continue;
          for (const [port, ref] of Object.entries(node.inputs)) {
            const link = typeof ref === "string" ? { node: ref, port: "out" } : ref;
            if (!link || typeof link !== "object" || !nexIds.has(link.node) || link.port === "prompt") continue;
            node.inputs[port] = typeof ref === "string" ? { node: link.node, port: "prompt" } : { ...link, port: "prompt" };
            changed = true;
          }
        }
      };
      for (const tab of data.tabs) visit(tab?.graph);
      if (changed) storage.setItem(key, JSON.stringify(data));
    } catch {
      // Storage unavailable/corrupt: leave core recovery behaviour untouched.
    }
  }
}
if (typeof window !== "undefined") migrateLegacySessions();


async function fetchJSON(path, options) {
  return httpFetchJSON(path, options, { allowUnavailableProviders: true });
}

function postJSON(path, body) {
  return httpPostJSON(path, body, { allowUnavailableProviders: true });
}

function esc(value) {
  return escapeHtml(value);
}

function graphSnapshot(state) {
  try { return state.context.getGraphSnapshot(); } catch { return null; }
}

function nodeExists(state) {
  const snapshot = graphSnapshot(state);
  return Boolean(snapshot && (snapshot.nodes || []).some(node => node.id === state.nodeId));
}

function outputConnected(state) {
  const snapshot = graphSnapshot(state);
  if (!snapshot) return false;
  return (snapshot.nodes || []).some(node => Object.values(node.inputs || {}).some(ref =>
    ref && ref.node === state.nodeId && ref.port === "prompt"));
}

function getState(nodeId, context) {
  let state = NODE_STATES.get(nodeId);
  if (!state) {
    state = {
      nodeId, context, params: context.getParams(),
      modal: null, isOpen: false, mini: null,
      providers: null, sessions: [], sessionId: getActiveSession(nodeId, "prompt"),
      session: null, turn: null, configBusy: false, codeBusy: false,
      activeAtelier: normalizeActiveAtelier(null, context.getParams().active_atelier),
      codeAtelier: null, chatAtelier: null, chatBusy: false,
      historySig: "", liveEl: null, liveTurnId: "", liveTimeline: null, liveSegmentNodes: [],
      openThinking: new Set(),
      scroll: null, scrollSession: "",
      polling: null, watcher: null, watchBusy: false, baseline: null,
    pollErrors: 0, releasing: false, compacting: false,
      starting: false, validating: false, busyTimer: null,
      attachments: [], uploading: false, visionBlocked: false,
      inputValues: { source_prompt: "", instructions: "" },
      linked: { source_prompt: false, instructions: false },
    };
    NODE_STATES.set(nodeId, state);
  } else {
    state.context = context;
    state.params = context.getParams();
    if (state.modal && state.params && Object.hasOwn(state.params, "active_atelier")) {
      const requested = normalizeActiveAtelier(state.providers, state.params.active_atelier);
      if (requested && requested !== state.activeAtelier) {
        setAtelierTab(state, requested, { persist: false });
      }
    }
  }
  return state;
}

function setParams(state, changes) {
  state.params = { ...state.params, ...changes };
  try { state.context.setParams(changes); } catch (error) {
    console.warn("nexAgent: could not persist params", error);
  }
  updateMini(state);
}

// --- run watcher (only active when prompt empty + prompt output wired) ---

function stopWatcher(state) {
  if (state.watcher) {
    clearInterval(state.watcher);
    state.watcher = null;
  }
  state.baseline = null;
}

function autoRelease(state, keepalive = false) {
  try {
    fetch("/api/nex_agent/release", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ all: false }), keepalive,
    }).catch(() => {});
  } catch {}
}

function cleanupState(state) {
  stopWatcher(state);
  state.promptAtelier?.stopRenderPolling?.();
  if (state.busyTimer) { clearInterval(state.busyTimer); state.busyTimer = null; }
  if (state.polling) { clearTimeout(state.polling); state.polling = null; }
  if (state.isOpen) autoRelease(state);
  if (state.promptAtelier?.dispose) state.promptAtelier.dispose();
  if (state.codeAtelier?.dispose) state.codeAtelier.dispose();
  if (state.chatAtelier?.dispose) state.chatAtelier.dispose();
  if (state.selectionBar?.dispose) state.selectionBar.dispose();
  state.selectionBar = null;
  if (state.notifier?.destroy) state.notifier.destroy();
  if (state.scroll?.dispose) state.scroll.dispose();
  state.scroll = null;
  if (state.modal?.backdrop) state.modal.backdrop.remove();
  state.isOpen = false;
  NODE_STATES.delete(state.nodeId);
}

function updateWatcher(state) {
  stopWatcher(state);
  const prompt = String(state.params.prompt || "").trim();
  if (state.isOpen || prompt || !nodeExists(state) || !outputConnected(state)) return;
  state.watcher = setInterval(() => pollRunRequirement(state), POLL_MS);
}

async function pollRunRequirement(state) {
  if (state.watchBusy) return;
  if (state.isOpen) { stopWatcher(state); return; }
  if (!nodeExists(state)) { cleanupState(state); return; }
  if (String(state.params.prompt || "").trim() || !outputConnected(state)) {
    stopWatcher(state);
    return;
  }
  state.watchBusy = true;
  try {
    const queue = await fetchJSON("/api/queue");
    const history = Array.isArray(queue.history) ? queue.history : [];
    const ids = new Set(history.map(job => job && job.id));
    if (!state.baseline) {
      // Only runs finishing after watcher start may open the editor (never old failures).
      state.baseline = ids;
      return;
    }
    const marker = `nex_agent [${state.nodeId}]`;
    const fresh = history.filter(job => job && !state.baseline.has(job.id)
      && job.state === "failed" && typeof job.error === "string"
      && job.error.includes(EMPTY_MARKER) && job.error.includes(marker));
    if (fresh.length) {
      state.baseline = ids;
      stopWatcher(state);
      openModal(state, { fromRun: true });
    }
  } catch {
    // Transient queue polling error: keep watching, next tick retries.
  } finally {
    state.watchBusy = false;
  }
}

// --- modal editor ---

function closeModal(state) {
  if (!state) return;
  const wasOpen = state.isOpen;
  hideBusy(state);
  state.isOpen = false;
  state.promptAtelier?.stopRenderPolling?.();
  if (state.modal?.backdrop) state.modal.backdrop.style.display = "none";
  if (wasOpen) autoRelease(state);
  updateWatcher(state);
}

function openModal(state, { fromRun = false } = {}) {
  if (!nodeExists(state)) { cleanupState(state); return; }
  ensurePackStyles();
  if (!state.modal) createModal(state);
  state.isOpen = true;
  state.modal.backdrop.style.display = "flex";
  state.scroll?.reset();
  state.scrollSession = state.sessionId || "";
  state.codeAtelier?.resetScroll?.();
  state.modal.els.panel.focus();
  updateWatcher(state);
  state.promptAtelier?.startRenderPolling?.();
  syncControls(state);
  state.promptAtelier?.syncInputFields?.();
  state.promptAtelier?.renderAttachments?.();
  refreshModal(state);
  if (state.activeAtelier === "code") state.codeAtelier?.setActive?.(true);
  if (state.activeAtelier === "chat") state.chatAtelier?.setActive?.(true);
  if (fromRun) {
    setModalStatus(state, "Le workflow a besoin d'un prompt validé : chattez puis cliquez Valider.", true);
  }
}

function updateVersion(state) {
  const el = state.modal?.shell?.version;
  if (!el) return;
  const version = String(state.providers?.version || "").trim();
  el.textContent = version ? `v${version}` : "";
  el.title = version ? `nexAgent version ${version}` : "";
  el.setAttribute("aria-label", version ? `nexAgent version ${version}` : "");
  el.hidden = !version;
}

async function refreshModal(state, options = {}) {
  const refresh = Boolean(options?.refresh);
  const provider = String(options?.provider || "");
  setModalStatus(state, provider && refresh
    ? `Refreshing provider ${provider}…`
    : (refresh ? "Refreshing providers…" : "Loading providers…"));
  try {
    const params = new URLSearchParams();
    if (refresh) params.set("refresh", "1");
    if (provider) params.set("provider", provider);
    const suffix = params.toString() ? `?${params.toString()}` : "";
    const [providers, sessions] = await Promise.all([
      fetchJSON(`/api/nex_agent/providers${suffix}`),
      promptSessionApi.sessions(),
    ]);
    state.providers = providers;
    updateVersion(state);
    state.chatAtelier?.refreshWebTools?.();
    syncModalTabs(state);
    state.sessions = sessions.sessions || [];
    state.sessionId = getActiveSession(state.nodeId, "prompt");
    state.promptAtelier?.renderSessions?.();
    state.codeAtelier?.refreshHitl?.();
    const inputError = state.promptAtelier ? await state.promptAtelier.resolveInputs() : "";
    if (state.sessionId && state.promptAtelier) await state.promptAtelier.loadSession(state.sessionId);
    else {
      state.session = null;
      state.promptAtelier?.renderMessages?.();
    }
    paintConfigFromActive(state);
    if (inputError) setModalStatus(state, `Entrées liées non résolues : ${inputError}`, true);
    else setModalStatus(state, `Settings: ${providers.settings_path || ""}`);
    syncControls(state);
    updateMini(state);
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  }
}

async function releaseLocal(state) {
  if (state.releasing) return;
  state.releasing = true;
  syncControls(state);
  setModalStatus(state, "Releasing local models…", false, true);
  try {
    const result = await postJSON("/api/nex_agent/release", { all: true });
    const unloaded = (result.release_ollama || []).join(", ") || "none";
    const models = (result.unloaded_servers || []).join(", ") || "none";
    const stopped = (result.stopped_servers || []).join(", ") || "none";
    const busy = (result.busy_servers || []).join(", ") || "none";
    const active = Boolean(state.turn && ["running", "stopping"].includes(state.turn.status));
    if (state.turn && !active) state.turn = null;
    state.promptAtelier?.renderMessages?.();
    if (active && !state.polling && state.promptAtelier) {
      state.polling = setTimeout(() => state.promptAtelier.pollTurn(), 120);
    }
    syncControls(state);
    setModalStatus(state, `Local models unloaded: ${unloaded} · managed models unloaded: ${models} · stopped: ${stopped} · busy: ${busy}`);
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  } finally {
    state.releasing = false;
    syncControls(state);
  }
}

function atelierSupportsHitl(state, atelierId = "code") {
  const list = state.providers?.ateliers;
  if (!Array.isArray(list)) return atelierId === "code";
  const found = list.find(item => item?.id === atelierId);
  return Boolean(found?.hitl);
}

function setAtelierTab(state, atelier, { persist = true } = {}) {
  let target = normalizeActiveAtelier(state.providers, atelier);
  const backdrop = state.modal?.backdrop;
  if (backdrop && !backdrop.querySelector(`.nxa-pane[data-atelier="${target}"]`)) {
    // Atelier pane not mounted yet (legacy modal before the new UI): keep the
    // requested value in params untouched and show the legacy Prompt pane.
    if (backdrop.querySelector('.nxa-pane[data-atelier="prompt"]')) target = "prompt";
    persist = false;
  }
  state.activeAtelier = target;
  if (persist && state.params && state.params.active_atelier !== target) {
    setParams(state, { active_atelier: target });
  }
  if (!backdrop) return;
  for (const button of backdrop.querySelectorAll(".nxa-tab")) {
    const active = button.dataset.atelier === target;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", active ? "true" : "false");
  }
  for (const pane of backdrop.querySelectorAll(".nxa-pane")) {
    pane.hidden = pane.dataset.atelier !== target;
  }
  if (target === "code") state.codeAtelier?.setActive?.(true);
  if (target === "chat") state.chatAtelier?.setActive?.(true);
  paintConfigFromActive(state);
  syncControls(state);
}

function syncModalTabs(state) {
  const host = state.modal?.shell?.tabs;
  if (!host) return;
  const payload = Array.isArray(state.providers?.ateliers) && state.providers.ateliers.length
    ? state.providers.ateliers
    : listAtelierModules().map(item => ({ id: item.id, label: item.label }));
  renderShellTabs(host, payload, state.activeAtelier);
}

function createModal(state) {
  const shell = createModalShell();
  const { backdrop } = shell;
  const promptPane = document.createElement("div");
  promptPane.className = "nxa-pane nxa-pane-prompt";
  promptPane.dataset.atelier = "prompt";
  promptPane.setAttribute("role", "tabpanel");
  const codePane = document.createElement("div");
  codePane.className = "nxa-pane nxa-pane-code";
  codePane.dataset.atelier = "code";
  codePane.setAttribute("role", "tabpanel");
  codePane.hidden = true;
  shell.paneHost.append(promptPane, codePane);
  const chatModule = getAtelierModule("chat");
  let chatPane = null;
  if (chatModule?.mount) {
    chatPane = document.createElement("div");
    chatPane.className = "nxa-pane nxa-pane-chat";
    chatPane.dataset.atelier = "chat";
    chatPane.setAttribute("role", "tabpanel");
    chatPane.hidden = true;
    shell.paneHost.append(chatPane);
  }
  document.body.appendChild(backdrop);
  for (const type of ["pointerdown", "mousedown", "wheel", "dblclick", "contextmenu", "keydown"]) {
    backdrop.addEventListener(type, event => event.stopPropagation());
  }
  const promptModule = getAtelierModule("prompt") || { mount: mountPromptAtelier };
  state.promptAtelier = promptModule.mount(promptPane, {
    state,
    setStatus: (text, error = false, busy = false) => setModalStatus(state, text, error, busy),
    syncControls: () => syncControls(state),
    paintConfigFromActive: () => paintConfigFromActive(state),
    updateMini: () => updateMini(state),
    setBusyStatus: () => setBusyStatus(state),
    setValidationErrors: (text) => setValidationErrors(state, text),
    showBusy: (profile) => showBusy(state, profile),
    hideBusy: () => hideBusy(state),
    closeModal: () => closeModal(state),
    setParams: (changes) => setParams(state, changes),
    modelSupportsVision: () => modelSupportsVision(state),
    sessionHasImages: () => sessionHasImages(state),
    modelBlockReason: () => modelBlockReason(state),
    isLocalModel: () => isLocalModel(state),
    readConfig: () => readConfigFromControls(state),
    defaultProfileId: () => defaultProfileId(state),
    onSelectorChange: (kind) => handleSelectorChange(state, kind),
  });
  const els = collectModalEls(backdrop);
  const selectionBar = createSelectionBar({
    onSelectProviderModel: selection => applySelectionBarConfig(state, {
      provider: selection.provider, model: selection.model,
    }),
    onSelectThinking: value => applySelectionBarConfig(state, { thinking: value }),
  });
  shell.tabsStatus?.appendChild(selectionBar.root);
  state.selectionBar = selectionBar;
  state.modal = { backdrop, els, shell, selectionBar };
  updateVersion(state);
  state.notifier = createNotifier({ document, position: "top-right" });
  selectionBar.update({
    providers: [],
    provider: "",
    model: "",
    thinking: "",
    status: { state: "waiting", title: "Providers not loaded" },
  });
  updateSelectionBar(state);
  state.scroll = createAutoScrollController({ scroller: els.msgs, button: els.jumpBottom });
  mountModalAteliers(state, { codePane, chatPane, chatModule, atelierSupportsHitl });
  shell.tabs.addEventListener("click", event => {
    const button = event.target?.closest?.(".nxa-tab");
    if (button?.dataset?.atelier) setAtelierTab(state, button.dataset.atelier);
  });
  syncModalTabs(state);
  setAtelierTab(state, state.activeAtelier || "prompt", { persist: false });
  els.provider.addEventListener("change", () => handleSelectorChange(state, "provider"));
  els.model.addEventListener("change", () => handleSelectorChange(state, "model"));
  els.thinking.addEventListener("change", () => handleSelectorChange(state, "thinking"));
  els.refreshBtn.addEventListener("click", () => refreshModal(state, { refresh: true }));
  els.refreshProviderBtn?.addEventListener("click", () => {
    const provider = els.provider.value || "";
    refreshModal(state, { refresh: true, provider });
  });
  els.releaseBtn.addEventListener("click", () => releaseLocal(state));
  els.closeBtn.addEventListener("click", () => closeModal(state));
  backdrop.addEventListener("mousedown", event => { if (event.target === backdrop) closeModal(state); });
  backdrop.addEventListener("dragover", event => { if (event.dataTransfer?.types.includes("Files")) event.preventDefault(); });
  backdrop.addEventListener("drop", event => { if (event.dataTransfer?.types.includes("Files")) event.preventDefault(); });

}

export function render(panel, context) {
  ensurePackStyles();
  const state = getState(context.nodeId, context);
  const mini = document.createElement("div");
  mini.className = "nxa-mini";
  mini.innerHTML = `
    <div class="nxa-top">
      <span class="nxa-title">◉ nexAgent</span>
      <button type="button" class="nxa-btn nxa-open">Open APP</button>
    </div>
    <div class="nxa-muted nxa-mini-status">—</div>
    <div class="nxa-mini-prompt"></div>`;
  panel.append(mini);
  state.mini = {
    root: mini,
    status: mini.querySelector(".nxa-mini-status"),
    prompt: mini.querySelector(".nxa-mini-prompt"),
    openBtn: mini.querySelector(".nxa-open"),
  };
  state.mini.openBtn.addEventListener("click", () => openModal(state));
  updateMini(state);
  updateWatcher(state);
  if (state.modal && state.isOpen) state.promptAtelier?.resolveInputs?.()?.catch?.(() => {});
  context.onDispose(() => {
    // Redraw disposes the panel only; the modal survives in document.body.
    // Deferred cleanup closes it if the node/tab was actually removed.
    setTimeout(() => {
      if (NODE_STATES.get(state.nodeId) === state && !nodeExists(state)) cleanupState(state);
    }, 0);
  });
}

if (typeof window !== "undefined") {
  const sweep = () => {
    for (const state of [...NODE_STATES.values()]) {
      if (!nodeExists(state)) cleanupState(state);
    }
  };
  window.addEventListener("spaghui:workflow-opened", sweep);
  window.addEventListener("spaghui:workflow-dropped", sweep);
  window.addEventListener("pagehide", () => {
    for (const state of NODE_STATES.values()) {
      if (state.isOpen) autoRelease(state, true);
    }
  });
}
