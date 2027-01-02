// Prompt atelier (PRD-040 T02): extracted from nex_agent/index.js.
// Owns the legacy Prompt pane, sessions, image attachments, validation and
// compaction; modal shell/config remains in index.js via the api callbacks.
import { currentRender, uploadRenderAsset } from "../../shared/render-source.js";
import { setActiveSession } from "../shared/session-state.js";
import { renderAssistantMarkdown } from "../shared/markdown.js";
import { createThinkingAccordion, updateThinkingAccordion } from "../shared/thinking.js";
import {
  displaySegments, hasExplicitSegments, segmentThinkingKey, lastContentIndex, reconcileSegmentNodes,
} from "../shared/segments.js";
import { contextStatsLine } from "../shared/context-stats.js";
import { compactionMarkerText, parseCompactCommand } from "../shared/compaction.js";
import { iconSvg } from "../../shared/icons.js";
import {
  esc, formatDuration as sharedFormatDuration, statsLine as sharedStatsLine, FR_STATS_LABELS,
} from "../shared/format.js";

const PROMPT_PANE_HTML = `        <div class="nxa-pane-toolbar">
          <button type="button" class="nxa-btn nxa-new">New session</button>
          <select class="nxa-btn nxa-sessions" aria-label="Saved sessions"><option value="">Sessions…</option></select>
          <button type="button" class="nxa-btn nxa-delete-session" title="Delete current session">Delete</button>
          <label class="nxa-field nxa-prompt-profile">Prompt profile <select class="nxa-profile"></select></label>
        </div>
        <details class="nxa-inputs">
          <summary class="nxa-inputs-summary">Prompt à améliorer &amp; instructions <span class="nxa-inputs-count"></span></summary>
        <div class="nxa-inputs-body">
          <label class="nxa-field">
            <span class="nxa-field-label">Prompt à améliorer <em class="nxa-linked nxa-source-linked" hidden>connecté au graphe</em></span>
            <textarea class="nxa-source-prompt" rows="2" placeholder="Prompt de départ à améliorer (optionnel)…"></textarea>
          </label>
          <label class="nxa-field">
            <span class="nxa-field-label">Instructions <em class="nxa-linked nxa-instructions-linked" hidden>connecté au graphe</em></span>
            <textarea class="nxa-instructions" rows="2" placeholder="Instructions spécifiques ajoutées au prompt système (optionnel)…"></textarea>
          </label>
        </div>
      </details>
      <div class="nxa-badges nxa-badges"></div>
      <div class="nxa-model-warning" hidden role="alert"></div>
      <div class="nxa-vision-warning" hidden role="alert"></div>
      <div class="nxa-msgs-wrap">
        <div class="nxa-msgs nxa-msgs"></div>
        <button type="button" class="nxa-jump-bottom" aria-label="Rejoindre le dernier message" hidden>↓ Rejoindre le dernier message</button>
      </div>
      <pre class="nxa-validation-errors" hidden></pre>
      <div class="nxa-compose">
        <div class="nxa-compose-main">
          <textarea class="nxa-input" rows="3" placeholder="Ask nexAgent… (Ctrl+Enter to send)"></textarea>
          <div class="nxa-attachments">
            <button type="button" class="nxa-btn nxa-add-image" title="Ajouter une image (PNG, JPEG, WebP)">+ Ajouter une image</button>
            <button type="button" class="nxa-btn nxa-add-render" title="Aucune preview image disponible — lancez le workflow">+ Ajouter la preview</button>
            <input type="file" class="nxa-file-input" accept="image/png,image/jpeg,image/webp" multiple>
            <span class="nxa-muted nxa-attachments-count"></span>
            <div class="nxa-attachment-list" style="display:contents"></div>
          </div>
        </div>
        <div class="nxa-row">
          <button type="button" class="nxa-btn primary nxa-action" title="Envoyer (Ctrl+Entrée)" aria-label="Envoyer"></button>
        </div>
      </div>
        <div class="nxa-status nxa-status" role="status"></div>
`;

export function mountPromptAtelier(container, api = {}) {
  const { state } = api;
  const elements = {};
  container.innerHTML = PROMPT_PANE_HTML;
  const selectors = {
  "profile": ".nxa-profile",
  "sourcePrompt": ".nxa-source-prompt",
  "instructions": ".nxa-instructions",
  "sourceLinked": ".nxa-source-linked",
  "instructionsLinked": ".nxa-instructions-linked",
  "inputsCount": ".nxa-inputs-count",
  "badges": ".nxa-badges",
  "modelWarning": ".nxa-model-warning",
  "visionWarning": ".nxa-vision-warning",
  "compose": ".nxa-compose",
  "attachmentList": ".nxa-attachment-list",
  "attachmentsCount": ".nxa-attachments-count",
  "addImage": ".nxa-add-image",
  "addRender": ".nxa-add-render",
  "fileInput": ".nxa-file-input",
  "msgs": ".nxa-msgs",
  "jumpBottom": ".nxa-jump-bottom",
  "input": ".nxa-input",
  "action": ".nxa-action",
  "iconSend": ".nxa-icon-send",
  "iconStop": ".nxa-icon-stop",
  "errors": ".nxa-validation-errors",
  "sessions": ".nxa-sessions",
  "newBtn": ".nxa-new",
  "deleteBtn": ".nxa-delete-session"
};
  for (const [key, selector] of Object.entries(selectors)) {
    elements[key] = container.querySelector(selector);
  }
  const action = elements.action;
  const sendIcon = iconSvg("send", { className: "nxa-icon nxa-icon-send" });
  const stopIcon = iconSvg("stop", { className: "nxa-icon nxa-icon-stop" });
  stopIcon.setAttribute("hidden", "");
  action?.append(sendIcon, stopIcon);

  async function resolveInputs(state) {
    const fields = ["source_prompt", "instructions"];
    let resolved = {};
    let error = "";
    try {
      if (typeof state.context.resolveParams === "function") {
        resolved = await state.context.resolveParams(fields) || {};
      }
    } catch (caught) {
      error = caught?.message || String(caught);
      resolved = {};
    }
    state.inputError = error;
    for (const key of fields) {
      const connected = Boolean(state.context.isConnected?.(key));
      state.linked[key] = connected;
      const value = connected
        ? (error ? "" : (resolved[key] ?? state.params[key] ?? ""))
        : (state.params[key] ?? state.inputValues?.[key] ?? "");
      state.inputValues[key] = String(value ?? "");
    }
    syncInputFields(state);
    return error;
  }

  function syncInputFields(state) {
    const els = elements;
    if (!els) return;
    const map = {
      source_prompt: [els.sourcePrompt, els.sourceLinked],
      instructions: [els.instructions, els.instructionsLinked],
    };
    for (const [key, [field, badge]] of Object.entries(map)) {
      if (document.activeElement !== field) field.value = state.inputValues?.[key] ?? state.params[key] ?? "";
      const linked = Boolean(state.linked?.[key]);
      field.disabled = linked;
      badge.hidden = !linked;
      const failed = Boolean(linked && state.inputError);
      badge.textContent = failed ? "connecté — résolution impossible" : "connecté au graphe";
      field.title = failed ? state.inputError : "";
    }
    const active = [];
    if (state.linked?.source_prompt) active.push("prompt lié");
    else if (String(state.inputValues?.source_prompt ?? state.params.source_prompt ?? "").trim()) active.push("prompt");
    if (state.linked?.instructions) active.push("instructions liées");
    else if (String(state.inputValues?.instructions ?? state.params.instructions ?? "").trim()) active.push("instructions");
    if (els.inputsCount) els.inputsCount.textContent = active.length ? `(${active.join(", ")})` : "";
  }

  function bindInputField(state, field, key) {
    let timer = null;
    field.addEventListener("input", () => {
      state.inputValues[key] = field.value;
      syncInputFields(state);
      if (state.linked?.[key]) return;
      clearTimeout(timer);
      timer = setTimeout(() => api.setParams({ [key]: field.value }), 250);
    });
  }

  function renderAttachments(state) {
    const els = elements;
    if (!els?.attachmentList) return;
    els.attachmentList.innerHTML = "";
    for (const [index, item] of state.attachments.entries()) {
      const chip = document.createElement("span");
      chip.className = "nxa-attachment";
      const img = document.createElement("img");
      img.src = `/api/assets/${encodeURIComponent(item.asset)}/preview`;
      img.alt = item.label || "Image jointe";
      const name = document.createElement("span");
      name.className = "nxa-attachment-name";
      name.textContent = item.label || "Image";
      name.title = item.label || item.asset;
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "nxa-attachment-remove";
      remove.textContent = "×";
      remove.title = "Retirer l'image";
      remove.setAttribute("aria-label", `Retirer ${item.label || "l'image"}`);
      remove.addEventListener("click", () => {
        if (state.uploading || state.validating) return;
        state.attachments.splice(index, 1);
        renderAttachments(state);
        api.syncControls();
      });
      chip.append(img, name, remove);
      els.attachmentList.appendChild(chip);
    }
    if (els.attachmentsCount) {
      els.attachmentsCount.textContent = state.attachments.length ? `${state.attachments.length}/4` : "";
    }
  }

  async function uploadFiles(state, files) {
    if (state.uploading) return;
    const list = Array.from(files || []);
    if (!list.length) return;
    if (!api.modelSupportsVision()) {
      api.setStatus("Ce modèle ne prend pas en charge les images (vision).", true);
      return;
    }
    const remaining = 4 - state.attachments.length;
    if (remaining <= 0) {
      api.setStatus("Maximum 4 images par message.", true);
      return;
    }
    if (list.length > remaining) {
      api.setStatus(`Maximum 4 images par message (${remaining} place(s) restante(s)).`, true);
      return;
    }
    state.uploading = true;
    api.syncControls();
    let imported = 0;
    try {
      for (const file of list) {
        api.setStatus(`Import de ${file.name || "l'image"}…`);
        const data = await fetchJSON("/api/assets", {
          method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file,
        });
        if (!data.asset) throw new Error("Import failed.");
        state.attachments.push({
          asset: data.asset, label: file.name || "image",
          width: data.width || 0, height: data.height || 0,
        });
        imported += 1;
        renderAttachments(state);
        api.syncControls();
      }
      if (imported) api.setStatus(`${imported} image(s) ajoutée(s).`);
    } catch (error) {
      api.setStatus(error.message || String(error), true);
    } finally {
      state.uploading = false;
      const els = elements;
      if (els?.fileInput) els.fileInput.value = "";
      api.syncControls();
    }
  }

  async function addRenderAttachment(state) {
    if (state.uploading || state.validating) return;
    if (!api.modelSupportsVision()) {
      api.setStatus("Ce modèle ne prend pas en charge les images (vision).", true);
      return;
    }
    if (state.attachments.length >= 4) {
      api.setStatus("Maximum 4 images par message.", true);
      return;
    }
    const render = currentRender(state.context);
    if (!render) {
      api.setStatus("Aucune preview image disponible — lancez le workflow.", true);
      api.syncControls();
      return;
    }
    state.uploading = true;
    api.syncControls();
    try {
      api.setStatus("Ajout de la preview…");
      const data = await uploadRenderAsset(render);
      if (state.attachments.some(item => item.asset === data.asset)) {
        api.setStatus("Cette preview est déjà jointe.");
        return;
      }
      state.attachments.push({
        asset: data.asset, label: nextPreviewLabel(state),
        width: data.width || 0, height: data.height || 0,
      });
      renderAttachments(state);
      api.setStatus("Preview ajoutée aux pièces jointes.");
    } catch (error) {
      api.setStatus(error.message || String(error), true);
    } finally {
      state.uploading = false;
      api.syncControls();
    }
  }

  function nextPreviewLabel(state) {
    const labels = new Set(state.attachments.map(item => item.label));
    if (!labels.has("preview.png")) return "preview.png";
    let index = 2;
    while (labels.has(`preview-${index}.png`)) index += 1;
    return `preview-${index}.png`;
  }

  function startRenderPolling(state) {
    if (state.renderTimer) clearInterval(state.renderTimer);
    state.renderTimer = setInterval(() => {
      if (!state.isOpen) { stopRenderPolling(state); return; }
      api.syncControls();
    }, 700);
  }

  function stopRenderPolling(state) {
    if (state.renderTimer) {
      clearInterval(state.renderTimer);
      state.renderTimer = null;
    }
  }

  function appendThinking(container, state, key, text) {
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

  function formatDuration(seconds) {
    return sharedFormatDuration(seconds);
  }

  function statsLine(stats) {
    return sharedStatsLine(stats, {
      ...FR_STATS_LABELS,
      contextLine: contextStatsLine,
    });
  }

  function autoGrowInput(state) {
    const el = elements?.input;
    if (!el) return;
    const styles = getComputedStyle(el);
    const min = parseFloat(styles.minHeight) || 0;
    const max = parseFloat(styles.maxHeight) || 0;
    el.style.height = "auto";
    const borders = el.offsetHeight - el.clientHeight;
    const desired = Math.max(min, Math.min(max, el.scrollHeight + borders));
    el.style.height = `${desired}px`;
    el.style.overflowY = el.scrollHeight + borders > max ? "auto" : "hidden";
  }

  async function copyRawResponse(content) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(content);
        return true;
      }
    } catch {}
    const area = document.createElement("textarea");
    area.value = content;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch {}
    area.remove();
    return ok;
  }

  function historySignature(state) {
    const messages = state.session?.messages || [];
    const compactions = state.session?.compactions || [];
    return [
      state.session?.id || "",
      messages.length,
      ...messages.map(message => [
        message?.role || "", String(message?.content || "").length,
        String(message?.reasoning || "").length,
        Array.isArray(message?.segments) ? message.segments.length : 0,
        Array.isArray(message?.attachments) ? message.attachments.length : 0,
        message?.stats ? 1 : 0,
      ].join(":")),
      ...compactions.map(compaction => [
        "cmp", compaction?.id || "", Number(compaction?.tokens_before || 0),
        Number(compaction?.tokens_after_est || 0), Number(compaction?.display_index || 0),
      ].join(":")),
    ].join("|");
  }

  function appendCompactionMarker(container, compaction) {
    const line = compactionMarkerText(compaction);
    if (!line) return;
    const marker = document.createElement("div");
    marker.className = "nxa-compaction-marker";
    marker.dataset.compactionId = String(compaction?.id || "");
    marker.textContent = line;
    container.appendChild(marker);
  }

  function appendPromptFooter(container, state, raw, buttonsDisabled) {
    const footer = document.createElement("div");
    footer.className = "nxa-msg-footer";
    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "nxa-msg-btn nxa-copy";
    copyBtn.textContent = "Copier";
    copyBtn.title = "Copier la réponse brute du LLM";
    copyBtn.disabled = buttonsDisabled;
    copyBtn.addEventListener("click", async () => {
      const ok = await copyRawResponse(raw);
      api.setStatus(ok ? "Réponse copiée." : "Copie impossible.", !ok);
    });
    const useBtn = document.createElement("button");
    useBtn.type = "button";
    useBtn.className = "nxa-msg-btn nxa-use";
    useBtn.textContent = "Utiliser";
    useBtn.title = "Valider cette réponse et l'écrire dans le nœud";
    useBtn.disabled = buttonsDisabled;
    useBtn.addEventListener("click", () => validatePrompt(state, raw));
    footer.append(copyBtn, useBtn);
    container.appendChild(footer);
    return footer;
  }

  function appendMessageNode(state, message, buttonsDisabled, index = 0) {
    const div = document.createElement("div");
    div.className = `nxa-msg ${message.role === "user" ? "user" : "assistant"}`;
    if (message.role === "user") {
      div.appendChild(document.createTextNode(message.content || ""));
    } else {
      const profile = message.prompt_profile || state.session?.prompt_profile || "text";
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
          appendThinking(timeline, state,
            segmentThinkingKey(baseKey, segmentIndex, explicit), segment.text);
          return;
        }
        const contentDiv = document.createElement("div");
        contentDiv.className = "nxa-content-segment";
        contentDiv.dataset.segmentType = "content";
        const md = document.createElement("div");
        md.className = "nxa-md";
        renderAssistantMarkdown(md, segment.text, { final: true, profile });
        contentDiv.appendChild(md);
        if (segmentIndex === lastContent) {
          if (message.stats) {
            const stats = document.createElement("div");
            stats.className = "nxa-stats";
            stats.textContent = statsLine(message.stats);
            contentDiv.appendChild(stats);
          }
          appendPromptFooter(contentDiv, state, message.content || "", buttonsDisabled);
        }
        timeline.appendChild(contentDiv);
      });
      div.appendChild(timeline);
    }
    if (message.role === "user" && Array.isArray(message.attachments) && message.attachments.length) {
      const attachments = document.createElement("div");
      attachments.className = "nxa-msg-attachments";
      for (const item of message.attachments) {
        if (!item?.asset) continue;
        const link = document.createElement("a");
        link.href = `/api/assets/${encodeURIComponent(item.asset)}/image`;
        link.target = "_blank";
        link.rel = "noopener";
        const img = document.createElement("img");
        img.src = `/api/assets/${encodeURIComponent(item.asset)}/preview`;
        img.alt = item.label || "Image jointe";
        img.title = item.label || item.asset;
        link.appendChild(img);
        attachments.appendChild(link);
      }
      div.appendChild(attachments);
    }
    return div;
  }

  function clearLiveMessage(state) {
    if (state.liveEl?.parentNode) state.liveEl.remove();
    state.liveEl = null;
    state.liveTurnId = "";
    state.liveTimeline = null;
    state.liveSegmentNodes = [];
  }

  function renderMessages(state) {
    const els = elements;
    const scrollSnapshot = state.scroll?.capture() || null;
    const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
    const buttonsDisabled = Boolean(turnBusy || state.starting || state.validating);
    const signature = historySignature(state);
    if (signature !== state.historySig) {
      els.msgs.replaceChildren();
      clearLiveMessage(state);
      const history = state.session?.messages || [];
      const compactions = state.session?.compactions || [];
      let ordinal = 0;
      for (let index = 0; index < history.length; index += 1) {
        const message = history[index];
        if (message?.role === "tool") continue;
        for (const compaction of compactions) {
          if (Number(compaction?.display_index ?? 0) === ordinal) {
            appendCompactionMarker(els.msgs, compaction);
          }
        }
        ordinal += 1;
        els.msgs.appendChild(appendMessageNode(state, message, buttonsDisabled, index));
      }
      for (const compaction of compactions) {
        if (Number(compaction?.display_index ?? 0) >= ordinal) {
          appendCompactionMarker(els.msgs, compaction);
        }
      }
      state.historySig = signature;
    }
    if (turnBusy) {
      const content = state.turn.content || "…";
      const segments = displaySegments(state.turn, { fallbackContent: content });
      const turnId = state.turn.turn_id || "";
      if (!state.liveEl || state.liveTurnId !== turnId || !state.liveTimeline) {
        if (state.liveEl?.parentNode) state.liveEl.remove();
        state.liveEl = document.createElement("div");
        state.liveEl.className = "nxa-msg assistant";
        state.liveEl.dataset.live = "1";
        const timeline = document.createElement("div");
        timeline.className = "nxa-segments";
        state.liveEl.appendChild(timeline);
        state.liveTimeline = timeline;
        state.liveSegmentNodes = [];
        state.liveTurnId = turnId;
      }
      const timeline = state.liveTimeline;
      const explicit = hasExplicitSegments(state.turn);
      const baseKey = `live:${turnId}`;
      const profile = state.session?.prompt_profile || "text";
      state.liveSegmentNodes = reconcileSegmentNodes(state.liveSegmentNodes, segments, {
        create(segment, segmentIndex) {
          if (segment.type === "reasoning") {
            const details = appendThinking(timeline, state,
              segmentThinkingKey(baseKey, segmentIndex, explicit), segment.text);
            return { type: "reasoning", el: details, text: segment.text };
          }
          const contentDiv = document.createElement("div");
          contentDiv.className = "nxa-content-segment";
          contentDiv.dataset.segmentType = "content";
          const md = document.createElement("div");
          md.className = "nxa-md";
          renderAssistantMarkdown(md, segment.text, { final: false, profile });
          contentDiv.appendChild(md);
          timeline.appendChild(contentDiv);
          return { type: "content", el: contentDiv, md, text: segment.text, statsEl: null };
        },
        update(entry, segment) {
          if (entry.text === segment.text) return;
          entry.text = segment.text;
          if (segment.type === "reasoning") updateThinkingAccordion(entry.el, segment.text);
          else renderAssistantMarkdown(entry.md, segment.text, { final: false, profile });
        },
      });
      const lastLiveContent = lastContentIndex(segments);
      for (let segmentIndex = 0; segmentIndex < state.liveSegmentNodes.length; segmentIndex += 1) {
        const entry = state.liveSegmentNodes[segmentIndex];
        if (entry.type !== "content") continue;
        const keepStats = segmentIndex === lastLiveContent && state.turn.stats;
        if (keepStats) {
          const line = statsLine(state.turn.stats);
          if (!entry.statsEl && line) {
            entry.statsEl = document.createElement("div");
            entry.statsEl.className = "nxa-stats";
            entry.el.appendChild(entry.statsEl);
          }
          if (entry.statsEl && entry.statsEl.textContent !== line) entry.statsEl.textContent = line;
          if (entry.statsEl && !line) { entry.statsEl.remove(); entry.statsEl = null; }
        } else if (entry.statsEl) {
          entry.statsEl.remove();
          entry.statsEl = null;
        }
      }
      if (state.liveEl.parentNode !== els.msgs) els.msgs.appendChild(state.liveEl);
    } else if (state.liveEl || state.liveTurnId) {
      clearLiveMessage(state);
    }
    if (state.scroll) state.scroll.afterRender(scrollSnapshot);
    else els.msgs.scrollTop = els.msgs.scrollHeight;
  }

  function renderSessions(state) {
    const els = elements;
    const items = state.sessions || [];
    els.sessions.innerHTML = `<option value="">Sessions (${items.length})…</option>` +
      items.map(item => `<option value="${esc(item.id)}">${esc(item.provider || "?")}/${esc(item.model || "?")} · ${esc((item.preview || "").slice(0, 40))}</option>`).join("");
    if (state.sessionId && items.some(item => item.id === state.sessionId)) {
      els.sessions.value = state.sessionId;
    }
  }

  async function refreshSessions(state) {
    const sessions = await fetchJSON("/api/nex_agent/prompt/sessions");
    state.sessions = sessions.sessions || [];
    renderSessions(state);
    return state.sessions;
  }

  async function loadSession(state, id) {
    if (!id) {
      if (state.scrollSession) {
        state.scroll?.reset();
        state.scrollSession = "";
      }
      state.session = null;
      renderMessages(state);
      if (state.activeAtelier === "prompt") api.paintConfigFromActive();
      api.syncControls();
      return;
    }
    const els = elements;
    if (state.scrollSession !== id) {
      state.scroll?.reset();
      state.scrollSession = id;
    }
    try {
      state.session = await fetchJSON(`/api/nex_agent/prompt/session?id=${encodeURIComponent(id)}`);
      if (state.sessionId !== id) {
        state.sessionId = id;
        setActiveSession(state.nodeId, "prompt", id);
      }
      if (state.activeAtelier === "prompt") api.paintConfigFromActive();
      else api.updateMini();
      renderMessages(state);
      api.syncControls();
    } catch (error) {
      state.session = null;
      if (state.sessionId === id) {
        state.sessionId = "";
        setActiveSession(state.nodeId, "prompt", "");
      }
      if (state.activeAtelier === "prompt") api.paintConfigFromActive();
      renderMessages(state);
      api.syncControls();
      api.setStatus(error.message || String(error), true);
    }
  }

  async function pollTurn(state) {
    if (!state.turn || !state.modal || !document.body.contains(state.modal.backdrop)) return;
    try {
      const turn = await fetchJSON(`/api/nex_agent/prompt/poll?turn_id=${encodeURIComponent(state.turn.turn_id)}`);
      state.pollErrors = 0;
      const busy = turn.status === "running" || turn.status === "stopping";
      if (busy) {
        state.turn = turn;
        api.syncControls();
        renderMessages(state);
        api.setBusyStatus();
        state.polling = setTimeout(() => pollTurn(state), 200);
        return;
      }
      state.polling = null;
      state.turn = null;
      api.syncControls();
      renderMessages(state);
      if (turn.status === "error") api.setStatus(turn.error || "Turn failed.", true);
      else if (turn.status === "stopped") api.setStatus("Stopped.");
      else api.setStatus(`Done (${turn.model || ""}).`);
      if (turn.session_id && turn.session_id !== state.sessionId) {
        state.sessionId = turn.session_id;
        setActiveSession(state.nodeId, "prompt", turn.session_id);
      }
      await refreshSessions(state).catch(() => {});
      await loadSession(state, turn.session_id || state.sessionId);
    } catch (error) {
      if (!state.turn) {
        state.polling = null;
        api.syncControls();
        api.setStatus(error.message || String(error), true);
        return;
      }
      state.pollErrors += 1;
      if (state.pollErrors <= 2) {
        state.polling = setTimeout(() => pollTurn(state), 500);
        api.setStatus("Reconnexion…", true, true);
        return;
      }
      state.pollErrors = 0;
      state.polling = null;
      state.turn = null;
      renderMessages(state);
      api.syncControls();
      api.setStatus(error.message || String(error), true);
    }
  }

  async function runCompact(state, instructions) {
    if (state.compacting) return;
    const els = elements;
    if (!els) return;
    if (!state.sessionId) {
      api.setStatus("Aucune session de chat.", true);
      return;
    }
    state.compacting = true;
    api.syncControls();
    api.setStatus("Compactage du contexte…", false, true);
    try {
      const result = await postJSON("/api/nex_agent/prompt/compact", {
        session_id: state.sessionId,
        instructions: instructions || "",
      });
      els.input.value = "";
      autoGrowInput(state);
      await loadSession(state, state.sessionId);
      api.setStatus(
        `Contexte compacté : ${result.tokens_before} → ${result.tokens_after_est} tokens (≈ −${result.reduction} %)`);
    } catch (error) {
      api.setStatus(error.message || String(error), true);
    } finally {
      state.compacting = false;
      api.syncControls();
    }
  }

  async function ensurePromptSession(state) {
    if (state.sessionId) {
      if (!state.session) await loadSession(state, state.sessionId);
      if (state.session) return state.session;
    }
    const config = api.readConfig();
    if (!config.provider) throw new Error("Configure providers in data/nex_agent/settings.toml first.");
    if (!config.model) throw new Error("No eligible model selected for this provider.");
    const modelBlock = api.modelBlockReason();
    if (modelBlock) throw new Error(modelBlock);
    const record = await postJSON("/api/nex_agent/prompt/session/new", {
      provider: config.provider,
      model: config.model,
      thinking: config.thinking || "",
      prompt_profile: config.prompt_profile || api.defaultProfileId(),
    });
    state.session = record;
    state.sessionId = record.id;
    setActiveSession(state.nodeId, "prompt", record.id);
    api.paintConfigFromActive();
    await refreshSessions(state).catch(() => {});
    return record;
  }

  async function sendMessage(state) {
    const els = elements;
    const text = els.input.value.trim();
    if (!text) { api.setStatus("Write a message first."); return; }
    const compactCommand = parseCompactCommand(text);
    if (compactCommand) {
      await runCompact(state, compactCommand.instructions);
      return;
    }
    const config = api.readConfig();
    if (!state.sessionId) {
      if (!config.provider) { api.setStatus("Configure providers in data/nex_agent/settings.toml first.", true); return; }
      if (!config.model) { api.setStatus("No eligible model selected for this provider.", true); return; }
    }
    const modelBlock = api.modelBlockReason();
    if (modelBlock) { api.setStatus(modelBlock, true); return; }
    await resolveInputs(state);
    if (state.inputError) {
      api.setStatus(`Entrées liées non résolues : ${state.inputError}`, true);
      return;
    }
    api.syncControls();
    if (state.visionBlocked) {
      api.setStatus("Ce modèle ne prend pas en charge les images (vision) : retirez les nouvelles images jointes (les images historiques utilisent un placeholder).", true);
      return;
    }
    const sourcePrompt = state.inputValues?.source_prompt ?? state.params.source_prompt ?? "";
    const instructions = state.inputValues?.instructions ?? state.params.instructions ?? "";
    const attachmentPayload = state.attachments.map(item => ({ asset: item.asset, label: item.label || "" }));
    state.starting = true;
    api.syncControls();
    api.setValidationErrors("");
    api.setStatus("Sending…", false, true);
    try {
      const session = await ensurePromptSession(state);
      const started = await postJSON("/api/nex_agent/prompt/chat", {
        session_id: session.id,
        source_prompt: sourcePrompt, instructions, message: text,
        attachments: attachmentPayload,
      });
      if (started.session_id && started.session_id !== state.sessionId) {
        state.sessionId = started.session_id;
        setActiveSession(state.nodeId, "prompt", started.session_id);
      }
      els.input.value = "";
      autoGrowInput(state);
      const optimisticAttachments = state.attachments.map(item => ({ ...item }));
      state.attachments = [];
      renderAttachments(state);
      state.starting = false;
      state.turn = {
        turn_id: started.turn_id, session_id: started.session_id,
        status: "running", phase: "loading", content: "", reasoning: "",
      };
      state.scroll?.reset();
      if (started.session_id) state.scrollSession = started.session_id;
      api.syncControls();
      state.session = state.session || { id: started.session_id, messages: [] };
      state.session.messages = (state.session.messages || []).concat([
        { role: "user", content: text, attachments: optimisticAttachments },
      ]);
      renderMessages(state);
      api.syncControls();
      api.setBusyStatus();
      if (state.polling) { clearTimeout(state.polling); state.polling = null; }
      state.polling = setTimeout(() => pollTurn(state), 120);
    } catch (error) {
      state.starting = false;
      api.syncControls();
      api.setStatus(error.message || String(error), true);
    }
  }

  async function stopTurn(state) {
    if (!state.turn?.turn_id) return;
    const turnId = state.turn.turn_id;
    const previous = state.turn.status;
    state.turn = { ...state.turn, status: "stopping" };
    api.syncControls();
    api.setStatus("Stopping…", false, true);
    try {
      const result = await postJSON("/api/nex_agent/prompt/stop", { turn_id: turnId });
      if (result && typeof result === "object" && result.status && state.turn?.turn_id === turnId) {
        state.turn = { ...state.turn, ...result };
      }
      const busy = Boolean(state.turn && ["running", "stopping"].includes(state.turn.status));
      if (busy) {
        if (!state.polling) state.polling = setTimeout(() => pollTurn(state), 120);
        api.syncControls();
        renderMessages(state);
        return;
      }
      state.polling = null;
      const stopped = state.turn;
      state.turn = null;
      api.syncControls();
      renderMessages(state);
      api.setStatus("Stopped.");
      if (stopped?.session_id) {
        if (state.sessionId !== stopped.session_id) {
          state.sessionId = stopped.session_id;
          setActiveSession(state.nodeId, "prompt", stopped.session_id);
        }
        await loadSession(state, stopped.session_id);
      }
    } catch (error) {
      if (state.turn?.turn_id === turnId) state.turn = { ...state.turn, status: previous };
      api.syncControls();
      renderMessages(state);
      if (!state.polling) state.polling = setTimeout(() => pollTurn(state), 200);
      api.setStatus(error.message || String(error), true);
    }
  }

  async function validatePrompt(state, content) {
    if (state.validating) return;
    const els = elements;
    const text = typeof content === "string" ? content : "";
    if (!text || !text.trim()) { api.setStatus("Aucune réponse assistant à valider.", true); return; }
    if (!state.sessionId) { api.setStatus("Aucune session de chat.", true); return; }
    const profile = state.session?.prompt_profile || els.profile.value;
    await resolveInputs(state);
    if (state.inputError) {
      api.setStatus(`Entrées liées non résolues : ${state.inputError}`, true);
      return;
    }
    const sourcePrompt = state.inputValues?.source_prompt ?? state.params.source_prompt ?? "";
    const instructions = state.inputValues?.instructions ?? state.params.instructions ?? "";
    state.validating = true;
    api.syncControls();
    api.setValidationErrors("");
    api.showBusy(profile);
    api.setStatus(profile === "ideogram46_json"
      ? "Validation puis reformatage LLM éventuel…" : "Validation…");
    try {
      const result = await postJSON("/api/nex_agent/finalize", {
        session_id: state.sessionId, text, prompt_profile: profile,
        source_prompt: sourcePrompt, instructions,
      });
      if (!result.ok) {
        api.setValidationErrors(result.errors || "Validation failed.");
        const note = result.repair_error
          ? `Reformatage impossible : ${result.repair_error}`
          : (result.repaired ? "Validation échouée après reformatage automatique." : "Validation échouée.");
        api.setStatus(note + " Corrige la réponse ou renvoie un message.", true);
        return;
      }
      api.setParams({ prompt: result.prompt });
      const warnings = Array.isArray(result.warnings) ? result.warnings : [];
      api.setStatus(warnings.length
        ? "Prompt validé avec avertissements de format non bloquants."
        : (result.repaired ? "Prompt validé après reformatage." : "Prompt validé."));
      state.validating = false;
      api.syncControls();
      api.closeModal();
    } catch (error) {
      api.setValidationErrors(error.message || String(error));
      api.setStatus(error.message || String(error), true);
    } finally {
      api.hideBusy();
      state.validating = false;
      api.syncControls();
    }
  }

  async function newSession(state) {
    const els = elements;
    if (state.polling) { clearTimeout(state.polling); state.polling = null; }
    state.turn = null;
    const config = api.readConfig();
    if (!config.provider) { api.setStatus("Configure providers in data/nex_agent/settings.toml first.", true); return; }
    if (!config.model) { api.setStatus("No eligible model selected for this provider.", true); return; }
    const modelBlock = api.modelBlockReason();
    if (modelBlock) { api.setStatus(modelBlock, true); return; }
    try {
      const record = await postJSON("/api/nex_agent/prompt/session/new", {
        provider: config.provider,
        model: config.model,
        thinking: config.thinking || "",
        prompt_profile: config.prompt_profile || api.defaultProfileId(),
      });
      state.session = record;
      state.sessionId = record.id;
      setActiveSession(state.nodeId, "prompt", record.id);
      state.scroll?.reset();
      state.scrollSession = record.id;
      api.paintConfigFromActive();
      renderMessages(state);
      await refreshSessions(state).catch(() => {});
      api.syncControls();
      api.setStatus("New session started.");
    } catch (error) {
      api.setStatus(error.message || String(error), true);
    }
  }

  async function deleteSession(state) {
    if (!state.sessionId) return;
    if (!window.confirm("Delete this session?")) return;
    if (state.polling) { clearTimeout(state.polling); state.polling = null; }
    try {
      await postJSON("/api/nex_agent/prompt/session/delete", { session_id: state.sessionId });
      setActiveSession(state.nodeId, "prompt", "");
      state.sessionId = "";
      state.session = null;
      state.turn = null;
      state.scroll?.reset();
      state.scrollSession = "";
      api.paintConfigFromActive();
      renderMessages(state);
      await refreshSessions(state).catch(() => {});
      api.syncControls();
      api.setStatus("Session deleted.");
    } catch (error) {
      api.setStatus(error.message || String(error), true);
    }
  }

  function bind() {
    elements.profile?.addEventListener("change", () => api.onSelectorChange("profile"));
    bindInputField(state, elements.sourcePrompt, "source_prompt");
    bindInputField(state, elements.instructions, "instructions");
    elements.sessions?.addEventListener("change", async () => {
      const id = elements.sessions.value;
      if (!id) return;
      if (state.polling) { clearTimeout(state.polling); state.polling = null; }
      state.turn = null;
      state.sessionId = id;
      setActiveSession(state.nodeId, "prompt", id);
      await loadSession(state, id);
      api.setStatus(`Loaded session ${id}.`);
    });
    elements.action?.addEventListener("click", () => {
      const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
      if (turnBusy) stopTurn(state);
      else sendMessage(state);
    });
    elements.addImage?.addEventListener("click", () => {
      if (elements.addImage.disabled) return;
      elements.fileInput.click();
    });
    elements.addRender?.addEventListener("click", () => {
      if (elements.addRender.disabled) return;
      addRenderAttachment(state);
    });
    elements.fileInput?.addEventListener("change", () => {
      uploadFiles(state, elements.fileInput.files);
    });
    for (const type of ["dragenter", "dragover"]) {
      elements.compose?.addEventListener(type, event => {
        if (!event.dataTransfer?.types.includes("Files")) return;
        event.preventDefault();
        event.stopPropagation();
        if (type === "dragover") event.dataTransfer.dropEffect = "copy";
        elements.compose.classList.add("dragover");
      });
    }
    elements.compose?.addEventListener("dragleave", event => {
      if (!event.dataTransfer?.types.includes("Files")) return;
      event.stopPropagation();
      if (!elements.compose.contains(event.relatedTarget)) elements.compose.classList.remove("dragover");
    });
    elements.compose?.addEventListener("drop", event => {
      if (!event.dataTransfer?.types.includes("Files")) return;
      event.preventDefault();
      event.stopPropagation();
      elements.compose.classList.remove("dragover");
      uploadFiles(state, event.dataTransfer.files);
    });
    elements.newBtn?.addEventListener("click", () => newSession(state));
    elements.deleteBtn?.addEventListener("click", () => deleteSession(state));
    elements.input?.addEventListener("input", () => autoGrowInput(state));
    autoGrowInput(state);
    elements.input?.addEventListener("keydown", event => {
      if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
        if (!turnBusy && !state.starting && !state.validating) sendMessage(state);
      }
    });
  }

  bind();

  return {
    els: elements,
    bind,
    resolveInputs: () => resolveInputs(state),
    syncInputFields: () => syncInputFields(state),
    renderAttachments: () => renderAttachments(state),
    renderMessages: () => renderMessages(state),
    renderSessions: () => renderSessions(state),
    refreshSessions: () => refreshSessions(state),
    loadSession: (id) => loadSession(state, id),
    pollTurn: () => pollTurn(state),
    runCompact: (instructions) => runCompact(state, instructions),
    sendMessage: () => sendMessage(state),
    stopTurn: () => stopTurn(state),
    validatePrompt: (content) => validatePrompt(state, content),
    newSession: () => newSession(state),
    deleteSession: () => deleteSession(state),
    addRenderAttachment: () => addRenderAttachment(state),
    uploadFiles: (files) => uploadFiles(state, files),
    startRenderPolling: () => startRenderPolling(state),
    stopRenderPolling: () => stopRenderPolling(state),
    dispose: () => stopRenderPolling(state),
  };
}
