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
import { createModalShell, renderShellTabs } from "./shell.js";
import { createSelectionBar, selectionStatus } from "./selection-bar.js";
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
import { renderAssistantMarkdown } from "./shared/markdown.js";
import { createThinkingAccordion, updateThinkingAccordion } from "./shared/thinking.js";
import { displaySegments, hasExplicitSegments, segmentThinkingKey, lastContentIndex, reconcileSegmentNodes } from "./shared/segments.js";
import { createAutoScrollController } from "./shared/autoscroll.js";
import { contextStatsLine } from "./shared/context-stats.js";
import { compactionMarkerText, parseCompactCommand } from "./shared/compaction.js";
import { getActiveSession, setActiveSession } from "./shared/session-state.js";
import { iconSvg } from "../shared/icons.js";
import { ensurePackStyles } from "../shared/styles.js";
import { createSessionApi } from "./shared/session-turn.js";

const promptSessionApi = createSessionApi("prompt");
import { fetchJSON as httpFetchJSON, postJSON as httpPostJSON } from "./shared/http.js";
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

function updateMini(state) {
  if (!state.mini) return;
  const sid = state.sessionId || "";
  const prov = state.session?.provider || state.providers?.default_provider || "—";
  const model = state.session?.model || "";
  state.mini.status.textContent = sid
    ? `${prov}${model ? " / " + model : ""} · session ${sid.slice(0, 10)}…`
    : `Provider: ${prov}${model ? " / " + model : ""}`;
  const prompt = String(state.params.prompt || "").trim();
  const profile = state.session?.prompt_profile || "text";
  state.mini.prompt.textContent = prompt
    ? `[${profile}] ${prompt}`
    : "Aucun prompt validé — « Open APP » pour chatter puis Valider.";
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

function modalEls(state) {
  return state.modal.els;
}

function setModalStatus(state, text, error = false, busy = false) {
  const els = modalEls(state);
  const next = text || "";
  if (els.status.textContent !== next) els.status.textContent = next;
  els.status.classList.toggle("error", Boolean(error));
  els.status.classList.toggle("busy", Boolean(busy));
  els.status.toggleAttribute("aria-busy", Boolean(busy));
  if (!busy) delete els.status.dataset.busyText;
}

function isLocalModel(state) {
  const model = modelEntry(state);
  const provider = providerEntry(state);
  if (!state.providers) return false;
  return Boolean(model ? model.local : provider?.local);
}

function turnStatusText(state) {
  return sharedTurnStatusText(state.turn, {
    localModel: isLocalModel(state),
    labels: FR_PROMPT_TURN_LABELS,
  });
}

function setBusyStatus(state) {
  const els = modalEls(state);
  const text = turnStatusText(state);
  if (els.status.classList.contains("busy") && els.status.dataset.busyText === text) return;
  setModalStatus(state, text, false, true);
  els.status.dataset.busyText = text;
}

function clearStaleError(state) {
  const els = state.modal?.els;
  if (!els || state.turn) return;
  if (els.status.classList.contains("error")) setModalStatus(state, "");
}

function setValidationErrors(state, text) {
  const els = modalEls(state);
  if (!text) {
    els.errors.hidden = true;
    els.errors.textContent = "";
    return;
  }
  els.errors.textContent = text;
  els.errors.hidden = false;
}

function showBusy(state, profile) {
  const els = modalEls(state);
  if (!els || !els.busyBackdrop) return;
  els.busyTitle.textContent = "Préparation du prompt…";
  els.busyMsg.textContent = profile === "ideogram46_json"
    ? "Nettoyage de la réponse, validation du JSON Ideogram 4.6 et reformatage LLM éventuel. Cela peut prendre plusieurs secondes."
    : "Nettoyage déterministe, validation du format et reformatage LLM éventuel si nécessaire.";
  const started = Date.now();
  els.busyElapsed.textContent = "0.0 s";
  els.busyBackdrop.classList.add("open");
  if (state.busyTimer) clearInterval(state.busyTimer);
  state.busyTimer = setInterval(() => {
    if (els.busyElapsed) els.busyElapsed.textContent = `${((Date.now() - started) / 1000).toFixed(1)} s`;
  }, 100);
}

function hideBusy(state) {
  if (state.busyTimer) { clearInterval(state.busyTimer); state.busyTimer = null; }
  const els = state.modal?.els;
  if (els?.busyBackdrop) els.busyBackdrop.classList.remove("open");
}

function modelSupportsVision(state) {
  const model = modelEntry(state);
  if (!state.providers) return true;
  return Boolean(model?.capabilities?.vision);
}

function sessionHasImages(state) {
  return (state.session?.messages || []).some(message =>
    message && message.role === "user" && Array.isArray(message.attachments) && message.attachments.length);
}

function syncControls(state) {
  const els = state.modal?.els;
  if (!els) return;
  const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
  const stopping = state.turn?.status === "stopping";
  const busy = Boolean(turnBusy || state.starting || state.validating || state.uploading || state.compacting);
  const activeBusy = state.activeAtelier === "code"
    ? Boolean(state.codeBusy)
    : (state.activeAtelier === "chat" ? Boolean(state.chatBusy) : turnBusy);
  const configDisabled = Boolean(state.configBusy || activeBusy || state.starting
    || state.validating || state.uploading || state.compacting);
  state.selectionBarDisabled = configDisabled;
  updateSelectionBar(state);
  const selectedModel = modelEntry(state);
  const thinkingValues = Array.isArray(selectedModel?.thinking?.values) ? selectedModel.thinking.values : [];
  if (els.provider) els.provider.disabled = configDisabled;
  if (els.model) els.model.disabled = configDisabled;
  if (els.thinking) els.thinking.disabled = configDisabled || (!thinkingValues.length && !els.thinking.value);
  if (els.profile) els.profile.disabled = configDisabled;
  const vision = modelSupportsVision(state);
  const hasNewImages = state.attachments.length > 0;
  const hasHistoryImages = sessionHasImages(state);
  // New attachments are still refused on non-vision models; historical images
  // are sent as explicit placeholders instead of blocking the conversation.
  const blocked = !vision && hasNewImages;
  state.visionBlocked = blocked;
  const modelBlock = modelBlockReason(state);
  if (els.modelWarning) {
    if (modelBlock) {
      els.modelWarning.hidden = false;
      els.modelWarning.textContent = modelBlock;
    } else {
      els.modelWarning.hidden = true;
      els.modelWarning.textContent = "";
    }
  }
  els.action.dataset.state = turnBusy ? "stop" : "send";
  els.action.disabled = Boolean(state.starting || state.validating || stopping || state.uploading || state.compacting || blocked || (modelBlock && !turnBusy));
  els.action.title = modelBlock && !turnBusy ? modelBlock
    : (blocked ? "Modèle sans vision : images non prises en charge"
      : (turnBusy ? "Arrêter la génération" : "Envoyer (Ctrl+Entrée)"));
  els.action.setAttribute("aria-label", turnBusy ? "Arrêter" : "Envoyer");
  els.iconSend.toggleAttribute("hidden", turnBusy);
  els.iconStop.toggleAttribute("hidden", !turnBusy);
  if (els.releaseBtn) {
    els.releaseBtn.disabled = Boolean(state.releasing || state.starting || state.validating || state.uploading || state.compacting);
    els.releaseBtn.setAttribute("aria-busy", state.releasing ? "true" : "false");
  }
  els.panel.querySelectorAll(".nxa-msg-btn").forEach(button => {
    button.disabled = busy;
  });
  const addDisabled = Boolean(busy || !vision || state.attachments.length >= 4);
  if (els.addImage) els.addImage.disabled = addDisabled;
  if (els.fileInput) els.fileInput.disabled = addDisabled;
  if (els.addRender) {
    const render = currentRender(state.context);
    state.currentRender = render;
    els.addRender.disabled = Boolean(addDisabled || !render);
    els.addRender.title = !render
      ? "Aucune preview image disponible — lancez le workflow"
      : (!vision ? "Modèle sans vision : preview non prise en charge"
        : (state.attachments.length >= 4 ? "Maximum 4 images par message"
          : "Ajouter la preview active du workflow actif"));
  }
  if (els.attachmentList) {
    els.attachmentList.querySelectorAll(".nxa-attachment-remove").forEach(button => {
      button.disabled = busy;
    });
  }
  if (els.visionWarning) {
    if (!vision) {
      els.visionWarning.hidden = false;
      if (blocked) {
        els.visionWarning.textContent = "Ce modèle ne prend pas en charge les images (vision) : retirez les nouvelles images jointes pour envoyer. Les images historiques seront remplacées par un placeholder [image — asset <label>].";
      } else if (hasHistoryImages) {
        els.visionWarning.textContent = "Ce modèle ne prend pas en charge les images (vision) : les images historiques sont remplacées par un placeholder [image — asset <label>].";
      } else {
        els.visionWarning.textContent = "Ce modèle ne prend pas en charge les images (vision) : l'ajout d'image est désactivé.";
      }
    } else {
      els.visionWarning.hidden = true;
      els.visionWarning.textContent = "";
    }
  }
}

function providerEntry(state) {
  const els = modalEls(state);
  return (state.providers?.providers || []).find(p => p.id === els.provider.value) || null;
}

function modelEntry(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  return (provider?.models || []).find(m => m.id === els.model.value) || null;
}

function modelEntryForConfig(state, config) {
  const provider = providerList(state).find(item => item.id === String(config?.provider || "")) || null;
  return (provider?.models || []).find(item => item.id === String(config?.model || "")) || null;
}

function providerList(state) {
  return state.providers?.providers || [];
}

function defaultProfileId(state) {
  const profiles = state.providers?.prompt_profiles?.length
    ? state.providers.prompt_profiles
    : [{ id: "text", label: "Text" }];
  return profiles[0]?.id || "text";
}

function defaultsForProvider(state, providerId = "", modelId = "") {
  const providers = providerList(state);
  let provider = String(providerId || state.providers?.default_provider || providers[0]?.id || "");
  if (!providerId && providers.length && !providers.some(item => item.id === provider)) {
    provider = providers[0]?.id || "";
  }
  const entry = providers.find(item => item.id === provider) || null;
  const models = entry?.models || [];
  let model = String(modelId || "");
  if (!model) {
    const declared = String(entry?.default_model || "");
    if (declared && (models.some(item => item.id === declared) || !models.length)) model = declared;
    else model = models[0]?.id || declared || "";
  }
  return {
    provider,
    model,
    thinking: "",
    prompt_profile: defaultProfileId(state),
  };
}

function defaultConfig(state) {
  return defaultsForProvider(state);
}

function configFromSession(state, session) {
  const base = defaultConfig(state);
  if (!session) {
    if (state.activeAtelier === "chat" && state.chatAtelier?.isDraft?.()) {
      const draft = state.chatDraftConfig;
      if (draft && draft.provider) {
        return {
          provider: String(draft.provider || base.provider || ""),
          model: String(draft.model || base.model || ""),
          thinking: draft.thinking != null ? String(draft.thinking) : "",
          prompt_profile: String(draft.prompt_profile || base.prompt_profile || "text"),
        };
      }
    }
    return base;
  }
  const provider = String(session.provider || base.provider || "");
  const fallback = defaultsForProvider(state, provider, session.model || "");
  return {
    provider: provider || fallback.provider,
    model: String(session.model || fallback.model || ""),
    thinking: session.thinking != null ? String(session.thinking) : "",
    prompt_profile: String(session.prompt_profile || base.prompt_profile || "text"),
  };
}

function fillThinking(state, desiredThinking = "") {
  const els = modalEls(state);
  const model = modelEntry(state);
  const thinking = model?.thinking;
  const values = Array.isArray(thinking?.values) ? thinking.values : [];
  const desired = String(desiredThinking || "");
  const options = [["", "Server default"]].concat(values.map(v => [v, v]));
  if (desired && !values.includes(desired)) options.push([desired, `${desired} (indisponible)`]);
  els.thinking.innerHTML = options.map(([value, label]) =>
    `<option value="${esc(value)}">${esc(label)}</option>`).join("");
  els.thinking.value = options.some(([value]) => value === desired) ? desired : "";
  els.thinking.disabled = !values.length && !desired;
}

function renderBadges(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const model = modelEntry(state);
  if (!provider) { els.badges.innerHTML = ""; return; }
  const caps = model?.capabilities || {};
  const items = [
    ["local", Boolean(model ? model.local : provider.local)],
    ["streaming", caps.streaming !== false],
    ["tools", caps.tools !== false],
    ["usage", caps.usage !== false],
    ["seed", Boolean(caps.seed)],
    ["temperature", caps.temperature !== false],
    ["vision", Boolean(caps.vision)],
    ["thinking", Boolean(model?.thinking?.supported)],
    ["key", provider.key_required ? Boolean(provider.key_present) : null],
  ].filter(([, value]) => value !== null);
  const extra = [];
  if (provider.inventory_state && provider.inventory_state !== "ok") {
    extra.push(`<span class="nxa-badge ${provider.inventory_state === "degraded" ? "warn" : "off"}">inventaire: ${esc(inventoryStateLabel(provider.inventory_state))}</span>`);
  }
  if (provider.warning) {
    extra.push(`<span class="nxa-badge warn" title="${esc(provider.warning)}">warning: ${esc(provider.warning)}</span>`);
  }
  if (model?.state && model.state !== "ready") {
    extra.push(`<span class="nxa-badge ${model.state === "failed" ? "off" : "warn"}">état: ${esc(modelStateLabel(model.state))}</span>`);
  }
  if (model?.label && model.label !== model.id) {
    extra.push(`<span class="nxa-badge" title="${esc(model.label)}">label: ${esc(model.label)}</span>`);
  }
  if (model?.provenance) {
    const prov = String(model.provenance);
    const short = prov.split("/").pop() || prov;
    extra.push(`<span class="nxa-badge" title="${esc(prov)}">config: ${esc(short)}</span>`);
  }
  if (model?.error) {
    extra.push(`<span class="nxa-badge off">${esc(model.error)}</span>`);
  }
  if (state.providers?.settings_reload_pending) {
    extra.push(`<span class="nxa-badge warn">settings: rechargement différé</span>`);
  }
  els.badges.innerHTML = items.map(([name, value]) =>
    `<span class="nxa-badge ${value ? "ok" : "off"}">${esc(name)}: ${value ? "yes" : "no"}</span>`).join("")
    + extra.join("")
    + (provider.error ? `<span class="nxa-badge off">${esc(provider.error)}</span>` : "");
}

function modelStateLabel(value) {
  switch (String(value || "")) {
    case "ready": return "prêt";
    case "loading": return "chargement";
    case "unloaded": return "déchargé";
    case "failed": return "échec";
    case "unverified": return "non vérifié (config)";
    case "unknown": return "état inconnu";
    default: return String(value || "");
  }
}

function inventoryStateLabel(value) {
  switch (String(value || "")) {
    case "ok": return "ok";
    case "degraded": return "dégradé";
    case "empty": return "vide";
    case "error": return "erreur";
    default: return String(value || "");
  }
}

function formatModelOption(model) {
  const ident = String(model?.id || "");
  const label = String(model?.label || "");
  const parts = [ident];
  if (label && label !== ident) parts.push(label);
  let text = parts.join(" — ");
  const state = modelStateLabel(model?.state);
  if (state && model?.state && model.state !== "ready") text += ` · ${state}`;
  if (model?.source === "config") text += " · config";
  else if (model?.source === "probe") text += " · probe";
  return text;
}

function modelBlockReason(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const model = modelEntry(state);
  if (!state.providers) return "";
  if (!provider) return "Provider indisponible.";
  const selected = String(els?.model?.value || "");
  if (!selected) return "Aucun modèle sélectionné pour ce provider.";
  if (!model) {
    if (!(provider.models || []).length && provider.error) return provider.error;
    return `Modèle ${selected} indisponible pour ${provider.id}.`;
  }
  if (model.state === "failed" || model.error) {
    return `Modèle ${model.id} en échec${model.error ? ` : ${model.error}` : ""}.`;
  }
  if (provider.inventory_state === "error" && !(provider.models || []).length) {
    return provider.error || `Inventaire indisponible pour ${provider.id}.`;
  }
  return "";
}

function fillModels(state, desiredModel = "") {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const models = provider?.models || [];
  const desired = String(desiredModel || "");
  const options = [];
  if (desired && !models.some(model => model.id === desired)) {
    options.push([desired, `${desired} (indisponible)`]);
  }
  for (const model of models) options.push([model.id, formatModelOption(model)]);
  if (!options.length && provider?.default_model) {
    options.push([provider.default_model, provider.default_model]);
  }
  if (!options.length) options.push(["", "No eligible model"]);
  els.model.innerHTML = options.map(([value, label]) =>
    `<option value="${esc(value)}">${esc(label)}</option>`).join("");
  let selected = desired;
  if (!selected || !options.some(([value]) => value === selected)) {
    const declared = provider?.default_model || "";
    if (declared && options.some(([value]) => value === declared)) selected = declared;
    else selected = options[0][0];
  }
  els.model.value = selected;
  return selected;
}

function paintConfig(state, config) {
  const els = modalEls(state);
  if (!els) return;
  const data = state.providers;
  const providers = providerList(state);
  const desiredProvider = String(config?.provider || "");
  const providerOptions = providers.map(p => {
    const flags = [];
    if (p.inventory_state && p.inventory_state !== "ok") flags.push(inventoryStateLabel(p.inventory_state));
    if (p.error) flags.push("erreur");
    return `<option value="${esc(p.id)}">${esc(p.id)}${p.is_default ? " (default)" : ""}${p.kind && p.kind !== p.id ? ` · ${esc(p.kind)}` : ""}${flags.length ? ` · ${esc(flags.join(", "))}` : ""}</option>`;
  });
  if (desiredProvider && !providers.some(p => p.id === desiredProvider)) {
    providerOptions.push(`<option value="${esc(desiredProvider)}">${esc(desiredProvider)} (indisponible)</option>`);
  }
  els.provider.innerHTML = providerOptions.length ? providerOptions.join("") : `<option value="">No provider configured</option>`;
  const providerIds = Array.from(els.provider.options).map(option => option.value);
  els.provider.value = providerIds.includes(desiredProvider)
    ? desiredProvider : (providerIds[0] || "");
  fillModels(state, config?.model || "");
  fillThinking(state, config?.thinking || "");
  const profiles = data?.prompt_profiles?.length
    ? data.prompt_profiles
    : [{ id: "text", label: "Text" }, { id: "ideogram46_json", label: "Ideogram 4.6 JSON" }];
  const desiredProfile = String(config?.prompt_profile || profiles[0]?.id || "text");
  const profileOptions = profiles.map(p =>
    `<option value="${esc(p.id)}">${esc(p.label || p.id)}</option>`);
  if (desiredProfile && !profiles.some(p => p.id === desiredProfile)) {
    profileOptions.push(`<option value="${esc(desiredProfile)}">${esc(desiredProfile)} (indisponible)</option>`);
  }
  els.profile.innerHTML = profileOptions.join("");
  els.profile.value = desiredProfile;
  state.selectionBarConfig = {
    provider: config?.provider || "",
    model: config?.model || "",
    thinking: config?.thinking || "",
    prompt_profile: config?.prompt_profile || desiredProfile,
  };
  if (state.activeAtelier === "chat" && state.chatAtelier?.isDraft?.()) {
    state.chatDraftConfig = { ...state.selectionBarConfig };
  }
  renderBadges(state);
  updateMini(state);
  updateSelectionBar(state, config);
}

function updateSelectionBar(state, config = null) {
  const bar = state.selectionBar;
  if (!bar) return;
  const pending = Boolean(state.selectionPending && state.selectionPendingConfig);
  const activeConfig = pending
    ? state.selectionPendingConfig
    : (config || state.selectionBarConfig || configFromSession(state, activeAtelierSession(state)));
  const providers = Array.isArray(state.providers?.providers) ? state.providers.providers : [];
  const status = pending
    ? { state: "waiting", title: state.selectionPendingTitle || "Applying selection…" }
    : selectionStatus(state.providers, activeConfig);
  bar.update({
    providers,
    provider: activeConfig.provider || "",
    model: activeConfig.model || "",
    thinking: activeConfig.thinking || "",
    status,
    pending,
    disabled: Boolean(state.selectionBarDisabled),
  });
}

function activeAtelierSession(state) {
  if (state.activeAtelier === "code") return state.codeAtelier?.getSession?.() || null;
  if (state.activeAtelier === "chat") return state.chatAtelier?.getSession?.() || null;
  return state.session;
}

function paintConfigFromActive(state) {
  const config = configFromSession(state, activeAtelierSession(state));
  paintConfig(state, config);
  return config;
}

function readConfigFromControls(state) {
  const els = modalEls(state);
  if (!els) return defaultConfig(state);
  return {
    provider: els.provider.value || "",
    model: els.model.value || "",
    thinking: els.thinking.value || "",
    prompt_profile: els.profile.value || defaultProfileId(state),
  };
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

async function handleSelectorChange(state, kind, override = null) {
  if (state.configBusy) return;
  const els = modalEls(state);
  if (!els) return;
  const before = configFromSession(state, activeAtelierSession(state));
  let next = override && typeof override === "object"
    ? { ...before, ...override }
    : readConfigFromControls(state);
  if (kind === "provider") {
    const fallback = defaultsForProvider(state, next.provider, "");
    next = { ...next, provider: next.provider, model: fallback.model, thinking: "" };
    paintConfig(state, next);
  } else if (kind === "model" || kind === "pair") {
    const model = override ? modelEntryForConfig(state, next) : modelEntry(state);
    const values = Array.isArray(model?.thinking?.values) ? model.thinking.values : [];
    if (next.thinking && !values.includes(next.thinking)) next.thinking = "";
    paintConfig(state, next);
  } else {
    paintConfig(state, next);
  }
  const session = activeAtelierSession(state);
  if (!session) {
    syncControls(state);
    updateMini(state);
    return;
  }
  const codeMode = state.activeAtelier === "code";
  const chatMode = state.activeAtelier === "chat";
  const payload = (codeMode || chatMode)
    ? { provider: next.provider, model: next.model, thinking: next.thinking || "" }
    : {
      provider: next.provider,
      model: next.model,
      thinking: next.thinking || "",
      prompt_profile: next.prompt_profile || defaultProfileId(state),
    };
  state.selectionPending = true;
  state.selectionPendingConfig = { ...next };
  state.selectionPendingTitle = next.model
    ? `Switching to ${next.provider}/${next.model}…`
    : "Applying selection…";
  state.configBusy = true;
  syncControls(state);
  try {
    if (codeMode) {
      await state.codeAtelier?.updateConfig?.(payload);
      state.selectionPending = false;
      state.selectionPendingConfig = null;
      paintConfigFromActive(state);
    } else if (chatMode) {
      await state.chatAtelier?.updateConfig?.(payload);
      state.selectionPending = false;
      state.selectionPendingConfig = null;
      paintConfigFromActive(state);
    } else {
      const record = await promptSessionApi.updateConfig({
        session_id: state.sessionId, ...payload,
      });
      state.selectionPending = false;
      state.selectionPendingConfig = null;
      state.session = record;
      paintConfigFromActive(state);
      Promise.resolve(state.promptAtelier?.refreshSessions?.()).catch(() => {});
    }
    clearStaleError(state);
  } catch (error) {
    state.selectionPending = false;
    state.selectionPendingConfig = null;
    paintConfig(state, before);
    if (codeMode) state.codeAtelier?.showStatus?.(error.message || String(error), true);
    else if (chatMode) state.chatAtelier?.showStatus?.(error.message || String(error), true);
    else setModalStatus(state, error.message || String(error), true);
  } finally {
    state.configBusy = false;
    syncControls(state);
  }
}

function applySelectionBarConfig(state, changes) {
  if (state.configBusy) return;
  const isThinkingOnly = Object.hasOwn(changes, "thinking")
    && !Object.hasOwn(changes, "provider") && !Object.hasOwn(changes, "model");
  handleSelectorChange(state, isThinkingOnly ? "thinking" : "pair", changes);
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
  const els = {
    panel: backdrop.querySelector(".nxa-panel"),
    provider: backdrop.querySelector(".nxa-provider"),
    model: backdrop.querySelector(".nxa-model"),
    thinking: backdrop.querySelector(".nxa-thinking"),
    profile: backdrop.querySelector(".nxa-profile"),
    sourcePrompt: backdrop.querySelector(".nxa-source-prompt"),
    instructions: backdrop.querySelector(".nxa-instructions"),
    sourceLinked: backdrop.querySelector(".nxa-source-linked"),
    instructionsLinked: backdrop.querySelector(".nxa-instructions-linked"),
    inputsCount: backdrop.querySelector(".nxa-inputs-count"),
    badges: backdrop.querySelector(".nxa-badges"),
    modelWarning: backdrop.querySelector(".nxa-model-warning"),
    visionWarning: backdrop.querySelector(".nxa-vision-warning"),
    compose: backdrop.querySelector(".nxa-compose"),
    attachmentList: backdrop.querySelector(".nxa-attachment-list"),
    attachmentsCount: backdrop.querySelector(".nxa-attachments-count"),
    addImage: backdrop.querySelector(".nxa-add-image"),
    addRender: backdrop.querySelector(".nxa-add-render"),
    fileInput: backdrop.querySelector(".nxa-file-input"),
    msgs: backdrop.querySelector(".nxa-msgs"),
    jumpBottom: backdrop.querySelector(".nxa-pane-prompt .nxa-jump-bottom"),
    input: backdrop.querySelector(".nxa-input"),
    action: backdrop.querySelector(".nxa-action"),
    iconSend: backdrop.querySelector(".nxa-icon-send"),
    iconStop: backdrop.querySelector(".nxa-icon-stop"),
    errors: backdrop.querySelector(".nxa-validation-errors"),
    status: backdrop.querySelector(".nxa-status"),
    busyBackdrop: backdrop.querySelector(".nxa-busy-backdrop"),
    busyTitle: backdrop.querySelector(".nxa-busy-title"),
    busyMsg: backdrop.querySelector(".nxa-busy-msg"),
    busyElapsed: backdrop.querySelector(".nxa-busy-elapsed"),
    sessions: backdrop.querySelector(".nxa-sessions"),
    newBtn: backdrop.querySelector(".nxa-new"),
    deleteBtn: backdrop.querySelector(".nxa-delete-session"),
    refreshBtn: backdrop.querySelector(".nxa-refresh"),
    refreshProviderBtn: backdrop.querySelector(".nxa-refresh-provider"),
    releaseBtn: backdrop.querySelector(".nxa-release"),
    closeBtn: backdrop.querySelector(".nxa-close"),
  };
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
  state.notifier = createNotifier({ document, window });
  selectionBar.update({
    providers: [],
    provider: "",
    model: "",
    thinking: "",
    status: { state: "waiting", title: "Providers not loaded" },
  });
  updateSelectionBar(state);
  state.scroll = createAutoScrollController({ scroller: els.msgs, button: els.jumpBottom });
  const codeLegacy = getAtelierModule("code");
  state.codeAtelier = codeLegacy?.mount
    ? codeLegacy.mount(codePane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        hitl: atelierSupportsHitl(state, "code"),
      }),
      onSessionChange: () => {
        if (state.activeAtelier === "code") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.codeBusy = Boolean(busy);
        syncControls(state);
      },
    })
    : mountCodeAtelier(codePane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        hitl: atelierSupportsHitl(state, "code"),
      }),
      onSessionChange: () => {
        if (state.activeAtelier === "code") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.codeBusy = Boolean(busy);
        syncControls(state);
      },
    });
  if (chatModule?.mount && chatPane) {
    state.chatAtelier = chatModule.mount(chatPane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        vision: modelSupportsVision(state),
      }),
      getProviders: () => state.providers,
      onSessionChange: (session, meta) => {
        if (meta?.draft && state.activeAtelier === "chat") {
          state.chatDraftConfig = state.selectionBarConfig
            ? { ...state.selectionBarConfig }
            : { ...readConfigFromControls(state) };
        }
        if (state.activeAtelier === "chat") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.chatBusy = Boolean(busy);
        syncControls(state);
      },
      notifications: state.notifier,
    });
  }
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
