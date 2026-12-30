// Code atelier UI: independent sessions, turns, approvals and sandbox viewer.
// Markdown rendering uses the shared pack parser/renderer.
import { renderAssistantMarkdown } from "../../shared/markdown.js";
import { createThinkingAccordion, updateThinkingAccordion } from "../../shared/thinking.js";
import { displaySegments, hasExplicitSegments, segmentThinkingKey, lastContentIndex, reconcileSegmentNodes } from "../../shared/segments.js";
import { createAutoScrollController } from "../../shared/autoscroll.js";
import { contextStatsLine } from "../../shared/context-stats.js";
import { compactionMarkerText, parseCompactCommand } from "../../shared/compaction.js";
// Mounted inside the shared nexAgent modal shell; no core changes.
const POLL_MS = 220;
const STORAGE_PREFIX = "spaghui.nex-agent.code-session.";

function esc(value) {
  return String(value ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

async function fetchJSON(path, options) {
  const response = await fetch(path, options);
  let data = {};
  try { data = await response.json(); } catch {}
  if (!response.ok || (data && data.error)) {
    throw new Error((data && data.error) || `HTTP ${response.status}`);
  }
  return data;
}

function postJSON(path, body) {
  return fetchJSON(path, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function storageGet(key) {
  try { return window.localStorage.getItem(key) || ""; } catch { return ""; }
}

function storageSet(key, value) {
  try {
    if (value) window.localStorage.setItem(key, value);
    else window.localStorage.removeItem(key);
  } catch {}
}

function approvalLabel(decision) {
  if (decision === "once") return "Accepter ponctuellement";
  if (decision === "session") return "Accepter et auto-valider pour la session";
  return "Refuser";
}

function turnStatusText(turn, localModel = false) {
  if (!turn) return "";
  if (turn.compaction?.status === "running") return "Compactage du contexte…";
  if (turn.status === "stopping") return "Arrêt…";
  if (turn.status === "awaiting_confirmation") return "Confirmation requise.";
  const phase = turn.phase || "loading";
  if (phase === "thinking") return "Réflexion…";
  if (phase === "tool") return turn.current_tool ? `Outil : ${turn.current_tool}…` : "Exécution d'outil…";
  if (phase === "generating") return "Génération…";
  if (phase === "loading") return localModel ? "Chargement du modèle…" : "En attente de réponse…";
  return "En attente de réponse…";
}

function formatDuration(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "";
  const totalMs = Math.round(seconds * 1000);
  const ms = String(totalMs % 1000).padStart(3, "0");
  const totalS = Math.floor(totalMs / 1000);
  const s = totalS % 60;
  const m = Math.floor(totalS / 60) % 60;
  const h = Math.floor(totalS / 3600);
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${ms}`;
  if (m > 0) return `${m}:${String(s).padStart(2, "0")}.${ms}`;
  return `${s}.${ms} s`;
}

function statsLine(stats) {
  if (!stats || typeof stats !== "object") return "";
  const parts = [];
  const contextLine = contextStatsLine(stats);
  if (contextLine) parts.push(contextLine);
  if (Number.isFinite(stats.duration_s)) parts.push(`durée ${formatDuration(stats.duration_s)}`);
  const input = stats.prompt_tokens;
  const output = stats.completion_tokens;
  let tokens = `E/S ${input === null || input === undefined ? "—" : input}/${output === null || output === undefined ? "—" : output} tokens`;
  if (stats.completion_estimated) tokens += " (estimé)";
  parts.push(tokens);
  const rate = Number.isFinite(stats.tokens_per_s) ? Number(stats.tokens_per_s).toFixed(1) : "—";
  parts.push(`${rate} tok/s`);
  return parts.join(" · ");
}

function appendStats(container, stats) {
  const line = statsLine(stats);
  if (!line) return null;
  const div = document.createElement("div");
  div.className = "nxa-stats";
  div.textContent = line;
  container.appendChild(div);
  return div;
}

export function mountCodeAtelier(container, { nodeId, getConfig }) {
  const storageKey = STORAGE_PREFIX + String(nodeId || "");
  container.innerHTML = `
    <div class="nxa-code-layout">
      <aside class="nxa-code-side">
        <section class="nxa-code-section nxa-projects-section">
          <div class="nxa-code-bar">
            <strong>Projets sandbox</strong>
            <button type="button" class="nxa-btn nxa-code-refresh-projects" title="Rafraîchir les projets">Refresh</button>
          </div>
          <div class="nxa-code-projects" role="list"></div>
        </section>
        <section class="nxa-code-section nxa-explorer-section">
          <div class="nxa-code-bar nxa-explorer-bar">
            <button type="button" class="nxa-btn nxa-explorer-back" title="Dossier parent" aria-label="Dossier parent" disabled>←</button>
            <div class="nxa-explorer-loc">
              <div class="nxa-explorer-path">Aucun projet</div>
              <div class="nxa-explorer-depth"></div>
            </div>
            <button type="button" class="nxa-btn nxa-explorer-refresh" title="Rafraîchir le dossier">↻</button>
          </div>
          <div class="nxa-code-files" role="list"></div>
        </section>
      </aside>
      <div class="nxa-code-main">
        <div class="nxa-code-toolbar">
          <select class="nxa-btn nxa-code-sessions" aria-label="Code sessions"><option value="">Sessions…</option></select>
          <button type="button" class="nxa-btn nxa-code-new">New session</button>
          <button type="button" class="nxa-btn nxa-code-delete">Delete</button>
          <div class="nxa-hitl-control" role="group" aria-label="Statut HITL de la session" hidden>
            <button type="button" class="nxa-hitl-badge strict" role="switch" aria-checked="false" title="Chaque création/édition demande confirmation." disabled>
              <span class="nxa-hitl-badge-text">HITL : strict</span>
              <span class="nxa-hitl-switch" aria-hidden="true"></span>
            </button>
            <button type="button" class="nxa-hitl-reset" title="Revenir au mode strict" aria-label="Désactiver l'auto-validation de session" hidden>×</button>
          </div>
        </div>
        <details class="nxa-inputs nxa-code-inputs">
          <summary class="nxa-inputs-summary">Contexte / tâche &amp; instructions</summary>
          <div class="nxa-inputs-body">
            <label class="nxa-field">
              <span class="nxa-field-label">Contexte / tâche</span>
              <textarea class="nxa-code-source" rows="2" placeholder="Contexte ou tâche pour l'atelier Code (optionnel)…"></textarea>
            </label>
            <label class="nxa-field">
              <span class="nxa-field-label">Instructions</span>
              <textarea class="nxa-code-instructions" rows="2" placeholder="Consignes spécifiques pour l'atelier Code (optionnel)…"></textarea>
            </label>
          </div>
        </details>
        <div class="nxa-file-viewer" hidden>
          <div class="nxa-file-viewer-bar">
            <span class="nxa-file-viewer-path"></span>
            <button type="button" class="nxa-btn nxa-file-viewer-close" title="Fermer l'aperçu" aria-label="Fermer l'aperçu">×</button>
          </div>
          <pre class="nxa-file-viewer-body"></pre>
        </div>
        <div class="nxa-msgs-wrap">
          <div class="nxa-msgs nxa-code-msgs"></div>
          <button type="button" class="nxa-jump-bottom" aria-label="Rejoindre le dernier message" hidden>↓ Rejoindre le dernier message</button>
        </div>
        <div class="nxa-approval nxa-code-approval" hidden role="alert"></div>
        <div class="nxa-compose nxa-code-compose">
          <div class="nxa-compose-main">
            <textarea class="nxa-input nxa-code-input" rows="3" placeholder="Demander à l'atelier Code… (Ctrl+Entrée pour envoyer)"></textarea>
          </div>
          <button type="button" class="nxa-btn primary nxa-action nxa-code-action" title="Envoyer (Ctrl+Entrée)" aria-label="Envoyer">
            <svg class="nxa-icon nxa-icon-send" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.4 20.4 22 12 3.4 3.6 3.4 10.2 16 12 3.4 13.8Z" fill="currentColor"/></svg>
            <svg class="nxa-icon nxa-icon-stop" viewBox="0 0 24 24" aria-hidden="true" hidden><rect x="5" y="5" width="14" height="14" rx="1.5" fill="currentColor"/></svg>
          </button>
        </div>
        <div class="nxa-status nxa-code-status" role="status"></div>
      </div>
    </div>`;
  const els = {
    sessions: container.querySelector(".nxa-code-sessions"),
    newBtn: container.querySelector(".nxa-code-new"),
    deleteBtn: container.querySelector(".nxa-code-delete"),
    msgs: container.querySelector(".nxa-code-msgs"),
    jumpBottom: container.querySelector(".nxa-jump-bottom"),
    approval: container.querySelector(".nxa-code-approval"),
    input: container.querySelector(".nxa-code-input"),
    action: container.querySelector(".nxa-code-action"),
    iconSend: container.querySelector(".nxa-code-action .nxa-icon-send"),
    iconStop: container.querySelector(".nxa-code-action .nxa-icon-stop"),
    status: container.querySelector(".nxa-code-status"),
    hitlControl: container.querySelector(".nxa-hitl-control"),
    hitlBadge: container.querySelector(".nxa-hitl-badge"),
    hitlBadgeText: container.querySelector(".nxa-hitl-badge-text"),
    hitlReset: container.querySelector(".nxa-hitl-reset"),
    source: container.querySelector(".nxa-code-source"),
    instructions: container.querySelector(".nxa-code-instructions"),
    projects: container.querySelector(".nxa-code-projects"),
    refreshProjects: container.querySelector(".nxa-code-refresh-projects"),
    explorerBack: container.querySelector(".nxa-explorer-back"),
    explorerPath: container.querySelector(".nxa-explorer-path"),
    explorerDepth: container.querySelector(".nxa-explorer-depth"),
    explorerRefresh: container.querySelector(".nxa-explorer-refresh"),
    files: container.querySelector(".nxa-code-files"),
    viewer: container.querySelector(".nxa-file-viewer"),
    viewerPath: container.querySelector(".nxa-file-viewer-path"),
    viewerBody: container.querySelector(".nxa-file-viewer-body"),
    viewerClose: container.querySelector(".nxa-file-viewer-close"),
  };
  const state = {
    nodeId, container, els, getConfig,
    sessions: [], sessionId: storageGet(storageKey), session: null,
    turn: null, polling: null, approvalBusy: false, approvalAwaiting: "",
    messagesKey: "", approvalKey: "", starting: false, compacting: false,
    localModel: false, pollErrors: 0, disposed: false, hitlBusy: false,
    projects: [], activeProject: "", cwd: "", explorerDepth: 0,
    historySig: "", liveEl: null, liveTurnId: "", liveCard: null, liveTimeline: null,
    liveSegmentNodes: [], liveFlashEl: null,
    openThinking: new Set(), toolFlashKey: "",
    scroll: null, scrollSession: "",
  };
  state.scroll = createAutoScrollController({ scroller: els.msgs, button: els.jumpBottom });

  function setStatus(text, error = false, busy = false) {
    const next = text || "";
    if (els.status.textContent !== next) els.status.textContent = next;
    els.status.classList.toggle("error", Boolean(error));
    els.status.classList.toggle("busy", Boolean(busy));
    els.status.toggleAttribute("aria-busy", Boolean(busy));
  }

  function turnBusy(turn = state.turn) {
    return Boolean(turn && ["running", "stopping", "awaiting_confirmation"].includes(turn.status));
  }

  function syncControls() {
    const active = turnBusy();
    const stopping = state.turn?.status === "stopping";
    const busy = Boolean(active || state.approvalBusy || state.starting || state.compacting);
    els.action.dataset.state = active ? "stop" : "send";
    els.action.title = active ? "Arrêter la génération" : "Envoyer (Ctrl+Entrée)";
    els.action.setAttribute("aria-label", active ? "Arrêter" : "Envoyer");
    els.action.disabled = Boolean(state.starting || state.approvalBusy || stopping || state.compacting);
    els.iconSend.toggleAttribute("hidden", active);
    els.iconStop.toggleAttribute("hidden", !active);
    els.input.disabled = Boolean(busy);
    els.newBtn.disabled = busy;
    els.deleteBtn.disabled = busy;
    els.sessions.disabled = busy;
  }

  function renderHitlIndicator() {
    const config = getConfig() || {};
    const supported = config.hitl !== false;
    els.hitlControl.hidden = !supported;
    if (!supported) return;
    const active = Boolean(state.session?.auto_approve_owned);
    const hasSession = Boolean(state.session?.id);
    const locked = Boolean(state.hitlBusy || !hasSession);
    els.hitlBadge.disabled = locked;
    els.hitlBadge.classList.toggle("auto", active);
    els.hitlBadge.classList.toggle("strict", !active);
    els.hitlBadge.setAttribute("aria-checked", active ? "true" : "false");
    els.hitlBadgeText.textContent = active ? "HITL : auto-session active" : "HITL : strict";
    const baseTitle = active
      ? "Les écritures dans le sandbox sont auto-validées pour cette session ; les fichiers hors sandbox demandent toujours confirmation. Cliquer pour revenir au mode strict."
      : "Chaque création/édition demande confirmation. Cliquer pour autoriser les modifications sandbox pour cette session.";
    els.hitlBadge.title = hasSession ? baseTitle : `${baseTitle} Aucune session active.`;
    els.hitlBadge.setAttribute("aria-label", active
      ? "HITL : auto-session active — revenir au mode strict"
      : "HITL : strict — autoriser les modifications sandbox pour la session");
    els.hitlReset.hidden = !active;
    els.hitlReset.disabled = locked;
  }

  async function setHitlMode(enabled) {
    const sessionId = state.session?.id;
    if (!sessionId || state.hitlBusy) return;
    if (Boolean(state.session?.auto_approve_owned) === Boolean(enabled)) return;
    state.hitlBusy = true;
    renderHitlIndicator();
    setStatus(enabled ? "Activation de l'auto-session…" : "Retour au mode strict…", false, true);
    try {
      const record = await postJSON("/api/nex_agent/code/session/hitl", {
        session_id: sessionId, auto_approve_owned: Boolean(enabled),
      });
      state.hitlBusy = false;
      state.session = {
        ...(state.session || {}),
        auto_approve_owned: Boolean(record?.auto_approve_owned),
      };
      renderHitlIndicator();
      setStatus(record?.auto_approve_owned
        ? "HITL : auto-session active (sandbox)."
        : "HITL : mode strict.", false, false);
    } catch (error) {
      state.hitlBusy = false;
      renderHitlIndicator();
      setStatus(error.message || String(error), true);
    }
  }

  function renderSessions() {
    const items = state.sessions || [];
    els.sessions.innerHTML = `<option value="">Sessions (${items.length})…</option>` +
      items.map(item => `<option value="${esc(item.id)}">${esc(item.provider || "?")}/${esc(item.model || "?")} · ${esc((item.preview || "").slice(0, 36))}</option>`).join("");
    if (state.sessionId && items.some(item => item.id === state.sessionId)) {
      els.sessions.value = state.sessionId;
    }
  }

  function appendThinking(container, key, text) {
    if (!text) return null;
    const details = createThinkingAccordion({
      key,
      text,
      open: state.openThinking.has(key),
      onToggle: (open) => {
        if (open) state.openThinking.add(key);
        else state.openThinking.delete(key);
      },
    });
    container.appendChild(details);
    if (details.open) updateThinkingAccordion(details, text);
    return details;
  }

  function ephemeralToolInfo(turn) {
    if (!turn) return null;
    const segments = Array.isArray(turn.segments) ? turn.segments : [];
    const endIndex = segments.length;
    const pending = turn.status === "awaiting_confirmation" ? turn.pending_approval : null;
    if (pending?.tool) {
      return {
        name: String(pending.tool),
        status: "pending",
        callKey: `approval:${pending.approval_id || pending.tool}`,
        segmentIndex: endIndex,
      };
    }
    const events = Array.isArray(turn.tool_events) ? turn.tool_events : [];
    const last = events.length ? events[events.length - 1] : null;
    const current = String(turn.current_tool || "");
    if (current && (!last || (last.name || last.tool_name) !== current)) {
      return {
        name: current, status: "running", callKey: `current:${current}`,
        segmentIndex: endIndex,
      };
    }
    if (last) {
      const name = String(last.name || last.tool_name || current || "tool");
      const result = String(last.result ?? "");
      const status = last.status
        || (result.startsWith("Tool error:") || result.startsWith("FAILED:") ? "error" : "ok");
      const segmentIndex = Number.isInteger(last.segment_index)
        ? last.segment_index : endIndex;
      return {
        name,
        status,
        callKey: `event:${last.call_id || last.callId || events.length}:${name}`,
        segmentIndex,
      };
    }
    if (current) {
      return {
        name: current, status: "running", callKey: `current:${current}`,
        segmentIndex: endIndex,
      };
    }
    return null;
  }

  function toolFlashText(info) {
    if (!info) return "";
    let suffix = "";
    if (info.status === "error") suffix = " — erreur";
    else if (info.status === "rejected") suffix = " — refusé";
    return `tool_call: ${info.name}${suffix}`;
  }

  function updateToolFlash(line, info, animate = false) {
    if (!line || !info) return line;
    line.classList.toggle("error", info.status === "error");
    line.classList.toggle("rejected", info.status === "rejected");
    line.dataset.toolCall = info.name;
    line.dataset.status = info.status || "";
    line.textContent = toolFlashText(info);
    if (animate) {
      line.classList.remove("nxa-tool-flash-anim");
      if (typeof line.getBoundingClientRect === "function") line.getBoundingClientRect();
      line.classList.add("nxa-tool-flash-anim");
    }
    return line;
  }

  function createToolFlash(info, animate = false) {
    if (!info) return null;
    const line = document.createElement("div");
    line.className = "nxa-tool-flash";
    return updateToolFlash(line, info, animate);
  }

  function clearLiveMessage() {
    if (state.liveEl?.parentNode) state.liveEl.remove();
    state.liveEl = null;
    state.liveCard = null;
    state.liveTimeline = null;
    state.liveSegmentNodes = [];
    state.liveFlashEl = null;
    state.liveTurnId = "";
    state.toolFlashKey = "";
  }

  function historySignature() {
    const messages = state.session?.messages || [];
    const compactions = state.session?.compactions || [];
    return [
      state.session?.id || "", messages.length,
      ...messages.map(message => [
        message?.role || "", String(message?.content || "").length,
        String(message?.reasoning || "").length,
        Array.isArray(message?.segments) ? message.segments.length : 0,
        message?.stats ? 1 : 0,
      ].join(":")),
      ...compactions.map(compaction => [
        "cmp", compaction?.id || "", Number(compaction?.tokens_before || 0),
        Number(compaction?.tokens_after_est || 0), Number(compaction?.display_index || 0),
      ].join(":")),
      ...(state.session?.resources || []).map(resource => [
        "res", resource?.id || "", resource?.active ? 1 : 0,
        resource?.compacted ? 1 : 0, resource?.pinned ? 1 : 0,
      ].join(":")),
    ].join("|");
  }

  function resourceDisplayLabel(resource) {
    if (!resource || typeof resource !== "object") return "";
    if (resource.kind === "asset") return resource.label || resource.asset || resource.id || "";
    return resource.label || resource.path || resource.value || resource.id || "";
  }

  function appendResourceActions(container, resources, disabled) {
    if (!Array.isArray(resources) || !resources.length) return;
    const list = document.createElement("div");
    list.className = "nxa-resource-list";
    for (const resource of resources) {
      if (!resource || !resource.id) continue;
      const row = document.createElement("div");
      row.className = "nxa-resource-item";
      row.dataset.resourceId = resource.id;
      const kind = document.createElement("span");
      kind.className = "nxa-resource-kind";
      kind.textContent = `${resource.kind || "resource"}:`;
      const label = document.createElement("span");
      label.textContent = resourceDisplayLabel(resource);
      const restore = document.createElement("button");
      restore.type = "button";
      restore.className = "nxa-btn nxa-resource-btn nxa-resource-restore";
      restore.textContent = "Réinjecter";
      restore.disabled = Boolean(disabled);
      restore.addEventListener("click", () => restoreResource(resource));
      const pin = document.createElement("button");
      pin.type = "button";
      pin.className = "nxa-btn nxa-resource-btn nxa-resource-pin";
      pin.textContent = resource.pinned ? "Dépingle" : "Épingler";
      pin.dataset.pinned = resource.pinned ? "1" : "0";
      pin.disabled = Boolean(disabled);
      pin.addEventListener("click", () => togglePinResource(resource, !resource.pinned));
      row.append(kind, label, restore, pin);
      list.appendChild(row);
    }
    container.appendChild(list);
  }

  function appendCompactionMarker(container, compaction, resources, disabled) {
    const line = compactionMarkerText(compaction);
    if (!line) return;
    const marker = document.createElement("div");
    marker.className = "nxa-compaction-marker";
    marker.dataset.compactionId = String(compaction?.id || "");
    const text = document.createElement("span");
    text.textContent = line;
    marker.appendChild(text);
    const linked = (resources || []).filter(resource =>
      Array.isArray(resource.compaction_ids) && resource.compaction_ids.includes(String(compaction?.id || "")));
    appendResourceActions(marker, linked, disabled);
    container.appendChild(marker);
  }

  function appendPinnedStrip(container, resources, disabled) {
    const pinned = (resources || []).filter(resource => resource && resource.pinned);
    if (!pinned.length) return;
    const strip = document.createElement("div");
    strip.className = "nxa-pinned-resources";
    const title = document.createElement("strong");
    title.textContent = "Ressources épinglées (hors compaction)";
    strip.appendChild(title);
    appendResourceActions(strip, pinned, disabled);
    container.appendChild(strip);
  }

  async function restoreResource(resource) {
    if (!resource || !state.sessionId) return;
    if (state.compacting || state.starting || state.approvalBusy) return;
    try {
      const result = await postJSON("/api/nex_agent/code/session/resources/restore", {
        session_id: state.sessionId, ref_id: resource.id,
      });
      if (result.suggestion) {
        els.input.value = els.input.value ? `${els.input.value}\n${result.suggestion}` : result.suggestion;
        els.input.focus();
        setStatus("Référence insérée dans le champ de saisie.");
      } else if (result.attachment) {
        setStatus(`Image ${result.attachment.label || result.attachment.asset} référencée : réinjection directe indisponible dans le composeur Code.`, true);
      }
    } catch (error) {
      setStatus(error.message || String(error), true);
    }
  }

  async function togglePinResource(resource, pinned) {
    if (!resource || !state.sessionId) return;
    if (state.compacting || state.starting || state.approvalBusy) return;
    try {
      const record = await postJSON("/api/nex_agent/code/session/resources/pin", {
        session_id: state.sessionId, ref_id: resource.id, pinned: Boolean(pinned),
      });
      state.session = record;
      renderMessages();
      renderHitlIndicator();
      syncControls();
      setStatus(pinned ? "Ressource épinglée." : "Ressource désépinglée.");
    } catch (error) {
      setStatus(error.message || String(error), true);
    }
  }

  function renderMessages() {
    const scrollSnapshot = state.scroll?.capture() || null;
    const signature = historySignature();
    if (signature !== state.historySig) {
      els.msgs.replaceChildren();
      clearLiveMessage();
      const history = state.session?.messages || [];
      const compactions = state.session?.compactions || [];
      const resources = state.session?.resources || [];
      const resourceActionsDisabled = Boolean(turnBusy() || state.starting || state.approvalBusy || state.compacting);
      appendPinnedStrip(els.msgs, resources, resourceActionsDisabled);
      let ordinal = 0;
      for (let index = 0; index < history.length; index += 1) {
        const message = history[index];
        if (!message || message.role === "tool") continue;
        for (const compaction of compactions) {
          if (Number(compaction?.display_index ?? 0) === ordinal) {
            appendCompactionMarker(els.msgs, compaction, resources, resourceActionsDisabled);
          }
        }
        ordinal += 1;
        const div = document.createElement("div");
        div.className = `nxa-msg ${message.role === "user" ? "user" : "assistant"}`;
        if (message.role === "user") {
          div.appendChild(document.createTextNode(message.content || ""));
        } else {
          const segments = displaySegments(message, {
            fallbackContent: String(message.content || ""),
          });
          const explicit = hasExplicitSegments(message);
          const baseKey = `history:${state.session?.id || ""}:${index}`;
          const lastContent = lastContentIndex(segments);
          const timeline = document.createElement("div");
          timeline.className = "nxa-segments";
          segments.forEach((segment, segmentIndex) => {
            if (segment.type === "reasoning") {
              appendThinking(timeline, segmentThinkingKey(baseKey, segmentIndex, explicit), segment.text);
              return;
            }
            const contentDiv = document.createElement("div");
            contentDiv.className = "nxa-content-segment";
            contentDiv.dataset.segmentType = "content";
            const md = document.createElement("div");
            md.className = "nxa-md";
            renderAssistantMarkdown(md, segment.text, { final: true });
            contentDiv.appendChild(md);
            if (segmentIndex === lastContent && message.stats) {
              appendStats(contentDiv, message.stats);
            }
            timeline.appendChild(contentDiv);
          });
          div.appendChild(timeline);
        }
        els.msgs.appendChild(div);
      }
      for (const compaction of compactions) {
        if (Number(compaction?.display_index ?? 0) >= ordinal) {
          appendCompactionMarker(els.msgs, compaction, resources, resourceActionsDisabled);
        }
      }
      state.historySig = signature;
    }
    if (state.turn && turnBusy()) {
      const content = state.turn.content || (state.turn.status === "awaiting_confirmation" ? "En attente de confirmation…" : "…");
      const turnId = state.turn.turn_id || "";
      if (state.liveTurnId && state.liveTurnId !== turnId) state.toolFlashKey = "";
      const toolInfo = ephemeralToolInfo(state.turn);
      const toolCallKey = toolInfo ? toolInfo.callKey : "";
      const animateTool = Boolean(toolCallKey) && toolCallKey !== state.toolFlashKey;
      if (toolCallKey) state.toolFlashKey = toolCallKey;
      const segments = displaySegments(state.turn, { fallbackContent: content });
      if (!state.liveEl || state.liveTurnId !== turnId || !state.liveTimeline) {
        if (state.liveEl?.parentNode) state.liveEl.remove();
        state.liveEl = document.createElement("div");
        state.liveEl.className = "nxa-live";
        state.liveEl.dataset.live = "1";
        const card = document.createElement("div");
        card.className = "nxa-msg assistant";
        const timeline = document.createElement("div");
        timeline.className = "nxa-segments";
        card.appendChild(timeline);
        state.liveEl.appendChild(card);
        state.liveCard = card;
        state.liveTimeline = timeline;
        state.liveSegmentNodes = [];
        state.liveFlashEl = null;
        state.liveTurnId = turnId;
      }
      const timeline = state.liveTimeline;
      const explicit = hasExplicitSegments(state.turn);
      const baseKey = `live:${turnId}`;
      state.liveSegmentNodes = reconcileSegmentNodes(state.liveSegmentNodes, segments, {
        create(segment, segmentIndex) {
          if (segment.type === "reasoning") {
            const details = appendThinking(timeline,
              segmentThinkingKey(baseKey, segmentIndex, explicit), segment.text);
            return { type: "reasoning", el: details, text: segment.text };
          }
          const contentDiv = document.createElement("div");
          contentDiv.className = "nxa-content-segment";
          contentDiv.dataset.segmentType = "content";
          const md = document.createElement("div");
          md.className = "nxa-md";
          renderAssistantMarkdown(md, segment.text, { final: false });
          contentDiv.appendChild(md);
          timeline.appendChild(contentDiv);
          return { type: "content", el: contentDiv, md, text: segment.text, statsEl: null };
        },
        update(entry, segment) {
          if (entry.text === segment.text) return;
          entry.text = segment.text;
          if (segment.type === "reasoning") updateThinkingAccordion(entry.el, segment.text);
          else renderAssistantMarkdown(entry.md, segment.text, { final: false });
        },
      });
      const lastContent = lastContentIndex(segments);
      for (let segmentIndex = 0; segmentIndex < state.liveSegmentNodes.length; segmentIndex += 1) {
        const entry = state.liveSegmentNodes[segmentIndex];
        if (entry.type !== "content") continue;
        const keepStats = segmentIndex === lastContent && state.turn.stats;
        if (keepStats) {
          if (!entry.statsEl) entry.statsEl = appendStats(entry.el, state.turn.stats);
          else {
            const line = statsLine(state.turn.stats);
            if (entry.statsEl.textContent !== line) entry.statsEl.textContent = line;
          }
        } else if (entry.statsEl) {
          entry.statsEl.remove();
          entry.statsEl = null;
        }
      }
      if (toolInfo) {
        if (!state.liveFlashEl) {
          state.liveFlashEl = createToolFlash(toolInfo, animateTool);
        } else {
          updateToolFlash(state.liveFlashEl, toolInfo, animateTool);
        }
        const flashIndex = Math.max(0, Math.min(toolInfo.segmentIndex ?? segments.length, segments.length));
        const anchor = state.liveSegmentNodes[flashIndex]?.el || null;
        if (anchor) timeline.insertBefore(state.liveFlashEl, anchor);
        else timeline.appendChild(state.liveFlashEl);
      } else if (state.liveFlashEl) {
        state.liveFlashEl.remove();
        state.liveFlashEl = null;
      }
      if (state.liveEl.parentNode !== els.msgs) els.msgs.appendChild(state.liveEl);
    } else if (state.liveEl || state.liveTurnId) {
      clearLiveMessage();
    }
    if (state.scroll) state.scroll.afterRender(scrollSnapshot);
    else els.msgs.scrollTop = els.msgs.scrollHeight;
  }

  function renderApproval() {
    const pending = state.turn?.status === "awaiting_confirmation" ? state.turn.pending_approval : null;
    if (!pending) {
      if (state.approvalKey || !els.approval.hidden) {
        state.approvalKey = "";
        els.approval.hidden = true;
        els.approval.innerHTML = "";
      }
      return;
    }
    const preview = pending.preview || {};
    const details = preview.operation === "edit"
      ? `Remplacer : ${preview.old || ""} → ${preview.new || ""}`
      : `${preview.operation === "create" ? "Créer" : "Écraser"} (${preview.chars || 0} caractères) : ${preview.preview || ""}`;
    const key = JSON.stringify([pending.approval_id, pending.tool, pending.path,
      pending.options, preview]);
    if (key !== state.approvalKey) {
      state.approvalKey = key;
      els.approval.hidden = false;
      els.approval.innerHTML = `
        <div class="nxa-approval-title">Confirmation requise — ${esc(pending.tool)}</div>
        <div class="nxa-approval-path">${esc(preview.path || pending.path || "")}</div>
        <pre class="nxa-approval-preview">${esc(details)}</pre>
        <div class="nxa-row nxa-approval-actions">
          ${(pending.options || []).map(decision =>
            `<button type="button" class="nxa-btn ${decision === "reject" ? "danger" : "primary"}" data-decision="${esc(decision)}">${esc(approvalLabel(decision))}</button>`).join("")}
        </div>`;
    }
    const locked = Boolean(state.approvalBusy || state.approvalAwaiting === pending.approval_id);
    for (const button of els.approval.querySelectorAll("button[data-decision]")) {
      button.disabled = locked;
    }
  }

  async function approve(decision) {
    const pending = state.turn?.pending_approval;
    const turnId = state.turn?.turn_id;
    if (!pending || !turnId || state.approvalBusy || state.approvalAwaiting) return;
    state.approvalBusy = true;
    renderApproval();
    syncControls();
    setStatus("Envoi de la décision…", false, true);
    try {
      await postJSON("/api/nex_agent/code/approval", {
        turn_id: turnId, approval_id: pending.approval_id, decision,
      });
      state.approvalBusy = false;
      state.approvalAwaiting = pending.approval_id;
      if (decision === "session" && state.session) {
        state.session = { ...state.session, auto_approve_owned: true };
        renderHitlIndicator();
      }
      setStatus("Décision transmise.", false, true);
      if (!state.polling) state.polling = setTimeout(pollTurn, POLL_MS);
    } catch (error) {
      state.approvalBusy = false;
      state.approvalAwaiting = "";
      setStatus(error.message || String(error), true);
    } finally {
      renderApproval();
      syncControls();
    }
  }

  async function loadSession(id) {
    if (!id) {
      if (state.scrollSession) {
        state.scroll?.reset();
        state.scrollSession = "";
      }
      state.session = null;
      renderHitlIndicator();
      renderMessages();
      return;
    }
    if (state.scrollSession !== id) {
      state.scroll?.reset();
      state.scrollSession = id;
    }
    state.session = await fetchJSON(`/api/nex_agent/code/session?id=${encodeURIComponent(id)}`);
    renderHitlIndicator();
    renderMessages();
  }

  async function refreshSessions() {
    const data = await fetchJSON("/api/nex_agent/code/sessions");
    state.sessions = data.sessions || [];
    if (state.sessionId && !state.sessions.some(item => item.id === state.sessionId)) {
      state.sessionId = "";
      storageSet(storageKey, "");
    }
    if (!state.sessionId && state.sessions.length) {
      state.sessionId = state.sessions[0].id;
      storageSet(storageKey, state.sessionId);
    }
    renderSessions();
    if (state.sessionId) await loadSession(state.sessionId);
    else renderMessages();
  }

  async function newSession() {
    if (turnBusy()) return;
    const { provider, model, thinking } = getConfig() || {};
    try {
      const record = await postJSON("/api/nex_agent/code/session/new", {
        provider: provider || "", model: model || "", thinking: thinking || "",
      });
      state.sessionId = record.id;
      storageSet(storageKey, record.id);
      state.session = record;
      state.turn = null;
      state.scroll?.reset();
      state.scrollSession = record.id;
      renderHitlIndicator();
      await refreshSessions();
      setStatus("Nouvelle session Code.");
    } catch (error) {
      setStatus(error.message || String(error), true);
    }
  }

  async function deleteSession() {
    if (!state.sessionId || turnBusy()) return;
    if (!window.confirm("Delete this Code session?")) return;
    try {
      await postJSON("/api/nex_agent/code/session/delete", { session_id: state.sessionId });
      state.sessionId = "";
      state.session = null;
      state.turn = null;
      storageSet(storageKey, "");
      state.scroll?.reset();
      state.scrollSession = "";
      renderHitlIndicator();
      await refreshSessions();
      setStatus("Session Code supprimée.");
    } catch (error) {
      setStatus(error.message || String(error), true);
    }
  }

  async function stopTurn() {
    if (!state.turn?.turn_id) return;
    const turnId = state.turn.turn_id;
    const previous = state.turn.status;
    state.turn = { ...state.turn, status: "stopping" };
    state.approvalBusy = false;
    syncControls();
    setStatus("Arrêt…", false, true);
    try {
      const turn = await postJSON("/api/nex_agent/code/stop", { turn_id: turnId });
      if (turn && typeof turn === "object" && turn.status && state.turn?.turn_id === turnId) {
        state.turn = turn;
      }
      if (state.turn && !turnBusy()) {
        state.polling = null;
        const terminal = state.turn;
        state.turn = null;
        renderApproval();
        renderMessages();
        syncControls();
        setStatus(terminal.status === "error" ? (terminal.error || "Échec du tour.") : "Arrêté.",
                  terminal.status === "error");
        await refreshSessions();
      } else if (!state.polling) {
        state.polling = setTimeout(pollTurn, POLL_MS);
      }
    } catch (error) {
      if (state.turn?.turn_id === turnId) state.turn = { ...state.turn, status: previous };
      setStatus(error.message || String(error), true);
      if (!state.polling) state.polling = setTimeout(pollTurn, POLL_MS);
    } finally {
      syncControls();
    }
  }

  async function runCompact(instructions) {
    if (state.compacting) return;
    if (!state.sessionId) { setStatus("Aucune session Code.", true); return; }
    state.compacting = true;
    syncControls();
    setStatus("Compactage du contexte…", false, true);
    try {
      const result = await postJSON("/api/nex_agent/code/compact", {
        session_id: state.sessionId, instructions: instructions || "",
      });
      els.input.value = "";
      await loadSession(state.sessionId);
      setStatus(`Contexte compacté : ${result.tokens_before} → ${result.tokens_after_est} tokens (≈ −${result.reduction} %)`);
    } catch (error) {
      setStatus(error.message || String(error), true);
    } finally {
      state.compacting = false;
      syncControls();
    }
  }

  async function send() {
    const text = els.input.value.trim();
    if (!text) { setStatus("Écrire un message d'abord.", true); return; }
    const compactCommand = parseCompactCommand(text);
    if (compactCommand) {
      await runCompact(compactCommand.instructions);
      return;
    }
    const config = getConfig() || {};
    const { provider, model, thinking } = config;
    state.localModel = Boolean(config.local);
    if (!provider) { setStatus("Configurer un provider dans data/nex_agent/settings.toml.", true); return; }
    if (!model) { setStatus("Aucun modèle éligible sélectionné.", true); return; }
    state.starting = true;
    state.pollErrors = 0;
    syncControls();
    setStatus("Envoi…", false, true);
    try {
      const started = await postJSON("/api/nex_agent/code/chat", {
        session_id: state.sessionId || null,
        provider, model, thinking: thinking || null,
        source_prompt: els.source.value || "",
        instructions: els.instructions.value || "",
        message: text,
      });
      if (started.session_id) {
        state.sessionId = started.session_id;
        storageSet(storageKey, state.sessionId);
      }
      els.input.value = "";
      state.starting = false;
      state.turn = {
        turn_id: started.turn_id, session_id: started.session_id,
        status: "running", phase: "loading", content: "", reasoning: "", tool_events: [],
      };
      state.toolFlashKey = "";
      state.scroll?.reset();
      if (started.session_id) state.scrollSession = started.session_id;
      state.session = state.session || { id: state.sessionId, messages: [] };
      state.session.messages = (state.session.messages || []).concat([{ role: "user", content: text }]);
      renderHitlIndicator();
      renderMessages();
      syncControls();
      setStatus(turnStatusText(state.turn, state.localModel), false, true);
      if (state.polling) { clearTimeout(state.polling); state.polling = null; }
      state.polling = setTimeout(pollTurn, 120);
    } catch (error) {
      state.starting = false;
      syncControls();
      setStatus(error.message || String(error), true);
    }
  }

  async function pollTurn() {
    if (state.disposed || !state.turn?.turn_id) return;
    try {
      const turn = await fetchJSON(`/api/nex_agent/code/poll?turn_id=${encodeURIComponent(state.turn.turn_id)}`);
      state.pollErrors = 0;
      state.turn = turn;
      if (state.approvalAwaiting && (turn.pending_approval?.approval_id !== state.approvalAwaiting
          || turn.status !== "awaiting_confirmation")) {
        state.approvalAwaiting = "";
        state.approvalBusy = false;
      }
      renderMessages();
      renderApproval();
      syncControls();
      if (turn.session_id && turn.session_id !== state.sessionId) {
        state.sessionId = turn.session_id;
        storageSet(storageKey, state.sessionId);
      }
      if (["running", "stopping", "awaiting_confirmation"].includes(turn.status)) {
        setStatus(turnStatusText(turn, state.localModel), false, true);
        state.polling = setTimeout(pollTurn, POLL_MS);
        return;
      }
      state.polling = null;
      state.starting = false;
      state.approvalBusy = false;
      state.approvalAwaiting = "";
      if (turn.status === "error") setStatus(turn.error || "Échec du tour.", true);
      else if (turn.status === "stopped") setStatus("Arrêté.");
      else setStatus(`Terminé (${turn.model || ""}).`);
      await refreshSessions();
      syncControls();
    } catch (error) {
      state.pollErrors += 1;
      if (state.pollErrors <= 2) {
        state.polling = setTimeout(pollTurn, 500);
        setStatus("Reconnexion…", true, true);
        return;
      }
      state.polling = null;
      state.pollErrors = 0;
      state.starting = false;
      state.approvalBusy = false;
      state.approvalAwaiting = "";
      state.turn = null;
      renderApproval();
      renderMessages();
      syncControls();
      setStatus(error.message || String(error), true);
    }
  }

  function renderProjects() {
    els.projects.innerHTML = "";
    if (!state.projects.length) {
      els.projects.innerHTML = `<div class="nxa-empty">Aucun projet sandbox.</div>`;
      return;
    }
    for (const item of state.projects) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = `nxa-btn nxa-project-btn${item.name === state.activeProject ? " active" : ""}`;
      button.textContent = item.has_init === false ? `${item.name} (sans __init__.py)` : item.name;
      button.title = `Ouvrir le projet sandbox ${item.name}`;
      button.addEventListener("click", () => selectProject(item.name));
      els.projects.appendChild(button);
    }
  }

  function renderExplorer() {
    els.files.innerHTML = "";
    const entries = state.entries || [];
    if (!entries.length) {
      els.files.innerHTML = `<div class="nxa-empty">Dossier vide.</div>`;
      return;
    }
    for (const item of entries) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = `nxa-btn nxa-code-file${item.type === "dir" ? " dir" : ""}`;
      button.textContent = item.type === "dir" ? `📁 ${item.name}/` : `📄 ${item.name} (${item.size || 0} o)`;
      button.title = item.path;
      if (item.type === "dir") button.addEventListener("click", () => navigate(item.path));
      else button.addEventListener("click", () => openFile(item.path));
      els.files.appendChild(button);
    }
  }

  async function refreshExplorer() {
    if (!state.activeProject) {
      state.entries = [];
      state.cwd = "";
      state.explorerDepth = 0;
      els.explorerPath.textContent = "Aucun projet";
      els.explorerDepth.textContent = "";
      els.explorerBack.disabled = true;
      renderExplorer();
      return;
    }
    try {
      const data = await fetchJSON(`/api/nex_agent/code/projects/tree?project=${encodeURIComponent(state.activeProject)}&path=${encodeURIComponent(state.cwd || "")}`);
      state.entries = data.entries || [];
      state.cwd = data.path || "";
      state.explorerDepth = Number(data.depth || 0);
      els.explorerPath.textContent = data.path ? `${data.project} / ${data.path}` : data.project;
      els.explorerDepth.textContent = `Profondeur ${state.explorerDepth}`;
      els.explorerBack.disabled = state.explorerDepth <= 0;
      renderExplorer();
    } catch (error) {
      state.entries = [];
      renderExplorer();
      els.explorerDepth.textContent = error.message || String(error);
    }
  }

  async function selectProject(name) {
    state.activeProject = name;
    state.cwd = "";
    closeViewer();
    renderProjects();
    await refreshExplorer();
  }

  async function navigate(path) {
    state.cwd = path || "";
    closeViewer();
    await refreshExplorer();
  }

  function backDirectory() {
    if (!state.activeProject || state.explorerDepth <= 0) return;
    const parts = String(state.cwd || "").split("/").filter(Boolean);
    parts.pop();
    navigate(parts.join("/"));
  }

  function closeViewer() {
    els.viewer.hidden = true;
    els.viewerPath.textContent = "";
    els.viewerBody.textContent = "";
  }

  async function openFile(path) {
    if (!state.activeProject || !path) return;
    try {
      const file = await fetchJSON(`/api/nex_agent/code/projects/file?project=${encodeURIComponent(state.activeProject)}&path=${encodeURIComponent(path)}`);
      els.viewerPath.textContent = `${file.project} / ${file.path}`;
      els.viewerBody.textContent = file.content || "";
      els.viewer.hidden = false;
    } catch (error) {
      els.viewerPath.textContent = path;
      els.viewerBody.textContent = error.message || String(error);
      els.viewer.hidden = false;
    }
  }

  async function refreshProjects() {
    try {
      const data = await fetchJSON("/api/nex_agent/code/projects");
      state.projects = data.projects || [];
      if (state.activeProject && !state.projects.some(item => item.name === state.activeProject)) {
        state.activeProject = "";
      }
      if (!state.activeProject && state.projects.length) {
        state.activeProject = state.projects[0].name;
        state.cwd = "";
      }
      renderProjects();
      await refreshExplorer();
    } catch (error) {
      els.projects.innerHTML = `<div class="nxa-empty">${esc(error.message || String(error))}</div>`;
    }
  }

  async function refresh() {
    setStatus("Chargement de l'atelier Code…");
    try {
      await refreshSessions();
      await refreshProjects();
      if (!turnBusy()) setStatus("Atelier Code prêt.");
    } catch (error) {
      setStatus(error.message || String(error), true);
    }
  }

  els.sessions.addEventListener("change", async () => {
    if (!els.sessions.value) return;
    state.sessionId = els.sessions.value;
    storageSet(storageKey, state.sessionId);
    try { await loadSession(state.sessionId); setStatus(`Session ${state.sessionId}.`); }
    catch (error) { setStatus(error.message || String(error), true); }
  });
  els.approval.addEventListener("click", event => {
    const button = event.target.closest("button[data-decision]");
    if (!button || button.disabled) return;
    approve(button.dataset.decision);
  });
  els.newBtn.addEventListener("click", newSession);
  els.deleteBtn.addEventListener("click", deleteSession);
  els.hitlBadge.addEventListener("click", () => {
    setHitlMode(!Boolean(state.session?.auto_approve_owned));
  });
  els.hitlReset.addEventListener("click", () => {
    setHitlMode(false);
  });
  els.refreshProjects.addEventListener("click", refreshProjects);
  els.explorerRefresh.addEventListener("click", refreshExplorer);
  els.explorerBack.addEventListener("click", backDirectory);
  els.viewerClose.addEventListener("click", closeViewer);
  els.action.addEventListener("click", () => {
    if (turnBusy() && state.turn?.status !== "awaiting_confirmation") stopTurn();
    else send();
  });
  els.input.addEventListener("keydown", event => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      if (!turnBusy() && !state.approvalBusy) send();
    }
  });

  syncControls();
  renderHitlIndicator();
  renderMessages();
  renderApproval();

  return {
    refresh,
    refreshHitl() { renderHitlIndicator(); },
    resetScroll() { state.scroll?.reset(); },
    setActive(active) { if (active) refresh().catch(() => {}); },
    dispose() {
      state.disposed = true;
      if (state.polling) { clearTimeout(state.polling); state.polling = null; }
      if (state.scroll?.dispose) state.scroll.dispose();
      state.scroll = null;
    },
  };
}
