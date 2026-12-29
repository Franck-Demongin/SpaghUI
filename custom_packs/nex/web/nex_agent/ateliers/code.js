// Code atelier UI: independent sessions, turns, approvals and sandbox viewer.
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
  if (turn.status === "stopping") return "Arrêt…";
  if (turn.status === "awaiting_confirmation") return "Confirmation requise.";
  const phase = turn.phase || "loading";
  if (phase === "thinking") return "Réflexion…";
  if (phase === "tool") return turn.current_tool ? `Outil : ${turn.current_tool}…` : "Exécution d'outil…";
  if (phase === "generating") return "Génération…";
  if (phase === "loading") return localModel ? "Chargement du modèle…" : "En attente de réponse…";
  return "En attente de réponse…";
}

export function mountCodeAtelier(container, { nodeId, getConfig }) {
  const storageKey = STORAGE_PREFIX + String(nodeId || "");
  container.innerHTML = `
    <div class="nxa-code-layout">
      <aside class="nxa-code-side">
        <div class="nxa-code-bar">
          <strong>Sandbox</strong>
          <button type="button" class="nxa-btn nxa-code-refresh-files">Refresh</button>
        </div>
        <div class="nxa-code-files" role="list"></div>
        <pre class="nxa-code-preview" aria-label="Selected sandbox file preview">Select a sandbox file…</pre>
      </aside>
      <div class="nxa-code-main">
        <div class="nxa-code-toolbar">
          <select class="nxa-btn nxa-code-sessions" aria-label="Code sessions"><option value="">Sessions…</option></select>
          <button type="button" class="nxa-btn nxa-code-new">New session</button>
          <button type="button" class="nxa-btn nxa-code-delete">Delete</button>
          <span class="nxa-hitl-badge" hidden title="Les écritures dans le sandbox sont auto-validées pour cette session ; les fichiers hors sandbox demandent toujours confirmation.">HITL : auto-session active</span>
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
        <div class="nxa-msgs nxa-code-msgs"></div>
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
    approval: container.querySelector(".nxa-code-approval"),
    input: container.querySelector(".nxa-code-input"),
    action: container.querySelector(".nxa-code-action"),
    iconSend: container.querySelector(".nxa-code-action .nxa-icon-send"),
    iconStop: container.querySelector(".nxa-code-action .nxa-icon-stop"),
    status: container.querySelector(".nxa-code-status"),
    hitlBadge: container.querySelector(".nxa-hitl-badge"),
    source: container.querySelector(".nxa-code-source"),
    instructions: container.querySelector(".nxa-code-instructions"),
    files: container.querySelector(".nxa-code-files"),
    preview: container.querySelector(".nxa-code-preview"),
    refreshFiles: container.querySelector(".nxa-code-refresh-files"),
  };
  const state = {
    nodeId, container, els, getConfig,
    sessions: [], sessionId: storageGet(storageKey), session: null,
    turn: null, polling: null, approvalBusy: false, approvalAwaiting: "",
    messagesKey: "", approvalKey: "", starting: false,
    localModel: false, pollErrors: 0, disposed: false,
  };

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
    const busy = Boolean(active || state.approvalBusy || state.starting);
    els.action.dataset.state = active ? "stop" : "send";
    els.action.title = active ? "Arrêter la génération" : "Envoyer (Ctrl+Entrée)";
    els.action.setAttribute("aria-label", active ? "Arrêter" : "Envoyer");
    els.action.disabled = Boolean(state.starting || state.approvalBusy || stopping);
    els.iconSend.toggleAttribute("hidden", active);
    els.iconStop.toggleAttribute("hidden", !active);
    els.input.disabled = Boolean(busy);
    els.newBtn.disabled = busy;
    els.deleteBtn.disabled = busy;
    els.sessions.disabled = busy;
  }

  function renderHitlIndicator() {
    const active = Boolean(state.session?.auto_approve_owned);
    els.hitlBadge.hidden = !active;
    els.hitlBadge.textContent = active ? "HITL : auto-session active" : "";
  }

  function renderSessions() {
    const items = state.sessions || [];
    els.sessions.innerHTML = `<option value="">Sessions (${items.length})…</option>` +
      items.map(item => `<option value="${esc(item.id)}">${esc(item.provider || "?")}/${esc(item.model || "?")} · ${esc((item.preview || "").slice(0, 36))}</option>`).join("");
    if (state.sessionId && items.some(item => item.id === state.sessionId)) {
      els.sessions.value = state.sessionId;
    }
  }

  function appendToolCard(container, item) {
    const div = document.createElement("div");
    div.className = "nxa-msg nxa-tool-msg";
    const header = document.createElement("div");
    header.className = "nxa-tool-head";
    const status = item.status || (String(item.result || "").startsWith("Tool error:") ? "error" : "ok");
    header.textContent = `[${item.name || item.tool_name || "tool"}] ${status}`;
    const body = document.createElement("pre");
    body.className = "nxa-tool-body";
    body.textContent = String(item.result ?? item.content ?? "");
    div.append(header, body);
    container.appendChild(div);
  }

  function renderMessages() {
    const messages = state.session?.messages || [];
    const last = messages.length ? messages[messages.length - 1] : null;
    const events = state.turn?.tool_events || [];
    const key = [
      state.session?.id || "", messages.length, last?.role || "",
      String(last?.content || "").length,
      state.turn?.turn_id || "", state.turn?.status || "",
      String(state.turn?.content || "").length,
      String(state.turn?.reasoning || "").length,
      events.length, String(events[events.length - 1]?.result || "").length,
      state.turn?.pending_approval?.approval_id || "",
    ].join("|");
    if (key === state.messagesKey) return;
    state.messagesKey = key;
    els.msgs.innerHTML = "";
    for (const message of messages) {
      if (!message) continue;
      if (message.role === "tool") {
        appendToolCard(els.msgs, {
          name: message.tool_name || "tool",
          status: message.status || "ok",
          result: message.content || "",
        });
        continue;
      }
      const div = document.createElement("div");
      div.className = `nxa-msg ${message.role === "user" ? "user" : "assistant"}`;
      div.appendChild(document.createTextNode(message.content || ""));
      els.msgs.appendChild(div);
    }
    if (state.turn && turnBusy()) {
      for (const item of state.turn.tool_events || []) {
        appendToolCard(els.msgs, item);
      }
      const live = document.createElement("div");
      live.className = "nxa-msg assistant";
      live.dataset.live = "1";
      live.appendChild(document.createTextNode(state.turn.content || (state.turn.status === "awaiting_confirmation" ? "En attente de confirmation…" : "…")));
      els.msgs.appendChild(live);
    }
    els.msgs.scrollTop = els.msgs.scrollHeight;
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
      state.session = null;
      renderHitlIndicator();
      renderMessages();
      return;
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
      renderHitlIndicator();
      await refreshSessions();
      setStatus("Session Code supprimée.");
    } catch (error) {
      setStatus(error.message || String(error), true);
    }
  }

  async function stopTurn() {
    if (!state.turn?.turn_id) return;
    state.turn = { ...state.turn, status: "stopping" };
    state.approvalBusy = false;
    syncControls();
    setStatus("Arrêt…", false, true);
    try {
      const turn = await postJSON("/api/nex_agent/code/stop", { turn_id: state.turn.turn_id });
      if (turn && typeof turn === "object" && turn.status) state.turn = turn;
      if (state.turn && !turnBusy()) {
        state.polling = null;
        setStatus(state.turn.status === "error" ? (state.turn.error || "Échec du tour.") : "Arrêté.",
                  state.turn.status === "error");
        await refreshSessions();
      } else if (!state.polling) {
        state.polling = setTimeout(pollTurn, POLL_MS);
      }
    } catch (error) {
      state.turn = { ...state.turn, status: "error" };
      setStatus(error.message || String(error), true);
    } finally {
      syncControls();
    }
  }

  async function send() {
    const text = els.input.value.trim();
    if (!text) { setStatus("Écrire un message d'abord.", true); return; }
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
      state.session = state.session || { id: state.sessionId, messages: [] };
      state.session.messages = (state.session.messages || []).concat([{ role: "user", content: text }]);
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

  async function refreshFiles() {
    try {
      const data = await fetchJSON("/api/nex_agent/code/sandbox/files");
      const files = data.files || [];
      els.files.innerHTML = "";
      if (!files.length) {
        els.files.innerHTML = `<div class="nxa-muted">Sandbox vide.</div>`;
        return;
      }
      for (const item of files) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "nxa-btn nxa-code-file";
        button.textContent = item.type === "dir" ? `${item.path}/` : item.path;
        if (item.type !== "dir") {
          button.addEventListener("click", async () => {
            try {
              const file = await fetchJSON(`/api/nex_agent/code/sandbox/file?path=${encodeURIComponent(item.path)}`);
              els.preview.textContent = file.content || "";
            } catch (error) {
              els.preview.textContent = error.message || String(error);
            }
          });
        } else {
          button.disabled = true;
        }
        els.files.appendChild(button);
      }
    } catch (error) {
      els.files.innerHTML = `<div class="nxa-muted">${esc(error.message || String(error))}</div>`;
    }
  }

  async function refresh() {
    setStatus("Chargement de l'atelier Code…");
    try {
      await refreshSessions();
      await refreshFiles();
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
  els.refreshFiles.addEventListener("click", refreshFiles);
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
    setActive(active) { if (active) refresh().catch(() => {}); },
    dispose() {
      state.disposed = true;
      if (state.polling) { clearTimeout(state.polling); state.polling = null; }
    },
  };
}
