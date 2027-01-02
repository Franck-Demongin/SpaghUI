// Modal atelier mounting (Prompt/Code/Chat) for nexAgent (PRD-040 T05).
import { getAtelierModule } from "../ateliers/registry.js";
import { mountCodeAtelier } from "../ateliers/code.js";
import {
  readConfigFromControls, isLocalModel, paintConfigFromActive, updateMini,
} from "./provider-config.js";
import { syncControls, modelSupportsVision } from "./modal-controls.js";

export function mountModalAteliers(state, { codePane, chatPane, chatModule, atelierSupportsHitl }) {
  const codeLegacy = getAtelierModule("code");
  state.codeAtelier = codeLegacy?.mount
    ? codeLegacy.mount(codePane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        hitl: atelierSupportsHitl(state, "code"),
      }),
      onSessionChange: () => {
        if (state.activeAtelier === "code") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.codeBusy = Boolean(busy);
        syncControls(state);
      },
    })
    : mountCodeAtelier(codePane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        hitl: atelierSupportsHitl(state, "code"),
      }),
      onSessionChange: () => {
        if (state.activeAtelier === "code") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.codeBusy = Boolean(busy);
        syncControls(state);
      },
    });
  if (chatModule?.mount && chatPane) {
    state.chatAtelier = chatModule.mount(chatPane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        vision: modelSupportsVision(state),
      }),
      getProviders: () => state.providers,
      onSessionChange: (session, meta) => {
        if (meta?.draft && state.activeAtelier === "chat") {
          state.chatDraftConfig = state.selectionBarConfig
            ? { ...state.selectionBarConfig }
            : { ...readConfigFromControls(state) };
        }
        if (state.activeAtelier === "chat") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.chatBusy = Boolean(busy);
        syncControls(state);
      },
      notifications: state.notifier,
    });
  }
}
