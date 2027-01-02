// Modal status/busy/controls helpers for nexAgent (PRD-040 T05).
// Extracted from index.js; depends on provider-config helpers.
import { currentRender } from "../../shared/render-source.js";
import { turnStatusText as sharedTurnStatusText, FR_PROMPT_TURN_LABELS } from "./format.js";
import {
  modalEls, providerEntry, modelEntry, providerList, modelBlockReason, updateSelectionBar, isLocalModel,
} from "./provider-config.js";

export function setModalStatus(state, text, error = false, busy = false) {
  const els = modalEls(state);
  const next = text || "";
  if (els.status.textContent !== next) els.status.textContent = next;
  els.status.classList.toggle("error", Boolean(error));
  els.status.classList.toggle("busy", Boolean(busy));
  els.status.toggleAttribute("aria-busy", Boolean(busy));
  if (!busy) delete els.status.dataset.busyText;
}

export function turnStatusText(state) {
  return sharedTurnStatusText(state.turn, {
    localModel: isLocalModel(state),
    labels: FR_PROMPT_TURN_LABELS,
  });
}

export function setBusyStatus(state) {
  const els = modalEls(state);
  const text = turnStatusText(state);
  if (els.status.classList.contains("busy") && els.status.dataset.busyText === text) return;
  setModalStatus(state, text, false, true);
  els.status.dataset.busyText = text;
}

export function clearStaleError(state) {
  const els = state.modal?.els;
  if (!els || state.turn) return;
  if (els.status.classList.contains("error")) setModalStatus(state, "");
}

export function setValidationErrors(state, text) {
  const els = modalEls(state);
  if (!text) {
    els.errors.hidden = true;
    els.errors.textContent = "";
    return;
  }
  els.errors.textContent = text;
  els.errors.hidden = false;
}

export function showBusy(state, profile) {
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

export function hideBusy(state) {
  if (state.busyTimer) { clearInterval(state.busyTimer); state.busyTimer = null; }
  const els = state.modal?.els;
  if (els?.busyBackdrop) els.busyBackdrop.classList.remove("open");
}

export function modelSupportsVision(state) {
  const model = modelEntry(state);
  if (!state.providers) return true;
  return Boolean(model?.capabilities?.vision);
}

export function sessionHasImages(state) {
  return (state.session?.messages || []).some(message =>
    message && message.role === "user" && Array.isArray(message.attachments) && message.attachments.length);
}

export function syncControls(state) {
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
