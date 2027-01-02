// Headless check: Chat footer status spinner is visible while the local model
// is loading and hidden once the model is ready/responding.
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
<div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
let phase = "starting";
let record = { id: "s1", atelier: "chat", title: "Session", provider: "ollama", model: "m", thinking: "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] };
const sessions = [{ id: "s1", atelier: "chat", title: "Session", provider: "ollama", model: "m", updated_at: Date.now() / 1000, message_count: 0, preview: "" }];
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (u.includes("/api/nex_agent/chat/sessions")) return json({ sessions, total: sessions.length, has_more: false });
  if (u.includes("/api/nex_agent/chat/session?id=")) return json(record);
  if (u.endsWith("/api/nex_agent/chat/session/config")) return json(record);
  if (u.endsWith("/api/nex_agent/chat/chat")) return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running" });
  if (u.includes("/api/nex_agent/chat/poll")) {
    if (phase === "starting") return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running", phase: "loading", load_stage: "starting_server", content: "", reasoning: "", segments: [], tool_events: [] });
    if (phase === "loading") return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running", phase: "loading", load_stage: "loading_model", content: "", reasoning: "", segments: [], tool_events: [] });
    if (phase === "prefill") return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running", phase: "prefill", load_stage: "", content: "", reasoning: "", segments: [], tool_events: [] });
    if (phase === "generating") return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running", phase: "generating", content: "Réponse", reasoning: "", segments: [{ type: "content", text: "Réponse" }], tool_events: [] });
    record = { ...record, messages: [{ role: "user", content: "Bonjour", attachments: [] }, { role: "assistant", content: "Réponse", attachments: [] }] };
    sessions[0].message_count = 2;
    return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "completed", phase: "done", content: "Réponse", reasoning: "", segments: [{ type: "content", text: "Réponse" }], tool_events: [] });
  }
  if (u.endsWith("/api/nex_agent/chat/stop")) return json({ turn_id: "t1", status: "stopping" });
  return json({});
};
const mount = document.getElementById("mount");
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m", thinking: "", local: true, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: () => {} },
});
chat.setActive(true);
window.__setPhase = value => { phase = value; };
window.__status = () => {
  const el = mount.querySelector(".nxa-atelier-status");
  return { text: el?.textContent || "", busy: Boolean(el?.classList.contains("busy")), error: Boolean(el?.classList.contains("error")) };
};
window.__send = () => {
  const input = mount.querySelector(".nxa-atelier-input");
  input.value = "Bonjour";
  input.dispatchEvent(new Event("input", { bubbles: true }));
  mount.querySelector(".nxa-atelier-action").click();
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
  const page = await browser.newPage({ viewport: { width: 1000, height: 800 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  await page.waitForSelector('#mount .nxa-session-row[data-session-id="s1"]', { timeout: 3000 });
  const failures = [];
  await page.evaluate(() => window.__send());
  await page.waitForFunction(() => {
    const status = window.__status();
    return status.text === "Starting server…" && status.busy;
  }, null, { timeout: 2500 });
  const starting = await page.evaluate(() => window.__status());
  if (starting.text !== "Starting server…" || !starting.busy) failures.push(`server start spinner missing: ${JSON.stringify(starting)}`);
  await page.evaluate(() => window.__setPhase("loading"));
  await page.waitForFunction(() => {
    const status = window.__status();
    return status.text === "Loading model…" && status.busy;
  }, null, { timeout: 2500 });
  const loading = await page.evaluate(() => window.__status());
  if (loading.text !== "Loading model…" || !loading.busy) failures.push(`loading spinner missing: ${JSON.stringify(loading)}`);
  await page.evaluate(() => window.__setPhase("prefill"));
  await page.waitForFunction(() => {
    const status = window.__status();
    return status.text === "Prefill…" && status.busy;
  }, null, { timeout: 2500 });
  const prefill = await page.evaluate(() => window.__status());
  if (prefill.text !== "Prefill…" || !prefill.busy) failures.push(`prefill spinner missing: ${JSON.stringify(prefill)}`);
  await page.evaluate(() => window.__setPhase("generating"));
  await page.waitForFunction(() => {
    const status = window.__status();
    return status.text === "Generating…" && !status.busy;
  }, null, { timeout: 2500 });
  const generating = await page.evaluate(() => window.__status());
  if (generating.text !== "Generating…" || generating.busy) failures.push(`spinner should hide once model is ready/generating: ${JSON.stringify(generating)}`);
  await page.evaluate(() => window.__setPhase("completed"));
  await page.waitForFunction(() => {
    const status = window.__status();
    return status.text === "Done." && !status.busy;
  }, null, { timeout: 2500 });
  const done = await page.evaluate(() => window.__status());
  if (done.text !== "Done." || done.busy) failures.push(`spinner should stay hidden when done: ${JSON.stringify(done)}`);
  if (failures.length) { console.error("CHAT LOADING SPINNER FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Chat loading spinner check OK", JSON.stringify({ starting, loading, prefill, generating, done }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
