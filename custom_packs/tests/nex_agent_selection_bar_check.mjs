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
const cssMatch = indexSource.match(/style\.textContent = `([\s\S]*?)`;\s*\n\s*document\.head\.appendChild\(style\);/);
if (!cssMatch) { console.error("Could not extract modal CSS"); process.exit(2); }
const html = `<!doctype html><html><head><meta charset="utf-8"><style>${coreCss}</style><style>${cssMatch[1]}</style></head><body style="margin:0">
<div id="mount" style="height:520px;display:flex"></div>
<script type="module">
import { createModalShell, renderShellTabs } from "/nex_agent/shell.js";
import { createSelectionBar, selectionStatus } from "/nex_agent/selection-bar.js";
const shell = createModalShell();
shell.backdrop.style.display = "flex";
document.getElementById("mount").appendChild(shell.backdrop);
renderShellTabs(shell.tabs, [{id:"chat",label:"Chat"},{id:"prompt",label:"Prompt"},{id:"code",label:"Code"}], "chat");
const bar = createSelectionBar();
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
    providerMenuHidden: document.querySelector(".nxa-provider-menu")?.hidden,
    thinkingMenuHidden: document.querySelector(".nxa-thinking-menu")?.hidden,
    providerCols: document.querySelectorAll(".nxa-provider-menu-col").length,
    paneHost: rect(".nxa-pane-host"),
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
  res.writeHead(200, { "Content-Type": target.endsWith(".js") ? "text/javascript; charset=utf-8" : "text/plain; charset=utf-8" });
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
  // T02: status mapping + dynamic thinking badge/label.
  const statuses = await page.evaluate(() => {
    const payload = { providers: [
      { id: "ollama", key_required: false, inventory_state: "ok", models: [{ id: "gemma:e4b", state: "ready" }] },
      { id: "basalt", inventory_state: "degraded", warning: "server offline", models: [{ id: "qwen4-stq4", state: "unverified" }] },
      { id: "broken", inventory_state: "error", error: "bad config", models: [] },
      { id: "keyed", key_required: true, key_present: false, inventory_state: "ok", models: [{ id: "m", state: "ready" }] },
      { id: "failing", inventory_state: "ok", models: [{ id: "bad", state: "failed", error: "boom" }] },
    ]};
    return {
      active: window.__status(payload, { provider: "ollama", model: "gemma:e4b" }),
      waitingDegraded: window.__status(payload, { provider: "basalt", model: "qwen4-stq4" }),
      waitingUnverified: window.__status({ providers: [{ id: "p", inventory_state: "ok", models: [{ id: "m", state: "unverified" }] }] }, { provider: "p", model: "m" }),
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
  expectState("degraded", statuses.waitingDegraded, "waiting");
  expectState("unverified", statuses.waitingUnverified, "waiting");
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
  if (failures.length) { console.error("SELECTION BAR FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Selection bar T01 check OK / wiring OK", JSON.stringify({ height: info.badgeHeight, tabsBar: info.tabsBar.height, statuses: 10 }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
