// Headless check (PRD-033 T03): 30-session pages, Load more + sentinel,
// Showing X of Y counter, scroll preservation, search pagination, actions
// after pagination and blank draft after active deletion.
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
const pad = n => String(n).padStart(2, "0");
let sessions = [];
const records = {};
for (let i = 0; i < 50; i += 1) {
  const id = "s" + pad(i);
  const title = i < 35 ? "Batch session " + pad(i) : "Other session " + pad(i);
  sessions.push({ id, atelier: "chat", title, provider: "ollama", model: "m" + (i % 3), updated_at: now - i, message_count: 2, preview: "preview " + pad(i) });
  records[id] = { id, atelier: "chat", title, provider: "ollama", model: "m" + (i % 3), thinking: "", prompt_profile: "text", entries: [], messages: [{ role: "user", content: "Message de " + id, attachments: [] }, { role: "assistant", content: "Réponse de " + id, attachments: [] }], compactions: [], resources: [] };
}
window.__calls = [];
window.__deleted = [];
window.__renamed = [];
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const parsed = new URL(u, "http://local");
  const body = options.body ? JSON.parse(options.body) : {};
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/sessions")) {
    const q = (parsed.searchParams.get("q") || "").trim().toLowerCase();
    const limit = Number(parsed.searchParams.get("limit") || 30);
    const offset = Number(parsed.searchParams.get("offset") || 0);
    window.__calls.push({ q, limit, offset });
    const terms = q ? q.split(/\\s+/) : [];
    const filtered = sessions.filter(item => {
      if (!terms.length) return true;
      const hay = [item.title, item.provider, item.model, item.preview].join(" ").toLowerCase();
      return terms.every(term => hay.includes(term));
    });
    return json({ sessions: filtered.slice(offset, offset + limit), total: filtered.length, has_more: offset + limit < filtered.length });
  }
  if (u.includes("/api/nex_agent/chat/session?id=")) {
    const id = decodeURIComponent(u.split("id=")[1]);
    return records[id] ? json(records[id]) : json({ error: "missing" }, 404);
  }
  if (u.endsWith("/api/nex_agent/chat/session/rename")) {
    window.__renamed.push(body);
    const item = sessions.find(s => s.id === body.session_id);
    if (item) item.title = String(body.title || "").trim();
    if (records[body.session_id]) records[body.session_id].title = item ? item.title : "";
    return json(records[body.session_id] || { error: "missing" }, records[body.session_id] ? 200 : 404);
  }
  if (u.endsWith("/api/nex_agent/chat/session/delete")) {
    window.__deleted.push(body.session_id);
    sessions = sessions.filter(s => s.id !== body.session_id);
    delete records[body.session_id];
    return json({ deleted: true });
  }
  return json({});
};
const mount = document.getElementById("mount");
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m0", thinking: "", local: false, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: () => {} },
});
chat.setActive(true);
window.__inspect = () => {
  const list = mount.querySelector(".nxa-sidebar-section[data-section='sessions'] .nxa-sidebar-section-body");
  const meta = mount.querySelector(".nxa-session-list-meta");
  const loadMore = mount.querySelector(".nxa-session-load-more");
  return {
    rows: [...mount.querySelectorAll(".nxa-session-row")].map(row => ({
      id: row.dataset.sessionId,
      title: row.querySelector(".nxa-session-title")?.textContent || "",
      active: row.querySelector(".nxa-session-open")?.getAttribute("aria-current") === "true",
    })),
    count: meta?.textContent || "",
    loadMore: loadMore ? { text: loadMore.textContent, disabled: loadMore.disabled } : null,
    sentinel: Boolean(mount.querySelector(".nxa-session-sentinel")),
    scrollTop: list?.scrollTop || 0,
    messages: [...mount.querySelectorAll(".nxa-msg")].map(el => el.textContent),
    activeCount: mount.querySelectorAll('.nxa-session-row .nxa-session-open[aria-current="true"]').length,
    draftHint: Boolean(mount.querySelector(".nxa-session-draft-hint")),
    calls: JSON.parse(JSON.stringify(window.__calls)),
    deleted: JSON.parse(JSON.stringify(window.__deleted)),
    renamed: JSON.parse(JSON.stringify(window.__renamed)),
  };
};
window.__scrollList = value => {
  const list = mount.querySelector(".nxa-sidebar-section[data-section='sessions'] .nxa-sidebar-section-body");
  list.scrollTop = value === "bottom" ? list.scrollHeight : Number(value);
};
window.__rowMenu = (id, action) => {
  const row = mount.querySelector('.nxa-session-row[data-session-id="' + id + '"]');
  row.querySelector(".nxa-session-menu-btn").click();
  [...row.querySelectorAll(".nxa-session-menu-item")].find(el => el.textContent === action).click();
};
window.__modalInput = value => {
  const input = document.querySelector(".nxa-session-modal input");
  input.value = value;
  input.dispatchEvent(new Event("input", { bubbles: true }));
};
window.__modalClick = label => {
  const modal = document.querySelector(".nxa-session-modal");
  [...modal.querySelectorAll(".nxa-session-modal-actions button")].find(el => el.textContent === label).click();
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
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 30, null, { timeout: 3000 });
  const failures = [];
  const initial = await page.evaluate(() => window.__inspect());
  if (initial.rows.length !== 30) failures.push(`page 1 should have 30 rows, got ${initial.rows.length}`);
  if (initial.count !== "Showing 30 of 50") failures.push(`initial counter wrong: ${initial.count}`);
  if (!initial.loadMore || initial.loadMore.text !== "Load more" || initial.loadMore.disabled) failures.push(`load more button wrong: ${JSON.stringify(initial.loadMore)}`);
  if (!initial.sentinel) failures.push("pagination sentinel missing when has_more");
  if (initial.activeCount !== 1 || initial.rows[0].id !== "s00" || initial.rows[0].active !== true) failures.push(`initial active row wrong: ${JSON.stringify(initial.rows.slice(0, 2))}`);
  if (!initial.messages.some(text => text.includes("Message de s00"))) failures.push("initial session content missing");
  // Scroll is preserved when Load more appends page 2.
  await page.evaluate(() => window.__scrollList(120));
  await page.evaluate(() => document.querySelector("#mount .nxa-session-load-more").click());
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 50, null, { timeout: 3000 });
  const page2 = await page.evaluate(() => window.__inspect());
  const ids = page2.rows.map(row => row.id);
  if (ids.length !== 50 || new Set(ids).size !== 50) failures.push(`pagination duplicated/missed sessions: ${ids.length}/${new Set(ids).size}`);
  if (page2.count !== "Showing 50 of 50") failures.push(`final counter wrong: ${page2.count}`);
  if (page2.loadMore !== null || page2.sentinel) failures.push(`load more/sentinel should disappear at end: ${JSON.stringify({ loadMore: page2.loadMore, sentinel: page2.sentinel })}`);
  if (Math.abs(page2.scrollTop - 120) > 2) failures.push(`scroll position not preserved on load more: ${page2.scrollTop}`);
  if (!page2.calls.some(call => call.q === "" && call.limit === 30 && call.offset === 30)) failures.push(`second page request wrong: ${JSON.stringify(page2.calls)}`);
  // Click a row after pagination loads its session.
  await page.locator('#mount .nxa-session-row[data-session-id="s31"] .nxa-session-open').click();
  await page.waitForFunction(() => [...document.querySelectorAll("#mount .nxa-msg")].some(el => el.textContent.includes("Message de s31")), null, { timeout: 2000 });
  // Rename after pagination keeps pagination state.
  await page.evaluate(() => window.__rowMenu("s01", "Rename"));
  await page.waitForSelector(".nxa-session-modal", { timeout: 1000 });
  await page.evaluate(() => { window.__modalInput("Session renommée"); window.__modalClick("Save"); });
  await page.waitForFunction(() => [...document.querySelectorAll("#mount .nxa-session-title")].some(el => el.textContent === "Session renommée"), null, { timeout: 2000 });
  const renamed = await page.evaluate(() => window.__inspect());
  if (renamed.rows.length !== 50 || renamed.count !== "Showing 50 of 50") failures.push(`rename broke pagination state: ${JSON.stringify({ rows: renamed.rows.length, count: renamed.count })}`);
  if (!renamed.renamed.some(call => call.session_id === "s01" && call.title === "Session renommée")) failures.push(`rename call missing: ${JSON.stringify(renamed.renamed)}`);
  // Delete non-active after pagination: total/rows decrease, active remains s31.
  await page.evaluate(() => window.__rowMenu("s49", "Delete"));
  await page.waitForSelector(".nxa-session-modal", { timeout: 1000 });
  await page.evaluate(() => window.__modalClick("Delete"));
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 49, null, { timeout: 2000 });
  const afterNonActiveDelete = await page.evaluate(() => window.__inspect());
  if (afterNonActiveDelete.count !== "Showing 49 of 49") failures.push(`non-active delete counter wrong: ${afterNonActiveDelete.count}`);
  if (afterNonActiveDelete.activeCount !== 1 || afterNonActiveDelete.rows.find(r => r.id === "s31")?.active !== true) failures.push(`non-active delete changed active session: ${JSON.stringify(afterNonActiveDelete.rows.filter(r => r.active))}`);
  // Delete active s31: blank draft, no auto-selection of another session.
  await page.evaluate(() => window.__rowMenu("s31", "Delete"));
  await page.waitForSelector(".nxa-session-modal", { timeout: 1000 });
  await page.evaluate(() => window.__modalClick("Delete"));
  await page.waitForFunction(() => document.querySelector("#mount .nxa-session-draft-hint") && document.querySelectorAll("#mount .nxa-session-row").length === 48, null, { timeout: 2000 });
  const afterActiveDelete = await page.evaluate(() => window.__inspect());
  if (!afterActiveDelete.draftHint || afterActiveDelete.activeCount !== 0) failures.push(`active delete did not leave draft: ${JSON.stringify(afterActiveDelete)}`);
  if (afterActiveDelete.messages.length !== 0) failures.push(`active delete left messages: ${JSON.stringify(afterActiveDelete.messages)}`);
  if (afterActiveDelete.count !== "Showing 48 of 48") failures.push(`active delete counter wrong: ${afterActiveDelete.count}`);
  // Search pagination: 33 remaining Batch sessions; page 30 then sentinel loads 3.
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  const input = page.locator("#mount .nxa-sidebar-section-search .nxa-search-bar-input");
  await input.fill("Batch");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 30 && document.querySelector("#mount .nxa-session-list-meta")?.textContent === "Showing 30 of 33", null, { timeout: 3000 });
  const batch1 = await page.evaluate(() => window.__inspect());
  if (!batch1.loadMore || !batch1.sentinel) failures.push(`search pagination controls missing: ${JSON.stringify({ loadMore: batch1.loadMore, sentinel: batch1.sentinel })}`);
  await page.evaluate(() => window.__scrollList("bottom"));
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 33, null, { timeout: 3000 });
  const batch2 = await page.evaluate(() => window.__inspect());
  if (batch2.count !== "Showing 33 of 33") failures.push(`search pagination counter wrong: ${batch2.count}`);
  if (batch2.loadMore !== null || batch2.sentinel) failures.push("search pagination controls should disappear at end");
  if (!batch2.calls.some(call => call.q === "batch" && call.limit === 30 && call.offset === 30)) failures.push(`sentinel did not load next search page: ${JSON.stringify(batch2.calls)}`);
  const batchIds = batch2.rows.map(row => row.id);
  if (new Set(batchIds).size !== batchIds.length) failures.push("search pagination duplicated sessions");
  if (failures.length) {
    console.error("CHAT SESSION PAGINATION FAILURES:\n- " + failures.join("\n- "));
    process.exitCode = 1;
  } else {
    console.log("Chat session pagination check OK", JSON.stringify({ page1: 30, total: 50, searchTotal: 33, draft: true }));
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
