// Provider/model/selection config helpers for nexAgent modal (PRD-040 T05).
// Extracted from index.js to keep the node orchestrator thin.
import { esc } from "./format.js";
import { selectionStatus } from "../selection-bar.js";

export function modalEls(state) {
  return state.modal.els;
}

export function providerEntry(state) {
  const els = modalEls(state);
  return (state.providers?.providers || []).find(p => p.id === els.provider.value) || null;
}

export function modelEntry(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  return (provider?.models || []).find(m => m.id === els.model.value) || null;
}

export function modelEntryForConfig(state, config) {
  const provider = providerList(state).find(item => item.id === String(config?.provider || "")) || null;
  return (provider?.models || []).find(item => item.id === String(config?.model || "")) || null;
}

export function providerList(state) {
  return state.providers?.providers || [];
}

export function defaultProfileId(state) {
  const profiles = state.providers?.prompt_profiles?.length
    ? state.providers.prompt_profiles
    : [{ id: "text", label: "Text" }];
  return profiles[0]?.id || "text";
}

export function defaultsForProvider(state, providerId = "", modelId = "") {
  const providers = providerList(state);
  let provider = String(providerId || state.providers?.default_provider || providers[0]?.id || "");
  if (!providerId && providers.length && !providers.some(item => item.id === provider)) {
    provider = providers[0]?.id || "";
  }
  const entry = providers.find(item => item.id === provider) || null;
  const models = entry?.models || [];
  let model = String(modelId || "");
  if (!model) {
    const declared = String(entry?.default_model || "");
    if (declared && (models.some(item => item.id === declared) || !models.length)) model = declared;
    else model = models[0]?.id || declared || "";
  }
  return {
    provider,
    model,
    thinking: "",
    prompt_profile: defaultProfileId(state),
  };
}

export function defaultConfig(state) {
  return defaultsForProvider(state);
}

export function configFromSession(state, session) {
  const base = defaultConfig(state);
  if (!session) {
    if (state.activeAtelier === "chat" && state.chatAtelier?.isDraft?.()) {
      const draft = state.chatDraftConfig;
      if (draft && draft.provider) {
        return {
          provider: String(draft.provider || base.provider || ""),
          model: String(draft.model || base.model || ""),
          thinking: draft.thinking != null ? String(draft.thinking) : "",
          prompt_profile: String(draft.prompt_profile || base.prompt_profile || "text"),
        };
      }
    }
    return base;
  }
  const provider = String(session.provider || base.provider || "");
  const fallback = defaultsForProvider(state, provider, session.model || "");
  return {
    provider: provider || fallback.provider,
    model: String(session.model || fallback.model || ""),
    thinking: session.thinking != null ? String(session.thinking) : "",
    prompt_profile: String(session.prompt_profile || base.prompt_profile || "text"),
  };
}

export function fillThinking(state, desiredThinking = "") {
  const els = modalEls(state);
  const model = modelEntry(state);
  const thinking = model?.thinking;
  const values = Array.isArray(thinking?.values) ? thinking.values : [];
  const desired = String(desiredThinking || "");
  const options = [["", "Server default"]].concat(values.map(v => [v, v]));
  if (desired && !values.includes(desired)) options.push([desired, `${desired} (indisponible)`]);
  els.thinking.innerHTML = options.map(([value, label]) =>
    `<option value="${esc(value)}">${esc(label)}</option>`).join("");
  els.thinking.value = options.some(([value]) => value === desired) ? desired : "";
  els.thinking.disabled = !values.length && !desired;
}

export function renderBadges(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const model = modelEntry(state);
  if (!provider) { els.badges.innerHTML = ""; return; }
  const caps = model?.capabilities || {};
  const items = [
    ["local", Boolean(model ? model.local : provider.local)],
    ["streaming", caps.streaming !== false],
    ["tools", caps.tools !== false],
    ["usage", caps.usage !== false],
    ["seed", Boolean(caps.seed)],
    ["temperature", caps.temperature !== false],
    ["vision", Boolean(caps.vision)],
    ["thinking", Boolean(model?.thinking?.supported)],
    ["key", provider.key_required ? Boolean(provider.key_present) : null],
  ].filter(([, value]) => value !== null);
  const extra = [];
  if (provider.inventory_state && provider.inventory_state !== "ok") {
    extra.push(`<span class="nxa-badge ${provider.inventory_state === "degraded" ? "warn" : "off"}">inventaire: ${esc(inventoryStateLabel(provider.inventory_state))}</span>`);
  }
  if (provider.warning) {
    extra.push(`<span class="nxa-badge warn" title="${esc(provider.warning)}">warning: ${esc(provider.warning)}</span>`);
  }
  if (model?.state && model.state !== "ready") {
    extra.push(`<span class="nxa-badge ${model.state === "failed" ? "off" : "warn"}">état: ${esc(modelStateLabel(model.state))}</span>`);
  }
  if (model?.label && model.label !== model.id) {
    extra.push(`<span class="nxa-badge" title="${esc(model.label)}">label: ${esc(model.label)}</span>`);
  }
  if (model?.provenance) {
    const prov = String(model.provenance);
    const short = prov.split("/").pop() || prov;
    extra.push(`<span class="nxa-badge" title="${esc(prov)}">config: ${esc(short)}</span>`);
  }
  if (model?.error) {
    extra.push(`<span class="nxa-badge off">${esc(model.error)}</span>`);
  }
  if (state.providers?.settings_reload_pending) {
    extra.push(`<span class="nxa-badge warn">settings: rechargement différé</span>`);
  }
  els.badges.innerHTML = items.map(([name, value]) =>
    `<span class="nxa-badge ${value ? "ok" : "off"}">${esc(name)}: ${value ? "yes" : "no"}</span>`).join("")
    + extra.join("")
    + (provider.error ? `<span class="nxa-badge off">${esc(provider.error)}</span>` : "");
}

export function modelStateLabel(value) {
  switch (String(value || "")) {
    case "ready": return "prêt";
    case "loading": return "chargement";
    case "unloaded": return "déchargé";
    case "failed": return "échec";
    case "unverified": return "non vérifié (config)";
    case "unknown": return "état inconnu";
    default: return String(value || "");
  }
}

export function inventoryStateLabel(value) {
  switch (String(value || "")) {
    case "ok": return "ok";
    case "degraded": return "dégradé";
    case "empty": return "vide";
    case "error": return "erreur";
    default: return String(value || "");
  }
}

export function formatModelOption(model) {
  const ident = String(model?.id || "");
  const label = String(model?.label || "");
  const parts = [ident];
  if (label && label !== ident) parts.push(label);
  let text = parts.join(" — ");
  const state = modelStateLabel(model?.state);
  if (state && model?.state && model.state !== "ready") text += ` · ${state}`;
  if (model?.source === "config") text += " · config";
  else if (model?.source === "probe") text += " · probe";
  return text;
}

export function modelBlockReason(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const model = modelEntry(state);
  if (!state.providers) return "";
  if (!provider) return "Provider indisponible.";
  const selected = String(els?.model?.value || "");
  if (!selected) return "Aucun modèle sélectionné pour ce provider.";
  if (!model) {
    if (!(provider.models || []).length && provider.error) return provider.error;
    return `Modèle ${selected} indisponible pour ${provider.id}.`;
  }
  if (model.state === "failed" || model.error) {
    return `Modèle ${model.id} en échec${model.error ? ` : ${model.error}` : ""}.`;
  }
  if (provider.inventory_state === "error" && !(provider.models || []).length) {
    return provider.error || `Inventaire indisponible pour ${provider.id}.`;
  }
  return "";
}

export function fillModels(state, desiredModel = "") {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const models = provider?.models || [];
  const desired = String(desiredModel || "");
  const options = [];
  if (desired && !models.some(model => model.id === desired)) {
    options.push([desired, `${desired} (indisponible)`]);
  }
  for (const model of models) options.push([model.id, formatModelOption(model)]);
  if (!options.length && provider?.default_model) {
    options.push([provider.default_model, provider.default_model]);
  }
  if (!options.length) options.push(["", "No eligible model"]);
  els.model.innerHTML = options.map(([value, label]) =>
    `<option value="${esc(value)}">${esc(label)}</option>`).join("");
  let selected = desired;
  if (!selected || !options.some(([value]) => value === selected)) {
    const declared = provider?.default_model || "";
    if (declared && options.some(([value]) => value === declared)) selected = declared;
    else selected = options[0][0];
  }
  els.model.value = selected;
  return selected;
}

export function paintConfig(state, config) {
  const els = modalEls(state);
  if (!els) return;
  const data = state.providers;
  const providers = providerList(state);
  const desiredProvider = String(config?.provider || "");
  const providerOptions = providers.map(p => {
    const flags = [];
    if (p.inventory_state && p.inventory_state !== "ok") flags.push(inventoryStateLabel(p.inventory_state));
    if (p.error) flags.push("erreur");
    return `<option value="${esc(p.id)}">${esc(p.id)}${p.is_default ? " (default)" : ""}${p.kind && p.kind !== p.id ? ` · ${esc(p.kind)}` : ""}${flags.length ? ` · ${esc(flags.join(", "))}` : ""}</option>`;
  });
  if (desiredProvider && !providers.some(p => p.id === desiredProvider)) {
    providerOptions.push(`<option value="${esc(desiredProvider)}">${esc(desiredProvider)} (indisponible)</option>`);
  }
  els.provider.innerHTML = providerOptions.length ? providerOptions.join("") : `<option value="">No provider configured</option>`;
  const providerIds = Array.from(els.provider.options).map(option => option.value);
  els.provider.value = providerIds.includes(desiredProvider)
    ? desiredProvider : (providerIds[0] || "");
  fillModels(state, config?.model || "");
  fillThinking(state, config?.thinking || "");
  const profiles = data?.prompt_profiles?.length
    ? data.prompt_profiles
    : [{ id: "text", label: "Text" }, { id: "ideogram46_json", label: "Ideogram 4.6 JSON" }];
  const desiredProfile = String(config?.prompt_profile || profiles[0]?.id || "text");
  const profileOptions = profiles.map(p =>
    `<option value="${esc(p.id)}">${esc(p.label || p.id)}</option>`);
  if (desiredProfile && !profiles.some(p => p.id === desiredProfile)) {
    profileOptions.push(`<option value="${esc(desiredProfile)}">${esc(desiredProfile)} (indisponible)</option>`);
  }
  els.profile.innerHTML = profileOptions.join("");
  els.profile.value = desiredProfile;
  state.selectionBarConfig = {
    provider: config?.provider || "",
    model: config?.model || "",
    thinking: config?.thinking || "",
    prompt_profile: config?.prompt_profile || desiredProfile,
  };
  if (state.activeAtelier === "chat" && state.chatAtelier?.isDraft?.()) {
    state.chatDraftConfig = { ...state.selectionBarConfig };
  }
  renderBadges(state);
  updateMini(state);
  updateSelectionBar(state, config);
}

export function updateSelectionBar(state, config = null) {
  const bar = state.selectionBar;
  if (!bar) return;
  const pending = Boolean(state.selectionPending && state.selectionPendingConfig);
  const activeConfig = pending
    ? state.selectionPendingConfig
    : (config || state.selectionBarConfig || configFromSession(state, activeAtelierSession(state)));
  const providers = Array.isArray(state.providers?.providers) ? state.providers.providers : [];
  const status = pending
    ? { state: "waiting", title: state.selectionPendingTitle || "Applying selection…" }
    : selectionStatus(state.providers, activeConfig);
  bar.update({
    providers,
    provider: activeConfig.provider || "",
    model: activeConfig.model || "",
    thinking: activeConfig.thinking || "",
    status,
    pending,
    disabled: Boolean(state.selectionBarDisabled),
  });
}

export function activeAtelierSession(state) {
  if (state.activeAtelier === "code") return state.codeAtelier?.getSession?.() || null;
  if (state.activeAtelier === "chat") return state.chatAtelier?.getSession?.() || null;
  return state.session;
}

export function paintConfigFromActive(state) {
  const config = configFromSession(state, activeAtelierSession(state));
  paintConfig(state, config);
  return config;
}

export function readConfigFromControls(state) {
  const els = modalEls(state);
  if (!els) return defaultConfig(state);
  return {
    provider: els.provider.value || "",
    model: els.model.value || "",
    thinking: els.thinking.value || "",
    prompt_profile: els.profile.value || defaultProfileId(state),
  };
}

export function isLocalModel(state) {
  const model = modelEntry(state);
  const provider = providerEntry(state);
  if (!state.providers) return false;
  return Boolean(model ? model.local : provider?.local);
}

export function updateMini(state) {
  if (!state.mini) return;
  const sid = state.sessionId || "";
  const prov = state.session?.provider || state.providers?.default_provider || "—";
  const model = state.session?.model || "";
  state.mini.status.textContent = sid
    ? `${prov}${model ? " / " + model : ""} · session ${sid.slice(0, 10)}…`
    : `Provider: ${prov}${model ? " / " + model : ""}`;
  const prompt = String(state.params.prompt || "").trim();
  const profile = state.session?.prompt_profile || "text";
  state.mini.prompt.textContent = prompt
    ? `[${profile}] ${prompt}`
    : "Aucun prompt validé — « Open APP » pour chatter puis Valider.";
}
