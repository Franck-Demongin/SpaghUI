// Mutualized provider/model/thinking selection bar for nexAgent (PRD-032).
// Reusable by every atelier: callers feed providers payload + active session
// config via update() and handle pair/thinking selections through callbacks.
// No backend/session knowledge lives here; no secrets are ever rendered.

const STYLE_ID = "nxa-selection-bar-style";

function ensureSelectionBarStyle(documentRef = document) {
  if (!documentRef?.head || documentRef.getElementById?.(STYLE_ID)) return;
  const style = documentRef.createElement("style");
  style.id = STYLE_ID;
  style.textContent = `
.nxa-tabs-status { display:flex; align-items:center; gap:6px; margin-left:auto; padding:0 0 5px;
  min-width:0; max-width:72%; }
.nxa-selection-bar { position:relative; display:flex; align-items:center; gap:4px; min-width:0;
  max-width:100%; }
.nxa-selector-badge { display:inline-flex; align-items:center; gap:5px; height:24px; min-height:0;
  box-sizing:border-box; padding:0 6px; border:1px solid #2a3849; border-radius:4px; background:#111a24; color:#dce6f2;
  font:inherit; font-size:11px; line-height:1; cursor:pointer; min-width:0; }
.nxa-selector-badge:hover { background:#172230; border-color:#3c4d63; }
.nxa-selector-badge:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-selector-badge:disabled { opacity:.55; cursor:default; }
.nxa-provider-badge { max-width:220px; }
.nxa-provider-dot { flex:0 0 auto; width:8px; height:8px; border-radius:50%; display:inline-block;
  background:#7f90a3; box-shadow:0 0 0 1px rgba(0,0,0,.25); }
.nxa-provider-dot[data-state="active"] { background:#7cc9ba; }
.nxa-provider-dot[data-state="waiting"] { background:#f2c879; }
.nxa-provider-dot[data-state="error"] { background:#fca5a5; }
.nxa-provider-spinner { display:none; flex:0 0 auto; width:10px; height:10px; box-sizing:border-box;
  border:1.5px solid #3c4d63; border-top-color:#7cc9ba; border-radius:50%;
  animation:nxa-selection-spin .8s linear infinite; }
.nxa-provider-badge[data-pending="true"] .nxa-provider-dot { display:none; }
.nxa-provider-badge[data-pending="true"] .nxa-provider-spinner { display:inline-block; }
.nxa-provider-badge[data-pending="true"]:disabled { opacity:1; cursor:progress; }
@keyframes nxa-selection-spin { to { transform:rotate(360deg); } }
.nxa-provider-label, .nxa-thinking-label { min-width:0; overflow:hidden; text-overflow:ellipsis;
  white-space:nowrap; }
.nxa-thinking-badge { max-width:150px; }
.nxa-selector-chevron { flex:0 0 auto; color:#7f90a3; font-size:9px; line-height:1; }
.nxa-options-menu-btn { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:24px;
  padding:0; display:inline-flex; align-items:center; justify-content:center; border:1px solid transparent;
  border-radius:4px; background:transparent; color:#7f90a3; cursor:default; font:inherit; font-size:15px;
  line-height:1; opacity:.6; }
.nxa-options-menu-btn[aria-disabled="true"] { pointer-events:none; }
.nxa-options-menu-btn:hover { background:rgba(255,255,255,.04); color:#dce6f2; }
.nxa-options-menu-btn:focus-visible { outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-provider-menu { position:absolute; top:calc(100% + 6px); right:0; z-index:60; display:flex;
  width:min(560px, calc(100vw - 60px)); height:360px; max-height:min(360px, 68vh); overflow:hidden;
  background:#192331; border:1px solid #3c4d63; border-radius:6px; box-shadow:0 10px 26px rgba(0,0,0,.45); }
.nxa-provider-menu[hidden], .nxa-thinking-menu[hidden] { display:none; }
.nxa-provider-menu-col { flex:1 1 0; min-width:0; display:flex; flex-direction:column; min-height:0; }
.nxa-provider-menu-providers { flex:0 0 214px; width:214px; border-right:1px solid #2a3849; }
.nxa-provider-menu-models { flex:1 1 auto; min-width:0; }
.nxa-provider-menu-heading { display:flex; align-items:center; gap:5px; padding:6px 8px;
  font-size:10px; font-weight:600; color:#93a4b8; border-bottom:1px solid #2a3849; background:#141c27; }
.nxa-provider-menu-heading-icon { width:12px; height:12px; display:inline-flex; align-items:center;
  justify-content:center; color:#7f90a3; flex:0 0 auto; }
.nxa-provider-menu-heading-icon svg { width:12px; height:12px; display:block; }
.nxa-provider-menu-list { flex:1; min-height:0; overflow:auto; padding:4px; display:grid; gap:2px;
  align-content:start; }
.nxa-provider-option, .nxa-model-option, .nxa-thinking-option { width:100%; box-sizing:border-box;
  min-height:28px; padding:4px 7px; border:1px solid transparent; border-radius:3px; background:transparent;
  color:#dce6f2; cursor:pointer; font:inherit; font-size:11px; line-height:1.3; text-align:left;
  overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.nxa-provider-menu-models .nxa-provider-menu-list { align-content:start; }
.nxa-model-option { display:grid; gap:2px; min-height:38px; padding:4px 7px; white-space:normal; }
.nxa-model-top { display:flex; align-items:center; gap:4px; min-width:0; }
.nxa-model-name { flex:1 1 auto; min-width:0; overflow:hidden; text-overflow:ellipsis;
  white-space:nowrap; }
.nxa-model-caps { display:inline-flex; align-items:center; gap:3px; flex:0 0 auto; color:#7f90a3; }
.nxa-model-option.selected .nxa-model-caps { color:#b9c7d6; }
.nxa-model-cap { width:12px; height:12px; display:inline-flex; align-items:center; justify-content:center;
  flex:0 0 auto; }
.nxa-model-cap svg { width:12px; height:12px; display:block; }
.nxa-model-meta { min-width:0; font-size:10px; color:#7f90a3; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.nxa-model-option.selected .nxa-model-meta { color:#b9c7d6; }
.nxa-provider-option:hover, .nxa-model-option:hover, .nxa-thinking-option:hover { background:#202b39; }
.nxa-provider-option:focus-visible, .nxa-model-option:focus-visible, .nxa-thinking-option:focus-visible {
  outline:2px solid #93a4b8; outline-offset:-2px; }
.nxa-provider-option.selected, .nxa-model-option.selected, .nxa-thinking-option.selected {
  background:#24384b; border-color:#3a4d63; color:#f0f6fc; }
.nxa-provider-option.active, .nxa-model-option.active { font-weight:600; }
.nxa-provider-option.error, .nxa-model-option.error { color:#fca5a5; }
.nxa-provider-option:disabled, .nxa-model-option:disabled, .nxa-thinking-option:disabled {
  opacity:.45; cursor:default; }
.nxa-menu-empty { padding:8px; font-size:11px; color:#7f90a3; line-height:1.35; white-space:normal; }
.nxa-thinking-menu { position:absolute; top:calc(100% + 6px); right:0; z-index:60; min-width:160px;
  max-height:260px; overflow:auto; padding:4px; display:grid; gap:2px; background:#192331;
  border:1px solid #3c4d63; border-radius:6px; box-shadow:0 10px 26px rgba(0,0,0,.45); }
@media (prefers-reduced-motion:reduce) {
  .nxa-selector-badge, .nxa-provider-option, .nxa-model-option, .nxa-thinking-option { transition:none; }
  .nxa-provider-spinner { animation:none; border-top-color:#7cc9ba; }
}
`;
  documentRef.head.appendChild(style);
}

function makeElement(tag, className = "", text = "") {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function makeSvg(paths = [], circles = []) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.8");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  for (const d of paths) {
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", d);
    svg.appendChild(path);
  }
  for (const [cx, cy, r] of circles) {
    const circle = document.createElementNS(ns, "circle");
    circle.setAttribute("cx", String(cx)); circle.setAttribute("cy", String(cy)); circle.setAttribute("r", String(r));
    svg.appendChild(circle);
  }
  return svg;
}

function makeHeading(label, iconPaths) {
  const heading = makeElement("div", "nxa-provider-menu-heading");
  const icon = makeElement("span", "nxa-provider-menu-heading-icon");
  icon.appendChild(makeSvg(iconPaths));
  const text = makeElement("span", "nxa-provider-menu-heading-label", label);
  heading.append(icon, text);
  return heading;
}

function formatContext(value) {
  const n = Number(value);
  if (!Number.isFinite(n) || n <= 0) return "";
  if (n >= 1000000) return `${Number((n / 1000000).toFixed(1))}M`;
  if (n >= 1000) return `${Math.round(n / 1000)}k`;
  return String(n);
}

function formatSize(model) {
  const bytes = Number(model.size_bytes ?? model.size);
  if (Number.isFinite(bytes) && bytes > 0) {
    if (bytes >= 1024 ** 3) return `${(bytes / 1024 ** 3).toFixed(1)} GB`;
    if (bytes >= 1024 ** 2) return `${Math.round(bytes / 1024 ** 2)} MB`;
  }
  const params = model.parameters ?? model.parameter_count;
  if (typeof params === "string" && params.trim()) return params.trim();
  if (Number.isFinite(Number(params)) && Number(params) > 0) {
    const n = Number(params);
    if (n >= 1e9) return `${Number((n / 1e9).toFixed(1))}B`;
    if (n >= 1e6) return `${Number((n / 1e6).toFixed(1))}M`;
  }
  const quant = model.quantization ?? model.quant;
  if (typeof quant === "string" && quant.trim()) return quant.trim();
  return "";
}

function modelMetaText(model) {
  const parts = [];
  const caps = model?.capabilities && typeof model.capabilities === "object" ? model.capabilities : {};
  const context = formatContext(caps.context_window ?? model?.context_window);
  if (context) parts.push(`ctx ${context}`);
  const size = formatSize(model || {});
  if (size) parts.push(size);
  if (model?.error) parts.push(String(model.error));
  else if (model?.state && model.state !== "ready") parts.push(String(model.state));
  return parts.join(" · ");
}

function modelCapabilities(model) {
  const caps = model?.capabilities && typeof model.capabilities === "object" ? model.capabilities : {};
  const items = [];
  if (caps.tools !== false) {
    items.push({
      key: "tools", label: "Tools",
      icon: [makeSvg(["M14.7 6.3a4 4 0 0 0-5 5L3 18l3 3 6.7-6.7a4 4 0 0 0 5-5l-2.3 2.3-2.5-2.5 2.8-2.8z"])],
    });
  }
  if (caps.vision) {
    items.push({
      key: "vision", label: "Vision",
      icon: [makeSvg(["M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12z"], [[12, 12, 2.5]])],
    });
  }
  const thinking = model?.thinking && typeof model.thinking === "object" ? model.thinking : {};
  if (thinking.supported || (Array.isArray(thinking.values) && thinking.values.length)) {
    items.push({
      key: "thinking", label: "Thinking",
      icon: [makeSvg(["M12 3a6 6 0 0 0-3.5 10.9V17h7v-3.1A6 6 0 0 0 12 3z", "M9 20h6"])],
    });
  }
  if (model?.local) {
    items.push({
      key: "local", label: "Local",
      icon: [makeSvg(["M4 5h16v6H4z", "M4 13h16v6H4z", "M8 8h.01", "M8 16h.01"])],
    });
  }
  return items;
}

function modelText(model) {
  if (!model || typeof model !== "object") return "";
  const id = String(model.id || "");
  const parts = [id];
  const label = String(model.label || "");
  if (label && label !== id) parts.push(label);
  let text = parts.join(" — ");
  const state = String(model.state || "");
  if (state && state !== "ready") text += ` · ${state}`;
  if (model.error) text += ` — ${model.error}`;
  return text;
}

function modelTextName(model) {
  if (!model || typeof model !== "object") return "";
  const id = String(model.id || "");
  const label = String(model.label || "");
  if (label && label !== id) return `${id} — ${label}`;
  return id;
}

export function selectionStatus(providersPayload, config = {}) {
  const providers = Array.isArray(providersPayload)
    ? providersPayload
    : (Array.isArray(providersPayload?.providers) ? providersPayload.providers : null);
  if (!providers) return { state: "error", title: "Providers unavailable" };
  const providerId = String(config?.provider || "");
  const modelId = String(config?.model || "");
  if (!providerId) return { state: "error", title: "No provider configured" };
  const provider = providers.find(item => item && String(item.id) === providerId);
  if (!provider) return { state: "error", title: `Provider ${providerId} unavailable` };
  if (provider.key_required && !provider.key_present) {
    return { state: "error", title: `Missing API key for ${providerId}` };
  }
  if (provider.inventory_state === "error") {
    return { state: "error", title: provider.error || `Inventory unavailable for ${providerId}` };
  }
  if (!modelId) return { state: "error", title: `No model selected for ${providerId}` };
  const models = Array.isArray(provider.models) ? provider.models : [];
  const model = models.find(item => item && String(item.id) === modelId);
  if (!model) return { state: "error", title: `Model ${modelId} unavailable for ${providerId}` };
  if (model.error || model.state === "failed") {
    return { state: "error", title: model.error || `Model ${modelId} failed` };
  }
  if (model.state === "loading") return { state: "waiting", title: `Loading model ${modelId}` };
  const localOrManaged = Boolean(
    provider.local || model.local || provider.lifecycle === "managed",
  );
  if (provider.inventory_state === "degraded") {
    if (localOrManaged) {
      return { state: "active", title: `${providerId}/${modelId} available (starts on demand)` };
    }
    return {
      state: "error",
      title: provider.error || provider.warning || `Provider ${providerId} unreachable`,
    };
  }
  if (model.state === "unverified") {
    if (localOrManaged) {
      return { state: "active", title: `${providerId}/${modelId} available (starts on demand)` };
    }
    return { state: "error", title: provider.warning || `Model ${modelId} unavailable` };
  }
  return { state: "active", title: `${providerId}/${modelId} ready` };
}

export function createSelectionBar({
  onSelectProviderModel = null,
  onSelectThinking = null,
  onOpenOptions = null,
} = {}) {
  ensureSelectionBarStyle(document);
  const root = makeElement("div", "nxa-selection-bar");

  const providerBadge = makeElement("button", "nxa-provider-badge nxa-selector-badge");
  providerBadge.type = "button";
  providerBadge.setAttribute("aria-haspopup", "menu");
  providerBadge.setAttribute("aria-expanded", "false");
  providerBadge.title = "Select provider and model";
  const dot = makeElement("span", "nxa-provider-dot");
  dot.dataset.state = "waiting";
  dot.setAttribute("aria-hidden", "true");
  const spinner = makeElement("span", "nxa-provider-spinner");
  spinner.setAttribute("aria-hidden", "true");
  const providerLabel = makeElement("span", "nxa-provider-label", "No provider");
  const providerChevron = makeElement("span", "nxa-selector-chevron", "▾");
  providerChevron.setAttribute("aria-hidden", "true");
  providerBadge.append(spinner, dot, providerLabel, providerChevron);

  const thinkingBadge = makeElement("button", "nxa-thinking-badge nxa-selector-badge");
  thinkingBadge.type = "button";
  thinkingBadge.setAttribute("aria-haspopup", "menu");
  thinkingBadge.setAttribute("aria-expanded", "false");
  thinkingBadge.title = "Thinking level";
  const thinkingLabel = makeElement("span", "nxa-thinking-label", "Thinking: n/a");
  const thinkingChevron = makeElement("span", "nxa-selector-chevron", "▾");
  thinkingChevron.setAttribute("aria-hidden", "true");
  thinkingBadge.append(thinkingLabel, thinkingChevron);
  thinkingBadge.disabled = true;

  const optionsBtn = makeElement("button", "nxa-options-menu-btn");
  optionsBtn.type = "button";
  optionsBtn.setAttribute("aria-label", "More options (coming soon)");
  optionsBtn.setAttribute("aria-disabled", "true");
  optionsBtn.title = "More options (coming soon)";
  const optionsGlyph = makeElement("span", "", "⋮");
  optionsGlyph.setAttribute("aria-hidden", "true");
  optionsBtn.appendChild(optionsGlyph);

  const providerMenu = makeElement("div", "nxa-provider-menu");
  providerMenu.hidden = true;
  providerMenu.setAttribute("role", "menu");
  providerMenu.setAttribute("aria-label", "Select provider and model");
  const providersCol = makeElement("div", "nxa-provider-menu-col nxa-provider-menu-providers");
  const modelsCol = makeElement("div", "nxa-provider-menu-col nxa-provider-menu-models");
  const providersHeading = makeHeading("Providers", [
    "M9 3v3", "M15 3v3", "M9 18v3", "M15 18v3", "M3 9h3", "M3 15h3",
    "M18 9h3", "M18 15h3", "M7 7h10v10H7z",
  ]);
  const modelsHeading = makeHeading("Models", [
    "M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z", "M4 7.5l8 4.5 8-4.5", "M12 12v9",
  ]);
  const providersList = makeElement("div", "nxa-provider-menu-list");
  const modelsList = makeElement("div", "nxa-provider-menu-list");
  providersCol.append(providersHeading, providersList);
  modelsCol.append(modelsHeading, modelsList);
  providerMenu.append(providersCol, modelsCol);

  const thinkingMenu = makeElement("div", "nxa-thinking-menu");
  thinkingMenu.hidden = true;
  thinkingMenu.setAttribute("role", "menu");
  thinkingMenu.setAttribute("aria-label", "Thinking level");

  root.append(providerBadge, thinkingBadge, optionsBtn, providerMenu, thinkingMenu);

  let data = {
    providers: [], provider: "", model: "", thinking: "",
    status: { state: "waiting", title: "" }, disabled: false, pending: false,
  };
  let menuProvider = "";
  let openName = "";
  let lastTrigger = null;
  let providerMenuSig = "";
  let thinkingMenuSig = "";

  const providerList = () => (Array.isArray(data.providers) ? data.providers : []).filter(
    item => item && typeof item === "object" && item.id,
  );
  const findProvider = id => providerList().find(item => String(item.id) === String(id)) || null;
  const findModel = (providerId, modelId) => {
    const provider = findProvider(providerId);
    const models = Array.isArray(provider?.models) ? provider.models : [];
    return models.find(item => item && String(item.id) === String(modelId)) || null;
  };
  const thinkingValues = () => {
    const model = findModel(data.provider, data.model);
    const values = model?.thinking && Array.isArray(model.thinking.values)
      ? model.thinking.values.map(String) : [];
    return values;
  };
  function renderBadges() {
    const provider = String(data.provider || "");
    const model = String(data.model || "");
    const label = provider && model ? `${provider} / ${model}` : (provider || "No provider");
    providerLabel.textContent = label;
    const stateName = ["active", "waiting", "error"].includes(data.status?.state)
      ? data.status.state : "waiting";
    dot.dataset.state = stateName;
    const detail = String(data.status?.title || "");
    const pending = Boolean(data.pending);
    providerBadge.dataset.pending = pending ? "true" : "false";
    providerBadge.setAttribute("aria-busy", pending ? "true" : "false");
    providerBadge.title = pending
      ? `${label} — ${detail || "Applying selection…"}`
      : (detail ? `${label} — ${detail}` : label);
    providerBadge.setAttribute("aria-label", `Provider and model: ${label}${pending ? ` (${detail || "loading"})` : (detail ? ` (${detail})` : "")}`);
    const disabled = Boolean(data.disabled);
    providerBadge.disabled = disabled;

    const values = thinkingValues();
    const hasThinking = values.length > 0;
    thinkingBadge.disabled = disabled || !hasThinking;
    if (!hasThinking) {
      thinkingLabel.textContent = "Thinking: n/a";
      thinkingBadge.title = "Selected model does not expose thinking levels";
      thinkingBadge.setAttribute("aria-label", "Thinking level unavailable for this model");
    } else {
      const current = String(data.thinking || "");
      thinkingLabel.textContent = `Thinking: ${current || "default"}`;
      const labelText = current ? `Thinking level: ${current}` : "Thinking level: server default";
      thinkingBadge.title = labelText;
      thinkingBadge.setAttribute("aria-label", labelText);
    }
    if (openName === "provider") renderProviderMenu();
    if (openName === "thinking") renderThinkingMenu();
  }

  function focusProviderOption(id) {
    const buttons = [...providersList.querySelectorAll(".nxa-provider-option")];
    (buttons.find(button => button.dataset.provider === id) || buttons[0])?.focus();
  }

  function providerMenuSignature() {
    return JSON.stringify({
      menuProvider,
      provider: data.provider,
      model: data.model,
      disabled: data.disabled,
      providers: providerList().map(provider => ({
        id: provider.id,
        error: provider.error || "",
        warning: provider.warning || "",
        models: (Array.isArray(provider.models) ? provider.models : []).map(model => ({
          id: model.id, name: model.name || "", label: model.label || "", alias: model.alias || "",
          local: Boolean(model.local), state: model.state || "", loaded: Boolean(model.loaded),
          current: Boolean(model.current), source: model.source || "",
          provenance: model.provenance || "", error: model.error || "", warnings: model.warnings || [],
          capabilities: model.capabilities || {}, thinking: model.thinking || {},
          context_window: model.context_window, size: model.size, size_bytes: model.size_bytes,
          parameters: model.parameters, parameter_count: model.parameter_count,
          quantization: model.quantization, quant: model.quant,
        })),
      })),
    });
  }

  function renderProviderMenu(force = false) {
    const providers = providerList();
    if (!findProvider(menuProvider)) {
      menuProvider = findProvider(data.provider)?.id || providers[0]?.id || "";
    }
    const signature = providerMenuSignature();
    if (!force && signature === providerMenuSig) return;
    providerMenuSig = signature;
    providersList.replaceChildren();
    modelsList.replaceChildren();
    if (!providers.length) {
      providersList.appendChild(makeElement("div", "nxa-menu-empty", "No providers configured."));
      modelsList.appendChild(makeElement("div", "nxa-menu-empty", "No models."));
      return;
    }
    for (const provider of providers) {
      const id = String(provider.id);
      const button = makeElement("button", "nxa-provider-option");
      button.type = "button";
      button.setAttribute("role", "menuitem");
      button.dataset.provider = id;
      button.classList.toggle("selected", id === menuProvider);
      button.classList.toggle("active", id === String(data.provider || ""));
      button.disabled = Boolean(data.disabled);
      if (provider.error) button.classList.add("error");
      button.textContent = provider.error ? `${id} — error` : id;
      button.title = provider.error || provider.warning || provider.id;
      button.addEventListener("click", event => {
        event.stopPropagation();
        menuProvider = id;
        renderProviderMenu();
        focusProviderOption(id);
      });
      providersList.appendChild(button);
    }
    const provider = findProvider(menuProvider);
    const models = Array.isArray(provider?.models) ? provider.models : [];
    if (!provider) {
      modelsList.appendChild(makeElement("div", "nxa-menu-empty", "No provider selected."));
      return;
    }
    if (!models.length) {
      modelsList.appendChild(makeElement("div", "nxa-menu-empty",
        provider.error || provider.warning || "No models for this provider."));
      return;
    }
    for (const model of models) {
      const id = String(model.id || "");
      const button = makeElement("button", "nxa-model-option");
      button.type = "button";
      button.setAttribute("role", "menuitemradio");
      button.dataset.model = id;
      const active = String(data.provider || "") === menuProvider
        && String(data.model || "") === id;
      button.setAttribute("aria-checked", active ? "true" : "false");
      button.classList.toggle("selected", active);
      button.classList.toggle("active", active);
      if (model.error || model.state === "failed") button.classList.add("error");
      button.disabled = Boolean(data.disabled) || model.state === "failed";
      const top = makeElement("span", "nxa-model-top");
      const name = makeElement("span", "nxa-model-name", modelTextName(model));
      const caps = makeElement("span", "nxa-model-caps");
      for (const capability of modelCapabilities(model)) {
        const cap = makeElement("span", "nxa-model-cap");
        cap.dataset.capability = capability.key;
        cap.title = capability.label;
        cap.setAttribute("aria-label", capability.label);
        cap.appendChild(capability.icon[0]);
        caps.appendChild(cap);
      }
      top.appendChild(name);
      if (caps.childElementCount) top.appendChild(caps);
      button.appendChild(top);
      const metaText = modelMetaText(model);
      if (metaText) button.appendChild(makeElement("span", "nxa-model-meta", metaText));
      button.title = [modelText(model), metaText].filter(Boolean).join(" · ");
      button.addEventListener("click", event => {
        event.stopPropagation();
        if (button.disabled) return;
        const selection = { provider: menuProvider, model: id };
        closeMenus(true);
        onSelectProviderModel?.(selection);
      });
      modelsList.appendChild(button);
    }
  }

  function thinkingMenuSignature() {
    return JSON.stringify({
      provider: data.provider,
      model: data.model,
      thinking: data.thinking,
      disabled: data.disabled,
      values: thinkingValues(),
    });
  }

  function renderThinkingMenu(force = false) {
    const signature = thinkingMenuSignature();
    if (!force && signature === thinkingMenuSig) return;
    thinkingMenuSig = signature;
    thinkingMenu.replaceChildren();
    const values = thinkingValues();
    if (!values.length) {
      thinkingMenu.appendChild(makeElement("div", "nxa-menu-empty", "Thinking unavailable."));
      return;
    }
    const current = String(data.thinking || "");
    const options = [{ value: "", label: "Server default" }];
    for (const value of values) options.push({ value, label: value });
    if (current && !values.includes(current)) options.push({ value: current, label: `${current} (unavailable)` });
    for (const option of options) {
      const button = makeElement("button", "nxa-thinking-option");
      button.type = "button";
      button.setAttribute("role", "menuitemradio");
      button.dataset.thinking = option.value;
      const selected = option.value === current;
      button.setAttribute("aria-checked", selected ? "true" : "false");
      button.classList.toggle("selected", selected);
      button.textContent = option.label;
      button.disabled = Boolean(data.disabled);
      button.addEventListener("click", event => {
        event.stopPropagation();
        if (button.disabled) return;
        const value = option.value;
        closeMenus(true);
        onSelectThinking?.(value);
      });
      thinkingMenu.appendChild(button);
    }
  }

  function menuFocusables(menu) {
    return [...menu.querySelectorAll(
      "button:not(:disabled), [role=menuitem]:not([aria-disabled=true]), [role=menuitemradio]:not([aria-disabled=true])",
    )].filter(el => !el.disabled);
  }

  function handleMenuKeydown(event, menu) {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      closeMenus(true);
      return;
    }
    if (event.key === "Tab") {
      closeMenus(false);
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp" || event.key === "Home" || event.key === "End") {
      const items = menuFocusables(menu);
      if (!items.length) return;
      event.preventDefault();
      const index = items.indexOf(document.activeElement);
      let next = 0;
      if (event.key === "End") next = items.length - 1;
      else if (event.key === "ArrowDown") next = (index + 1 + items.length) % items.length;
      else if (event.key === "ArrowUp") next = (index - 1 + items.length) % items.length;
      else if (event.key === "Home") next = 0;
      else next = Math.max(0, index);
      items[next]?.focus();
      return;
    }
    if (event.key === "ArrowRight" && menu === providerMenu
        && document.activeElement?.classList.contains("nxa-provider-option")) {
      event.preventDefault();
      menuFocusables(modelsList)[0]?.focus();
    } else if (event.key === "ArrowLeft" && menu === providerMenu
        && document.activeElement?.classList.contains("nxa-model-option")) {
      event.preventDefault();
      const selected = providersList.querySelector(".nxa-provider-option.selected");
      selected?.focus();
    }
  }

  function closeMenus(restoreFocus = false) {
    const trigger = lastTrigger;
    openName = "";
    providerMenu.hidden = true;
    thinkingMenu.hidden = true;
    providerBadge.setAttribute("aria-expanded", "false");
    thinkingBadge.setAttribute("aria-expanded", "false");
    if (restoreFocus && trigger && typeof trigger.focus === "function") trigger.focus();
  }

  function openMenu(kind, trigger) {
    if (kind === "provider" && providerBadge.disabled) return;
    if (kind === "thinking" && thinkingBadge.disabled) return;
    closeMenus(false);
    openName = kind;
    lastTrigger = trigger;
    if (kind === "provider") {
      menuProvider = findProvider(data.provider)?.id || providerList()[0]?.id || "";
      renderProviderMenu(true);
      providerMenu.hidden = false;
      providerBadge.setAttribute("aria-expanded", "true");
      (providersList.querySelector(".nxa-provider-option.selected")
        || providersList.querySelector(".nxa-provider-option"))?.focus();
    } else {
      renderThinkingMenu(true);
      thinkingMenu.hidden = false;
      thinkingBadge.setAttribute("aria-expanded", "true");
      (thinkingMenu.querySelector(".nxa-thinking-option.selected")
        || thinkingMenu.querySelector(".nxa-thinking-option"))?.focus();
    }
  }

  function toggleMenu(kind, trigger) {
    if (openName === kind) closeMenus(false);
    else openMenu(kind, trigger);
  }

  const onProviderBadgeClick = event => {
    event.stopPropagation();
    toggleMenu("provider", providerBadge);
  };
  const onThinkingBadgeClick = event => {
    event.stopPropagation();
    toggleMenu("thinking", thinkingBadge);
  };
  const onBadgeKeydown = (kind, badge) => event => {
    if (event.key === "Enter" || event.key === " " || event.key === "ArrowDown") {
      event.preventDefault();
      if (badge.disabled) return;
      if (kind === "provider") openMenu("provider", badge);
      else openMenu("thinking", badge);
    } else if (event.key === "Escape" && openName === kind) {
      event.preventDefault();
      closeMenus(true);
    }
  };
  const onDocumentPointer = event => {
    if (!openName) return;
    if (root.contains(event.target)) return;
    closeMenus(false);
  };
  const onDocumentKeydown = event => {
    if (!openName || event.key !== "Escape") return;
    event.preventDefault();
    event.stopPropagation();
    closeMenus(true);
  };

  providerBadge.addEventListener("click", onProviderBadgeClick);
  thinkingBadge.addEventListener("click", onThinkingBadgeClick);
  providerBadge.addEventListener("keydown", onBadgeKeydown("provider", providerBadge));
  thinkingBadge.addEventListener("keydown", onBadgeKeydown("thinking", thinkingBadge));
  providerMenu.addEventListener("keydown", event => handleMenuKeydown(event, providerMenu));
  thinkingMenu.addEventListener("keydown", event => handleMenuKeydown(event, thinkingMenu));
  providerMenu.addEventListener("click", event => event.stopPropagation());
  thinkingMenu.addEventListener("click", event => event.stopPropagation());
  optionsBtn.addEventListener("click", event => {
    event.stopPropagation();
    onOpenOptions?.();
  });
  document.addEventListener("pointerdown", onDocumentPointer, true);
  document.addEventListener("keydown", onDocumentKeydown, true);

  renderBadges();

  return {
    root,
    elements: {
      providerBadge, providerDot: dot, providerSpinner: spinner, providerLabel, providerChevron,
      thinkingBadge, thinkingLabel, thinkingChevron,
      optionsBtn, providerMenu, providersList, modelsList, thinkingMenu,
    },
    update(next = {}) {
      data = {
        providers: Array.isArray(next.providers) ? next.providers : data.providers,
        provider: next.provider !== undefined ? String(next.provider || "") : data.provider,
        model: next.model !== undefined ? String(next.model || "") : data.model,
        thinking: next.thinking !== undefined ? String(next.thinking || "") : data.thinking,
        status: next.status && typeof next.status === "object" ? { ...next.status } : data.status,
        disabled: next.disabled !== undefined ? Boolean(next.disabled) : data.disabled,
        pending: next.pending !== undefined ? Boolean(next.pending) : data.pending,
      };
      if (data.disabled) closeMenus(false);
      renderBadges();
    },
    openProviderMenu: () => openMenu("provider", providerBadge),
    openThinkingMenu: () => openMenu("thinking", thinkingBadge),
    closeMenus: (restoreFocus = false) => closeMenus(restoreFocus),
    isMenuOpen: () => openName,
    dispose: () => {
      closeMenus(false);
      document.removeEventListener("pointerdown", onDocumentPointer, true);
      document.removeEventListener("keydown", onDocumentKeydown, true);
      root.remove();
    },
  };
}
