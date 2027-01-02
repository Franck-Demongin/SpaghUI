// Headless check (PRD-032 T01): mutualized selection bar structure/CSS and
// tab-bar geometry: provider/model badge + thinking badge + mock overflow ⋮.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
let playwright;
try { playwright = require("playwright"); } catch {
  console.log("SKIP: playwright module not available"); process.exit(0);
}
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "nex", "web");
const coreCss = fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "spaghui_app", "web", "style.css"), "utf8");
const indexSource = fs.readFileSync(path.join(root, "nex_agent", "index.js"), "utf8");
const packCss = fs.readFileSync(path.join(root, "assets", "nex-ui.css"), "utf8");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"><style>${coreCss}</style><style>${packCss}</style></head><body style="margin:0">
<div id="mount" style="height:520px;display:flex"></div>
<script type="module">
import { createModalShell, renderShellTabs } from "/nex_agent/shell.js";
import { createSelectionBar, selectionStatus } from "/nex_agent/selection-bar.js";
const shell = createModalShell();
shell.backdrop.style.display = "flex";
document.getElementById("mount").appendChild(shell.backdrop);
renderShellTabs(shell.tabs, [{id:"chat",label:"Chat"},{id:"prompt",label:"Prompt"},{id:"code",label:"Code"}], "chat");
const events = [];
const bar = createSelectionBar({
  onSelectProviderModel: selection => events.push({ type: "pair", ...selection }),
  onSelectThinking: value => events.push({ type: "thinking", value }),
});
window.__events = events;
shell.tabsStatus.appendChild(bar.root);
bar.update({
  providers: [
    { id: "ollama", models: [{ id: "gemma:e4b", label: "Gemma", state: "ready" }], inventory_state: "ok" },
    { id: "basalt", models: [{ id: "qwen4-stq4", state: "unloaded" }] },
  ],
  provider: "ollama", model: "gemma:e4b", thinking: "",
  status: { state: "active", title: "ready" },
});
window.__bar = bar;
window.__status = selectionStatus;
window.__updateBar = payload => { bar.update(payload); return window.__inspect(); };
window.__menu = () => {
  const providerMenu = document.querySelector(".nxa-provider-menu");
  const thinkingMenu = document.querySelector(".nxa-thinking-menu");
  const providerBadge = document.querySelector(".nxa-provider-badge");
  const thinkingBadge = document.querySelector(".nxa-thinking-badge");
  const texts = sel => [...document.querySelectorAll(sel)].map(el => el.textContent);
  const selectedProviders = [...document.querySelectorAll(".nxa-provider-option.selected")].map(el => el.dataset.provider);
  const selectedModels = [...document.querySelectorAll(".nxa-model-option.selected")].map(el => el.dataset.model);
  const disabledModels = [...document.querySelectorAll(".nxa-model-option:disabled")].map(el => el.dataset.model);
  const thinkingOptions = [...document.querySelectorAll(".nxa-thinking-option")].map(el => ({ value: el.dataset.thinking, selected: el.getAttribute("aria-checked") === "true" }));
  return {
    providerHidden: providerMenu?.hidden,
    thinkingHidden: thinkingMenu?.hidden,
    providerExpanded: providerBadge?.getAttribute("aria-expanded"),
    thinkingExpanded: thinkingBadge?.getAttribute("aria-expanded"),
    providerOptions: texts(".nxa-provider-option"),
    modelOptions: texts(".nxa-model-option"),
    selectedProviders, selectedModels, disabledModels,
    thinkingOptions,
    headingIcons: document.querySelectorAll(".nxa-provider-menu-heading-icon").length,
    headingLabels: [...document.querySelectorAll(".nxa-provider-menu-heading-label")].map(el => el.textContent),
    headingStyles: [...document.querySelectorAll(".nxa-provider-menu-heading")].map(el => {
      const style = getComputedStyle(el);
      const rect = el.getBoundingClientRect();
      const icon = el.querySelector(".nxa-provider-menu-heading-icon")?.getBoundingClientRect();
      const label = el.querySelector(".nxa-provider-menu-heading-label")?.getBoundingClientRect();
      return { fontSize: style.fontSize, paddingTop: style.paddingTop, paddingLeft: style.paddingLeft, height: rect.height, top: rect.top, iconWidth: icon?.width || 0, iconHeight: icon?.height || 0, labelFontSize: label ? getComputedStyle(el.querySelector(".nxa-provider-menu-heading-label")).fontSize : "" };
    }),
    modelOptionFontSize: document.querySelector(".nxa-model-option") ? getComputedStyle(document.querySelector(".nxa-model-option")).fontSize : "",
    modelCaps: [...document.querySelectorAll(".nxa-model-option")].map(el => [...el.querySelectorAll(".nxa-model-cap")].map(c => c.dataset.capability)),
    modelMetas: [...document.querySelectorAll(".nxa-model-option")].map(el => el.querySelector(".nxa-model-meta")?.textContent || ""),
    emptyText: document.querySelector(".nxa-provider-menu .nxa-menu-empty")?.textContent || "",
    searchToggle: (() => {
      const el = document.querySelector(".nxa-model-search-toggle");
      const r = el?.getBoundingClientRect();
      const heading = el?.closest(".nxa-provider-menu-heading")?.getBoundingClientRect();
      const col = el?.closest(".nxa-provider-menu-models")?.getBoundingClientRect();
      return el ? { ariaLabel: el.getAttribute("aria-label"), title: el.title, expanded: el.getAttribute("aria-expanded"), controls: el.getAttribute("aria-controls"), icon: Boolean(el.querySelector("svg")), visible: Boolean(el.getClientRects().length), rect: r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom } : null, headingRight: heading?.right || 0, colRight: col?.right || 0 } : null;
    })(),
    searchZone: (() => {
      const zone = document.querySelector(".nxa-model-search-zone");
      const input = zone?.querySelector(".nxa-search-bar-input");
      const clear = zone?.querySelector(".nxa-search-bar-clear");
      const bar = zone?.querySelector(".nxa-search-bar");
      const r = zone?.getBoundingClientRect();
      const inputRect = input?.getBoundingClientRect();
      const toggle = document.querySelector(".nxa-model-search-toggle");
      const toggleRect = toggle?.getBoundingClientRect();
      const heading = zone?.closest(".nxa-provider-menu-heading");
      const icon = heading?.querySelector(".nxa-provider-menu-heading-icon");
      const label = heading?.querySelector(".nxa-provider-menu-heading-label");
      const fieldIcon = zone?.querySelector(".nxa-search-bar-icon");
      const fieldIconRect = fieldIcon?.getBoundingClientRect();
      const zoneStyle = zone ? getComputedStyle(zone) : null;
      return zone ? { hidden: zone.hidden, id: zone.id, withinHeader: Boolean(zone.closest(".nxa-provider-menu-heading")), inputPresent: Boolean(input), placeholder: input?.placeholder || "", ariaLabel: input?.getAttribute("aria-label") || "", value: input?.value || "", clearHidden: clear?.hidden, display: getComputedStyle(zone).display, animationName: zoneStyle?.animationName || "", animationDuration: zoneStyle?.animationDuration || "", barRect: r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width } : null, inputRect: inputRect ? { left:inputRect.left, right:inputRect.right, top:inputRect.top, bottom:inputRect.bottom, width:inputRect.width, height:inputRect.height } : null, toggleRect: toggleRect ? { left:toggleRect.left, right:toggleRect.right, top:toggleRect.top, bottom:toggleRect.bottom } : null, headingRect: heading ? { left:heading.getBoundingClientRect().left, right:heading.getBoundingClientRect().right, top:heading.getBoundingClientRect().top, bottom:heading.getBoundingClientRect().bottom, height:heading.getBoundingClientRect().height } : null, iconVisible: Boolean(icon && icon.getClientRects().length), labelVisible: Boolean(label && label.getClientRects().length), toggleVisible: Boolean(toggle && toggle.getClientRects().length), fieldIconVisible: Boolean(fieldIcon && fieldIcon.getClientRects().length), fieldIconTag: fieldIcon?.tagName || "", fieldIconLabel: fieldIcon?.getAttribute("aria-label") || "", fieldIconRect: fieldIconRect ? { left:fieldIconRect.left, right:fieldIconRect.right, top:fieldIconRect.top, bottom:fieldIconRect.bottom } : null, inputOutlineStyle: input ? getComputedStyle(input).outlineStyle : "" } : null;
    })(),
    activeId: document.activeElement?.id || "",
    activeTitle: document.activeElement?.title || "",
    activeText: document.activeElement?.textContent || "",
    menuHeight: document.querySelector(".nxa-provider-menu")?.getBoundingClientRect().height || 0,
    menuWidth: document.querySelector(".nxa-provider-menu")?.getBoundingClientRect().width || 0,
    providerColWidth: document.querySelector(".nxa-provider-menu-providers")?.getBoundingClientRect().width || 0,
    modelColWidth: document.querySelector(".nxa-provider-menu-models")?.getBoundingClientRect().width || 0,
    menuOverflowX: (() => { const el = document.querySelector(".nxa-provider-menu"); return el ? el.scrollWidth - el.clientWidth : 0; })(),
    activeClass: document.activeElement?.className || "",
    activeTag: document.activeElement?.tagName || "",
    events: JSON.parse(JSON.stringify(events)),
  };
};
window.__inspect = () => {
  const rect = sel => { const el = document.querySelector(sel); const r = el?.getBoundingClientRect(); return r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height } : null; };
  const barEl = document.querySelector(".nxa-selection-bar");
  const tabsBar = document.querySelector(".nxa-tabs-bar");
  const tabs = document.querySelector(".nxa-tabs");
  return {
    tabsBar: rect(".nxa-tabs-bar"), tabs: rect(".nxa-tabs"), bar: rect(".nxa-selection-bar"),
    providerBadge: rect(".nxa-provider-badge"), thinkingBadge: rect(".nxa-thinking-badge"),
    optionsBtn: rect(".nxa-options-menu-btn"),
    dot: rect(".nxa-provider-dot"),
    optionsText: document.querySelector(".nxa-options-menu-btn")?.textContent.trim() || "",
    optionsAria: document.querySelector(".nxa-options-menu-btn")?.getAttribute("aria-label") || "",
    providerLabel: document.querySelector(".nxa-provider-label")?.textContent || "",
    thinkingLabel: document.querySelector(".nxa-thinking-label")?.textContent || "",
    dotState: document.querySelector(".nxa-provider-dot")?.dataset.state || "",
    pendingAttr: document.querySelector(".nxa-provider-badge")?.dataset.pending || "",
    ariaBusy: document.querySelector(".nxa-provider-badge")?.getAttribute("aria-busy") || "",
    dotDisplay: document.querySelector(".nxa-provider-dot") ? getComputedStyle(document.querySelector(".nxa-provider-dot")).display : "",
    spinnerDisplay: document.querySelector(".nxa-provider-spinner") ? getComputedStyle(document.querySelector(".nxa-provider-spinner")).display : "",
    providerMenuHidden: document.querySelector(".nxa-provider-menu")?.hidden,
    thinkingMenuHidden: document.querySelector(".nxa-thinking-menu")?.hidden,
    providerCols: document.querySelectorAll(".nxa-provider-menu-col").length,
    headingIcons: document.querySelectorAll(".nxa-provider-menu-heading-icon").length,
    headingLabels: [...document.querySelectorAll(".nxa-provider-menu-heading-label")].map(el => el.textContent),
    modelCaps: [...document.querySelectorAll(".nxa-model-option")].map(el => [...el.querySelectorAll(".nxa-model-cap")].map(c => c.dataset.capability)),
    modelMetas: [...document.querySelectorAll(".nxa-model-option")].map(el => el.querySelector(".nxa-model-meta")?.textContent || ""),
    menuHeight: document.querySelector(".nxa-provider-menu")?.getBoundingClientRect().height || 0,
    menuWidth: document.querySelector(".nxa-provider-menu")?.getBoundingClientRect().width || 0,
    providerColWidth: document.querySelector(".nxa-provider-menu-providers")?.getBoundingClientRect().width || 0,
    modelColWidth: document.querySelector(".nxa-provider-menu-models")?.getBoundingClientRect().width || 0,
    menuOverflowX: (() => { const el = document.querySelector(".nxa-provider-menu"); return el ? el.scrollWidth - el.clientWidth : 0; })(),
    paneHost: rect(".nxa-pane-host"),
    configHidden: document.querySelector(".nxa-config")?.hidden,
    configDisplay: document.querySelector(".nxa-config") ? getComputedStyle(document.querySelector(".nxa-config")).display : "",
    dotRadius: getComputedStyle(document.querySelector(".nxa-provider-dot")).borderRadius,
    badgeHeight: getComputedStyle(document.querySelector(".nxa-provider-badge")).height,
  };
};
window.__ready = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  if (urlPath === "/" || urlPath === "/harness.html") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }); res.end(html); return;
  }
  const target = path.resolve(root, "." + urlPath);
  if (!target.startsWith(root) || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
    res.writeHead(404); res.end("not found"); return;
  }
  res.writeHead(200, { "Content-Type": target.endsWith(".js") ? "text/javascript; charset=utf-8" : target.endsWith(".css") ? "text/css; charset=utf-8" : target.endsWith(".svg") ? "image/svg+xml" : "text/plain; charset=utf-8" });
  res.end(fs.readFileSync(target));
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
let browser;
try {
  browser = await playwright.firefox.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1200, height: 800 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const info = await page.evaluate(() => window.__inspect());
  const failures = [];
  if (!info.tabsBar || !info.tabs || !info.bar || !info.providerBadge || !info.thinkingBadge || !info.optionsBtn) failures.push(`missing selection bar elements: ${JSON.stringify(info)}`);
  if (info.bar.left < info.tabs.right - 1) failures.push(`selection bar overlaps tabs: ${JSON.stringify({ tabs: info.tabs, bar: info.bar })}`);
  if (info.bar.right > info.tabsBar.right + 1) failures.push(`selection bar overflows tab bar: ${JSON.stringify({ bar: info.bar, tabsBar: info.tabsBar })}`);
  if (!(info.providerBadge.left < info.thinkingBadge.left && info.thinkingBadge.left < info.optionsBtn.left)) failures.push(`selection bar order wrong: ${JSON.stringify(info)}`);
  if (info.optionsText !== "⋮" || info.optionsAria !== "More options (coming soon)") failures.push(`options mock button wrong: ${info.optionsText}/${info.optionsAria}`);
  if (!("chat" === "chat")) {} // no-op
  if (info.providerLabel !== "ollama / gemma:e4b" || info.dotState !== "active" || info.thinkingLabel !== "Thinking: n/a") failures.push(`badge static data wrong: ${JSON.stringify(info)}`);
  if (!info.providerMenuHidden || !info.thinkingMenuHidden) failures.push("menus should start hidden");
  if (info.providerCols !== 2) failures.push(`provider menu should have 2 columns, got ${info.providerCols}`);
  if (info.dotRadius !== "50%") failures.push(`status dot not round: ${info.dotRadius}`);
  if (Math.abs(parseFloat(info.badgeHeight) - 24) > 1) failures.push(`badge height not compact 24px: ${info.badgeHeight}`);
  if (info.paneHost.height < 300) failures.push(`pane host collapsed after tab-bar change: ${info.paneHost.height}`);
  if (!info.configHidden || info.configDisplay !== "none") failures.push(`legacy .nxa-config bar not hidden: ${JSON.stringify({ hidden: info.configHidden, display: info.configDisplay })}`);
  // T02: status mapping + dynamic thinking badge/label.
  const statuses = await page.evaluate(() => {
    const payload = { providers: [
      { id: "ollama", key_required: false, inventory_state: "ok", models: [{ id: "gemma:e4b", state: "ready" }] },
      { id: "basalt", lifecycle: "managed", local: true, inventory_state: "degraded", warning: "server offline", models: [{ id: "qwen4-stq4", state: "unverified" }] },
      { id: "remote-down", lifecycle: "remote", local: false, inventory_state: "degraded", warning: "network down", models: [{ id: "r", state: "unverified" }] },
      { id: "broken", inventory_state: "error", error: "bad config", models: [] },
      { id: "keyed", key_required: true, key_present: false, inventory_state: "ok", models: [{ id: "m", state: "ready" }] },
      { id: "failing", inventory_state: "ok", models: [{ id: "bad", state: "failed", error: "boom" }] },
    ]};
    return {
      active: window.__status(payload, { provider: "ollama", model: "gemma:e4b" }),
      managedDegraded: window.__status(payload, { provider: "basalt", model: "qwen4-stq4" }),
      managedUnverified: window.__status({ providers: [{ id: "p", lifecycle: "managed", inventory_state: "ok", models: [{ id: "m", state: "unverified" }] }] }, { provider: "p", model: "m" }),
      remoteDegraded: window.__status(payload, { provider: "remote-down", model: "r" }),
      remoteUnverified: window.__status({ providers: [{ id: "p", lifecycle: "remote", inventory_state: "ok", models: [{ id: "m", state: "unverified" }] }] }, { provider: "p", model: "m" }),
      waitingLoading: window.__status({ providers: [{ id: "p", inventory_state: "ok", models: [{ id: "m", state: "loading" }] }] }, { provider: "p", model: "m" }),
      errorConfig: window.__status(payload, { provider: "broken", model: "x" }),
      errorKey: window.__status(payload, { provider: "keyed", model: "m" }),
      errorFailed: window.__status(payload, { provider: "failing", model: "bad" }),
      errorMissing: window.__status(payload, { provider: "ollama", model: "missing" }),
      errorNoProvider: window.__status(payload, { provider: "", model: "" }),
      errorNull: window.__status(null, { provider: "ollama", model: "m" }),
    };
  });
  const expectState = (name, actual, wanted) => {
    if (actual?.state !== wanted) failures.push(`status ${name} expected ${wanted}, got ${JSON.stringify(actual)}`);
  };
  expectState("active", statuses.active, "active");
  expectState("managed degraded", statuses.managedDegraded, "active");
  expectState("managed unverified", statuses.managedUnverified, "active");
  expectState("remote degraded", statuses.remoteDegraded, "error");
  expectState("remote unverified", statuses.remoteUnverified, "error");
  expectState("loading", statuses.waitingLoading, "waiting");
  expectState("broken config", statuses.errorConfig, "error");
  expectState("missing key", statuses.errorKey, "error");
  expectState("failed model", statuses.errorFailed, "error");
  expectState("missing model", statuses.errorMissing, "error");
  expectState("no provider", statuses.errorNoProvider, "error");
  expectState("null payload", statuses.errorNull, "error");
  const dynamic = await page.evaluate(() => {
    window.__updateBar({
      providers: [
        { id: "ollama", inventory_state: "ok", models: [
          { id: "gemma:e4b", state: "ready", thinking: { supported: true, values: ["off", "low", "high"], default: "low" } },
        ]},
        { id: "basalt", inventory_state: "ok", models: [{ id: "qwen4-stq4", state: "unverified" }] },
      ],
      provider: "ollama", model: "gemma:e4b", thinking: "high",
      status: { state: "active", title: "ready" },
    });
    const first = window.__inspect();
    const disabledBadge = (() => {
      window.__updateBar({ provider: "basalt", model: "qwen4-stq4", thinking: "" , status: { state: "waiting", title: "waiting" } });
      const second = window.__inspect();
      return { second, thinkingDisabled: document.querySelector(".nxa-thinking-badge").disabled };
    })();
    window.__updateBar({ disabled: true, provider: "ollama", model: "gemma:e4b", thinking: "high", status: { state: "active", title: "ready" } });
    return {
      first, disabledBadge,
      disabledProvider: document.querySelector(".nxa-provider-badge").disabled,
      disabledThinking: document.querySelector(".nxa-thinking-badge").disabled,
    };
  });
  if (dynamic.first.providerLabel !== "ollama / gemma:e4b" || dynamic.first.thinkingLabel !== "Thinking: high" || dynamic.first.dotState !== "active") failures.push(`dynamic active badge wrong: ${JSON.stringify(dynamic.first)}`);
  if (!dynamic.disabledBadge.second || dynamic.disabledBadge.second.thinkingLabel !== "Thinking: n/a" || !dynamic.disabledBadge.thinkingDisabled) failures.push(`dynamic non-thinking badge wrong: ${JSON.stringify(dynamic.disabledBadge)}`);
  if (!dynamic.disabledProvider || !dynamic.disabledThinking) failures.push(`disabled flag did not disable badges: ${JSON.stringify({ provider: dynamic.disabledProvider, thinking: dynamic.disabledThinking })}`);
  // Pending selection: optimistic label + spinner replaces dot until done.
  const pendingState = await page.evaluate(() => {
    window.__updateBar({
      provider: "basalt", model: "qwen4-stq4", thinking: "",
      status: { state: "waiting", title: "Switching to basalt/qwen4-stq4…" },
      pending: true, disabled: true,
    });
    const during = window.__inspect();
    window.__updateBar({
      provider: "basalt", model: "qwen4-stq4", thinking: "",
      status: { state: "active", title: "basalt/qwen4-stq4 ready" },
      pending: false, disabled: false,
    });
    const after = window.__inspect();
    return { during, after };
  });
  if (pendingState.during.providerLabel !== "basalt / qwen4-stq4" || pendingState.during.pendingAttr !== "true" || pendingState.during.ariaBusy !== "true" || pendingState.during.spinnerDisplay === "none" || pendingState.during.dotDisplay !== "none") failures.push(`pending spinner state wrong: ${JSON.stringify(pendingState.during)}`);
  if (pendingState.after.pendingAttr !== "false" || pendingState.after.ariaBusy !== "false" || pendingState.after.spinnerDisplay !== "none" || pendingState.after.dotDisplay === "none") failures.push(`pending spinner did not clear: ${JSON.stringify(pendingState.after)}`);
  // T03: linked menus, selection callbacks, close rules, keyboard, mock options.
  const setMenuData = async () => {
    await page.evaluate(() => window.__updateBar({
      providers: [
        { id: "ollama", inventory_state: "ok", models: [
          { id: "gemma:e4b", label: "Gemma", alias: "gemma-alias", state: "ready", local: true,
            capabilities: { tools: true, vision: true, context_window: 131072 },
            parameters: "39.8B", quantization: "Q4_K_M", size_bytes: 24166853011,
            thinking: { supported: true, values: ["off", "low", "high"], default: "low" } },
          { id: "failing", state: "failed", error: "boom", local: true, capabilities: { tools: true } },
        ]},
        { id: "basalt", inventory_state: "ok", models: [{ id: "qwen4-stq4", state: "unloaded", local: true, capabilities: { tools: true, context_window: 32768 }, parameters: "35B" }] },
      ],
      provider: "ollama", model: "gemma:e4b", thinking: "high",
      status: { state: "active", title: "ready" }, disabled: false,
    }));
    await page.evaluate(() => { window.__events.length = 0; });
  };
  await setMenuData();
  await page.locator("#mount .nxa-provider-badge").click();
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  let menu = await page.evaluate(() => window.__menu());
  if (menu.providerHidden || menu.providerExpanded !== "true") failures.push(`provider menu did not open: ${JSON.stringify(menu)}`);
  if (JSON.stringify(menu.providerOptions) !== JSON.stringify(["ollama", "basalt"])) failures.push(`provider options wrong: ${JSON.stringify(menu.providerOptions)}`);
  if (JSON.stringify(menu.selectedProviders) !== JSON.stringify(["ollama"])) failures.push(`selected provider wrong: ${JSON.stringify(menu)}`);
  if (!menu.modelOptions.some(text => text.includes("gemma:e4b")) || !menu.modelOptions.some(text => text.includes("failing")) || menu.modelOptions.some(text => text.includes("qwen4-stq4"))) failures.push(`model column not linked to ollama: ${JSON.stringify(menu.modelOptions)}`);
  if (JSON.stringify(menu.disabledModels) !== JSON.stringify(["failing"])) failures.push(`failed model not disabled: ${JSON.stringify(menu.disabledModels)}`);
  if (!menu.activeClass.includes("nxa-provider-option")) failures.push(`menu open should focus provider option: ${JSON.stringify(menu)}`);
  if (menu.headingIcons !== 2 || JSON.stringify(menu.headingLabels) !== JSON.stringify(["Providers", "Models"])) failures.push(`menu heading icons/labels wrong: ${JSON.stringify({ icons: menu.headingIcons, labels: menu.headingLabels })}`);
  if (menu.headingStyles.length !== 2 || menu.headingStyles.some(h => h.fontSize !== "12px" || h.labelFontSize !== "12px" || h.paddingTop !== "8px" || h.paddingLeft !== "10px" || h.iconWidth !== 14 || h.iconHeight !== 14)) failures.push(`menu heading style not enlarged: ${JSON.stringify(menu.headingStyles)}`);
  if (menu.modelOptionFontSize !== "11px" || !(parseFloat(menu.headingStyles[0].fontSize) > parseFloat(menu.modelOptionFontSize))) failures.push(`menu heading not larger than content: ${JSON.stringify({ heading: menu.headingStyles, content: menu.modelOptionFontSize })}`);
  if (Math.abs(menu.headingStyles[0].height - menu.headingStyles[1].height) > 0.5 || Math.abs(menu.headingStyles[0].top - menu.headingStyles[1].top) > 0.5) failures.push(`menu heading columns misaligned: ${JSON.stringify(menu.headingStyles)}`);
  if (Math.abs(menu.menuHeight - 360) > 1) failures.push(`provider menu height not fixed 360px: ${menu.menuHeight}`);
  if (Math.abs(menu.menuWidth - 560) > 1) failures.push(`provider menu width not 560px: ${menu.menuWidth}`);
  if (Math.abs(menu.providerColWidth - 214) > 1) failures.push(`providers column width changed: ${menu.providerColWidth}`);
  if (Math.abs(menu.modelColWidth - 344) > 1) failures.push(`models column should fill remaining width: ${menu.modelColWidth}`);
  if (menu.providerColWidth + menu.modelColWidth < menu.menuWidth - 6) failures.push(`menu columns do not cover full width: ${JSON.stringify({ menu: menu.menuWidth, provider: menu.providerColWidth, model: menu.modelColWidth })}`);
  if (menu.menuOverflowX > 1) failures.push(`provider menu overflows horizontally: ${menu.menuOverflowX}`);
  const gemmaCaps = menu.modelCaps.find((caps, index) => menu.modelOptions[index].includes("gemma:e4b")) || [];
  if (!gemmaCaps.includes("tools") || !gemmaCaps.includes("vision") || !gemmaCaps.includes("thinking") || !gemmaCaps.includes("local")) failures.push(`model capability icons wrong: ${JSON.stringify(menu.modelCaps)}`);
  const gemmaMeta = menu.modelMetas.find((meta, index) => menu.modelOptions[index].includes("gemma:e4b")) || "";
  if (gemmaMeta !== "ctx 131k · 39.8B · Q4_K_M · 22.5 GB") failures.push(`model meta composition wrong: ${JSON.stringify(menu.modelMetas)}`);
  const failingMeta = menu.modelMetas.find((meta, index) => menu.modelOptions[index].includes("failing")) || "";
  if (failingMeta !== "boom") failures.push(`failed model meta wrong: ${JSON.stringify(menu.modelMetas)}`);
  await page.locator('.nxa-provider-option[data-provider="basalt"]').click();
  await page.waitForTimeout(40);
  menu = await page.evaluate(() => window.__menu());
  if (menu.providerHidden || menu.providerExpanded !== "true") failures.push(`provider switch closed menu: ${JSON.stringify(menu)}`);
  if (JSON.stringify(menu.selectedProviders) !== JSON.stringify(["basalt"])) failures.push(`provider selection did not update: ${JSON.stringify(menu)}`);
  if (menu.modelOptions.length !== 1 || !menu.modelOptions[0].includes("qwen4-stq4")) failures.push(`model column not relinked to basalt: ${JSON.stringify(menu.modelOptions)}`);
  if (Math.abs(menu.menuHeight - 360) > 1) failures.push(`provider menu height changed with model count: ${menu.menuHeight}`);
  if (Math.abs(menu.providerColWidth - 214) > 1 || Math.abs(menu.modelColWidth - 344) > 1) failures.push(`menu column widths changed with model count: ${JSON.stringify({ provider: menu.providerColWidth, model: menu.modelColWidth })}`);
  if (menu.modelMetas[0] !== "ctx 33k · 35B · unloaded") failures.push(`relinked partial model meta wrong: ${JSON.stringify(menu.modelMetas)}`);
  if (menu.events.length !== 0) failures.push(`provider switch should not emit selection yet: ${JSON.stringify(menu.events)}`);
  // Periodic UI sync (same data) must not rebuild the open menu DOM between provider switch and model click.
  const stableMenu = await page.evaluate(() => {
    window.__modelButton = document.querySelector('.nxa-model-option[data-model="qwen4-stq4"]');
    window.__updateBar({
      providers: [
        { id: "ollama", inventory_state: "ok", models: [
          { id: "gemma:e4b", label: "Gemma", alias: "gemma-alias", state: "ready", local: true,
            capabilities: { tools: true, vision: true, context_window: 131072 },
            parameters: "39.8B", quantization: "Q4_K_M", size_bytes: 24166853011,
            thinking: { supported: true, values: ["off", "low", "high"], default: "low" } },
          { id: "failing", state: "failed", error: "boom", local: true, capabilities: { tools: true } },
        ]},
        { id: "basalt", inventory_state: "ok", models: [{ id: "qwen4-stq4", state: "unloaded", local: true, capabilities: { tools: true, context_window: 32768 }, parameters: "35B" }] },
      ],
      provider: "ollama", model: "gemma:e4b", thinking: "high",
      status: { state: "active", title: "ready" }, disabled: false,
    });
    const after = document.querySelector('.nxa-model-option[data-model="qwen4-stq4"]');
    return { sameNode: Boolean(after && window.__modelButton && after === window.__modelButton), menuHidden: document.querySelector(".nxa-provider-menu")?.hidden };
  });
  if (!stableMenu.sameNode || stableMenu.menuHidden) failures.push(`periodic update rebuilt open menu: ${JSON.stringify(stableMenu)}`);
  await page.locator('.nxa-model-option[data-model="qwen4-stq4"]').click();
  await page.waitForTimeout(40);
  menu = await page.evaluate(() => window.__menu());
  if (!menu.providerHidden || menu.providerExpanded !== "false") failures.push(`pair selection did not close menu: ${JSON.stringify(menu)}`);
  if (JSON.stringify(menu.events) !== JSON.stringify([{ type: "pair", provider: "basalt", model: "qwen4-stq4" }])) failures.push(`pair selection callback wrong: ${JSON.stringify(menu.events)}`);
  if (!menu.activeClass.includes("nxa-provider-badge")) failures.push(`pair selection did not restore focus to badge: ${JSON.stringify(menu)}`);
  // Escape + outside click close rules.
  await setMenuData();
  await page.locator("#mount .nxa-provider-badge").click();
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  await page.keyboard.press("Escape");
  await page.waitForTimeout(30);
  menu = await page.evaluate(() => window.__menu());
  if (!menu.providerHidden || menu.providerExpanded !== "false" || !menu.activeClass.includes("nxa-provider-badge")) failures.push(`Escape close/restore failed: ${JSON.stringify(menu)}`);
  await page.locator("#mount .nxa-provider-badge").click();
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  await page.locator("#mount .nxa-pane-host").click({ position: { x: 10, y: 10 } });
  await page.waitForTimeout(40);
  menu = await page.evaluate(() => window.__menu());
  if (!menu.providerHidden || menu.providerExpanded !== "false") failures.push(`outside click did not close menu: ${JSON.stringify(menu)}`);
  // Keyboard open + ArrowRight moves from provider to models column.
  await page.locator("#mount .nxa-provider-badge").focus();
  await page.keyboard.press("ArrowDown");
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  await page.keyboard.press("ArrowRight");
  menu = await page.evaluate(() => window.__menu());
  if (!menu.activeClass.includes("nxa-model-option")) failures.push(`ArrowRight did not move focus to models: ${JSON.stringify(menu)}`);
  await page.keyboard.press("Escape");

  // PRD-047 T02: model search toggle/zone/filter/keyboard/reset.
  await setMenuData();
  await page.locator("#mount .nxa-provider-badge").click();
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  menu = await page.evaluate(() => window.__menu());
  if (!menu.searchToggle || !menu.searchToggle.icon || menu.searchToggle.ariaLabel !== "Search models" || menu.searchToggle.title !== "Search models" || menu.searchToggle.expanded !== "false" || menu.searchToggle.controls !== "nxa-model-search-zone") failures.push(`model search toggle missing/wrong: ${JSON.stringify(menu.searchToggle)}`);
  if (!menu.searchToggle.rect || !menu.searchToggle.rect.right || menu.searchToggle.rect.right > menu.searchToggle.colRight + 1 || menu.searchToggle.rect.right < menu.searchToggle.headingRight - 45) failures.push(`model search toggle not at right of Models header: ${JSON.stringify(menu.searchToggle)}`);
  if (!menu.searchZone || !menu.searchZone.hidden || menu.searchZone.display !== "none" || !menu.searchZone.inputPresent || !menu.searchZone.withinHeader || !menu.searchZone.labelVisible) failures.push(`model search zone initial state wrong: ${JSON.stringify(menu.searchZone)}`);
  await page.locator(".nxa-model-search-toggle").click();
  await page.waitForSelector(".nxa-model-search-zone .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  menu = await page.evaluate(() => window.__menu());
  if (menu.searchZone.hidden || menu.searchZone.display === "none" || menu.searchToggle.expanded !== "true" || menu.searchZone.placeholder !== "Search models…" || menu.searchZone.ariaLabel !== "Search models") failures.push(`model search zone did not open: ${JSON.stringify({ toggle: menu.searchToggle, zone: menu.searchZone })}`);
  if (!menu.searchZone.withinHeader || menu.searchZone.iconVisible || menu.searchZone.labelVisible || menu.searchZone.toggleVisible) failures.push(`search field not embedded in Models header (label/icon/toggle hidden): ${JSON.stringify(menu.searchZone)}`);
  if (!menu.searchZone.fieldIconVisible || menu.searchZone.fieldIconTag !== "BUTTON" || menu.searchZone.fieldIconLabel !== "Close model search") failures.push(`field loupe not inside search bar on left: ${JSON.stringify(menu.searchZone)}`);
  if (!menu.searchZone.inputRect || !menu.searchZone.barRect || menu.searchZone.inputRect.left < menu.searchZone.headingRect.left - 0.5 || menu.searchZone.inputRect.right > menu.searchZone.headingRect.right + 0.5 || menu.searchZone.barRect.width < menu.searchZone.headingRect.width - 25) failures.push(`search field does not fill Models header: ${JSON.stringify({ input: menu.searchZone.inputRect, bar: menu.searchZone.barRect, heading: menu.searchZone.headingRect })}`);
  if (!menu.searchZone.fieldIconRect || menu.searchZone.fieldIconRect.left < menu.searchZone.barRect.left - 0.5 || menu.searchZone.fieldIconRect.right > menu.searchZone.inputRect.left + 24) failures.push(`field loupe not positioned inside input left: ${JSON.stringify({ fieldIcon: menu.searchZone.fieldIconRect, input: menu.searchZone.inputRect, bar: menu.searchZone.barRect })}`);
  if (!menu.searchZone.animationName.includes("nxa-model-search-expand") || menu.searchZone.animationDuration === "0s") failures.push(`search field opening animation missing: ${JSON.stringify({ name: menu.searchZone.animationName, duration: menu.searchZone.animationDuration })}`);
  if (Math.abs(menu.searchZone.inputRect.height - 22) > 1) failures.push(`header search field height not compact 22px: ${JSON.stringify(menu.searchZone.inputRect)}`);
  if (menu.searchZone.inputOutlineStyle !== "none") failures.push(`header search field focus outline not removed: ${menu.searchZone.inputOutlineStyle}`);
  if (menu.headingStyles.length === 2 && Math.abs(menu.headingStyles[0].height - menu.headingStyles[1].height) > 0.5) failures.push(`open search broke header alignment: ${JSON.stringify(menu.headingStyles)}`);
  if (!menu.activeClass.includes("nxa-search-bar-input")) failures.push(`search input not focused on open: ${JSON.stringify({ activeClass: menu.activeClass, activeTag: menu.activeTag })}`);
  if (Math.abs(menu.menuHeight - 360) > 1 || Math.abs(menu.menuWidth - 560) > 1 || Math.abs(menu.providerColWidth - 214) > 1 || Math.abs(menu.modelColWidth - 344) > 1 || menu.menuOverflowX > 1) failures.push(`search zone changed menu geometry: ${JSON.stringify({ h: menu.menuHeight, w: menu.menuWidth, prov: menu.providerColWidth, models: menu.modelColWidth, overflow: menu.menuOverflowX })}`);
  if (menu.searchZone.barRect && (menu.searchZone.barRect.width > menu.modelColWidth + 1 || menu.searchZone.barRect.left < 0)) failures.push(`search bar does not fit model column: ${JSON.stringify({ bar: menu.searchZone.barRect, col: menu.modelColWidth })}`);
  // Clicking field loupe closes search and restores focus to header toggle; reopen before filters.
  await page.locator(".nxa-model-search-zone .nxa-search-bar-icon-button").click();
  await page.waitForTimeout(30);
  menu = await page.evaluate(() => window.__menu());
  if (!menu.searchZone.hidden || menu.searchZone.display !== "none" || !menu.searchToggle.visible || menu.searchToggle.expanded !== "false" || !menu.activeClass.includes("nxa-model-search-toggle")) failures.push(`field loupe click did not close search/restore toggle focus: ${JSON.stringify({ zone: menu.searchZone, toggle: menu.searchToggle, activeClass: menu.activeClass })}`);
  await page.locator(".nxa-model-search-toggle").click();
  await page.waitForSelector(".nxa-model-search-zone .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  const searchInput = page.locator(".nxa-model-search-zone .nxa-search-bar-input");
  await searchInput.fill("GEMMA");
  await page.waitForTimeout(20);
  menu = await page.evaluate(() => window.__menu());
  if (menu.modelOptions.length !== 1 || !menu.modelOptions[0].includes("gemma:e4b") || !menu.modelOptions[0].includes("ctx 131k")) failures.push(`case-insensitive search filter wrong: ${JSON.stringify(menu.modelOptions)}`);
  if (menu.searchZone.clearHidden) failures.push("model search clear should show with query");
  await searchInput.fill("gemma-alias");
  await page.waitForTimeout(20);
  menu = await page.evaluate(() => window.__menu());
  if (menu.modelOptions.length !== 1 || !menu.modelOptions[0].includes("gemma:e4b")) failures.push(`alias search filter wrong: ${JSON.stringify(menu.modelOptions)}`);
  await searchInput.fill("zzz-none");
  await page.waitForTimeout(20);
  menu = await page.evaluate(() => window.__menu());
  if (menu.modelOptions.length !== 0 || menu.emptyText !== "No models match “zzz-none”.") failures.push(`model search empty state wrong: ${JSON.stringify({ options: menu.modelOptions, empty: menu.emptyText })}`);
  await searchInput.fill("gemma");
  await page.waitForTimeout(20);
  await page.keyboard.press("Escape");
  await page.waitForTimeout(30);
  menu = await page.evaluate(() => window.__menu());
  if (menu.providerHidden || !menu.searchZone.hidden || menu.searchZone.display !== "none" || menu.searchZone.value !== "" || menu.modelOptions.length !== 2 || !menu.searchToggle.visible || menu.searchToggle.expanded !== "false") failures.push(`Escape with query should clear and close search field (menu stays open): ${JSON.stringify({ hidden: menu.providerHidden, zone: menu.searchZone, toggle: menu.searchToggle, options: menu.modelOptions })}`);
  if (!menu.activeClass.includes("nxa-model-search-toggle")) failures.push(`Escape close did not restore focus to toggle: ${JSON.stringify(menu.activeClass)}`);
  // Reopen; Escape on empty input closes field too; clear cross closes field; then ArrowDown from input.
  await page.locator(".nxa-model-search-toggle").click();
  await page.waitForSelector(".nxa-model-search-zone .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await page.keyboard.press("Escape");
  await page.waitForTimeout(30);
  menu = await page.evaluate(() => window.__menu());
  if (menu.providerHidden || !menu.searchZone.hidden || !menu.searchToggle.visible || !menu.activeClass.includes("nxa-model-search-toggle")) failures.push(`Escape empty should close search field only: ${JSON.stringify({ hidden: menu.providerHidden, zone: menu.searchZone, toggle: menu.searchToggle, activeClass: menu.activeClass })}`);
  await page.locator(".nxa-model-search-toggle").click();
  await page.waitForSelector(".nxa-model-search-zone .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await searchInput.fill("gemma");
  await page.waitForTimeout(20);
  await page.locator(".nxa-model-search-zone .nxa-search-bar-clear").click();
  await page.waitForTimeout(30);
  menu = await page.evaluate(() => window.__menu());
  if (menu.providerHidden || !menu.searchZone.hidden || menu.searchZone.value !== "" || menu.modelOptions.length !== 2 || !menu.searchToggle.visible || menu.searchToggle.expanded !== "false" || !menu.activeClass.includes("nxa-model-search-toggle")) failures.push(`clear cross should clear and close search field: ${JSON.stringify({ hidden: menu.providerHidden, zone: menu.searchZone, toggle: menu.searchToggle, options: menu.modelOptions, activeClass: menu.activeClass })}`);
  await page.locator(".nxa-model-search-toggle").click();
  await page.waitForSelector(".nxa-model-search-zone .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await searchInput.fill("gemma");
  await page.waitForTimeout(20);
  await page.keyboard.press("ArrowDown");
  await page.waitForTimeout(20);
  menu = await page.evaluate(() => window.__menu());
  if (!menu.activeClass.includes("nxa-model-option")) failures.push(`ArrowDown from search input did not focus first model: ${JSON.stringify({ activeClass: menu.activeClass, activeText: menu.activeText })}`);
  await page.locator('.nxa-provider-option[data-provider="basalt"]').click();
  await page.waitForTimeout(30);
  menu = await page.evaluate(() => window.__menu());
  if (menu.searchZone.value !== "" || menu.modelOptions.length !== 1 || !menu.modelOptions[0].includes("qwen4-stq4")) failures.push(`provider switch did not reset model search: ${JSON.stringify({ zone: menu.searchZone, options: menu.modelOptions })}`);
  // Close menu, reopen resets search zone closed/empty; periodic update keeps input node/query.
  await page.keyboard.press("Escape");
  await page.waitForTimeout(20);
  await page.locator("#mount .nxa-provider-badge").click();
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  menu = await page.evaluate(() => window.__menu());
  if (!menu.searchZone.hidden || menu.searchZone.value !== "") failures.push(`reopening menu did not reset search: ${JSON.stringify(menu.searchZone)}`);
  await page.locator(".nxa-model-search-toggle").click();
  await page.waitForSelector(".nxa-model-search-zone .nxa-search-bar-input", { timeout: 1000 });
  await searchInput.fill("gemma");
  await page.waitForTimeout(20);
  const stableSearch = await page.evaluate(() => {
    const input = document.querySelector(".nxa-model-search-zone .nxa-search-bar-input");
    window.__searchInput = input;
    window.__updateBar({
      providers: [
        { id: "ollama", inventory_state: "ok", models: [
          { id: "gemma:e4b", label: "Gemma", alias: "gemma-alias", state: "ready", local: true,
            capabilities: { tools: true, vision: true, context_window: 131072 },
            parameters: "39.8B", quantization: "Q4_K_M", size_bytes: 24166853011,
            thinking: { supported: true, values: ["off", "low", "high"], default: "low" } },
          { id: "failing", state: "failed", error: "boom", local: true, capabilities: { tools: true } },
        ]},
        { id: "basalt", inventory_state: "ok", models: [{ id: "qwen4-stq4", state: "unloaded", local: true, capabilities: { tools: true, context_window: 32768 }, parameters: "35B" }] },
      ],
      provider: "ollama", model: "gemma:e4b", thinking: "high",
      status: { state: "active", title: "ready" }, disabled: false,
    });
    const after = document.querySelector(".nxa-model-search-zone .nxa-search-bar-input");
    return { sameNode: Boolean(after && after === window.__searchInput), value: after?.value || "", options: [...document.querySelectorAll(".nxa-model-option")].map(el => el.dataset.model) };
  });
  if (!stableSearch.sameNode || stableSearch.value !== "gemma" || JSON.stringify(stableSearch.options) !== JSON.stringify(["gemma:e4b"])) failures.push(`periodic update disturbed search input/filter: ${JSON.stringify(stableSearch)}`);
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await page.locator("#mount .nxa-provider-badge").click();
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  await page.locator(".nxa-provider-option[data-provider='ollama']").click();
  // PRD-046 IRL: default "unknown" state must not pollute metadata line.
  await page.evaluate(() => window.__updateBar({
    providers: [{ id: "opencode-go", inventory_state: "ok", models: [{
      id: "model-one", label: "Model One", state: "unknown", local: false,
      capabilities: { tools: true, context_window: 65536 },
    }] }],
    provider: "opencode-go", model: "model-one", thinking: "",
    status: { state: "active", title: "ready" },
  }));
  await page.waitForTimeout(20);
  menu = await page.evaluate(() => window.__menu());
  if (menu.modelMetas[0] !== "ctx 66k") failures.push(`unknown state should be hidden in metadata: ${JSON.stringify(menu.modelMetas)}`);
  await page.keyboard.press("Escape");
  await page.waitForTimeout(20);
  // Thinking menu dynamic and selection callback.
  await setMenuData();
  await page.locator("#mount .nxa-thinking-badge").click();
  await page.waitForSelector(".nxa-thinking-menu:not([hidden])", { timeout: 1000 });
  menu = await page.evaluate(() => window.__menu());
  if (menu.thinkingHidden || menu.thinkingExpanded !== "true") failures.push(`thinking menu did not open: ${JSON.stringify(menu)}`);
  if (JSON.stringify(menu.thinkingOptions.map(o => o.value)) !== JSON.stringify(["", "off", "low", "high"])) failures.push(`thinking options wrong: ${JSON.stringify(menu.thinkingOptions)}`);
  if (!menu.thinkingOptions.find(o => o.value === "high")?.selected) failures.push(`thinking current value not selected: ${JSON.stringify(menu.thinkingOptions)}`);
  await page.locator('.nxa-thinking-option[data-thinking="low"]').click();
  await page.waitForTimeout(40);
  menu = await page.evaluate(() => window.__menu());
  if (!menu.thinkingHidden || menu.thinkingExpanded !== "false") failures.push(`thinking selection did not close menu: ${JSON.stringify(menu)}`);
  if (JSON.stringify(menu.events) !== JSON.stringify([{ type: "thinking", value: "low" }])) failures.push(`thinking callback wrong: ${JSON.stringify(menu.events)}`);
  if (!menu.activeClass.includes("nxa-thinking-badge")) failures.push(`thinking selection did not restore focus: ${JSON.stringify(menu)}`);
  // Mock options placeholder disabled; disabled state prevents opening.
  const mockOptions = await page.evaluate(() => ({
    disabled: document.querySelector(".nxa-options-menu-btn")?.getAttribute("aria-disabled"),
    glyph: document.querySelector(".nxa-options-menu-btn")?.textContent.trim(),
    providerDisabled: document.querySelector(".nxa-provider-badge")?.disabled,
  }));
  if (mockOptions.disabled !== "true" || mockOptions.glyph !== "⋮") failures.push(`mock options button wrong: ${JSON.stringify(mockOptions)}`);
  await page.evaluate(() => window.__updateBar({ disabled: true }));
  await page.locator("#mount .nxa-provider-badge").click({ force: true });
  await page.waitForTimeout(30);
  menu = await page.evaluate(() => window.__menu());
  if (!menu.providerHidden || menu.providerExpanded !== "false") failures.push(`disabled badge opened menu: ${JSON.stringify(menu)}`);
  if (failures.length) { console.error("SELECTION BAR FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Selection bar T01 check OK / wiring OK", JSON.stringify({ height: info.badgeHeight, tabsBar: info.tabsBar.height, statuses: 10, menus: true }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
