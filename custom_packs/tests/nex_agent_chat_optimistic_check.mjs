// Headless check: the optimistic user message must appear immediately on send,
// before the /chat request resolves.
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
let releaseChat;
const chatGate = new Promise(resolve => { releaseChat = resolve; });
window.__releaseChat = () => releaseChat();
let sessionRecord = { id: "s1", atelier: "chat", provider: "ollama", model: "m", thinking: "", messages: [], compactions: [], entries: [], resources: [] };
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
Object.defineProperty(navigator, "clipboard", {
  configurable: true,
  value: { writeText: async text => { window.__copied = text; } },
});
window.fetch = async (url, options = {}) => {
  const u = String(url);
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (u.includes("/api/nex_agent/chat/sessions")) return json({ sessions: [{ id: "s1", provider: "ollama", model: "m", title: "Session", preview: "" }], total: 1, has_more: false });
  if (u.endsWith("/api/nex_agent/chat/session/new")) {
    sessionRecord = { ...sessionRecord, messages: [], entries: [], compactions: [], resources: [] };
    return json(sessionRecord);
  }
  if (u.includes("/api/nex_agent/chat/session?id=")) return json(sessionRecord);
  if (u.endsWith("/api/nex_agent/chat/chat")) {
    await chatGate;
    return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running" });
  }
  if (u.includes("/api/nex_agent/chat/poll")) {
    sessionRecord = {
      ...sessionRecord,
      messages: [
        { role: "user", content: "Bonjour optimiste", attachments: [] },
        { role: "assistant", content: "Réponse finale", attachments: [] },
      ],
    };
    return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "completed", content: "Réponse finale", segments: [{ type: "content", text: "Réponse finale" }] });
  }
  if (u.endsWith("/api/nex_agent/chat/stop")) return json({ turn_id: "t1", status: "stopping" });
  return json({});
};
const mount = document.getElementById("mount");
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m", thinking: "", local: false, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: null,
});
const input = mount.querySelector(".nxa-atelier-input");
input.value = "Bonjour optimiste";
mount.querySelector(".nxa-atelier-action").click();
window.__inspect = () => {
  const pending = mount.querySelector('.nxa-msg.user[data-pending="1"]');
  const allUsers = [...mount.querySelectorAll(".nxa-msg.user")].map(el => el.textContent);
  return { pending: pending ? pending.textContent : null, allUsers, actionDisabled: mount.querySelector(".nxa-atelier-action").disabled };
};
window.__releaseChat = () => releaseChat();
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
  await page.waitForSelector('.nxa-msg.user[data-pending="1"]', { timeout: 1000 });
  const during = await page.evaluate(() => window.__inspect());
  const failures = [];
  if (during.pending !== "Bonjour optimiste") failures.push(`optimistic message missing/wrong: ${JSON.stringify(during)}`);
  if (!during.allUsers.includes("Bonjour optimiste")) failures.push("optimistic user bubble not rendered");
  await page.evaluate(() => window.__releaseChat());
  // Wait for the first poll to finish and the final history to replace the optimistic bubble.
  await page.waitForFunction(() => {
    const users = [...document.querySelectorAll(".nxa-msg.user")];
    return users.length === 1 && users[0].textContent === "Bonjour optimiste"
      && !users[0].dataset.pending
      && [...document.querySelectorAll(".nxa-msg.assistant")].some(el => el.textContent.includes("Réponse finale"));
  }, null, { timeout: 3000 });
  const after = await page.evaluate(() => window.__inspect());
  if (after.allUsers.length !== 1 || after.allUsers[0] !== "Bonjour optimiste") {
    failures.push(`post-response user message duplicated or wrong: ${JSON.stringify(after)}`);
  }
  const copyBtn = page.locator('.nxa-msg-actions-user .nxa-msg-action[data-action="copy"]');
  if (await copyBtn.count() !== 1) failures.push(`expected one user copy button, got ${await copyBtn.count()}`);
  else {
    await copyBtn.click();
    await page.waitForFunction(() => window.__copied === "Bonjour optimiste", null, { timeout: 1000 });
    const copied = await page.evaluate(() => {
      const button = document.querySelector('.nxa-msg-actions-user .nxa-msg-action[data-action="copy"]');
      return {
        value: window.__copied,
        label: button?.getAttribute("title") || "",
        aria: button?.getAttribute("aria-label") || "",
        status: document.querySelector('.nxa-msg-actions-user .nxa-msg-action-feedback')?.textContent || "",
      };
    });
    if (copied.value !== "Bonjour optimiste") failures.push(`user message copy failed: ${JSON.stringify(copied)}`);
    if (copied.label !== "Copied" || copied.aria !== "Copied" || copied.status !== "Copied") failures.push(`copy button feedback wrong: ${JSON.stringify(copied)}`);
  }
  const assistantCopy = page.locator('.nxa-msg-actions-assistant .nxa-msg-action[data-action="copy"]');
  if (await assistantCopy.count() !== 1) failures.push(`expected one assistant copy button, got ${await assistantCopy.count()}`);
  else {
    await assistantCopy.click();
    await page.waitForFunction(() => window.__copied === "Réponse finale", null, { timeout: 1000 });
  }
  if (failures.length) {
    console.error("OPTIMISTIC UI FAILURES:\n- " + failures.join("\n- "));
    process.exitCode = 1;
  } else {
    console.log("Optimistic user message check OK", JSON.stringify({ during, after }));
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
