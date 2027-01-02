// Shared message action bar for nexAgent ateliers (PRD-035).
// Reusable across ateliers: Chat is the first wiring. Pure DOM/vanilla module
// with icon pack integration, clipboard copy feedback and optional edit action.

import { iconSvg } from "../../shared/icons.js";
import { ensurePackStyles } from "../../shared/styles.js";
import { createAttachmentAction } from "./message-attachments.js";

const COPY_FEEDBACK_MS = 1200;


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
  ensurePackStyles();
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
    if (!ok && typeof notify === "function") notify("alert", "Could not copy message.");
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
