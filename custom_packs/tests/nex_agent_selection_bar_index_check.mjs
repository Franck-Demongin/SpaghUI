// Headless integration check (PRD-032): real index modal + selection bar.
// New Chat draft keeps the user's selected config; loading an existing session
// restores that session's config.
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
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"></head><body style="margin:0;background:#141c27">
<div id="panel" style="height:640px;display:flex"></div>
<script type="module">
import "/nex_agent/index.js";
const providers = {
  version: "0.6.1",
  settings_path: "/tmp/settings.toml",
  settings_reload_pending: false,
  default_provider: "ollama",
  providers: [
    { id: "ollama", kind: "ollama-native", lifecycle: "external", local: true, is_default: true,
      key_required: false, key_present: true, inventory_state: "ok", error: null, warning: null,
      models: [
        { id: "gemma:e4b", name: "gemma:e4b", label: "Gemma", state: "ready", local: true,
          capabilities: { streaming: true, tools: true, usage: true, vision: true, seed: true, temperature: true },
          thinking: { supported: false, values: [], default: null } },
        { id: "qwen3:8b", name: "qwen3:8b", label: "Qwen", state: "ready", local: true,
          capabilities: { streaming: true, tools: true, usage: true, vision: true, seed: true, temperature: true },
          thinking: { supported: true, values: ["off", "low", "high"], default: "low" } },
      ] },
    { id: "basalt", kind: "basalt", lifecycle: "managed", local: true,
      key_required: false, key_present: true, inventory_state: "ok", error: null, warning: null,
      models: [
        { id: "qwen4-stq4", name: "qwen4-stq4", label: "Qwen4", state: "ready", local: true,
          capabilities: { streaming: true, tools: true, usage: true, vision: true, seed: true, temperature: true },
          thinking: { supported: true, values: ["off", "on"], default: "on" } },
      ] },
  ],
  prompt_profiles: [{ id: "text", label: "Text" }],
  ateliers: [
    { id: "chat", label: "Chat", hitl: false },
    { id: "prompt", label: "Prompt", hitl: false },
    { id: "code", label: "Code", hitl: true },
  ],
};
const records = {
  s1: { id: "s1", atelier: "chat", title: "Session A", provider: "ollama", model: "gemma:e4b", thinking: "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] },
  s2: { id: "s2", atelier: "chat", title: "Session B", provider: "basalt", model: "qwen4-stq4", thinking: "on", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] },
};
let sessions = [
  { id: "s1", atelier: "chat", title: "Session A", provider: "ollama", model: "gemma:e4b", updated_at: Date.now() / 1000, message_count: 0, preview: "" },
  { id: "s2", atelier: "chat", title: "Session B", provider: "basalt", model: "qwen4-stq4", updated_at: Date.now() / 1000 - 60, message_count: 0, preview: "" },
];
window.__configCalls = [];
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const parsed = new URL(u, "http://local");
  const body = options.body ? JSON.parse(options.body) : {};
  if (parsed.pathname.endsWith("/api/nex_agent/providers")) return json(providers);
  if (parsed.pathname.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (parsed.pathname.endsWith("/api/nex_agent/prompt/sessions")) return json({ sessions: [] });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/sessions")) return json({ sessions, total: sessions.length, has_more: false });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session/config")) {
    window.__configCalls.push(body);
    const rec = records[body.session_id];
    if (rec) { rec.provider = body.provider; rec.model = body.model; rec.thinking = body.thinking || ""; }
    return json(rec || { error: "missing" }, rec ? 200 : 404);
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session")) {
    const id = parsed.searchParams.get("id");
    return json(records[id] || { error: "missing" }, records[id] ? 200 : 404);
  }
  return json({});
};
localStorage.clear();
const panel = document.getElementById("panel");
let params = { active_atelier: "chat" };
const context = {
  nodeId: "n1",
  getParams: () => ({ ...params }),
  setParams: changes => { params = { ...params, ...changes }; },
  resolveParams: async () => ({}),
  isConnected: () => false,
  getGraphSnapshot: () => ({ nodes: [{ id: "n1", inputs: {} }] }),
  onDispose: () => {},
};
const mod = await import("/nex_agent/index.js");
mod.render(panel, context);
panel.querySelector(".nxa-open").click();
window.__inspect = () => ({
  label: document.querySelector(".nxa-provider-label")?.textContent || "",
  thinking: document.querySelector(".nxa-thinking-label")?.textContent || "",
  rowTitles: [...document.querySelectorAll(".nxa-session-title")].map(el => el.textContent),
  activeRows: [...document.querySelectorAll(".nxa-session-open[aria-current=true]")].map(el => el.closest(".nxa-session-row")?.dataset.sessionId),
  draftHint: Boolean(document.querySelector(".nxa-session-draft-hint")),
  configCalls: JSON.parse(JSON.stringify(window.__configCalls)),
  versionText: document.querySelector(".nxa-head .nxa-version")?.textContent || "",
  versionHidden: document.querySelector(".nxa-head .nxa-version")?.hidden ?? true,
  versionTitle: document.querySelector(".nxa-head .nxa-version")?.title || "",
  s1: JSON.parse(JSON.stringify(records.s1)),
});
window.__openPair = () => {
  document.querySelector(".nxa-provider-badge").click();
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
  await page.waitForFunction(() => {
    const bar = document.querySelector(".nxa-provider-label");
    return bar && bar.textContent === "ollama / gemma:e4b"
      && [...document.querySelectorAll(".nxa-session-open[aria-current=true]")].some(el => el.closest(".nxa-session-row")?.dataset.sessionId === "s1");
  }, null, { timeout: 5000 });
  const failures = [];
  // 1. Select qwen3:8b + thinking high on s1.
  await page.evaluate(() => window.__openPair());
  await page.waitForSelector(".nxa-provider-menu:not([hidden])", { timeout: 1000 });
  await page.locator('.nxa-model-option[data-model="qwen3:8b"]').click();
  await page.waitForFunction(() => document.querySelector(".nxa-provider-label")?.textContent === "ollama / qwen3:8b" && document.querySelector(".nxa-provider-badge")?.dataset.pending === "false", null, { timeout: 3000 });
  await page.locator(".nxa-thinking-badge").click();
  await page.waitForSelector(".nxa-thinking-menu:not([hidden])", { timeout: 1000 });
  await page.locator('.nxa-thinking-option[data-thinking="high"]').click();
  await page.waitForFunction(() => document.querySelector(".nxa-thinking-label")?.textContent === "Thinking: high" && document.querySelector(".nxa-provider-badge")?.dataset.pending === "false", null, { timeout: 3000 });
  const selected = await page.evaluate(() => window.__inspect());
  if (selected.label !== "ollama / qwen3:8b" || selected.thinking !== "Thinking: high") failures.push(`selection not applied: ${JSON.stringify(selected)}`);
  if (selected.versionText !== "v0.6.1" || selected.versionHidden || selected.versionTitle !== "nexAgent version 0.6.1") failures.push(`editor header version wrong: ${JSON.stringify(selected)}`);
  // 2. New discussion keeps user selection (not default gemma:e4b).
  await page.locator('.nxa-sidebar-section-actions [data-action="new-session"]').click();
  await page.waitForSelector(".nxa-session-draft-hint", { timeout: 1000 });
  const draft = await page.evaluate(() => window.__inspect());
  if (!draft.draftHint || draft.label !== "ollama / qwen3:8b" || draft.thinking !== "Thinking: high") failures.push(`new draft lost selected config: ${JSON.stringify(draft)}`);
  // 3. Loading existing session s2 restores its own settings (basalt/qwen4-stq4 + thinking on).
  await page.locator('.nxa-session-row[data-session-id="s2"] .nxa-session-open').click();
  await page.waitForFunction(() => document.querySelector(".nxa-provider-label")?.textContent === "basalt / qwen4-stq4" && document.querySelector(".nxa-thinking-label")?.textContent === "Thinking: on", null, { timeout: 3000 });
  const loaded = await page.evaluate(() => window.__inspect());
  if (loaded.label !== "basalt / qwen4-stq4" || loaded.thinking !== "Thinking: on") failures.push(`existing session did not restore its config: ${JSON.stringify(loaded)}`);
  // 4. Another new draft keeps s2's config.
  await page.locator('.nxa-sidebar-section-actions [data-action="new-session"]').click();
  await page.waitForSelector(".nxa-session-draft-hint", { timeout: 1000 });
  const draft2 = await page.evaluate(() => window.__inspect());
  if (draft2.label !== "basalt / qwen4-stq4" || draft2.thinking !== "Thinking: on") failures.push(`second draft lost loaded config: ${JSON.stringify(draft2)}`);
  if (failures.length) { console.error("SELECTION BAR INDEX FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Selection bar index check OK", JSON.stringify({ selected: selected.label, draft: draft.label, loaded: loaded.label }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
