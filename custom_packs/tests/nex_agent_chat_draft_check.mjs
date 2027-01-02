// Headless check (PRD-031 T03): New session is a local draft; the session is
// created only on first send with an auto title; errors keep the draft clean.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
let playwright;
try {
  playwright = require("playwright");
} catch {
  console.log("SKIP: playwright module not available");
  process.exit(0);
}
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "nex", "web");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"></head><body style="margin:0;background:#141c27">
<div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
const now = Date.now() / 1000;
let sessions = [
  { id: "s1", atelier: "chat", title: "Session existante", provider: "ollama", model: "m1", updated_at: now - 60, message_count: 2, preview: "ancien" },
];
const records = {
  s1: { id: "s1", atelier: "chat", title: "Session existante", provider: "ollama", model: "m1", thinking: "", prompt_profile: "text", entries: [], messages: [{ role: "user", content: "ancien", attachments: [] }, { role: "assistant", content: "réponse", attachments: [] }], compactions: [], resources: [] },
};
let seq = 0;
let currentTurnSession = "";
let failNextChat = false;
window.__calls = { sessionNew: [], deleted: [], chat: [] };
window.__notices = [];
window.__failNextChat = () => { failNextChat = true; };
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const body = options.body ? JSON.parse(options.body) : {};
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (u.includes("/api/nex_agent/chat/sessions")) return json({ sessions, total: sessions.length, has_more: false });
  if (u.endsWith("/api/nex_agent/chat/session/new")) {
    window.__calls.sessionNew.push(body);
    const id = "s_new_" + (++seq);
    const record = { id, atelier: "chat", title: body.title || "", provider: body.provider || "ollama", model: body.model || "m1", thinking: body.thinking || "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] };
    records[id] = record;
    sessions = [{ id, atelier: "chat", title: record.title, provider: record.provider, model: record.model, updated_at: Date.now() / 1000, message_count: 0, preview: "" }, ...sessions];
    return json(record);
  }
  if (u.includes("/api/nex_agent/chat/session?id=")) {
    const id = decodeURIComponent(u.split("id=")[1]);
    const record = records[id];
    return record ? json(record) : json({ error: "missing" }, 404);
  }
  if (u.endsWith("/api/nex_agent/chat/session/delete")) {
    window.__calls.deleted.push(body.session_id);
    sessions = sessions.filter(s => s.id !== body.session_id);
    delete records[body.session_id];
    return json({ deleted: true });
  }
  if (u.endsWith("/api/nex_agent/chat/session/config")) return json(records[body.session_id] || {});
  if (u.endsWith("/api/nex_agent/chat/chat")) {
    window.__calls.chat.push(body);
    if (failNextChat) {
      failNextChat = false;
      return json({ error: "boom" }, 500);
    }
    currentTurnSession = body.session_id;
    return json({ turn_id: "t1", session_id: body.session_id, atelier: "chat", status: "running" });
  }
  if (u.includes("/api/nex_agent/chat/poll")) {
    const record = records[currentTurnSession];
    if (record) {
      record.messages = [
        { role: "user", content: "Premier message de test", attachments: [] },
        { role: "assistant", content: "Réponse finale", attachments: [] },
      ];
      const item = sessions.find(s => s.id === record.id);
      if (item) item.message_count = record.messages.length;
    }
    return json({ turn_id: "t1", session_id: currentTurnSession, atelier: "chat", status: "completed", content: "Réponse finale", segments: [{ type: "content", text: "Réponse finale" }] });
  }
  if (u.endsWith("/api/nex_agent/chat/stop")) return json({ turn_id: "t1", status: "stopping" });
  return json({});
};
const mount = document.getElementById("mount");
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m1", thinking: "", local: false, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: (level, text) => window.__notices.push({ level, text }) },
});
chat.setActive(true);
window.__inspect = () => ({
  rows: [...mount.querySelectorAll(".nxa-session-row")].map(row => ({
    id: row.dataset.sessionId,
    title: row.querySelector(".nxa-session-title")?.textContent || "",
    meta: row.querySelector(".nxa-session-meta")?.textContent || "",
    active: row.querySelector(".nxa-session-open")?.getAttribute("aria-current") === "true",
  })),
  messages: [...mount.querySelectorAll(".nxa-msg")].map(el => el.textContent),
  input: mount.querySelector(".nxa-atelier-input")?.value || "",
  status: mount.querySelector(".nxa-atelier-status")?.textContent || "",
  statusError: Boolean(mount.querySelector(".nxa-atelier-status")?.classList.contains("error")),
  notices: JSON.parse(JSON.stringify(window.__notices)),
  calls: JSON.parse(JSON.stringify(window.__calls)),
});
window.__clickNew = () => mount.querySelector('.nxa-sidebar-section-actions [data-action="new-session"]').click();
window.__clickRow = id => mount.querySelector('.nxa-session-row[data-session-id="' + id + '"] .nxa-session-open').click();
window.__send = value => {
  const input = mount.querySelector(".nxa-atelier-input");
  input.value = value;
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
  await page.waitForSelector('.nxa-session-row[data-session-id="s1"]', { timeout: 3000 });
  const failures = [];
  // 1. New session creates NO backend session and clears composer/messages.
  await page.evaluate(() => window.__clickNew());
  await page.waitForFunction(() => document.querySelectorAll(".nxa-msg").length === 0, null, { timeout: 1000 });
  await page.waitForTimeout(80);
  const draft = await page.evaluate(() => window.__inspect());
  if (draft.calls.sessionNew.length !== 0) failures.push(`session/new called on New session: ${JSON.stringify(draft.calls.sessionNew)}`);
  if (draft.rows.length !== 1 || draft.rows.some(row => row.active)) failures.push(`draft altered session list/active: ${JSON.stringify(draft.rows)}`);
  if (draft.messages.length !== 0 || draft.input !== "") failures.push(`draft did not clear conversation/composer: ${JSON.stringify(draft)}`);
  // 2. Clicking an existing session abandons the draft without persistence.
  await page.evaluate(() => window.__clickRow("s1"));
  await page.waitForFunction(() => document.querySelector('.nxa-session-row[data-session-id="s1"] .nxa-session-open')?.getAttribute("aria-current") === "true", null, { timeout: 2000 });
  const afterSwitch = await page.evaluate(() => window.__inspect());
  if (afterSwitch.calls.sessionNew.length !== 0) failures.push("switching session created a session");
  // 3. /compact without session never creates a session.
  await page.evaluate(() => window.__clickNew());
  await page.evaluate(() => window.__send("/compact"));
  await page.waitForTimeout(80);
  const compact = await page.evaluate(() => window.__inspect());
  if (compact.calls.sessionNew.length !== 0 || compact.status.includes("No Chat session") || !compact.notices.some(n => n.level === "alert" && n.text.includes("No Chat session"))) failures.push(`compact without session wrong: ${JSON.stringify(compact)}`);
  // 4. First message creates the session with a deterministic title and sends.
  await page.evaluate(() => window.__send("Premier message de test"));
  await page.waitForFunction(() => [...document.querySelectorAll(".nxa-session-title")].some(el => el.textContent === "Premier message de test"), null, { timeout: 3000 });
  await page.waitForFunction(() => [...document.querySelectorAll(".nxa-msg.assistant")].some(el => el.textContent.includes("Réponse finale")), null, { timeout: 3000 });
  await page.waitForFunction(() => [...document.querySelectorAll(".nxa-session-row")].some(row => (row.querySelector(".nxa-session-meta")?.textContent || "").includes("2 messages")), null, { timeout: 3000 });
  const created = await page.evaluate(() => window.__inspect());
  if (created.calls.sessionNew.length !== 1) failures.push(`expected 1 session/new, got ${JSON.stringify(created.calls.sessionNew)}`);
  if (created.calls.sessionNew[0]?.title !== "Premier message de test") failures.push(`auto title missing/wrong: ${JSON.stringify(created.calls.sessionNew)}`);
  const newRow = created.rows.find(row => row.title === "Premier message de test");
  if (!newRow || !newRow.active) failures.push(`new titled session not active: ${JSON.stringify(created.rows)}`);
  if (!newRow || !newRow.meta.includes("2 messages")) failures.push(`new session metadata wrong: ${JSON.stringify(newRow)}`);
  if (created.rows.some(row => row.title === "")) failures.push(`empty session created: ${JSON.stringify(created.rows)}`);
  if (created.input !== "") failures.push("composer not cleared after send");
  // 5. Send failure after creation cleans up the empty session and keeps draft.
  await page.evaluate(() => window.__clickNew());
  await page.evaluate(() => { window.__failNextChat(); window.__send("Message en erreur"); });
  await page.waitForFunction(() => window.__notices.some(n => n.level === "alert" && n.text.includes("boom")), null, { timeout: 2000 });
  await page.waitForFunction(() => window.__calls.deleted.length === 1, null, { timeout: 2000 });
  const failed = await page.evaluate(() => window.__inspect());
  if (failed.statusError || failed.status.includes("boom")) failures.push(`failed send error must be a toast not footer alert: ${JSON.stringify({ status: failed.status, error: failed.statusError })}`);
  if (failed.calls.sessionNew.length !== 2) failures.push(`expected second session/new attempt: ${JSON.stringify(failed.calls)}`);
  if (failed.rows.length !== 2 || failed.rows.some(row => row.title === "")) failures.push(`empty session leaked after failure: ${JSON.stringify(failed.rows)}`);
  if (failed.rows.some(row => row.active)) failures.push(`draft not restored after failure: ${JSON.stringify(failed.rows)}`);
  if (failed.input !== "Message en erreur") failures.push(`message not kept in composer after failure: ${JSON.stringify(failed.input)}`);
  if (failed.messages.length !== 0) failures.push(`failed draft should be empty history: ${JSON.stringify(failed.messages)}`);
  // 6. Retrying from the kept draft succeeds with the same title.
  await page.evaluate(() => window.__send("Message en erreur"));
  await page.waitForFunction(() => [...document.querySelectorAll(".nxa-session-title")].some(el => el.textContent === "Message en erreur"), null, { timeout: 3000 });
  const retried = await page.evaluate(() => window.__inspect());
  if (retried.calls.sessionNew.length !== 3 || retried.calls.sessionNew[2]?.title !== "Message en erreur") failures.push(`retry call wrong: ${JSON.stringify(retried.calls.sessionNew)}`);
  if (failures.length) {
    console.error("CHAT DRAFT LIFECYCLE FAILURES:\n- " + failures.join("\n- "));
    process.exitCode = 1;
  } else {
    console.log("Chat draft lifecycle check OK", JSON.stringify({ created: created.rows.length, retried: true }));
  }
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) {
    console.log("SKIP: Playwright browser not installed");
  } else {
    console.error(error);
    process.exitCode = 2;
  }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
