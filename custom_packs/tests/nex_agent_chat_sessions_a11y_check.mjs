// Headless check (PRD-031 T04): keyboard menu/modals, focus trap/restore, states,
// draft hint and sidebar geometry/overflow with long titles.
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
const html = `<!doctype html><html><body style="margin:0;background:#141c27">
<div id="mount" style="height:640px;display:flex"></div>
<div id="mount2" style="height:300px;display:flex"></div>
<div id="mount3" style="height:300px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
const now = Date.now() / 1000;
const longTitle = "Un titre de session particulièrement long qui doit être tronqué proprement dans la sidebar";
let sessions = [
  { id: "s1", atelier: "chat", title: longTitle, provider: "ollama", model: "m1", updated_at: now, message_count: 12, preview: "x" },
  { id: "s2", atelier: "chat", title: "Session deux", provider: "ollama", model: "m2", updated_at: now - 3600, message_count: 1, preview: "y" },
];
const records = {
  s1: { id: "s1", atelier: "chat", title: longTitle, provider: "ollama", model: "m1", thinking: "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] },
  s2: { id: "s2", atelier: "chat", title: "Session deux", provider: "ollama", model: "m2", thinking: "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] },
};
window.__sessionsRespond = "ok";
window.__deleted = [];
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const body = options.body ? JSON.parse(options.body) : {};
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (u.includes("/api/nex_agent/chat/sessions")) {
    if (window.__sessionsRespond === "loading") return new Promise(() => {});
    if (window.__sessionsRespond === "error") return json({ error: "sessions offline" }, 500);
    return json({ sessions, total: sessions.length, has_more: false });
  }
  if (u.includes("/api/nex_agent/chat/session?id=")) {
    const record = records[decodeURIComponent(u.split("id=")[1])];
    return record ? json(record) : json({ error: "missing" }, 404);
  }
  if (u.endsWith("/api/nex_agent/chat/session/rename")) {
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
const chat = (containerId, nodeId) => mountChatAtelier(document.getElementById(containerId), {
  nodeId,
  getConfig: () => ({ provider: "ollama", model: "m1", thinking: "", local: false, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: () => {} },
});
window.__mountExtra = (containerId, nodeId) => {
  const instance = chat(containerId, nodeId);
  instance.setActive(true);
  return true;
};
const main = chat("mount", "n1");
main.setActive(true);
window.__menuOpen = () => {
  const row = document.querySelector('.nxa-session-row[data-session-id="s1"]');
  return {
    hidden: row.querySelector(".nxa-session-menu").hidden,
    expanded: row.querySelector(".nxa-session-menu-btn").getAttribute("aria-expanded"),
    active: document.activeElement?.textContent || "",
    activeRole: document.activeElement?.getAttribute("role") || "",
    activeInsideMenu: Boolean(document.activeElement?.closest(".nxa-session-menu")),
  };
};
window.__modalState = () => {
  const modal = document.querySelector(".nxa-session-modal");
  if (!modal) return null;
  return {
    active: document.activeElement?.tagName + ":" + (document.activeElement?.textContent || "").slice(0, 20),
    inside: modal.contains(document.activeElement),
    ariaModal: modal.getAttribute("aria-modal"),
    role: modal.getAttribute("role"),
    describedBy: modal.getAttribute("aria-describedby") || "",
  };
};
window.__geometry = () => {
  const sidebar = document.querySelector(".nxa-atelier-sidebar");
  const action = document.querySelector('.nxa-sidebar-section-actions [data-action="new-session"]');
  const row = document.querySelector('.nxa-session-row[data-session-id="s1"]');
  const title = row?.querySelector(".nxa-session-title");
  const menu = row?.querySelector(".nxa-session-menu");
  const menuBtn = row?.querySelector(".nxa-session-menu-btn");
  const providersChevron = document.querySelector('.nxa-sidebar-section[data-section="providers"] .nxa-sidebar-section-chevron');
  const sessionsChevron = document.querySelector('.nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-chevron');
  const sessionsActions = document.querySelector('.nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-actions');
  const rect = el => { const r = el?.getBoundingClientRect(); return r ? { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height } : null; };
  const rowBefore = row ? getComputedStyle(row, "::before") : null;
  const secondRow = document.querySelectorAll(".nxa-session-row")[1];
  const secondBefore = secondRow ? getComputedStyle(secondRow, "::before") : null;
  return {
    sidebar: rect(sidebar),
    action: rect(action),
    actionDisplay: action ? getComputedStyle(action).display : "",
    row: rect(row),
    secondRowBeforeBorder: secondBefore ? secondBefore.borderTopStyle : "",
    rowBeforeContent: rowBefore ? rowBefore.content : "",
    titleOverflow: title ? getComputedStyle(title).overflow : "",
    menu: rect(menu),
    menuBtn: rect(menuBtn),
    menuGlyph: menuBtn ? menuBtn.textContent : "",
    providersChevron: rect(providersChevron),
    sessionsChevron: rect(sessionsChevron),
    sessionsActions: rect(sessionsActions),
    sidebarScrollWidth: sidebar?.scrollWidth || 0,
    sidebarClientWidth: sidebar?.clientWidth || 0,
  };
};
window.__clickNew = () => document.querySelector('#mount [data-action="new-session"]').click();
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
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  await page.waitForSelector('#mount .nxa-session-row[data-session-id="s1"]', { timeout: 3000 });
  const failures = [];
  // Keyboard menu: ArrowDown opens and focuses Rename, arrows move, Escape closes + restores focus.
  await page.evaluate(() => document.querySelector('#mount .nxa-session-row[data-session-id="s1"] .nxa-session-menu-btn').focus());
  await page.keyboard.press("ArrowDown");
  let menu = await page.evaluate(() => window.__menuOpen());
  if (menu.hidden || menu.expanded !== "true" || menu.active !== "Rename" || !menu.activeInsideMenu) failures.push(`menu ArrowDown failed: ${JSON.stringify(menu)}`);
  await page.keyboard.press("ArrowDown");
  const menuDown = await page.evaluate(() => window.__menuOpen());
  if (menuDown.active !== "Delete") failures.push(`menu ArrowDown navigation failed: ${JSON.stringify(menuDown)}`);
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowUp");
  const menuWrap = await page.evaluate(() => window.__menuOpen());
  if (menuWrap.active !== "Delete") failures.push(`menu ArrowUp wrap failed: ${JSON.stringify(menuWrap)}`);
  await page.keyboard.press("Escape");
  const menuClosed = await page.evaluate(() => ({
    state: window.__menuOpen(),
    focusedMenuBtn: document.activeElement === document.querySelector('#mount .nxa-session-row[data-session-id="s1"] .nxa-session-menu-btn'),
  }));
  if (!menuClosed.state.hidden || menuClosed.state.expanded !== "false" || !menuClosed.focusedMenuBtn) failures.push(`menu Escape/restore failed: ${JSON.stringify(menuClosed)}`);
  // Rename modal: focus input, Tab trap, Escape closes and restores focus.
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await page.waitForSelector(".nxa-session-modal", { timeout: 1000 });
  let modal = await page.evaluate(() => window.__modalState());
  if (!modal || !modal.inside || modal.role !== "dialog" || modal.ariaModal !== "true" || !modal.active.startsWith("INPUT")) failures.push(`rename modal initial focus/a11y wrong: ${JSON.stringify(modal)}`);
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  const trap = await page.evaluate(() => window.__modalState());
  if (!trap?.inside) failures.push(`modal focus escaped trap: ${JSON.stringify(trap)}`);
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-session-modal"), null, { timeout: 1000 });
  const restored = await page.evaluate(() => ({
    focusedNew: document.activeElement === document.querySelector('#mount [data-action="new-session"]'),
    focusedSidebar: Boolean(document.activeElement?.closest?.("#mount .nxa-atelier-sidebar")),
  }));
  if (!restored.focusedNew || !restored.focusedSidebar) failures.push(`modal focus restore failed: ${JSON.stringify(restored)}`);
  // Delete modal: initial focus Cancel, describedby, Escape cancels without call.
  await page.evaluate(() => {
    const btn = document.querySelector('#mount .nxa-session-row[data-session-id="s1"] .nxa-session-menu-btn');
    btn.focus();
  });
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await page.waitForSelector(".nxa-session-modal", { timeout: 1000 });
  const deleteModal = await page.evaluate(() => window.__modalState());
  if (!deleteModal || !deleteModal.active.startsWith("BUTTON:Cancel") || !deleteModal.describedBy) failures.push(`delete modal initial focus/describedby wrong: ${JSON.stringify(deleteModal)}`);
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-session-modal"), null, { timeout: 1000 });
  const noDelete = await page.evaluate(() => window.__deleted.length);
  if (noDelete !== 0) failures.push("Escape on delete modal deleted a session");
  // Draft hint without fake entry.
  await page.evaluate(() => window.__clickNew());
  await page.waitForSelector("#mount .nxa-session-draft-hint", { timeout: 1000 });
  const draft = await page.evaluate(() => ({
    hint: document.querySelector("#mount .nxa-session-draft-hint")?.textContent || "",
    rows: document.querySelectorAll("#mount .nxa-session-row").length,
    empty: Boolean(document.querySelector("#mount .nxa-empty")),
    emptyText: document.querySelector("#mount .nxa-empty")?.textContent || "",
  }));
  if (!draft.hint.includes("draft") || draft.rows !== 2 || draft.empty) failures.push(`draft hint/state wrong: ${JSON.stringify(draft)}`);
  // Geometry open: long title truncated, row/menu inside sidebar, action visible.
  const open = await page.evaluate(() => window.__geometry());
  if (!open.action || open.action.width <= 0) failures.push(`new session action not visible: ${JSON.stringify(open.action)}`);
  if (open.action && (Math.abs(open.action.width - open.action.height) > 0.5 || Math.abs(open.action.width - 24) > 0.5)) failures.push(`new session action click zone not square 24: ${JSON.stringify(open.action)}`);
  if (open.menuGlyph !== "⋮") failures.push(`session menu glyph not vertical ellipsis: ${JSON.stringify(open.menuGlyph)}`);
  if (!open.menuBtn || Math.abs(open.menuBtn.width - open.menuBtn.height) > 0.5 || Math.abs(open.menuBtn.width - 24) > 0.5) failures.push(`session menu click zone not square 24: ${JSON.stringify(open.menuBtn)}`);
  if (!open.sessionsActions || !open.sessionsChevron || open.sessionsActions.right > open.sessionsChevron.left + 1) failures.push(`new session action not before chevron: ${JSON.stringify({ actions: open.sessionsActions, chevron: open.sessionsChevron })}`);
  if (!open.providersChevron || !open.sessionsChevron || Math.abs(open.providersChevron.right - open.sessionsChevron.right) > 1) failures.push(`section chevrons not aligned: ${JSON.stringify({ providers: open.providersChevron, sessions: open.sessionsChevron })}`);
  if (open.secondRowBeforeBorder !== "solid") failures.push(`session row separator missing: ${JSON.stringify({ style: open.secondRowBeforeBorder, content: open.rowBeforeContent })}`);
  if (open.titleOverflow !== "hidden") failures.push(`long title not truncated: ${JSON.stringify(open.titleOverflow)}`);
  if (open.row.right > open.sidebar.right + 1) failures.push(`row overflows sidebar: ${JSON.stringify(open)}`);
  if (open.sidebarScrollWidth > open.sidebarClientWidth + 1) failures.push(`sidebar horizontal overflow: ${JSON.stringify(open)}`);
  await page.evaluate(() => document.querySelector('#mount .nxa-session-row[data-session-id="s1"] .nxa-session-menu-btn').click());
  const menuGeo = await page.evaluate(() => window.__geometry());
  if (!menuGeo.menu || menuGeo.menu.right > menuGeo.sidebar.right + 1 || menuGeo.menu.left < menuGeo.sidebar.left - 1) failures.push(`menu clipped outside sidebar: ${JSON.stringify(menuGeo)}`);
  await page.evaluate(() => document.querySelector('#mount .nxa-session-row[data-session-id="s1"] .nxa-session-menu-btn').click());
  // Collapsed sidebar hides action, stays narrow, no overflow; expanded restores action.
  await page.evaluate(() => document.querySelector('#mount .nxa-sidebar-toggle').click());
  await page.waitForTimeout(260);
  const collapsed = await page.evaluate(() => ({
    geo: window.__geometry(),
    actionsDisplay: getComputedStyle(document.querySelector('#mount .nxa-sidebar-section-actions')).display,
  }));
  if (collapsed.geo.sidebar.width > 45) failures.push(`collapsed sidebar too wide: ${JSON.stringify(collapsed.geo.sidebar)}`);
  if (collapsed.actionsDisplay !== "none") failures.push(`section actions not hidden collapsed: ${collapsed.actionsDisplay}`);
  if (collapsed.geo.sidebarScrollWidth > collapsed.geo.sidebarClientWidth + 1) failures.push(`collapsed sidebar overflow: ${JSON.stringify(collapsed.geo)}`);
  await page.evaluate(() => document.querySelector('#mount .nxa-sidebar-toggle').click());
  await page.waitForTimeout(260);
  const expanded = await page.evaluate(() => window.__geometry());
  if (!expanded.action || expanded.action.width <= 0) failures.push("new session action missing after expand");
  // Loading and error states on extra mounts.
  await page.evaluate(() => { window.__sessionsRespond = "loading"; window.__mountExtra("mount2", "n2"); });
  await page.waitForFunction(() => document.querySelector("#mount2 .nxa-empty")?.textContent.includes("Loading sessions"), null, { timeout: 2000 });
  await page.evaluate(() => { window.__sessionsRespond = "error"; window.__mountExtra("mount3", "n3"); });
  await page.waitForFunction(() => document.querySelector("#mount3 .nxa-empty.error")?.textContent.includes("sessions offline"), null, { timeout: 2000 });
  const errorRole = await page.evaluate(() => document.querySelector("#mount3 .nxa-empty.error")?.getAttribute("role") || "");
  if (errorRole !== "alert") failures.push(`sessions error role wrong: ${errorRole}`);
  if (failures.length) {
    console.error("CHAT SESSIONS A11Y FAILURES:\n- " + failures.join("\n- "));
    process.exitCode = 1;
  } else {
    console.log("Chat sessions a11y check OK", JSON.stringify({ keyboardMenu: true, modals: true, responsive: true, states: true }));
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
