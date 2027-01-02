// Selection bar actions for nexAgent modal (PRD-040 T05).
import { createSessionApi } from "./session-turn.js";
import {
  configFromSession, activeAtelierSession, defaultsForProvider, modelEntry, modelEntryForConfig,
  modalEls, paintConfig, paintConfigFromActive, readConfigFromControls, defaultProfileId, updateMini, providerList,
} from "./provider-config.js";
import { setModalStatus, syncControls, clearStaleError } from "./modal-controls.js";

const promptSessionApi = createSessionApi("prompt");

export async function handleSelectorChange(state, kind, override = null) {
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

export function applySelectionBarConfig(state, changes) {
  if (state.configBusy) return;
  const isThinkingOnly = Object.hasOwn(changes, "thinking")
    && !Object.hasOwn(changes, "provider") && !Object.hasOwn(changes, "model");
  handleSelectorChange(state, isThinkingOnly ? "thinking" : "pair", changes);
}
