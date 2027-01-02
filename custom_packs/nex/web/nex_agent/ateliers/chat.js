// Chat atelier UI v1 (PRD-029 T09): sessions sidebar, turns, config projection,
// text/image attachments, notifications and PoC tool line, built on the shared
// atelier template and registry. English UI strings (English-first).
import { createAtelierTemplate } from "../atelier-template.js";
import { registerAtelier } from "./registry.js";
import { getActiveSession, setActiveSession } from "../shared/session-state.js";
import { iconSvg } from "../../shared/icons.js";
import { renderAssistantMarkdown } from "../shared/markdown.js";
import { createThinkingAccordion, updateThinkingAccordion } from "../shared/thinking.js";
import {
  displaySegments, hasExplicitSegments, segmentThinkingKey, lastContentIndex, reconcileSegmentNodes,
} from "../shared/segments.js";
import { contextStatsLine } from "../shared/context-stats.js";
import { compactionMarkerText, parseCompactCommand } from "../shared/compaction.js";
import { createMessageActions } from "../shared/message-actions.js";
import {
  closeAttachmentPopover, createAttachmentAction, openAttachmentViewer,
} from "../shared/message-attachments.js";
import {
  ATTACHMENT_ACCEPT, MAX_ATTACHMENTS, TEXT_EXTENSIONS, classifyAttachmentFiles,
} from "../shared/composer-attachments.js";
import { fetchJSON as httpFetchJSON, postJSON as httpPostJSON } from "../shared/http.js";
import { createSessionApi, turnBusy as sharedTurnBusy } from "../shared/session-turn.js";
import {
  appendThinkingAccordion, appendCompactionMarker as appendSharedCompactionMarker,
  messagesSignature, compactionsSignature,
} from "../shared/message-view.js";

const chatApi = createSessionApi("chat");
import {
  esc as escapeHtml,
  formatDuration as sharedFormatDuration,
  statsLine as sharedStatsLine,
  appendStats as sharedAppendStats,
  turnStatusText as sharedTurnStatusText,
  EN_STATS_LABELS,
  EN_TURN_LABELS,
} from "../shared/format.js";

const POLL_MS = 220;
const SESSION_PAGE_SIZE = 30;
const SESSION_SEARCH_DEBOUNCE_MS = 200;
let sessionModalSeq = 0;
export const CHAT_CAPABILITIES = {
  sessions: true,
  sidebar: true,
  "attachments.images": true,
  "attachments.text": true,
  tools: true,
  "web.search": true,
  "web.fetch": true,
  prompt_profiles: false,
  sandbox: false,
  hitl: false,
  validation: false,
  compaction: true,
  "outputs.finalize": false,
};

async function fetchJSON(path, options) {
  return httpFetchJSON(path, options);
}

function postJSON(path, body) {
  return httpPostJSON(path, body);
}

function formatDuration(seconds) {
  return sharedFormatDuration(seconds);
}

function formatSessionDate(value) {
  const seconds = Number(value || 0);
  if (!Number.isFinite(seconds) || seconds <= 0) return "";
  const date = new Date(seconds * 1000);
  const now = new Date();
  const pad = number => String(number).padStart(2, "0");
  const time = `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  const dayKey = item => `${item.getFullYear()}-${item.getMonth()}-${item.getDate()}`;
  if (dayKey(date) === dayKey(now)) return `Today ${time}`;
  const yesterday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
  if (dayKey(date) === dayKey(yesterday)) return `Yesterday ${time}`;
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function titleFromMessage(text, maxChars = 60) {
  const normalized = String(text || "").trim().replace(/\s+/g, " ");
  if (!normalized) return "New session";
  if (normalized.length <= maxChars) return normalized;
  return normalized.slice(0, maxChars - 1).trimEnd() + "…";
}

function statsLine(stats) {
  return sharedStatsLine(stats, {
    ...EN_STATS_LABELS,
    contextLine: contextStatsLine,
  });
}

function appendStats(container, stats) {
  return sharedAppendStats(container, stats, {
    ...EN_STATS_LABELS,
    contextLine: contextStatsLine,
  });
}

function turnStatusText(turn, localModel = false) {
  return sharedTurnStatusText(turn, { localModel, labels: EN_TURN_LABELS });
}

export function mountChatAtelier(container, {
  nodeId, getConfig, getProviders, onSessionChange, onBusyChange, notifications,
} = {}) {
  let disposed = false;
  const state = {
    sessions: [], sessionId: getActiveSession(nodeId, "chat"), session: null,
    turn: null, polling: null, starting: false, compacting: false, uploading: false,
    attachments: [], disposed: false, historySig: "", liveEl: null, liveTurnId: "",
    liveTimeline: null, liveSegmentNodes: [], liveFlashEl: null, liveActions: null, openThinking: new Set(),
    toolFlashKey: "", scrollSession: "", pollErrors: 0, lastBusy: null,
    active: false, loaded: false, noticeKey: "",
    webTools: null, webToolsError: "", webToolsNoticeKey: "", webToolWarnKey: "",
    pendingUser: null, editing: null, draft: false, openMenuId: "", modal: null,
    sessionsLoading: false, sessionsError: "",
    sessionsTotal: 0, sessionsHasMore: false, sessionsQuery: "",
    sessionsLoadingMore: false, sessionsRequestSeq: 0, sessionsSearchTimer: null,
    attachButton: null, fileInput: null, composerViewer: null,
  };
  let els = null;
  const template = createAtelierTemplate({
    container,
    atelier: { id: "chat", label: "Chat" },
    capabilities: CHAT_CAPABILITIES,
    onSend: () => sendMessage(),
    onStop: () => stopTurn(),
    labels: {
      sessions: "Sessions", placeholder: "Ask nexAgent… (Ctrl+Enter to send)",
      send: "Send", stop: "Stop",
    },
  });
  els = template.elements;
  const sessionsSection = template.addSidebarSection({
    id: "sessions",
    label: "Sessions",
    open: true,
    icon: host => {
      host.appendChild(iconSvg("sessions"));
    },
  });
  els.sidebarList = sessionsSection?.body || null;
  if (sessionsSection) {
    state.newBtn = sessionsSection.addAction({
      id: "new-session",
      label: "New session",
      title: "New session",
      icon: host => {
        host.appendChild(iconSvg("plus"));
      },
      onClick: () => newSession(),
    });
  }
  if (sessionsSection) {
    const search = document.createElement("div");
    search.className = "nxa-session-search";
    const searchIcon = document.createElement("span");
    searchIcon.className = "nxa-session-search-icon";
    searchIcon.setAttribute("aria-hidden", "true");
    searchIcon.appendChild(iconSvg("search"));
    const searchInput = document.createElement("input");
    searchInput.type = "text";
    searchInput.className = "nxa-session-search-input";
    searchInput.placeholder = "Search sessions…";
    searchInput.setAttribute("aria-label", "Search sessions");
    searchInput.autocomplete = "off";
    searchInput.spellcheck = false;
    const searchClear = document.createElement("button");
    searchClear.type = "button";
    searchClear.className = "nxa-session-search-clear";
    searchClear.textContent = "×";
    searchClear.title = "Clear search";
    searchClear.setAttribute("aria-label", "Clear search");
    searchClear.hidden = true;
    const cancelSearchTimer = () => {
      if (state.sessionsSearchTimer) {
        clearTimeout(state.sessionsSearchTimer);
        state.sessionsSearchTimer = null;
      }
    };
    const applySearchQuery = value => {
      const query = String(value || "").trim();
      if (query === state.sessionsQuery && !state.sessionsError) return;
      refreshSessions({ query }).catch(error => {
        setStatus(error.message || String(error), true);
      });
    };
    const clearSearch = () => {
      cancelSearchTimer();
      searchInput.value = "";
      searchClear.hidden = true;
      applySearchQuery("");
      searchInput.focus();
    };
    searchInput.addEventListener("input", () => {
      searchClear.hidden = !searchInput.value.trim();
      cancelSearchTimer();
      const value = searchInput.value;
      state.sessionsSearchTimer = setTimeout(() => {
        state.sessionsSearchTimer = null;
        if (disposed) return;
        applySearchQuery(value);
      }, SESSION_SEARCH_DEBOUNCE_MS);
    });
    searchInput.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      if (searchInput.value) clearSearch();
      else searchInput.blur();
    });
    searchClear.addEventListener("click", clearSearch);
    search.append(searchIcon, searchInput, searchClear);
    sessionsSection.content.insertBefore(search, sessionsSection.body);
    state.sessionSearchInput = searchInput;
    state.sessionSearchClear = searchClear;
  }
  template.slots.register("composer-extra", host => {
    const fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.className = "nxa-file-input nxa-composer-file-input";
    fileInput.accept = ATTACHMENT_ACCEPT;
    fileInput.multiple = true;
    fileInput.hidden = true;
    const attach = document.createElement("button");
    attach.type = "button";
    attach.className = "nxa-btn nxa-composer-attach";
    attach.title = "Add attachments (images or text files)";
    attach.setAttribute("aria-label", "Add attachments");
    attach.appendChild(iconSvg("plus"));
    attach.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => {
      uploadFiles(fileInput.files);
      fileInput.value = "";
    });
    host.append(attach, fileInput);
    state.attachButton = attach;
    state.fileInput = fileInput;
  });
  template.slots.register("sidebar-extra", host => {
    const icon = document.createElement("span");
    icon.className = "nxa-web-tools-icon inactive";
    icon.setAttribute("role", "img");
    icon.setAttribute("aria-label", "Web tools: checking…");
    icon.title = "Web tools: checking…";
    icon.appendChild(iconSvg("globe"));
    host.appendChild(icon);
    state.webToolsEl = icon;

    const buildFooterIcon = (className, label, iconName) => {
      const footerIcon = document.createElement("span");
      footerIcon.className = className;
      footerIcon.setAttribute("role", "img");
      footerIcon.setAttribute("aria-label", label);
      footerIcon.setAttribute("aria-disabled", "true");
      footerIcon.title = label;
      footerIcon.appendChild(iconSvg(iconName));
      host.appendChild(footerIcon);
      return footerIcon;
    };
    state.settingsFooterIcon = buildFooterIcon(
      "nxa-footer-icon inactive",
      "Settings (coming soon)",
      "settings",
    );
  });
  template.mountSlots(() => ({
    nodeId,
    providers: getProviders?.(),
    capabilities: CHAT_CAPABILITIES,
  }));
  const onDocumentClick = event => {
    if (!state.openMenuId) return;
    if (event.target?.closest?.(".nxa-session-menu, .nxa-session-menu-btn")) return;
    closeSessionMenus();
  };
  document.addEventListener("click", onDocumentClick);
  let sessionObserver = null;
  function observeSessionSentinel() {
    if (!sessionObserver || !els.sidebarList) return;
    sessionObserver.disconnect();
    const sentinel = els.sidebarList.querySelector(".nxa-session-sentinel");
    if (sentinel && state.sessionsHasMore) sessionObserver.observe(sentinel);
  }
  if (typeof IntersectionObserver === "function" && els.sidebarList) {
    sessionObserver = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)
          && state.sessionsHasMore && !state.sessionsLoading && !state.sessionsLoadingMore) {
        loadMoreSessions();
      }
    }, { root: els.sidebarList, rootMargin: "60px" });
  }

  function setStatus(text, error = false, busy = false) {
    template.setStatus(text, error, busy);
  }

  function notify(level, text) {
    if (notifications && typeof notifications.notify === "function") {
      notifications.notify(level, text, { source: "chat" });
    }
  }

  function editBusyReason() {
    if (turnBusy()) return "Edit unavailable while generating a response";
    if (state.starting || state.compacting || state.uploading) {
      return "Edit unavailable while the conversation is busy";
    }
    return "";
  }

  function editBlockedReason() {
    const busyReason = editBusyReason();
    if (busyReason) return busyReason;
    if (state.editing?.busy) return "Edit unavailable while the conversation is busy";
    if (state.editing) return "Finish editing the current message first";
    return "";
  }

  function syncMessageEditActions() {
    if (!els?.messages) return;
    const reason = editBlockedReason();
    for (const button of els.messages.querySelectorAll('.nxa-msg-actions-user [data-action="edit"]')) {
      button.disabled = Boolean(reason);
      const title = reason || "Edit message";
      button.title = title;
      button.setAttribute("aria-label", title);
    }
  }

  function focusEditButton(entryId) {
    if (!entryId || !els?.messages) return;
    const wrap = [...els.messages.querySelectorAll(".nxa-user-turn")]
      .find(node => node.dataset.entryId === String(entryId));
    wrap?.querySelector('[data-action="edit"]')?.focus();
  }

  function updateEditorControls() {
    const edit = state.editing;
    if (!edit) return;
    const input = els.messages?.querySelector(".nxa-msg-edit-input");
    const save = els.messages?.querySelector(".nxa-msg-edit-save");
    const cancel = els.messages?.querySelector(".nxa-msg-edit-cancel");
    if (input) input.disabled = Boolean(edit.busy);
    if (cancel) cancel.disabled = Boolean(edit.busy);
    if (save) save.disabled = Boolean(edit.busy) || !String(edit.content || "").trim();
  }

  function userEditorElement(message, edit) {
    const wrap = document.createElement("div");
    wrap.className = "nxa-user-turn";
    if (message?.entry_id) wrap.dataset.entryId = String(message.entry_id);
    const bubble = document.createElement("div");
    bubble.className = "nxa-msg user nxa-msg-editing";
    const textarea = document.createElement("textarea");
    textarea.className = "nxa-msg-edit-input";
    textarea.rows = 3;
    textarea.value = String(edit.content || "");
    textarea.disabled = Boolean(edit.busy);
    textarea.setAttribute("aria-label", "Edit message");
    textarea.addEventListener("input", () => {
      edit.content = textarea.value;
      edit.error = "";
      const error = bubble.querySelector(".nxa-msg-edit-error");
      if (error) { error.textContent = ""; error.hidden = true; }
      updateEditorControls();
    });
    textarea.addEventListener("keydown", event => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        cancelEdit();
      } else if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        event.stopPropagation();
        saveEdit();
      }
    });
    bubble.appendChild(textarea);
    const attachmentAction = createAttachmentAction({ attachments: message?.attachments || [], notify });
    const hint = document.createElement("div");
    hint.className = "nxa-msg-edit-hint";
    hint.textContent = "Saving removes later messages and regenerates the response.";
    const error = document.createElement("div");
    error.className = "nxa-msg-edit-error";
    error.setAttribute("role", "alert");
    error.textContent = String(edit.error || "");
    error.hidden = !edit.error;
    const actions = document.createElement("div");
    actions.className = "nxa-msg-edit-actions";
    const save = document.createElement("button");
    save.type = "button";
    save.className = "nxa-btn primary nxa-msg-edit-save";
    save.textContent = "Save & regenerate";
    save.disabled = Boolean(edit.busy) || !String(edit.content || "").trim();
    save.addEventListener("click", () => saveEdit());
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "nxa-btn nxa-msg-edit-cancel";
    cancel.textContent = "Cancel";
    cancel.disabled = Boolean(edit.busy);
    cancel.addEventListener("click", () => cancelEdit());
    if (attachmentAction) actions.appendChild(attachmentAction.button);
    actions.append(save, cancel);
    bubble.append(hint, error, actions);
    wrap.appendChild(bubble);
    return wrap;
  }

  function startEdit(message) {
    if (!message?.entry_id || !state.sessionId) return;
    if (editBlockedReason()) return;
    state.editing = {
      sessionId: state.sessionId,
      entryId: String(message.entry_id),
      content: String(message.content || ""),
      busy: false,
      error: "",
    };
    state.historySig = "";
    renderMessages();
    syncControls();
    const input = els.messages?.querySelector(".nxa-msg-edit-input");
    if (input) {
      input.focus();
      input.setSelectionRange(input.value.length, input.value.length);
    }
  }

  function cancelEdit() {
    const edit = state.editing;
    if (!edit || edit.busy) return;
    state.editing = null;
    state.historySig = "";
    renderMessages();
    syncControls();
    focusEditButton(edit.entryId);
  }

  async function saveEdit() {
    const edit = state.editing;
    if (!edit || edit.busy) return;
    const text = String(edit.content || "").trim();
    if (!text) { updateEditorControls(); return; }
    if (editBusyReason()) return;
    edit.busy = true;
    edit.error = "";
    syncControls();
    updateEditorControls();
    setStatus("Saving edited message…", false, true);
    try {
      const result = await chatApi.editSession({
        session_id: edit.sessionId,
        entry_id: edit.entryId,
        message: text,
      });
      if (!result?.session || !result?.turn?.turn_id) throw new Error("Invalid edit response.");
      state.editing = null;
      state.session = result.session;
      state.pendingUser = null;
      state.historySig = "";
      state.turn = {
        turn_id: result.turn.turn_id,
        session_id: result.turn.session_id || result.session.id,
        status: result.turn.status || "running",
        phase: result.turn.phase || "loading",
        content: result.turn.content || "",
        reasoning: result.turn.reasoning || "",
      };
      template.scroll?.reset();
      state.scrollSession = result.session.id || state.sessionId;
      syncControls();
      renderMessages();
      setStatus(turnStatusText(state.turn, getConfig?.().local), false, true);
      state.polling = setTimeout(() => pollTurn(), POLL_MS);
    } catch (error) {
      edit.busy = false;
      edit.error = error?.message || String(error);
      state.historySig = "";
      syncControls();
      renderMessages();
      syncControls();
      setStatus(edit.error, true);
      notify("error", edit.error);
      const input = els.messages?.querySelector(".nxa-msg-edit-input");
      input?.focus();
    }
  }

  function userTurnElement(message, { pending = false } = {}) {
    const editing = !pending && state.editing?.entryId === String(message?.entry_id || "");
    if (editing) return userEditorElement(message, state.editing);
    const wrap = document.createElement("div");
    wrap.className = "nxa-user-turn";
    if (message?.entry_id) wrap.dataset.entryId = String(message.entry_id);
    const bubble = document.createElement("div");
    bubble.className = "nxa-msg user";
    if (pending) bubble.dataset.pending = "1";
    if (message?.content) bubble.appendChild(document.createTextNode(message.content));
    const blocked = editBlockedReason();
    const actions = createMessageActions({
      role: "user",
      content: message?.content || "",
      attachments: message?.attachments || [],
      canEdit: !pending && Boolean(message?.entry_id),
      editDisabled: Boolean(blocked),
      editDisabledTitle: blocked || "Edit message",
      onEdit: () => startEdit(message),
      notify,
    });
    bubble.appendChild(actions.element);
    wrap.appendChild(bubble);
    return wrap;
  }

  function turnBusy(turn = state.turn) {
    return Boolean(turn && ["running", "stopping", "awaiting_confirmation"].includes(turn.status));
  }

  function syncControls() {
    const active = turnBusy();
    const stopping = state.turn?.status === "stopping";
    const busy = Boolean(active || state.starting || state.compacting || state.uploading || state.editing?.busy);
    template.scroll?.setBadgeEnabled?.(active);
    template.setBusy(active);
    if (els.action) {
      els.action.disabled = Boolean(state.starting || stopping || state.compacting || state.uploading);
    }
    if (els.input) els.input.disabled = Boolean(busy && !active ? true : (state.starting || state.compacting || state.uploading));
    if (state.newBtn) state.newBtn.disabled = busy;
    if (els.sidebarList) {
      els.sidebarList.querySelectorAll(
        ".nxa-session-open, .nxa-session-menu-btn, .nxa-session-menu-item",
      ).forEach(button => { button.disabled = busy; });
    }
    if (state.attachButton) {
      const quotaReached = state.attachments.length >= MAX_ATTACHMENTS;
      state.attachButton.disabled = Boolean(busy || quotaReached);
      state.attachButton.title = quotaReached
        ? `Maximum ${MAX_ATTACHMENTS} attachments reached`
        : "Add attachments (images or text files)";
    }
    if (state.fileInput) state.fileInput.disabled = Boolean(busy || state.attachments.length >= MAX_ATTACHMENTS);
    syncMessageEditActions();
    if (state.lastBusy !== busy) {
      state.lastBusy = busy;
      onBusyChange?.(busy);
    }
  }

  function sessionActionsBusy() {
    return Boolean(turnBusy() || state.starting || state.compacting || state.uploading);
  }

  function closeSessionMenus() {
    state.openMenuId = "";
    if (!els.sidebarList) return;
    for (const menu of els.sidebarList.querySelectorAll(".nxa-session-menu")) {
      menu.hidden = true;
      const button = menu.closest(".nxa-session-row")?.querySelector(".nxa-session-menu-btn");
      button?.setAttribute("aria-expanded", "false");
    }
  }

  function toggleSessionMenu(id, button) {
    const next = state.openMenuId !== id;
    closeSessionMenus();
    if (!next) return;
    const row = button.closest(".nxa-session-row");
    const menu = row?.querySelector(".nxa-session-menu");
    if (!menu) return;
    state.openMenuId = id;
    menu.hidden = false;
    button.setAttribute("aria-expanded", "true");
    const first = [...menu.querySelectorAll(".nxa-session-menu-item")].find(el => !el.disabled);
    first?.focus();
  }

  function closeSessionModal() {
    const modal = state.modal;
    state.modal = null;
    if (modal?.close) modal.close();
    else modal?.backdrop?.remove();
  }

  function openSessionModal({
    title, message = "", input = null, confirmLabel = "Confirm", danger = false, onConfirm,
  }) {
    closeSessionModal();
    const previousFocus = document.activeElement;
    closeSessionMenus();
    const backdrop = document.createElement("div");
    backdrop.className = "nxa-session-modal-backdrop";
    const dialog = document.createElement("div");
    dialog.className = "nxa-session-modal";
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    dialog.setAttribute("aria-label", title);
    const heading = document.createElement("h3");
    heading.textContent = title;
    dialog.appendChild(heading);
    if (message) {
      const paragraph = document.createElement("p");
      const messageId = `nxa-session-modal-msg-${++sessionModalSeq}`;
      paragraph.id = messageId;
      paragraph.textContent = message;
      dialog.setAttribute("aria-describedby", messageId);
      dialog.appendChild(paragraph);
    }
    let inputEl = null;
    if (input) {
      inputEl = document.createElement("input");
      inputEl.type = "text";
      inputEl.value = String(input.value || "");
      inputEl.placeholder = String(input.placeholder || "");
      inputEl.maxLength = Number(input.maxLength || 120);
      inputEl.setAttribute("aria-label", String(input.label || title));
      dialog.appendChild(inputEl);
    }
    const errorEl = document.createElement("p");
    errorEl.className = "nxa-session-modal-error";
    errorEl.setAttribute("role", "alert");
    dialog.appendChild(errorEl);
    const actions = document.createElement("div");
    actions.className = "nxa-session-modal-actions";
    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "nxa-btn";
    cancelBtn.textContent = "Cancel";
    const confirmBtn = document.createElement("button");
    confirmBtn.type = "button";
    confirmBtn.className = `nxa-btn${danger ? " danger" : " primary"}`;
    confirmBtn.textContent = confirmLabel;
    actions.append(cancelBtn, confirmBtn);
    dialog.appendChild(actions);
    backdrop.appendChild(dialog);
    let busy = false;
    const focusables = () => [...dialog.querySelectorAll(
      'input, button:not(:disabled), [tabindex]:not([tabindex="-1"])',
    )].filter(el => !el.hidden && el.getAttribute("aria-hidden") !== "true");
    const onKey = event => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        if (!busy) close();
        return;
      }
      if (event.key === "Tab") {
        const items = focusables();
        if (!items.length) { event.preventDefault(); return; }
        const first = items[0];
        const last = items[items.length - 1];
        if (event.shiftKey && (document.activeElement === first || !dialog.contains(document.activeElement))) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && (document.activeElement === last || !dialog.contains(document.activeElement))) {
          event.preventDefault();
          first.focus();
        }
        return;
      }
      if (event.key === "Enter" && inputEl && event.target === inputEl) {
        event.preventDefault();
        submit();
      }
    };
    const close = () => {
      document.removeEventListener("keydown", onKey, true);
      backdrop.remove();
      if (state.modal?.backdrop === backdrop) state.modal = null;
      const visible = previousFocus && previousFocus.isConnected
        && previousFocus.getClientRects().length > 0;
      const focusTarget = visible && !dialog.contains(previousFocus) ? previousFocus : state.newBtn;
      if (focusTarget && typeof focusTarget.focus === "function") focusTarget.focus();
    };
    const submit = async () => {
      if (busy) return;
      const value = inputEl ? inputEl.value.trim() : "";
      if (inputEl && !value) {
        errorEl.textContent = "Title is required.";
        inputEl.focus();
        return;
      }
      busy = true;
      confirmBtn.disabled = true;
      cancelBtn.disabled = true;
      errorEl.textContent = "";
      try {
        await onConfirm?.(value);
        close();
      } catch (error) {
        busy = false;
        confirmBtn.disabled = false;
        cancelBtn.disabled = false;
        errorEl.textContent = error?.message || String(error);
        inputEl?.focus();
      }
    };
    cancelBtn.addEventListener("click", () => { if (!busy) close(); });
    confirmBtn.addEventListener("click", () => submit());
    backdrop.addEventListener("mousedown", event => {
      if (event.target === backdrop && !busy) close();
    });
    document.addEventListener("keydown", onKey, true);
    document.body.appendChild(backdrop);
    state.modal = { backdrop, close };
    if (inputEl) { inputEl.focus(); inputEl.select(); }
    else if (danger) cancelBtn.focus();
    else confirmBtn.focus();
    return { close, submit };
  }

  function openRenameModal(item) {
    openSessionModal({
      title: "Rename session",
      input: { value: item.title || "", placeholder: "Session title", label: "Session title", maxLength: 120 },
      confirmLabel: "Save",
      onConfirm: async value => {
        const record = await chatApi.renameSession({
          session_id: item.id, title: value,
        });
        const target = state.sessions.find(entry => entry.id === item.id);
        if (target) target.title = record.title;
        if (state.session?.id === item.id) {
          state.session = { ...state.session, title: record.title };
          onSessionChange?.(state.session);
        }
        if (state.sessionsQuery) {
          await refreshSessions({ query: state.sessionsQuery }).catch(() => {});
        } else {
          renderSidebar();
        }
        setStatus("Session renamed.");
      },
    });
  }

  function openDeleteModal(item) {
    const label = item.title || item.id;
    openSessionModal({
      title: "Delete session",
      message: `Delete “${label}”? This cannot be undone.`,
      confirmLabel: "Delete",
      danger: true,
      onConfirm: async () => {
        await deleteSession(item.id);
      },
    });
  }

  function renderSidebar() {
    if (!els.sidebarList) return;
    closeSessionMenus();
    els.sidebarList.replaceChildren();
    const sessions = state.sessions || [];
    if (state.draft) {
      const hint = document.createElement("div");
      hint.className = "nxa-session-draft-hint";
      hint.setAttribute("role", "status");
      hint.textContent = "New session draft — send a message to save it.";
      els.sidebarList.appendChild(hint);
    }
    if (state.sessionsError) {
      const error = document.createElement("div");
      error.className = "nxa-empty error";
      error.setAttribute("role", "alert");
      error.textContent = `Unable to load sessions: ${state.sessionsError}`;
      els.sidebarList.appendChild(error);
    } else if (state.sessionsLoading && !sessions.length) {
      const loading = document.createElement("div");
      loading.className = "nxa-empty";
      loading.setAttribute("role", "status");
      loading.textContent = "Loading sessions…";
      els.sidebarList.appendChild(loading);
    } else if (!sessions.length) {
      const empty = document.createElement("div");
      empty.className = "nxa-empty";
      empty.setAttribute("role", "status");
      empty.textContent = state.sessionsQuery ? "No matching sessions." : "No sessions yet.";
      els.sidebarList.appendChild(empty);
    }
    const actionsDisabled = sessionActionsBusy();
    for (const item of sessions) {
      const row = document.createElement("div");
      row.className = "nxa-session-row";
      row.classList.toggle("active", item.id === state.sessionId);
      row.dataset.sessionId = item.id;
      row.setAttribute("role", "listitem");
      const open = document.createElement("button");
      open.type = "button";
      open.className = "nxa-session-open";
      open.disabled = actionsDisabled;
      if (item.id === state.sessionId) open.setAttribute("aria-current", "true");
      const title = document.createElement("span");
      title.className = "nxa-session-title";
      title.textContent = String(item.title || "");
      const meta = document.createElement("span");
      meta.className = "nxa-session-meta";
      const parts = [];
      const date = formatSessionDate(item.updated_at);
      if (date) parts.push(date);
      const count = Number(item.message_count || 0);
      parts.push(`${count} message${count === 1 ? "" : "s"}`);
      meta.textContent = parts.join(" · ");
      const providerModel = `${item.provider || "?"}/${item.model || "?"}`;
      meta.title = providerModel;
      open.title = providerModel;
      open.append(title, meta);
      open.addEventListener("click", () => {
        if (sessionActionsBusy()) return;
        closeSessionMenus();
        loadSession(item.id).catch(error => setStatus(error.message || String(error), true));
      });
      const menuBtn = document.createElement("button");
      menuBtn.type = "button";
      menuBtn.className = "nxa-session-menu-btn";
      menuBtn.textContent = "⋮";
      menuBtn.title = "Session actions";
      menuBtn.setAttribute("aria-label", `Session actions for ${item.title || item.id}`);
      menuBtn.setAttribute("aria-haspopup", "menu");
      menuBtn.setAttribute("aria-expanded", "false");
      menuBtn.disabled = actionsDisabled;
      const menu = document.createElement("div");
      menu.className = "nxa-session-menu";
      menu.setAttribute("role", "menu");
      menu.hidden = true;
      menu.setAttribute("aria-label", `Actions for ${item.title || item.id}`);
      const renameBtn = document.createElement("button");
      renameBtn.type = "button";
      renameBtn.className = "nxa-session-menu-item";
      renameBtn.setAttribute("role", "menuitem");
      renameBtn.tabIndex = -1;
      renameBtn.textContent = "Rename";
      renameBtn.disabled = actionsDisabled;
      renameBtn.addEventListener("click", event => {
        event.stopPropagation();
        if (sessionActionsBusy()) return;
        openRenameModal(item);
      });
      const deleteBtn = document.createElement("button");
      deleteBtn.type = "button";
      deleteBtn.className = "nxa-session-menu-item danger";
      deleteBtn.setAttribute("role", "menuitem");
      deleteBtn.tabIndex = -1;
      deleteBtn.textContent = "Delete";
      deleteBtn.disabled = actionsDisabled;
      deleteBtn.addEventListener("click", event => {
        event.stopPropagation();
        if (sessionActionsBusy()) return;
        openDeleteModal(item);
      });
      menu.append(renameBtn, deleteBtn);
      menu.addEventListener("keydown", event => {
        const items = [...menu.querySelectorAll(".nxa-session-menu-item:not(:disabled)")];
        const index = items.indexOf(document.activeElement);
        if (event.key === "ArrowDown") {
          event.preventDefault();
          items[(index + 1 + items.length) % items.length]?.focus();
        } else if (event.key === "ArrowUp") {
          event.preventDefault();
          items[(index - 1 + items.length) % items.length]?.focus();
        } else if (event.key === "Home") {
          event.preventDefault();
          items[0]?.focus();
        } else if (event.key === "End") {
          event.preventDefault();
          items[items.length - 1]?.focus();
        } else if (event.key === "Escape") {
          event.preventDefault();
          event.stopPropagation();
          closeSessionMenus();
          menuBtn.focus();
        } else if (event.key === "Tab") {
          closeSessionMenus();
        }
      });
      menuBtn.addEventListener("keydown", event => {
        if (event.key === "ArrowDown" || event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          if (state.openMenuId !== item.id) toggleSessionMenu(item.id, menuBtn);
          else menu.querySelector(".nxa-session-menu-item:not(:disabled)")?.focus();
        } else if (event.key === "Escape") {
          event.preventDefault();
          closeSessionMenus();
        }
      });
      menuBtn.addEventListener("click", event => {
        event.stopPropagation();
        if (sessionActionsBusy()) return;
        toggleSessionMenu(item.id, menuBtn);
      });
      row.append(open, menuBtn, menu);
      els.sidebarList.appendChild(row);
    }
    if (sessions.length) {
      const total = Math.max(state.sessionsTotal, sessions.length);
      const meta = document.createElement("div");
      meta.className = "nxa-session-list-meta";
      meta.textContent = `Showing ${sessions.length} of ${total}`;
      els.sidebarList.appendChild(meta);
    }
    if (state.sessionsHasMore) {
      const loadMore = document.createElement("button");
      loadMore.type = "button";
      loadMore.className = "nxa-session-load-more";
      loadMore.textContent = state.sessionsLoadingMore ? "Loading…" : "Load more";
      loadMore.disabled = state.sessionsLoadingMore;
      loadMore.setAttribute("aria-label", "Load more sessions");
      loadMore.addEventListener("click", event => {
        event.stopPropagation();
        loadMoreSessions();
      });
      els.sidebarList.appendChild(loadMore);
      const sentinel = document.createElement("div");
      sentinel.className = "nxa-session-sentinel";
      sentinel.setAttribute("aria-hidden", "true");
      els.sidebarList.appendChild(sentinel);
    }
    if (state.newBtn) state.newBtn.disabled = actionsDisabled;
    observeSessionSentinel();
  }
  function openComposerAttachmentViewer(index, trigger) {
    if (!state.attachments.length) return;
    closeAttachmentPopover();
    state.composerViewer = openAttachmentViewer(state.attachments, index, { trigger });
  }

  function renderAttachments() {
    if (!els.attachments) return;
    state.composerViewer?.close({ restoreFocus: false });
    state.composerViewer = null;
    els.attachments.replaceChildren();
    state.attachments.forEach((item, index) => {
      const chip = document.createElement("span");
      chip.className = "nxa-attachment";
      const preview = document.createElement("button");
      preview.type = "button";
      preview.className = "nxa-attachment-open";
      const label = item.label || (item.asset ? "image" : "file");
      preview.title = `Preview ${label}`;
      preview.setAttribute("aria-label", `Preview ${label}`);
      if (item.asset) {
        const img = document.createElement("img");
        img.src = `/api/assets/${encodeURIComponent(item.asset)}/preview`;
        img.alt = label;
        preview.appendChild(img);
      }
      const name = document.createElement("span");
      name.className = "nxa-attachment-name";
      name.textContent = label;
      name.title = item.label || item.store_key || "attachment";
      preview.appendChild(name);
      preview.addEventListener("click", event => {
        event.stopPropagation();
        openComposerAttachmentViewer(index, preview);
      });
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "nxa-attachment-remove";
      remove.textContent = "×";
      remove.title = "Remove attachment";
      remove.setAttribute("aria-label", `Remove ${item.label || "attachment"}`);
      remove.addEventListener("click", () => {
        if (state.uploading || turnBusy()) return;
        state.attachments.splice(index, 1);
        renderAttachments();
        syncControls();
      });
      chip.append(preview, remove);
      els.attachments.appendChild(chip);
    });
    if (state.attachments.length) {
      const count = document.createElement("span");
      count.className = "nxa-muted nxa-chat-attachments-count";
      count.textContent = `${state.attachments.length}/${MAX_ATTACHMENTS}`;
      els.attachments.appendChild(count);
    }
  }

  function appendThinking(target, key, text) {
    return appendThinkingAccordion(target, key, text, state.openThinking);
  }

  function attachmentSignature(items) {
    return (Array.isArray(items) ? items : []).map(item => {
      if (!item || typeof item !== "object") return "";
      if (item.asset) return `a:${item.asset}:${item.label || ""}`;
      if (item.store_key) return `t:${item.store_key}:${item.label || ""}`;
      return "";
    }).join("|");
  }

  function hasUserMessage(messages, pending) {
    if (!pending) return false;
    const wanted = attachmentSignature(pending.attachments);
    return (Array.isArray(messages) ? messages : []).some(message =>
      message && message.role === "user"
      && String(message.content || "") === String(pending.content || "")
      && attachmentSignature(message.attachments) === wanted);
  }

  function historySignature() {
    const messages = state.session?.messages || [];
    const compactions = state.session?.compactions || [];
    const pendingSig = state.pendingUser
      ? `pending:${String(state.pendingUser.content || "").length}:${attachmentSignature(state.pendingUser.attachments)}`
      : "";
    return [
      state.session?.id || "", messages.length, pendingSig,
      ...messagesSignature(messages, { includeEntryId: true, includeAttachments: true }),
      ...compactionsSignature(compactions),
    ].join("|");
  }

  function appendCompactionMarker(target, compaction) {
    return appendSharedCompactionMarker(target, compaction);
  }

  function clearLive() {
    if (state.liveEl?.parentNode) state.liveEl.remove();
    state.liveEl = null;
    state.liveTimeline = null;
    state.liveSegmentNodes = [];
    state.liveFlashEl = null;
    state.liveActions?.dispose?.();
    state.liveActions = null;
    state.liveTurnId = "";
    state.toolFlashKey = "";
  }

  function toolInfo(turn) {
    if (!turn) return null;
    const events = Array.isArray(turn.tool_events) ? turn.tool_events : [];
    const current = String(turn.current_tool || "");
    if (current) return { name: current, status: "running", key: `current:${current}` };
    const last = events.length ? events[events.length - 1] : null;
    if (!last) return null;
    const name = String(last.name || "tool");
    const result = String(last.result ?? "");
    const status = last.status || (result.startsWith("Tool error:") ? "error" : "ok");
    return { name, status, key: `event:${last.call_id || events.length}:${name}` };
  }

  function renderLive() {
    if (!state.turn || !turnBusy()) { if (state.liveEl) clearLive(); return; }
    const turn = state.turn;
    const turnId = turn.turn_id || "";
    if (state.liveTurnId && state.liveTurnId !== turnId) clearLive();
    const segments = displaySegments(turn, { fallbackContent: turn.content || "…" });
    if (!state.liveEl) {
      state.liveEl = document.createElement("div");
      state.liveEl.className = "nxa-live";
      state.liveEl.dataset.live = "1";
      const card = document.createElement("div");
      card.className = "nxa-msg assistant";
      const timeline = document.createElement("div");
      timeline.className = "nxa-segments";
      card.appendChild(timeline);
      state.liveActions = createMessageActions({ role: "assistant", content: String(turn.content || ""), notify });
      card.appendChild(state.liveActions.element);
      state.liveEl.appendChild(card);
      els.messages.appendChild(state.liveEl);
      state.liveTimeline = timeline;
      state.liveSegmentNodes = [];
      state.liveTurnId = turnId;
      state.toolFlashKey = "";
    }
    const timeline = state.liveTimeline;
    const explicit = hasExplicitSegments(turn);
    const baseKey = `live:${turnId}`;
    state.liveSegmentNodes = reconcileSegmentNodes(state.liveSegmentNodes, segments, {
      create(segment, segmentIndex) {
        if (segment.type === "reasoning") {
          const details = appendThinking(timeline, segmentThinkingKey(baseKey, segmentIndex, explicit), segment.text);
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
    state.liveActions?.setContent(String(turn.content || ""));
    const lastContent = lastContentIndex(segments);
    state.liveSegmentNodes.forEach((entry, index) => {
      if (entry.type !== "content") return;
      if (index === lastContent && turn.stats) {
        if (!entry.statsEl) entry.statsEl = appendStats(entry.el, turn.stats);
        else entry.statsEl.textContent = statsLine(turn.stats);
      } else if (entry.statsEl) {
        entry.statsEl.remove();
        entry.statsEl = null;
      }
    });
    const info = toolInfo(turn);
    if (info) {
      if (!state.liveFlashEl) {
        state.liveFlashEl = document.createElement("div");
        state.liveFlashEl.className = "nxa-tool-flash";
        timeline.appendChild(state.liveFlashEl);
      }
      let suffix = "";
      if (info.status === "error") suffix = " — error";
      else if (info.status === "rejected") suffix = " — rejected";
      const text = `tool_call: ${info.name}${suffix}`;
      if (state.liveFlashEl.textContent !== text) state.liveFlashEl.textContent = text;
      state.liveFlashEl.classList.toggle("error", info.status === "error");
      state.toolFlashKey = info.key;
    } else if (state.liveFlashEl) {
      state.liveFlashEl.remove();
      state.liveFlashEl = null;
    }
  }

  function renderMessages() {
    const scrollSnapshot = template.scroll?.capture() || null;
    const signature = historySignature();
    if (signature !== state.historySig) {
      closeAttachmentPopover();
      els.messages.replaceChildren();
      clearLive();
      const history = state.session?.messages || [];
      const compactions = state.session?.compactions || [];
      let ordinal = 0;
      for (let index = 0; index < history.length; index += 1) {
        const message = history[index];
        if (!message || message.role === "tool") continue;
        for (const compaction of compactions) {
          if (Number(compaction?.display_index ?? 0) === ordinal) appendCompactionMarker(els.messages, compaction);
        }
        ordinal += 1;
        if (message.role === "user") {
          els.messages.appendChild(userTurnElement(message));
          continue;
        }
        const div = document.createElement("div");
        div.className = "nxa-msg assistant";
        {
          const segments = displaySegments(message, { fallbackContent: String(message.content || "") });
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
            if (segmentIndex === lastContent && message.stats) appendStats(contentDiv, message.stats);
            timeline.appendChild(contentDiv);
          });
          div.appendChild(timeline);
          div.appendChild(createMessageActions({
            role: "assistant",
            content: String(message.content || ""),
            attachments: message.attachments || [],
            notify,
          }).element);
        }
        els.messages.appendChild(div);
      }
      for (const compaction of compactions) {
        if (Number(compaction?.display_index ?? 0) >= ordinal) appendCompactionMarker(els.messages, compaction);
      }
      if (state.pendingUser) {
        els.messages.appendChild(userTurnElement(state.pendingUser, { pending: true }));
      }
      state.historySig = signature;
    }
    renderLive();
    if (template.scroll) template.scroll.afterRender(scrollSnapshot);
    else els.messages.scrollTop = els.messages.scrollHeight;
    template.messageNav?.refresh?.();
  }

  async function refreshSessions({ query = state.sessionsQuery } = {}) {
    const cleanQuery = String(query || "").trim();
    const seq = ++state.sessionsRequestSeq;
    state.sessionsLoading = true;
    state.sessionsLoadingMore = false;
    state.sessionsError = "";
    if (state.sessionSearchClear && state.sessionSearchInput) {
      state.sessionSearchClear.hidden = !state.sessionSearchInput.value.trim();
    }
    renderSidebar();
    try {
      const data = await chatApi.sessions({ limit: SESSION_PAGE_SIZE, offset: 0, q: cleanQuery });
      if (seq !== state.sessionsRequestSeq) return;
      state.sessionsQuery = cleanQuery;
      state.sessions = data.sessions || [];
      state.sessionsTotal = Number.isFinite(data.total) ? data.total : state.sessions.length;
      state.sessionsHasMore = Boolean(data.has_more);
      if (!state.draft && !state.sessionId && state.sessions.length) {
        state.sessionId = state.sessions[0].id;
        setActiveSession(nodeId, "chat", state.sessionId);
      }
      if (state.draft) {
        renderSidebar();
        return;
      }
      if (state.sessionId) {
        if (!state.session || state.session.id !== state.sessionId) {
          await loadSession(state.sessionId);
        } else {
          renderSidebar();
        }
      } else {
        state.session = null;
        state.historySig = "";
        renderMessages();
        onSessionChange?.(null);
      }
    } catch (error) {
      if (seq !== state.sessionsRequestSeq) return;
      state.sessionsError = error?.message || String(error);
      throw error;
    } finally {
      if (seq === state.sessionsRequestSeq) {
        state.sessionsLoading = false;
        renderSidebar();
      }
    }
  }
  async function loadMoreSessions() {
    if (state.sessionsLoading || state.sessionsLoadingMore || !state.sessionsHasMore) return;
    const seq = ++state.sessionsRequestSeq;
    const query = state.sessionsQuery;
    const offset = state.sessions.length;
    const scrollTop = els.sidebarList?.scrollTop || 0;
    state.sessionsLoadingMore = true;
    renderSidebar();
    if (els.sidebarList) els.sidebarList.scrollTop = scrollTop;
    try {
      const data = await chatApi.sessions({ limit: SESSION_PAGE_SIZE, offset, q: query });
      if (seq !== state.sessionsRequestSeq || disposed) return;
      const seen = new Set(state.sessions.map(item => item.id));
      const additions = (data.sessions || []).filter(item => item && !seen.has(item.id));
      state.sessions = state.sessions.concat(additions);
      state.sessionsTotal = Number.isFinite(data.total) ? data.total : state.sessions.length;
      state.sessionsHasMore = Boolean(data.has_more);
      state.sessionsLoadingMore = false;
      renderSidebar();
      if (els.sidebarList) els.sidebarList.scrollTop = scrollTop;
    } catch (error) {
      if (seq !== state.sessionsRequestSeq) return;
      state.sessionsLoadingMore = false;
      state.sessionsError = error?.message || String(error);
      renderSidebar();
      setStatus(error.message || String(error), true);
    }
  }

  async function loadSession(id) {
    if (state.editing && state.editing.sessionId !== id) state.editing = null;
    if (!id) {
      state.session = null;
      state.pendingUser = null;
      state.historySig = "";
      renderMessages();
      renderSidebar();
      onSessionChange?.(null);
      return;
    }
    if (id !== state.sessionId) state.pendingUser = null;
    state.draft = false;
    if (state.scrollSession !== id) {
      template.scroll?.reset();
      state.scrollSession = id;
    }
    try {
      state.session = await chatApi.session(id);
      if (state.pendingUser && hasUserMessage(state.session.messages || [], state.pendingUser)) {
        state.pendingUser = null;
      }
      if (state.sessionId !== id) {
        state.sessionId = id;
        setActiveSession(nodeId, "chat", id);
      }
      renderSidebar();
      renderMessages();
      onSessionChange?.(state.session);
    } catch (error) {
      state.session = null;
      if (state.sessionId === id) {
        state.sessionId = "";
        setActiveSession(nodeId, "chat", "");
      }
      renderSidebar();
      renderMessages();
      onSessionChange?.(null);
      throw error;
    }
  }

  async function createSession(title = "") {
    const config = getConfig?.() || {};
    if (!config.provider) throw new Error("Configure providers in data/nex_agent/settings.toml first.");
    if (!config.model) throw new Error("No eligible model selected for this provider.");
    const record = await chatApi.createSession({
      provider: config.provider, model: config.model || "",
      thinking: config.thinking || "", title,
    });
    state.draft = false;
    state.sessionId = record.id;
    setActiveSession(nodeId, "chat", record.id);
    state.session = record;
    state.turn = null;
    state.historySig = "";
    template.scroll?.reset();
    state.scrollSession = record.id;
    renderSidebar();
    renderMessages();
    onSessionChange?.(record);
    return record;
  }

  async function ensureSession(message = "") {
    if (state.sessionId) {
      if (!state.session) await loadSession(state.sessionId);
      if (state.session) return state.session;
    }
    const record = await createSession(titleFromMessage(message));
    await refreshSessions().catch(() => {});
    return state.session || record;
  }

  async function newSession() {
    if (turnBusy() || state.starting || state.compacting) return;
    state.pendingUser = null;
    state.editing = null;
    state.sessionId = "";
    state.session = null;
    state.turn = null;
    state.draft = true;
    state.attachments = [];
    state.historySig = "";
    state.scrollSession = "";
    setActiveSession(nodeId, "chat", "");
    template.scroll?.reset();
    if (els.input) els.input.value = "";
    template.autoGrow();
    renderAttachments();
    renderMessages();
    renderSidebar();
    onSessionChange?.(null, { draft: true });
    syncControls();
    setStatus("New Chat session.");
  }

  async function deleteSession(id = state.sessionId) {
    const targetId = id || state.sessionId;
    if (!targetId || turnBusy() || state.starting || state.compacting) return false;
    try {
      await chatApi.deleteSession({ session_id: targetId });
      if (state.sessionId === targetId) {
        state.sessionId = "";
        state.session = null;
        state.turn = null;
        state.pendingUser = null;
        state.editing = null;
        state.draft = true;
        state.attachments = [];
        state.sessions = state.sessions.filter(item => item.id !== targetId);
        state.sessionsTotal = Math.max(0, state.sessionsTotal - 1);
        setActiveSession(nodeId, "chat", "");
        template.scroll?.reset();
        state.scrollSession = "";
        state.historySig = "";
        if (els.input) els.input.value = "";
        template.autoGrow();
        renderAttachments();
        renderMessages();
        renderSidebar();
        syncControls();
        onSessionChange?.(null, { draft: true });
      } else {
        state.sessions = state.sessions.filter(item => item.id !== targetId);
        state.sessionsTotal = Math.max(0, state.sessionsTotal - 1);
        renderSidebar();
      }
      setStatus("Chat session deleted.");
      return true;
    } catch (error) {
      setStatus(error.message || String(error), true);
      notify("error", error.message || String(error));
      throw error;
    }
  }
  async function updateConfig(config) {
    if (!state.sessionId || !state.session) return null;
    try {
      const record = await chatApi.updateConfig({
        session_id: state.sessionId,
        provider: config.provider,
        model: config.model,
        thinking: config.thinking || "",
      });
      state.session = record;
      onSessionChange?.(record);
      return record;
    } catch (error) {
      setStatus(error.message || String(error), true);
      throw error;
    }
  }

  async function uploadFiles(files) {
    if (state.uploading || turnBusy()) return;
    const list = Array.from(files || []);
    if (!list.length) return;
    const classified = classifyAttachmentFiles(list);
    const supported = classified.filter(entry => entry.kind !== "unsupported");
    const unsupportedNames = classified
      .filter(entry => entry.kind === "unsupported")
      .map(entry => entry.file.name || "file");
    if (!supported.length) {
      const message = `Unsupported attachment(s): ${unsupportedNames.join(", ")}. Allowed: PNG, JPEG, WebP images and ${TEXT_EXTENSIONS.join(", ")} files.`;
      setStatus(message, true);
      notify("warning", message);
      return;
    }
    const remaining = MAX_ATTACHMENTS - state.attachments.length;
    if (remaining <= 0) {
      setStatus(`Maximum ${MAX_ATTACHMENTS} attachments per message.`, true);
      return;
    }
    if (supported.length > remaining) {
      setStatus(`Maximum ${MAX_ATTACHMENTS} attachments per message (${remaining} slot(s) left).`, true);
      return;
    }
    const vision = getConfig?.().vision !== false;
    const queue = [];
    const refusedImages = [];
    for (const entry of supported) {
      if (entry.kind === "image" && !vision) {
        refusedImages.push(entry.file.name || "image");
      } else {
        queue.push(entry);
      }
    }
    if (!queue.length) {
      const message = "This model does not support vision; remove image attachments to send.";
      setStatus(message, true);
      notify("warning", message);
      return;
    }
    state.uploading = true;
    syncControls();
    let added = 0;
    try {
      for (const entry of queue) {
        const file = entry.file;
        if (entry.kind === "image") {
          setStatus(`Importing ${file.name || "image"}…`);
          const data = await fetchJSON("/api/assets", {
            method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file,
          });
          if (!data.asset) throw new Error("Image import failed.");
          state.attachments.push({
            asset: data.asset, label: file.name || "image",
            width: data.width || 0, height: data.height || 0,
          });
        } else {
          setStatus(`Uploading ${file.name || "text file"}…`);
          const data = await fetchJSON("/api/files", {
            method: "POST",
            headers: {
              "Content-Type": "application/octet-stream",
              "X-File-Name": encodeURIComponent(file.name || "file.txt"),
            },
            body: file,
          });
          if (!data.key) throw new Error("File upload failed.");
          state.attachments.push({
            kind: "text", store_key: data.key, label: file.name || "file.txt",
            size: file.size || 0,
          });
        }
        added += 1;
        renderAttachments();
        syncControls();
      }
      const skipped = [];
      if (unsupportedNames.length) skipped.push(`unsupported: ${unsupportedNames.join(", ")}`);
      if (refusedImages.length) {
        skipped.push(`images refused (model does not support vision): ${refusedImages.join(", ")}`);
      }
      if (skipped.length) {
        const message = `${added} attachment(s) added; refused ${skipped.join("; ")}.`;
        setStatus(message, true);
        notify("warning", message);
      } else {
        setStatus(`${added} attachment(s) added.`);
      }
    } catch (error) {
      setStatus(error.message || String(error), true);
      notify("error", error.message || String(error));
    } finally {
      state.uploading = false;
      syncControls();
    }
  }

  function attachmentPayload() {
    return state.attachments.map(item => {
      if (item.kind === "text" || item.store_key) {
        return { store_key: item.store_key, label: item.label || "" };
      }
      return { asset: item.asset, label: item.label || "" };
    });
  }

  async function pollTurn() {
    if (!state.turn || disposed) return;
    try {
      const turn = await chatApi.poll(state.turn.turn_id);
      state.pollErrors = 0;
      state.turn = turn;
      if (turn.tool_warning && turn.tools_capable === false) {
        const key = `${turn.turn_id}:tools`;
        if (state.noticeKey !== key) {
          state.noticeKey = key;
          notify("warning", turn.tool_warning);
        }
      }
      if (turn.web_tool_warning) {
        const key = `${turn.turn_id}:web`;
        if (state.webToolWarnKey !== key) {
          state.webToolWarnKey = key;
          notify("warning", turn.web_tool_warning);
        }
      }
      if (turnBusy(turn)) {
        syncControls();
        renderMessages();
        const loadingModel = turn.phase === "loading"
          || turn.compaction?.status === "running" || turn.status === "stopping";
        setStatus(turnStatusText(turn, getConfig?.().local), false, loadingModel);
        state.polling = setTimeout(() => pollTurn(), 200);
        return;
      }
      state.polling = null;
      state.turn = null;
      syncControls();
      await loadSession(turn.session_id || state.sessionId).catch(() => {});
      renderMessages();
      await refreshSessions().catch(() => {});
      if (turn.status === "error") {
        setStatus(turn.error || "Turn failed.", true);
        notify("error", turn.error || "Turn failed.");
      } else if (turn.status === "stopped") setStatus("Stopped.");
      else setStatus("Done.");
    } catch (error) {
      state.pollErrors += 1;
      if (state.pollErrors <= 2) {
        state.polling = setTimeout(() => pollTurn(), 500);
        setStatus("Reconnecting…", true, true);
        return;
      }
      state.pollErrors = 0;
      state.polling = null;
      state.turn = null;
      syncControls();
      renderMessages();
      setStatus(error.message || String(error), true);
      notify("error", error.message || String(error));
    }
  }

  async function sendMessage() {
    const input = els.input;
    const text = String(input?.value || "").trim();
    if (!text) { setStatus("Write a message first."); return; }
    if (state.starting || state.compacting) return;
    const compactCommand = parseCompactCommand(text);
    if (compactCommand) { await runCompact(compactCommand.instructions); return; }
    const config = getConfig?.() || {};
    if (!state.sessionId) {
      if (!config.provider) { setStatus("Configure providers in data/nex_agent/settings.toml first.", true); return; }
      if (!config.model) { setStatus("No eligible model selected for this provider.", true); return; }
    }
    if (state.attachments.some(item => item.asset) && config.vision === false) {
      setStatus("This model does not support vision; remove image attachments to send.", true);
      return;
    }
    state.starting = true;
    state.pendingUser = {
      content: text,
      attachments: state.attachments.map(item => ({ ...item })),
    };
    syncControls();
    renderMessages();
    setStatus("Sending…", false, true);
    const wasDraft = !state.sessionId;
    let createdSessionId = "";
    try {
      const session = await ensureSession(text);
      if (wasDraft) createdSessionId = session.id;
      const started = await chatApi.chat({
        session_id: session.id, message: text, attachments: attachmentPayload(),
      });
      if (started.session_id && started.session_id !== state.sessionId) {
        state.sessionId = started.session_id;
        setActiveSession(nodeId, "chat", started.session_id);
      }
      input.value = "";
      template.autoGrow();
      state.attachments = [];
      renderAttachments();
      state.starting = false;
      state.turn = {
        turn_id: started.turn_id, session_id: started.session_id,
        status: "running", phase: "loading", content: "", reasoning: "",
      };
      template.scroll?.reset();
      if (started.session_id) state.scrollSession = started.session_id;
      syncControls();
      renderMessages();
      setStatus(turnStatusText(state.turn, config.local), false, true);
      state.polling = setTimeout(() => pollTurn(), POLL_MS);
    } catch (error) {
      state.starting = false;
      state.pendingUser = null;
      if (createdSessionId) {
        await chatApi.deleteSession({ session_id: createdSessionId })
          .catch(() => {});
        state.sessionId = "";
        state.session = null;
        state.turn = null;
        state.draft = true;
        state.sessions = state.sessions.filter(item => item.id !== createdSessionId);
        setActiveSession(nodeId, "chat", "");
        state.historySig = "";
        renderMessages();
        renderSidebar();
        onSessionChange?.(null, { draft: true });
      }
      syncControls();
      renderMessages();
      setStatus(error.message || String(error), true);
      notify("error", error.message || String(error));
    }
  }

  async function stopTurn() {
    if (!state.turn?.turn_id) return;
    const turnId = state.turn.turn_id;
    try {
      const result = await chatApi.stop({ turn_id: turnId });
      state.turn = { ...state.turn, ...result };
      syncControls();
      if (!state.polling) state.polling = setTimeout(() => pollTurn(), 150);
    } catch (error) {
      setStatus(error.message || String(error), true);
    }
  }

  async function runCompact(instructions) {
    if (state.compacting) return;
    if (!state.sessionId) { setStatus("No Chat session.", true); return; }
    state.compacting = true;
    syncControls();
    setStatus("Compacting context…", false, true);
    try {
      const result = await chatApi.compact({
        session_id: state.sessionId, instructions: instructions || "",
      });
      if (els.input) els.input.value = "";
      template.autoGrow();
      await loadSession(state.sessionId);
      const message = `Context compacted: ${result.tokens_before} → ${result.tokens_after_est} tokens (≈ −${result.reduction} %)`;
      setStatus(message);
      notify("success", message);
    } catch (error) {
      setStatus(error.message || String(error), true);
      notify("error", error.message || String(error));
    } finally {
      state.compacting = false;
      syncControls();
    }
  }

  function webToolsSummary(payload) {
    if (!payload || typeof payload !== "object") {
      return { text: "Web tools: unavailable (status error)", level: "error",
        title: state.webToolsError || "Web tools status unavailable." };
    }
    const stateName = String(payload.state || "unavailable");
    const search = payload.search_provider ? String(payload.search_provider) : "";
    const fetchProvider = payload.fetch_provider ? String(payload.fetch_provider) : "";
    const providers = Array.isArray(payload.providers) ? payload.providers : [];
    const details = providers.map(item => {
      const caps = Object.entries(item.capabilities || {})
        .filter(([, enabled]) => enabled).map(([name]) => name).join("/");
      const keyInfo = item.api_key_env ? ` key_present=${Boolean(item.key_present)}` : "";
      return `${item.id} (${item.kind}): ${item.state}${keyInfo}${caps ? ` [${caps}]` : ""}${item.error ? ` — ${item.error}` : ""}`;
    });
    if (stateName === "ready") {
      const parts = [];
      if (search) parts.push(`search via ${search}`);
      if (fetchProvider) parts.push(`fetch via ${fetchProvider}`);
      return {
        text: `Web tools: ready${parts.length ? ` — ${parts.join(", ")}` : ""}`,
        level: "ok",
        title: details.join("\n") || "Web tools ready.",
      };
    }
    if (stateName === "unconfigured") {
      return {
        text: "Web tools: not configured",
        level: "muted",
        title: "No [web_tools] section in data/nex_agent/settings.toml; Chat works without web tools.",
      };
    }
    if (stateName === "missing_key") {
      const error = payload.error || providers.find(item => item.state === "missing_key")?.error || "";
      return { text: "Web tools: missing API key", level: "warn", title: error || "Missing API key." };
    }
    if (stateName === "invalid") {
      return { text: "Web tools: invalid configuration", level: "error",
        title: payload.error || "Invalid [web_tools] configuration." };
    }
    const error = payload.error || providers.find(item => item.error)?.error || "";
    return { text: "Web tools: unavailable", level: "warn", title: error || "No web tools provider is ready." };
  }

  function renderWebTools() {
    const el = state.webToolsEl;
    if (!el) return;
    const summary = webToolsSummary(state.webTools);
    const payload = state.webTools && typeof state.webTools === "object" ? state.webTools : null;
    const search = payload?.search_provider ? String(payload.search_provider) : "none";
    const fetchProvider = payload?.fetch_provider ? String(payload.fetch_provider) : "none";
    const active = Boolean(payload && payload.state === "ready");
    const tooltip = `search: ${search} · fetch: ${fetchProvider}`;
    el.classList.toggle("active", active);
    el.classList.toggle("inactive", !active);
    el.setAttribute("aria-label", tooltip);
    el.title = tooltip;
    el.dataset.state = payload ? String(payload.state || "") : "error";
    const signature = `${state.webTools?.state || "error"}:${state.webToolsError}:${state.webTools?.error || ""}`;
    if (state.webToolsNoticeKey !== signature) {
      state.webToolsNoticeKey = signature;
      const level = summary.level === "error" ? "error" : "warning";
      if (signature.startsWith("ready:")) {
        // ready state stays quiet; no toast spam.
      } else if (signature.startsWith("unconfigured:")) {
        notify("info", "Web tools are not configured; Chat works without web search/fetch.");
      } else {
        notify(level, `${summary.text}${summary.title ? ` — ${summary.title}` : ""}`);
      }
    }
  }

  async function refreshWebTools() {
    try {
      state.webTools = await fetchJSON("/api/nex_agent/web_tools");
      state.webToolsError = "";
    } catch (error) {
      state.webTools = null;
      state.webToolsError = error.message || String(error);
    }
    renderWebTools();
    return state.webTools;
  }

  function setActive(active) {
    state.active = Boolean(active);
    if (!state.active || state.loaded) return;
    state.loaded = true;
    refreshWebTools().catch(() => {});
    refreshSessions().catch(error => {
      setStatus(error.message || String(error), true);
    });
  }

  renderAttachments();
  syncControls();

  return {
    dispose: () => {
      if (state.disposed) return;
      state.disposed = true;
      disposed = true;
      if (state.polling) { clearTimeout(state.polling); state.polling = null; }
      if (state.sessionsSearchTimer) { clearTimeout(state.sessionsSearchTimer); state.sessionsSearchTimer = null; }
      if (sessionObserver) { sessionObserver.disconnect(); sessionObserver = null; }
      document.removeEventListener("click", onDocumentClick);
      state.composerViewer?.close({ restoreFocus: false });
      state.composerViewer = null;
      closeSessionModal();
      template.dispose();
    },
    setActive,
    refreshWebTools,
    getSession: () => state.session,
    isDraft: () => state.draft,
    updateConfig,
    showStatus: (text, error = false) => setStatus(text, error),
    isBusy: () => Boolean(turnBusy() || state.starting || state.compacting || state.uploading || state.editing?.busy),
    resetScroll: () => template.scroll?.reset(),
  };
}

registerAtelier({
  id: "chat",
  label: "Chat",
  order: 0,
  capabilities: CHAT_CAPABILITIES,
  slots: ["composer-extra", "notifications"],
  mount: (container, api) => mountChatAtelier(container, api),
});
