// nexAgent node panel + modal chat UI (vanilla JS, no build, no core changes).
export const replaceFields = true;

const MODALS = new Map();

function ensureStyle() {
  if (document.getElementById("nex-agent-style")) return;
  const style = document.createElement("style");
  style.id = "nex-agent-style";
  style.textContent = `
    .nxa-mini { display:grid; gap:6px; font-size:12px; min-width:0; }
    .nxa-top { display:flex; align-items:center; justify-content:space-between; gap:6px; }
    .nxa-title { font-weight:600; color:var(--text,#e2e8f2); }
    .nxa-btn { padding:3px 8px; border:1px solid var(--line,#485970); border-radius:4px;
      background:#202b39; color:var(--text,#e2e8f2); cursor:pointer; font-size:12px; }
    .nxa-btn:hover { border-color:var(--accent,#84efd5); }
    .nxa-btn:disabled { opacity:.45; cursor:default; }
    .nxa-btn.primary { background:#23424a; border-color:var(--accent,#84efd5); }
    .nxa-btn.danger { border-color:#7f4343; color:#fca5a5; }
    .nxa-muted { color:var(--muted,#93a4b8); overflow-wrap:anywhere; }
    .nxa-backdrop { position:fixed; inset:0; z-index:9000; background:rgba(4,8,14,.72);
      display:none; align-items:center; justify-content:center; padding:18px; }
    .nxa-panel { width:min(980px,96vw); height:min(760px,92vh); display:flex; flex-direction:column;
      background:#141c27; color:#e2e8f2; border:1px solid #3c4d63; border-radius:10px;
      box-shadow:0 18px 48px rgba(0,0,0,.5); overflow:hidden; }
    .nxa-head { display:flex; align-items:center; gap:8px; padding:10px 12px;
      border-bottom:1px solid #2a3849; background:#192331; flex-wrap:wrap; }
    .nxa-head h2 { margin:0; font-size:14px; }
    .nxa-spacer { flex:1; }
    .nxa-config { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:8px;
      padding:10px 12px; border-bottom:1px solid #2a3849; }
    .nxa-field { display:grid; gap:3px; font-size:11px; color:#a8b8ca; }
    .nxa-field select, .nxa-field input { background:#0f1620; color:#e2e8f2; border:1px solid #3c4d63;
      border-radius:4px; padding:5px 6px; font-size:12px; min-width:0; }
    .nxa-badges { display:flex; gap:5px; flex-wrap:wrap; padding:0 12px 8px; font-size:10px; }
    .nxa-badge { padding:2px 6px; border-radius:10px; background:#22303f; border:1px solid #344559; }
    .nxa-badge.ok { border-color:#2f7a68; color:#9ef0dc; }
    .nxa-badge.off { opacity:.55; }
    .nxa-msgs { flex:1; overflow:auto; padding:12px; display:grid; gap:8px; align-content:start; }
    .nxa-msg { max-width:86%; padding:8px 10px; border-radius:8px; white-space:pre-wrap;
      overflow-wrap:anywhere; font-size:13px; line-height:1.4; }
    .nxa-msg.user { justify-self:end; background:#22404a; border:1px solid #2f6170; }
    .nxa-msg.assistant { justify-self:start; background:#1b2634; border:1px solid #2e3e52; }
    .nxa-msg.error { justify-self:start; background:#3a2020; border:1px solid #7f4343; color:#fca5a5; }
    .nxa-msg .nxa-reason { max-height:140px; overflow-y:auto; overscroll-behavior:contain;
      margin:0 0 7px; padding:5px 7px; font-size:11px; color:#93a4b8; background:#111a24;
      border:1px solid #2a3a4c; border-radius:5px; white-space:pre-wrap;
      overflow-wrap:anywhere; }
    .nxa-msg .nxa-reason-label { font-weight:600; color:#b9c7d6; margin-bottom:3px; }
    .nxa-compose { display:flex; gap:8px; padding:10px 12px; border-top:1px solid #2a3849; background:#192331; }
    .nxa-compose textarea { flex:1; min-height:58px; max-height:160px; resize:vertical; background:#0f1620;
      color:#e2e8f2; border:1px solid #3c4d63; border-radius:5px; padding:7px 8px; font-size:13px; }
    .nxa-status { padding:4px 12px; font-size:11px; color:#93a4b8; background:#141c27; min-height:16px; }
    .nxa-status.error { color:#fca5a5; }
    .nxa-row { display:flex; gap:6px; align-items:center; flex-wrap:wrap; }
    .nxa-sessions { max-width:200px; }
  `;
  document.head.appendChild(style);
}

function esc(value) {
  return String(value ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

async function fetchJSON(path, options) {
  const response = await fetch(path, options);
  let data = {};
  try { data = await response.json(); } catch {}
  if (!response.ok || (data && data.error && !("providers" in data))) {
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

export function render(panel, context) {
  ensureStyle();
  const nodeId = context.nodeId;
  let params = context.getParams();
  let disposed = false;
  const state = { alive: true, polling: null, turn: null, session: null, providers: null, sessions: [] };

  const mini = document.createElement("div");
  mini.className = "nxa-mini";
  mini.innerHTML = `
    <div class="nxa-top">
      <span class="nxa-title">◉ nexAgent</span>
      <button type="button" class="nxa-btn nxa-open">Open APP</button>
    </div>
    <div class="nxa-muted nxa-mini-status">No session yet.</div>
  `;
  panel.append(mini);
  const miniStatus = mini.querySelector(".nxa-mini-status");
  const openBtn = mini.querySelector(".nxa-open");
  function updateMini() {
    const sid = params.session_id || "";
    const prov = params.provider || "default";
    const mod = params.model || "";
    miniStatus.textContent = sid
      ? `${prov}${mod ? " / " + mod : ""} · session ${sid.slice(0, 10)}…`
      : `Provider: ${prov} · no session yet`;
  }
  updateMini();

  function setParams(changes) {
    // Keep local snapshot in sync and persist into node params.
    params = { ...params, ...changes };
    try { context.setParams(changes); } catch (error) {
      console.warn("nexAgent: could not persist params", error);
    }
    updateMini();
  }

  function stopPolling() {
    if (state.polling) {
      clearTimeout(state.polling);
      state.polling = null;
    }
  }

  function openApp() {
    const existing = MODALS.get(nodeId);
    if (existing && document.body.contains(existing.backdrop)) {
      existing.show();
      return;
    }
    ensureStyle();
    const backdrop = document.createElement("div");
    backdrop.className = "nxa-backdrop";
    backdrop.style.display = "flex";
    backdrop.innerHTML = `
      <div class="nxa-panel" tabindex="-1" role="dialog" aria-label="nexAgent">
        <div class="nxa-head">
          <h2>◉ nexAgent</h2>
          <button type="button" class="nxa-btn nxa-new">New session</button>
          <select class="nxa-btn nxa-sessions" aria-label="Saved sessions"><option value="">Sessions…</option></select>
          <button type="button" class="nxa-btn nxa-delete-session" title="Delete current session">Delete</button>
          <span class="nxa-spacer"></span>
          <button type="button" class="nxa-btn nxa-refresh">Refresh providers</button>
          <button type="button" class="nxa-btn nxa-release" title="Unload local Ollama models / stop managed servers">Release local models</button>
          <button type="button" class="nxa-btn nxa-close">Close</button>
        </div>
        <div class="nxa-config">
          <label class="nxa-field">Provider <select class="nxa-provider"></select></label>
          <label class="nxa-field">Model <select class="nxa-model"></select></label>
          <label class="nxa-field">Thinking <select class="nxa-thinking"></select></label>
          <label class="nxa-field">Prompt profile <select class="nxa-profile"></select></label>
        </div>
        <div class="nxa-badges nxa-badges"></div>
        <div class="nxa-row nxa-apply-row" style="padding:0 12px 8px">
          <span class="nxa-field" style="flex:1;min-width:180px">Target node field
            <select class="nxa-target"></select>
          </span>
          <button type="button" class="nxa-btn primary nxa-apply" title="Write the last assistant answer into the selected node field (undoable)">Apply to node</button>
          <button type="button" class="nxa-btn nxa-copy" title="Copy the last assistant answer">Copy prompt</button>
          <button type="button" class="nxa-btn nxa-targets-refresh" title="Refresh editable targets (requires MCP Live and an open editor)">Refresh targets</button>
        </div>
        <div class="nxa-muted nxa-target-help" style="padding:0 12px 8px;font-size:11px">
          Cible = champ texte d'un nœud de l'onglet actif (MCP Live activé). Choisis le champ, puis « Apply to node »
          écrit la dernière réponse dans ce champ (undo possible) ; « Copy prompt » copie dans le presse-papiers.
        </div>
        <div class="nxa-msgs nxa-msgs"></div>
        <div class="nxa-compose">
          <textarea class="nxa-input" placeholder="Ask nexAgent… (Ctrl+Enter to send)"></textarea>
          <div class="nxa-row">
            <button type="button" class="nxa-btn primary nxa-send">Send</button>
            <button type="button" class="nxa-btn danger nxa-stop" disabled>Stop</button>
          </div>
        </div>
        <div class="nxa-status nxa-status" role="status"></div>
      </div>`;
    document.body.appendChild(backdrop);
    for (const type of ["pointerdown", "mousedown", "wheel", "dblclick", "contextmenu", "keydown"]) {
      backdrop.addEventListener(type, event => event.stopPropagation());
    }
    const els = {
      panel: backdrop.querySelector(".nxa-panel"),
      provider: backdrop.querySelector(".nxa-provider"),
      model: backdrop.querySelector(".nxa-model"),
      thinking: backdrop.querySelector(".nxa-thinking"),
      profile: backdrop.querySelector(".nxa-profile"),
      badges: backdrop.querySelector(".nxa-badges"),
      msgs: backdrop.querySelector(".nxa-msgs"),
      input: backdrop.querySelector(".nxa-input"),
      send: backdrop.querySelector(".nxa-send"),
      stop: backdrop.querySelector(".nxa-stop"),
      status: backdrop.querySelector(".nxa-status"),
      sessions: backdrop.querySelector(".nxa-sessions"),
      target: backdrop.querySelector(".nxa-target"),
      apply: backdrop.querySelector(".nxa-apply"),
      copy: backdrop.querySelector(".nxa-copy"),
      targetsRefresh: backdrop.querySelector(".nxa-targets-refresh"),
      targetHelp: backdrop.querySelector(".nxa-target-help"),
      newBtn: backdrop.querySelector(".nxa-new"),
      deleteBtn: backdrop.querySelector(".nxa-delete-session"),
      refreshBtn: backdrop.querySelector(".nxa-refresh"),
      releaseBtn: backdrop.querySelector(".nxa-release"),
      closeBtn: backdrop.querySelector(".nxa-close"),
    };
    const modal = {
      backdrop, els,
      show() {
        backdrop.style.display = "flex";
        els.panel.focus();
      },
    };
    MODALS.set(nodeId, modal);

    function setStatus(text, error = false) {
      els.status.textContent = text || "";
      els.status.classList.toggle("error", Boolean(error));
    }
    function providerEntry() {
      return (state.providers?.providers || []).find(p => p.id === els.provider.value) || null;
    }
    function modelEntry() {
      const provider = providerEntry();
      return (provider?.models || []).find(m => m.id === els.model.value) || null;
    }
    function fillThinking() {
      const model = modelEntry();
      const thinking = model?.thinking;
      const values = Array.isArray(thinking?.values) ? thinking.values : [];
      const options = [["", "Server default"]].concat(values.map(v => [v, v]));
      els.thinking.innerHTML = options.map(([value, label]) =>
        `<option value="${esc(value)}">${esc(label)}</option>`).join("");
      if (values.includes(params.thinking)) els.thinking.value = params.thinking;
      else els.thinking.value = "";
      els.thinking.disabled = !values.length;
    }
    function renderBadges() {
      const provider = providerEntry();
      const model = modelEntry();
      if (!provider) { els.badges.innerHTML = ""; return; }
      const caps = model?.capabilities || {};
      const items = [
        ["local", Boolean(model ? model.local : provider.local)],
        ["streaming", caps.streaming !== false],
        ["tools", caps.tools !== false],
        ["usage", caps.usage !== false],
        ["seed", Boolean(caps.seed)],
        ["temperature", caps.temperature !== false],
        ["thinking", Boolean(model?.thinking?.supported)],
        ["key", provider.key_required ? Boolean(provider.key_present) : null],
      ].filter(([, value]) => value !== null);
      els.badges.innerHTML = items.map(([name, value]) =>
        `<span class="nxa-badge ${value ? "ok" : "off"}">${esc(name)}: ${value ? "yes" : "no"}</span>`).join("")
        + (provider.error ? `<span class="nxa-badge off">${esc(provider.error)}</span>` : "");
    }
    function fillModels() {
      const provider = providerEntry();
      const models = provider?.models || [];
      const options = [];
      if (params.model && !models.some(m => m.id === params.model)) {
        options.push([params.model, params.model]);
      }
      for (const model of models) options.push([model.id, model.name || model.id]);
      if (!options.length && provider?.default_model) options.push([provider.default_model, provider.default_model]);
      if (!options.length) options.push(["", "No eligible model"]);
      els.model.innerHTML = options.map(([value, label]) =>
        `<option value="${esc(value)}">${esc(label)}</option>`).join("");
      if (params.model && options.some(([value]) => value === params.model)) els.model.value = params.model;
      fillThinking();
      renderBadges();
    }
    function fillProviders() {
      const data = state.providers;
      const providers = data?.providers || [];
      els.provider.innerHTML = providers.map(p =>
        `<option value="${esc(p.id)}">${esc(p.id)}${p.is_default ? " (default)" : ""} · ${esc(p.kind)}</option>`).join("");
      if (!providers.length) {
        els.provider.innerHTML = `<option value="">No provider configured</option>`;
      }
      const desired = params.provider || data?.default_provider || providers[0]?.id || "";
      if (providers.some(p => p.id === desired)) els.provider.value = desired;
      fillModels();
      const profiles = data?.prompt_profiles?.length
        ? data.prompt_profiles
        : [{ id: "text", label: "Text" }, { id: "ideogram46_json", label: "Ideogram 4.6 JSON" }];
      els.profile.innerHTML = profiles.map(p => `<option value="${esc(p.id)}">${esc(p.label || p.id)}</option>`).join("");
      if (profiles.some(p => p.id === params.prompt_profile)) els.profile.value = params.prompt_profile;
      else els.profile.value = profiles[0]?.id || "text";
    }
    function appendReasoning(container, text) {
      if (!text) return null;
      const reason = document.createElement("div");
      reason.className = "nxa-reason";
      const label = document.createElement("div");
      label.className = "nxa-reason-label";
      label.textContent = "Thinking";
      reason.append(label, document.createTextNode(text));
      container.appendChild(reason);
      return reason;
    }
    function renderMessages() {
      els.msgs.innerHTML = "";
      const messages = state.session?.messages || [];
      for (const message of messages) {
        const div = document.createElement("div");
        div.className = `nxa-msg ${message.role === "user" ? "user" : "assistant"}`;
        if (message.role !== "user") appendReasoning(div, message.reasoning || "");
        div.appendChild(document.createTextNode(message.content || ""));
        els.msgs.appendChild(div);
      }
      if (state.turn && (state.turn.status === "running" || state.turn?.status === "stopping")) {
        const live = document.createElement("div");
        live.className = "nxa-msg assistant";
        live.dataset.live = "1";
        const reason = appendReasoning(live, state.turn.reasoning || "");
        live.appendChild(document.createTextNode(state.turn.content || "…"));
        els.msgs.appendChild(live);
        if (reason) reason.scrollTop = reason.scrollHeight;
      }
      els.msgs.scrollTop = els.msgs.scrollHeight;
    }
    function renderSessions() {
      const items = state.sessions || [];
      els.sessions.innerHTML = `<option value="">Sessions (${items.length})…</option>` +
        items.map(item => `<option value="${esc(item.id)}">${esc(item.provider || "?")}/${esc(item.model || "?")} · ${esc((item.preview || "").slice(0, 40))}</option>`).join("");
      if (params.session_id && items.some(item => item.id === params.session_id)) els.sessions.value = params.session_id;
    }
    async function loadSession(id) {
      if (!id) { state.session = null; renderMessages(); return; }
      try {
        state.session = await fetchJSON(`/api/nex_agent/session?id=${encodeURIComponent(id)}`);
        if (state.session.provider && state.providers?.providers?.some(p => p.id === state.session.provider)) {
          els.provider.value = state.session.provider;
          params.model = state.session.model || params.model;
        }
        if (state.session.model) params.model = state.session.model;
        if (state.session.thinking != null && state.session.thinking !== "") params.thinking = state.session.thinking;
        if (state.session.prompt_profile && els.profile.querySelector(`option[value="${CSS.escape(state.session.prompt_profile)}"]`)) {
          els.profile.value = state.session.prompt_profile;
        }
        fillModels();
        renderMessages();
      } catch (error) {
        setStatus(error.message || String(error), true);
      }
    }
    async function refreshTargets(showErrors = false) {
      try {
        const data = await fetchJSON("/api/nex_agent/targets");
        const targets = data.targets || [];
        const previous = els.target.value;
        els.target.innerHTML = `<option value="">Choose a target field…</option>` + targets.map(item => {
          const value = JSON.stringify([item.node_id, item.param]);
          const label = `${item.name} (${item.type}) · ${item.param}`;
          return `<option value="${esc(value)}">${esc(label)}</option>`;
        }).join("");
        if (targets.length && !previous) els.target.selectedIndex = 1;
        else if (targets.some(item => JSON.stringify([item.node_id, item.param]) === previous)) {
          els.target.value = previous;
        }
        els.targetHelp.textContent = targets.length
          ? `${targets.length} champ(s) texte éditable(s) dans l'onglet actif. « Apply to node » écrit la dernière réponse dans le champ sélectionné.`
          : "Aucun champ texte éditable dans l'onglet actif. Ouvre un workflow contenant un nœud texte (ex. Text ou un prompt), active MCP Live, puis clique « Refresh targets ».";
        if (showErrors) {
          setStatus(targets.length
            ? `${targets.length} editable target field(s) in the active tab.`
            : "No editable text field in the active tab.");
        }
      } catch (error) {
        els.target.innerHTML = `<option value="">Targets unavailable</option>`;
        els.targetHelp.textContent = `Cibles indisponibles : ${error.message || error}`;
        if (showErrors) setStatus(error.message || String(error), true);
      }
    }
    function lastAssistantText() {
      const messages = state.session?.messages || [];
      for (let i = messages.length - 1; i >= 0; i -= 1) {
        if (messages[i].role === "assistant" && messages[i].content) return messages[i].content;
      }
      return state.turn?.content || "";
    }
    async function applyToNode() {
      const text = lastAssistantText().trim();
      if (!text) { setStatus("No assistant answer to apply yet.", true); return; }
      if (!els.target.value) { setStatus("Choose a target node field first (Refresh targets).", true); return; }
      let nodeId, param;
      try { [nodeId, param] = JSON.parse(els.target.value); } catch { setStatus("Invalid target.", true); return; }
      setStatus("Applying prompt…");
      try {
        const result = await postJSON("/api/nex_agent/apply", {
          node_id: nodeId, param, text, prompt_profile: els.profile.value,
        });
        setStatus(`Applied to ${result.node_id}.${result.param} (undo available${result.revision ? " · revision " + result.revision.slice(0, 8) : ""}).`);
      } catch (error) {
        setStatus((error.message || String(error)) + " — use Copy prompt as fallback.", true);
      }
    }
    async function copyPrompt() {
      const text = lastAssistantText().trim();
      if (!text) { setStatus("No assistant answer to copy yet.", true); return; }
      try {
        if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(text);
        else {
          const area = document.createElement("textarea");
          area.value = text; document.body.appendChild(area); area.select();
          document.execCommand("copy"); area.remove();
        }
        setStatus("Prompt copied.");
      } catch (error) {
        setStatus("Copy failed: " + (error.message || error), true);
      }
    }
    async function refresh({ reloadSession = true } = {}) {
      setStatus("Loading providers…");
      try {
        const [providers, sessions] = await Promise.all([
          fetchJSON("/api/nex_agent/providers"),
          fetchJSON("/api/nex_agent/sessions"),
        ]);
        state.providers = providers;
        state.sessions = sessions.sessions || [];
        fillProviders();
        renderSessions();
        if (reloadSession && params.session_id) await loadSession(params.session_id);
        else renderMessages();
        setStatus(`Settings: ${providers.settings_path || ""}`);
        refreshTargets(false);
      } catch (error) {
        setStatus(error.message || String(error), true);
      }
    }
    async function poll() {
      if (!state.turn || !document.body.contains(backdrop)) return;
      try {
        const turn = await fetchJSON(`/api/nex_agent/poll?turn_id=${encodeURIComponent(state.turn.turn_id)}`);
        if (!document.body.contains(backdrop)) return;
        state.turn = turn;
        els.stop.disabled = !(turn.status === "running" || turn.status === "stopping");
        els.send.disabled = (turn.status === "running" || turn.status === "stopping");
        renderMessages();
        if (turn.status === "running" || turn.status === "stopping") {
          state.polling = setTimeout(poll, 200);
          return;
        }
        state.polling = null;
        if (turn.status === "error") setStatus(turn.error || "Turn failed.", true);
        else if (turn.status === "stopped") setStatus("Stopped.");
        else setStatus(`Done (${turn.model || ""}${turn.turn_id ? " · " + turn.turn_id : ""}).`);
        if (turn.session_id) {
          params.session_id = turn.session_id;
          context.setParams({ session_id: turn.session_id });
          updateMini();
        }
        const sessions = await fetchJSON("/api/nex_agent/sessions");
        state.sessions = sessions.sessions || [];
        renderSessions();
        await loadSession(turn.session_id || params.session_id);
      } catch (error) {
        state.polling = null;
        els.send.disabled = false;
        els.stop.disabled = true;
        setStatus(error.message || String(error), true);
      }
    }
    async function send() {
      const text = els.input.value.trim();
      if (!text) { setStatus("Write a message first."); return; }
      const provider = els.provider.value;
      const model = els.model.value;
      const thinking = els.thinking.value;
      const profile = els.profile.value;
      if (!provider) { setStatus("Configure providers in data/nex_agent/settings.toml first.", true); return; }
      if (!model) { setStatus("No eligible model selected for this provider.", true); return; }
      setParams({ provider, model, thinking, prompt_profile: profile });
      els.send.disabled = true;
      els.stop.disabled = false;
      setStatus("Sending…");
      try {
        const started = await postJSON("/api/nex_agent/chat", {
          session_id: params.session_id || null,
          provider, model, thinking: thinking || null, prompt_profile: profile, message: text,
        });
        if (!document.body.contains(backdrop)) return;
        if (started.session_id && started.session_id !== params.session_id) {
          params.session_id = started.session_id;
          context.setParams({ session_id: started.session_id });
          updateMini();
        }
        els.input.value = "";
        state.turn = {
          turn_id: started.turn_id, session_id: started.session_id,
          status: "running", content: "", reasoning: "",
        };
        // Ensure the user message is shown immediately.
        state.session = state.session || { id: started.session_id, messages: [] };
        state.session.messages = (state.session.messages || []).concat([
          { role: "user", content: text },
        ]);
        renderMessages();
        stopPolling();
        state.polling = setTimeout(poll, 120);
      } catch (error) {
        els.send.disabled = false;
        els.stop.disabled = true;
        setStatus(error.message || String(error), true);
      }
    }
    async function stop() {
      if (!state.turn?.turn_id) return;
      els.stop.disabled = true;
      try {
        await postJSON("/api/nex_agent/stop", { turn_id: state.turn.turn_id });
        setStatus("Stopping…");
      } catch (error) {
        setStatus(error.message || String(error), true);
        els.stop.disabled = false;
      }
    }
    async function newSession() {
      stopPolling();
      state.turn = null;
      const provider = els.provider.value;
      const model = els.model.value;
      const thinking = els.thinking.value;
      const profile = els.profile.value;
      try {
        const record = await postJSON("/api/nex_agent/session/new", {
          provider, model, thinking, prompt_profile: profile,
        });
        params.session_id = record.id;
        context.setParams({ session_id: record.id, provider, model, thinking, prompt_profile: profile });
        state.session = record;
        renderMessages();
        const sessions = await fetchJSON("/api/nex_agent/sessions");
        state.sessions = sessions.sessions || [];
        renderSessions();
        setStatus("New session started.");
        updateMini();
      } catch (error) {
        setStatus(error.message || String(error), true);
      }
    }
    async function deleteSession() {
      if (!params.session_id) return;
      if (!window.confirm("Delete this session?")) return;
      stopPolling();
      try {
        await postJSON("/api/nex_agent/session/delete", { session_id: params.session_id });
        params.session_id = "";
        context.setParams({ session_id: "" });
        state.session = null;
        state.turn = null;
        renderMessages();
        const sessions = await fetchJSON("/api/nex_agent/sessions");
        state.sessions = sessions.sessions || [];
        renderSessions();
        setStatus("Session deleted.");
        updateMini();
      } catch (error) {
        setStatus(error.message || String(error), true);
      }
    }
    async function releaseLocal() {
      setStatus("Releasing local models…");
      try {
        const result = await postJSON("/api/nex_agent/release", {});
        const unloaded = (result.release_ollama || []).join(", ") || "none";
        const stopped = (result.stopped_servers || []).join(", ") || "none";
        setStatus(`Ollama unloaded: ${unloaded} · servers stopped: ${stopped}`);
      } catch (error) {
        setStatus(error.message || String(error), true);
      }
    }
    function close() {
      backdrop.style.display = "none";
    }

    els.provider.addEventListener("change", () => {
      params.provider = els.provider.value;
      params.model = "";
      fillModels();
      context.setParams({ provider: params.provider, model: "" });
      updateMini();
    });
    els.model.addEventListener("change", () => {
      params.model = els.model.value;
      fillThinking();
      renderBadges();
      context.setParams({ model: params.model });
      updateMini();
    });
    els.thinking.addEventListener("change", () => {
      params.thinking = els.thinking.value;
      context.setParams({ thinking: params.thinking });
    });
    els.profile.addEventListener("change", () => {
      params.prompt_profile = els.profile.value;
      context.setParams({ prompt_profile: params.prompt_profile });
    });
    els.sessions.addEventListener("change", async () => {
      const id = els.sessions.value;
      if (!id) return;
      stopPolling();
      state.turn = null;
      params.session_id = id;
      context.setParams({ session_id: id });
      updateMini();
      await loadSession(id);
      setStatus(`Loaded session ${id}.`);
    });
    els.send.addEventListener("click", send);
    els.stop.addEventListener("click", stop);
    els.newBtn.addEventListener("click", newSession);
    els.deleteBtn.addEventListener("click", deleteSession);
    els.refreshBtn.addEventListener("click", () => refresh({ reloadSession: false }));
    els.releaseBtn.addEventListener("click", releaseLocal);
    els.apply.addEventListener("click", applyToNode);
    els.copy.addEventListener("click", copyPrompt);
    els.targetsRefresh.addEventListener("click", () => refreshTargets(true));
    els.closeBtn.addEventListener("click", close);
    backdrop.addEventListener("mousedown", event => { if (event.target === backdrop) close(); });
    els.input.addEventListener("keydown", event => {
      if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        send();
      }
    });

    modal.refresh = refresh;
    refresh();
    if (state.session) renderMessages();
  }

  openBtn.addEventListener("click", openApp);
  const existingModal = MODALS.get(nodeId);
  if (existingModal && document.body.contains(existingModal.backdrop)) existingModal.show();

  // The modal lives in document.body and survives canvas redraws: do not stop
  // its polling here, otherwise a param commit during Send freezes the turn.
  context.onDispose(() => { disposed = true; });
  updateMini();
  // Expose a tiny test hook for manual/automated checks without touching the core.
  if (typeof window !== "undefined") {
    window.nexAgent = { nodeId, open: openApp };
  }
  void esc;
}
