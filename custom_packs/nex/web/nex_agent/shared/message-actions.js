// Shared message action bar for nexAgent ateliers (PRD-035).
// Reusable across ateliers: Chat is the first wiring. Pure DOM/vanilla module
// with icon pack integration, clipboard copy feedback and optional edit action.

import { iconSvg } from "../../shared/icons.js";
import { createAttachmentAction } from "./message-attachments.js";

const STYLE_ID = "nxa-message-actions-style";
const COPY_FEEDBACK_MS = 1200;

function ensureMessageActionsStyle(doc = typeof document !== "undefined" ? document : null) {
  if (!doc?.head || doc.getElementById?.(STYLE_ID)) return;
  const style = doc.createElement("style");
  style.id = STYLE_ID;
  style.textContent = `
.nxa-msg-actions { display:flex; align-items:center; gap:2px; min-height:20px;
  opacity:.72; transition:opacity 120ms ease; }
.nxa-msg-actions-user,
.nxa-msg-actions-assistant { justify-content:flex-start; margin-top:4px; }
.nxa-msg-actions:hover, .nxa-msg-actions:focus-within { opacity:1; }
.nxa-msg-action { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:0;
  padding:0; display:inline-flex; align-items:center; justify-content:center; border:0;
  border-radius:4px; background:transparent; color:#93a4b8; cursor:pointer; font:inherit; line-height:1; }
.nxa-msg-action:hover, .nxa-msg-action:focus-visible, .nxa-msg-action:disabled {
  background:transparent; border:0; }
.nxa-msg-action:hover:not(:disabled) { color:#e2e8f2; }
.nxa-msg-action:disabled { opacity:.32; cursor:default; }
.nxa-msg-action:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-msg-action svg { width:14px; height:14px; display:block; }
.nxa-msg-action.copied { color:var(--accent,#84efd5); }
.nxa-msg-action-feedback { position:absolute; width:1px; height:1px; margin:-1px; padding:0;
  overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; border:0; }
.nxa-msg.user.nxa-msg-editing { width:86%; max-width:86%; display:grid; gap:6px; padding-right:22px; }
.nxa-msg-edit-input { width:100%; box-sizing:border-box; min-height:64px; resize:vertical;
  background:#0f1620; color:#e2e8f2; border:1px solid #3c4d63; border-radius:5px;
  padding:6px 8px; font:inherit; font-size:13px; line-height:1.4; }
.nxa-msg-edit-input:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-msg-edit-hint { font-size:10px; color:#93a4b8; line-height:1.35; white-space:normal; }
.nxa-msg-edit-error { font-size:11px; color:#fca5a5; white-space:normal; }
.nxa-msg-edit-error[hidden] { display:none; }
.nxa-msg-edit-actions { display:flex; align-items:center; justify-content:flex-end; gap:6px; flex-wrap:wrap; }
@media (prefers-reduced-motion:reduce) { .nxa-msg-actions { transition:none; } }
`;
  doc.head.appendChild(style);
}

export async function copyTextToClipboard(text) {
  const value = String(text || "");
  if (!value) return false;
  try {
    if (typeof navigator !== "undefined" && navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(value);
      return true;
    }
  } catch {}
  try {
    const area = document.createElement("textarea");
    area.value = value;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    return Boolean(ok);
  } catch {
    return false;
  }
}

function actionButton(action, label) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "nxa-msg-action";
  button.dataset.action = action;
  button.setAttribute("aria-label", label);
  button.title = label;
  button.appendChild(iconSvg(action));
  return button;
}

export function createMessageActions({
  role = "assistant",
  content = "",
  attachments = [],
  getContent = null,
  canEdit = false,
  editDisabled = false,
  editTitle = "Edit message",
  editDisabledTitle = "Edit unavailable while the conversation is busy",
  copyTitle = "Copy message",
  onEdit = null,
  onCopy = null,
  notify = null,
} = {}) {
  if (typeof document === "undefined") {
    throw new TypeError("createMessageActions requires a DOM document.");
  }
  ensureMessageActionsStyle();
  const safeRole = role === "user" ? "user" : "assistant";
  const element = document.createElement("div");
  element.className = `nxa-msg-actions nxa-msg-actions-${safeRole}`;
  element.dataset.role = safeRole;
  let currentContent = String(content || "");
  let feedbackTimer = null;
  let editState = {
    disabled: Boolean(editDisabled),
    title: editDisabled ? editDisabledTitle : editTitle,
  };

  function readContent() {
    return String((typeof getContent === "function" ? getContent() : currentContent) ?? "");
  }

  const attachmentAction = createAttachmentAction({ attachments, notify });
  const copyButton = actionButton("copy", copyTitle);
  const feedback = document.createElement("span");
  feedback.className = "nxa-msg-action-feedback";
  feedback.setAttribute("role", "status");
  feedback.setAttribute("aria-live", "polite");

  function updateCopyState() {
    copyButton.disabled = !readContent().trim();
  }

  function restoreCopyFeedback() {
    copyButton.title = copyTitle;
    copyButton.setAttribute("aria-label", copyTitle);
    copyButton.classList.remove("copied");
    feedback.textContent = "";
  }

  function showCopyFeedback(ok) {
    const label = ok ? "Copied" : "Copy failed";
    copyButton.title = label;
    copyButton.setAttribute("aria-label", label);
    copyButton.classList.toggle("copied", ok);
    feedback.textContent = label;
    if (feedbackTimer) clearTimeout(feedbackTimer);
    feedbackTimer = setTimeout(() => {
      feedbackTimer = null;
      if (feedback.isConnected) restoreCopyFeedback();
      else restoreCopyFeedback();
    }, COPY_FEEDBACK_MS);
  }

  copyButton.addEventListener("click", async event => {
    event.stopPropagation();
    const value = readContent();
    if (!value.trim()) return;
    const ok = await copyTextToClipboard(value);
    showCopyFeedback(ok);
    if (!ok && typeof notify === "function") notify("error", "Could not copy message.");
    onCopy?.(value, ok);
  });

  let editButton = null;
  function updateEditState() {
    if (!editButton) return;
    editButton.disabled = Boolean(editState.disabled);
    const title = editState.title || editTitle;
    editButton.title = title;
    editButton.setAttribute("aria-label", title);
  }

  if (attachmentAction) element.appendChild(attachmentAction.button);
  element.appendChild(copyButton);
  if (canEdit) {
    editButton = actionButton("edit", editTitle);
    editButton.addEventListener("click", event => {
      event.stopPropagation();
      if (editState.disabled) return;
      onEdit?.();
    });
    element.appendChild(editButton);
    updateEditState();
  }
  element.appendChild(feedback);
  updateCopyState();

  return {
    element,
    attachmentAction,
    copyButton,
    editButton,
    setContent(next) {
      currentContent = String(next || "");
      updateCopyState();
    },
    setEditState(next = {}) {
      const disabled = next.disabled !== undefined ? Boolean(next.disabled) : editState.disabled;
      const title = next.title || (next.disabled !== undefined
        ? (disabled ? editDisabledTitle : editTitle)
        : (editState.title || editTitle));
      editState = { disabled, title };
      updateEditState();
    },
    dispose() {
      if (feedbackTimer) clearTimeout(feedbackTimer);
      feedbackTimer = null;
      attachmentAction?.dispose?.();
    },
  };
}
