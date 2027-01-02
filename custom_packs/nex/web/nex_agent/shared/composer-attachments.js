// Shared composer attachment helpers (PRD-044): single-picker accept list,
// limits and pure file classification (image / text / unsupported) used by the
// Chat composer before uploading to the existing asset/file endpoints.

import { iconSvg } from "../../shared/icons.js";
import { fetchJSON } from "./http.js";
import {
  closeAttachmentPopover, openAttachmentViewer,
} from "./message-attachments.js";

export const MAX_ATTACHMENTS = 4;
export const IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp"];
export const IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".webp"];
export const TEXT_EXTENSIONS = [".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".xml", ".log"];
export const ATTACHMENT_ACCEPT = [
  ...IMAGE_TYPES,
  ...TEXT_EXTENSIONS,
  "text/plain",
].join(",");

function fileExtension(name) {
  const value = String(name || "").trim().toLowerCase();
  const dot = value.lastIndexOf(".");
  return dot >= 0 ? value.slice(dot) : "";
}

export function classifyAttachmentFile(file) {
  if (!file || typeof file !== "object") return "unsupported";
  const ext = fileExtension(file.name);
  const mime = String(file.type || "").toLowerCase().split(";")[0].trim();
  if (IMAGE_EXTENSIONS.includes(ext)) return "image";
  if (TEXT_EXTENSIONS.includes(ext)) return "text";
  if (IMAGE_TYPES.includes(mime)) return "image";
  return "unsupported";
}

export function classifyAttachmentFiles(files) {
  return Array.from(files || []).map(file => ({
    file,
    kind: classifyAttachmentFile(file),
  }));
}

// Shared composer attachment controller (PRD-044/PRD-045): one implementation
// for the Chat composer and the inline user-message editor. Owns the mixed
// picker, upload queue, quota/vision rules, badges and the shared viewer.

export function createComposerAttachments({
  items: initialItems = [],
  badgesHost: initialBadgesHost = null,
  getVision = () => true,
  isBlocked = () => false,
  notify = () => {},
  setStatus = () => {},
  onItemsChange = () => {},
  onBusyChange = () => {},
} = {}) {
  const items = Array.isArray(initialItems) ? initialItems : [];
  let badgesHost = initialBadgesHost;
  let attach = null;
  let fileInput = null;
  let viewer = null;
  let uploading = false;
  let disabled = false;

  function closeViewer() {
    viewer?.close({ restoreFocus: false });
    viewer = null;
  }

  function syncControls() {
    if (!attach && !fileInput) return;
    const quotaReached = items.length >= MAX_ATTACHMENTS;
    const title = quotaReached
      ? `Maximum ${MAX_ATTACHMENTS} attachments reached`
      : "Add attachments (images or text files)";
    if (attach) {
      attach.disabled = Boolean(disabled || uploading || quotaReached);
      attach.title = title;
    }
    if (fileInput) fileInput.disabled = Boolean(disabled || uploading || quotaReached);
  }

  function ensureControls() {
    if (attach && fileInput) return;
    fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.className = "nxa-file-input nxa-composer-file-input";
    fileInput.accept = ATTACHMENT_ACCEPT;
    fileInput.multiple = true;
    fileInput.hidden = true;
    attach = document.createElement("button");
    attach.type = "button";
    attach.className = "nxa-btn nxa-composer-attach";
    attach.title = "Add attachments (images or text files)";
    attach.setAttribute("aria-label", "Add attachments");
    attach.appendChild(iconSvg("plus"));
    attach.addEventListener("click", () => {
      if (attach.disabled) return;
      fileInput.click();
    });
    fileInput.addEventListener("change", () => {
      addFiles(fileInput.files);
      fileInput.value = "";
    });
    syncControls();
  }

  function mountControls(host) {
    if (!host) return;
    ensureControls();
    host.append(attach, fileInput);
    syncControls();
  }

  function openViewer(index, trigger) {
    if (!items.length) return;
    closeAttachmentPopover();
    closeViewer();
    viewer = openAttachmentViewer(items, index, { trigger });
  }

  function render() {
    syncControls();
    if (!badgesHost) return;
    closeViewer();
    badgesHost.replaceChildren();
    items.forEach((item, index) => {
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
        openViewer(index, preview);
      });
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "nxa-attachment-remove";
      remove.textContent = "×";
      remove.title = "Remove attachment";
      remove.setAttribute("aria-label", `Remove ${item.label || "attachment"}`);
      remove.addEventListener("click", () => {
        if (uploading || isBlocked()) return;
        items.splice(index, 1);
        render();
        onItemsChange();
      });
      chip.append(preview, remove);
      badgesHost.appendChild(chip);
    });
    if (items.length) {
      const count = document.createElement("span");
      count.className = "nxa-muted nxa-chat-attachments-count";
      count.textContent = `${items.length}/${MAX_ATTACHMENTS}`;
      badgesHost.appendChild(count);
    }
  }

  async function addFiles(files) {
    if (uploading || isBlocked()) return;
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
    const remaining = MAX_ATTACHMENTS - items.length;
    if (remaining <= 0) {
      setStatus(`Maximum ${MAX_ATTACHMENTS} attachments per message.`, true);
      return;
    }
    if (supported.length > remaining) {
      setStatus(`Maximum ${MAX_ATTACHMENTS} attachments per message (${remaining} slot(s) left).`, true);
      return;
    }
    const vision = getVision() !== false;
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
    uploading = true;
    syncControls();
    onBusyChange(true);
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
          items.push({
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
          items.push({
            kind: "text", store_key: data.key, label: file.name || "file.txt",
            size: file.size || 0,
          });
        }
        added += 1;
        render();
        onItemsChange();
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
      uploading = false;
      syncControls();
      onBusyChange(false);
    }
  }

  function payload() {
    return items.map(item => {
      if (item.kind === "text" || item.store_key) {
        return { store_key: item.store_key, label: item.label || "" };
      }
      return { asset: item.asset, label: item.label || "" };
    });
  }

  function setDisabled(next) {
    disabled = Boolean(next);
    syncControls();
  }

  function mount({ badgesHost: nextBadgesHost = badgesHost, controlsHost = null } = {}) {
    badgesHost = nextBadgesHost;
    if (controlsHost) mountControls(controlsHost);
    render();
  }

  return {
    items,
    mount,
    mountControls,
    render,
    addFiles,
    payload,
    setDisabled,
    isUploading: () => uploading,
    isDisabled: () => Boolean(disabled || uploading),
    dispose() {
      closeViewer();
      attach?.remove();
      fileInput?.remove();
      attach = null;
      fileInput = null;
    },
  };
}
