// Shared modal shell for nexAgent (PRD-029 T07): backdrop/panel, header,
// provider/model/thinking bar, dynamic atelier tabs, pane host and global
// overlays. Prompt/Code legacy panes and new atelier modules mount into it.

export function createModalShell() {
  const backdrop = document.createElement("div");
  backdrop.className = "nxa-backdrop";
  backdrop.innerHTML = `
    <div class="nxa-panel" tabindex="-1" role="dialog" aria-label="nexAgent">
      <div class="nxa-head">
        <h2>◉ nexAgent <span class="nxa-version" hidden></span></h2>
        <span class="nxa-spacer"></span>
        <button type="button" class="nxa-btn nxa-refresh">Refresh providers</button>
        <button type="button" class="nxa-btn nxa-release" title="Unload all local models (servers stay up)">Release local models</button>
        <button type="button" class="nxa-btn nxa-close">Close</button>
      </div>
      <div class="nxa-config" hidden>
        <label class="nxa-field">Provider <span class="nxa-provider-row"><select class="nxa-provider"></select><button type="button" class="nxa-btn nxa-refresh-provider" title="Refresh this provider" aria-label="Refresh this provider">↻</button></span></label>
        <label class="nxa-field">Model <select class="nxa-model"></select></label>
        <label class="nxa-field">Thinking <select class="nxa-thinking"></select></label>
      </div>
      <div class="nxa-tabs-bar">
        <div class="nxa-tabs" role="tablist" aria-label="nexAgent ateliers"></div>
        <div class="nxa-tabs-status"></div>
      </div>
      <div class="nxa-pane-host"></div>
    </div>
    <div class="nxa-busy-backdrop" aria-live="assertive" aria-busy="true">
      <div class="nxa-busy" role="alertdialog" aria-modal="true" aria-label="Preparing prompt">
        <div class="nxa-spinner" aria-hidden="true"></div>
        <div>
          <div class="nxa-busy-title nxa-busy-title"></div>
          <div class="nxa-busy-msg"></div>
          <div class="nxa-busy-elapsed"></div>
        </div>
      </div>
    </div>`;
  const panel = backdrop.querySelector(".nxa-panel");
  const tabs = backdrop.querySelector(".nxa-tabs");
  const tabsStatus = backdrop.querySelector(".nxa-tabs-status");
  const paneHost = backdrop.querySelector(".nxa-pane-host");
  const version = backdrop.querySelector(".nxa-version");
  return { backdrop, panel, tabs, tabsStatus, paneHost, version };
}

export function renderShellTabs(host, ateliers, activeId = "") {
  if (!host) return;
  const items = (Array.isArray(ateliers) ? ateliers : []).filter(item => item && item.id);
  host.replaceChildren();
  for (const item of items) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "nxa-tab";
    button.dataset.atelier = String(item.id);
    button.setAttribute("role", "tab");
    const active = String(item.id) === String(activeId);
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", active ? "true" : "false");
    button.textContent = String(item.label || item.id);
    host.appendChild(button);
  }
}

export function collectModalEls(backdrop) {
  return {
  panel: backdrop.querySelector(".nxa-panel"),
  provider: backdrop.querySelector(".nxa-provider"),
  model: backdrop.querySelector(".nxa-model"),
  thinking: backdrop.querySelector(".nxa-thinking"),
  profile: backdrop.querySelector(".nxa-profile"),
  sourcePrompt: backdrop.querySelector(".nxa-source-prompt"),
  instructions: backdrop.querySelector(".nxa-instructions"),
  sourceLinked: backdrop.querySelector(".nxa-source-linked"),
  instructionsLinked: backdrop.querySelector(".nxa-instructions-linked"),
  inputsCount: backdrop.querySelector(".nxa-inputs-count"),
  badges: backdrop.querySelector(".nxa-badges"),
  modelWarning: backdrop.querySelector(".nxa-model-warning"),
  visionWarning: backdrop.querySelector(".nxa-vision-warning"),
  compose: backdrop.querySelector(".nxa-compose"),
  attachmentList: backdrop.querySelector(".nxa-attachment-list"),
  attachmentsCount: backdrop.querySelector(".nxa-attachments-count"),
  addImage: backdrop.querySelector(".nxa-add-image"),
  addRender: backdrop.querySelector(".nxa-add-render"),
  fileInput: backdrop.querySelector(".nxa-file-input"),
  msgs: backdrop.querySelector(".nxa-msgs"),
  jumpBottom: backdrop.querySelector(".nxa-pane-prompt .nxa-jump-bottom"),
  input: backdrop.querySelector(".nxa-input"),
  action: backdrop.querySelector(".nxa-action"),
  iconSend: backdrop.querySelector(".nxa-icon-send"),
  iconStop: backdrop.querySelector(".nxa-icon-stop"),
  errors: backdrop.querySelector(".nxa-validation-errors"),
  status: backdrop.querySelector(".nxa-status"),
  busyBackdrop: backdrop.querySelector(".nxa-busy-backdrop"),
  busyTitle: backdrop.querySelector(".nxa-busy-title"),
  busyMsg: backdrop.querySelector(".nxa-busy-msg"),
  busyElapsed: backdrop.querySelector(".nxa-busy-elapsed"),
  sessions: backdrop.querySelector(".nxa-sessions"),
  newBtn: backdrop.querySelector(".nxa-new"),
  deleteBtn: backdrop.querySelector(".nxa-delete-session"),
  refreshBtn: backdrop.querySelector(".nxa-refresh"),
  refreshProviderBtn: backdrop.querySelector(".nxa-refresh-provider"),
  releaseBtn: backdrop.querySelector(".nxa-release"),
  closeBtn: backdrop.querySelector(".nxa-close"),
  };
}

