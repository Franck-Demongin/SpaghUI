// Headless check (PRD-031 T02): sidebar new-session icon action, aerated
// two-line session rows, per-row actions menu, rename and delete modal.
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
const html = `<!doctype html><html><head><style>/* simulate core button:hover */ button:hover { background: rgb(54, 68, 88); }</style></head><body style="margin:0;background:#141c27">
<div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
const now = Date.now() / 1000;
let sessions = [
  { id: "s1", atelier: "chat", title: "Première session", provider: "ollama", model: "m1", updated_at: now - 3600, message_count: 3, preview: "salut" },
  { id: "s2", atelier: "chat", title: "Deuxième session", provider: "ollama", model: "m2", updated_at: now - 86400 * 2, message_count: 1, preview: "hello" },
];
const records = {
  s1: { id: "s1", atelier: "chat", title: "Première session", provider: "ollama", model: "m1", thinking: "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] },
  s2: { id: "s2", atelier: "chat", title: "Deuxième session", provider: "ollama", model: "m2", thinking: "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] },
};
window.__calls = { sessionNew: 0, rename: [], deleted: [] };
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const body = options.body ? JSON.parse(options.body) : {};
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (u.includes("/api/nex_agent/chat/sessions")) return json({ sessions, total: sessions.length, has_more: false });
  if (u.endsWith("/api/nex_agent/chat/session/new")) {
    window.__calls.sessionNew += 1;
    const id = "s" + (Object.keys(records).length + 1);
    const record = { id, atelier: "chat", title: "", provider: body.provider || "ollama", model: body.model || "m1", thinking: body.thinking || "", prompt_profile: "text", entries: [], messages: [], compactions: [], resources: [] };
    records[id] = record;
    sessions = [{ id, atelier: "chat", title: "", provider: record.provider, model: record.model, updated_at: Date.now() / 1000, message_count: 0, preview: "" }, ...sessions];
    return json(record);
  }
  if (u.includes("/api/nex_agent/chat/session?id=")) {
    const id = decodeURIComponent(u.split("id=")[1]);
    return json(records[id] || json({ error: "missing" }, 404));
  }
  if (u.endsWith("/api/nex_agent/chat/session/rename")) {
    window.__calls.rename.push(body);
    const item = sessions.find(s => s.id === body.session_id);
    if (item) item.title = String(body.title || "").trim();
    if (records[body.session_id]) records[body.session_id].title = item ? item.title : "";
    return json(records[body.session_id] || { error: "missing" }, records[body.session_id] ? 200 : 404);
  }
  if (u.endsWith("/api/nex_agent/chat/session/delete")) {
    window.__calls.deleted.push(body.session_id);
    sessions = sessions.filter(s => s.id !== body.session_id);
    delete records[body.session_id];
    return json({ deleted: true });
  }
  if (u.endsWith("/api/nex_agent/chat/session/config")) return json(records[body.session_id] || {});
  return json({});
};
const mount = document.getElementById("mount");
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m1", thinking: "", local: false, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: () => {} },
});
chat.setActive(true);
window.__inspect = () => {
  const newBtn = mount.querySelector('.nxa-sidebar-section-actions [data-action="new-session"]');
  const rows = [...mount.querySelectorAll(".nxa-session-row")].map(row => ({
    id: row.dataset.sessionId,
    title: row.querySelector(".nxa-session-title")?.textContent || "",
    meta: row.querySelector(".nxa-session-meta")?.textContent || "",
    metaTitle: row.querySelector(".nxa-session-meta")?.title || "",
    active: row.querySelector(".nxa-session-open")?.getAttribute("aria-current") === "true",
    menuButton: row.querySelector(".nxa-session-menu-btn")?.getAttribute("aria-expanded") || "",
    menuHidden: row.querySelector(".nxa-session-menu")?.hidden,
    menuItems: [...row.querySelectorAll(".nxa-session-menu-item")].map(el => el.textContent),
  }));
  return {
    toolbarHidden: !mount.querySelector(".nxa-pane-toolbar") || mount.querySelector(".nxa-pane-toolbar").hidden,
    draftHint: Boolean(mount.querySelector(".nxa-session-draft-hint")),
    messages: mount.querySelectorAll(".nxa-msg").length,
    legacyDeleteCount: mount.querySelectorAll(".nxa-chat-delete").length,
    newBtn: newBtn ? {
      tag: newBtn.tagName, title: newBtn.title, aria: newBtn.getAttribute("aria-label"),
      text: newBtn.textContent.trim(), hasSvg: Boolean(newBtn.querySelector("svg")),
      inSidebar: Boolean(newBtn.closest(".nxa-atelier-sidebar")),
    } : null,
    rows,
  };
};
window.__clickMenu = id => {
  const row = mount.querySelector('.nxa-session-row[data-session-id="' + id + '"]');
  row.querySelector(".nxa-session-menu-btn").click();
  return window.__inspect().rows.find(r => r.id === id);
};
window.__clickMenuAction = (id, label) => {
  const row = mount.querySelector('.nxa-session-row[data-session-id="' + id + '"]');
  [...row.querySelectorAll(".nxa-session-menu-item")].find(el => el.textContent === label).click();
};
window.__modal = () => {
  const modal = document.querySelector(".nxa-session-modal");
  if (!modal) return null;
  return {
    title: modal.querySelector("h3")?.textContent || "",
    message: modal.querySelector("p")?.textContent || "",
    input: modal.querySelector("input")?.value ?? null,
    buttons: [...modal.querySelectorAll(".nxa-session-modal-actions button")].map(el => el.textContent),
  };
};
window.__modalClick = label => {
  const modal = document.querySelector(".nxa-session-modal");
  [...modal.querySelectorAll(".nxa-session-modal-actions button")].find(el => el.textContent === label).click();
};
window.__modalInput = value => {
  const input = document.querySelector(".nxa-session-modal input");
  input.value = value;
  input.dispatchEvent(new Event("input", { bubbles: true }));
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
  const page = await browser.newPage({ viewport: { width: 1000, height: 800 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  await page.waitForFunction(() => document.querySelectorAll(".nxa-session-row").length === 2, null, { timeout: 3000 });
  const initial = await page.evaluate(() => window.__inspect());
  const failures = [];
  if (!initial.toolbarHidden) failures.push("Chat toolbar is not hidden");
  if (initial.legacyDeleteCount !== 0) failures.push("Delete button still present");
  if (!initial.newBtn) failures.push("sidebar New session action missing");
  else {
    if (initial.newBtn.title !== "New session" || initial.newBtn.aria !== "New session") failures.push(`new session tooltip wrong: ${JSON.stringify(initial.newBtn)}`);
    if (!initial.newBtn.hasSvg || initial.newBtn.text !== "") failures.push(`new session should be icon-only: ${JSON.stringify(initial.newBtn)}`);
    if (!initial.newBtn.inSidebar) failures.push("new session action not in sidebar");
  }
  const first = initial.rows[0];
  const second = initial.rows[1];
  if (initial.rows.length !== 2) failures.push(`expected 2 rows, got ${initial.rows.length}`);
  if (first.title !== "Première session" || second.title !== "Deuxième session") failures.push(`row titles wrong: ${JSON.stringify(initial.rows)}`);
  if (!first.meta.includes("messages") || !first.meta.includes("Today")) failures.push(`first meta wrong: ${first.meta}`);
  if (first.metaTitle !== "ollama/m1") failures.push(`meta tooltip wrong: ${first.metaTitle}`);
  if (!first.active) failures.push("active session row not marked");
  if (JSON.stringify(first.menuItems) !== JSON.stringify(["Rename", "Delete"])) failures.push(`menu items wrong: ${JSON.stringify(first.menuItems)}`);
  await page.locator('#mount .nxa-session-row[data-session-id="s1"] .nxa-session-title').hover();
  await page.waitForTimeout(160);
  const hover = await page.evaluate(() => {
    const row = document.querySelector('#mount .nxa-session-row[data-session-id="s1"]');
    const open = row.querySelector(".nxa-session-open");
    const menuBtn = row.querySelector(".nxa-session-menu-btn");
    return {
      rowBg: getComputedStyle(row).backgroundColor,
      openBg: getComputedStyle(open).backgroundColor,
      menuBg: getComputedStyle(menuBtn).backgroundColor,
    };
  });
  if (hover.rowBg === "rgba(0, 0, 0, 0)" || hover.openBg !== "rgba(0, 0, 0, 0)") {
    failures.push(`hover background does not cover whole row transparently: ${JSON.stringify(hover)}`);
  }
  const activeStyle = await page.evaluate(() => {
    const row = document.querySelector('#mount .nxa-session-row[data-session-id="s1"]');
    const style = getComputedStyle(row);
    const rows = [...document.querySelectorAll("#mount .nxa-session-row")];
    const list = document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-body');
    const second = rows[1];
    const firstRect = rows[0]?.getBoundingClientRect();
    const secondRect = second?.getBoundingClientRect();
    const listRect = list?.getBoundingClientRect();
    return {
      radius: style.borderRadius,
      bg: style.backgroundColor,
      borderWidth: style.borderTopWidth,
      titleColor: getComputedStyle(row.querySelector(".nxa-session-title")).color,
      rowLeft: firstRect?.left,
      rowRight: firstRect?.right,
      listLeft: listRect?.left,
      listRight: listRect?.right,
      listScrollWidth: list?.scrollWidth || 0,
      listClientWidth: list?.clientWidth || 0,
      secondBorderTopWidth: second ? getComputedStyle(second).borderTopWidth : "",
      secondBorderTopColor: second ? getComputedStyle(second).borderTopColor : "",
      verticalGap: secondRect && firstRect ? secondRect.top - firstRect.bottom : null,
    };
  });
  if (activeStyle.radius !== "0px") failures.push(`session row still rounded: ${JSON.stringify(activeStyle)}`);
  if (activeStyle.bg !== "rgb(27, 42, 58)") failures.push(`active session row background wrong: ${JSON.stringify(activeStyle)}`);
  if (activeStyle.borderWidth !== "0px" && activeStyle.borderWidth !== "1px") failures.push(`session row unexpected border width: ${JSON.stringify(activeStyle)}`);
  if (activeStyle.rowLeft > activeStyle.listLeft + 0.5 || activeStyle.rowRight < activeStyle.listRight - 0.5) failures.push(`session row does not span full list width: ${JSON.stringify(activeStyle)}`);
  if (Math.abs(activeStyle.rowRight - activeStyle.rowLeft - (activeStyle.listRight - activeStyle.listLeft)) > 1) failures.push(`session row width not full column: ${JSON.stringify(activeStyle)}`);
  if (activeStyle.listScrollWidth > activeStyle.listClientWidth + 1) failures.push(`session list overflows horizontally: ${JSON.stringify(activeStyle)}`);
  if (activeStyle.secondBorderTopWidth !== "1px" || activeStyle.secondBorderTopColor !== "rgb(35, 50, 68)") failures.push(`session row separator not full-width border-top: ${JSON.stringify(activeStyle)}`);
  if (Math.abs(activeStyle.verticalGap || 0) > 0.5) failures.push(`session rows not vertically contiguous: ${JSON.stringify(activeStyle)}`);
  await page.locator('#mount .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-head').hover();
  await page.waitForTimeout(160);
  const sectionHover = await page.evaluate(() => {
    const section = document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"]');
    const header = section.querySelector(".nxa-sidebar-section-header");
    const head = section.querySelector(".nxa-sidebar-section-head");
    const action = section.querySelector(".nxa-sidebar-section-action");
    const chevron = section.querySelector(".nxa-sidebar-section-chevron");
    const rect = el => { const r = el.getBoundingClientRect(); return { left: r.left, right: r.right }; };
    return {
      headerBg: getComputedStyle(header).backgroundColor,
      headBg: getComputedStyle(head).backgroundColor,
      header: rect(header),
      head: rect(head),
      action: action ? rect(action) : null,
      chevron: rect(chevron),
    };
  });
  if (sectionHover.headerBg === "rgba(0, 0, 0, 0)" || sectionHover.headBg !== "rgba(0, 0, 0, 0)") {
    failures.push(`section header hover background not transparently applied to whole header: ${JSON.stringify(sectionHover)}`);
  }
  if (sectionHover.action && (sectionHover.action.left < sectionHover.header.left - 1 || sectionHover.action.right > sectionHover.header.right + 1)) {
    failures.push(`section action outside header hover area: ${JSON.stringify(sectionHover)}`);
  }
  const menuOpen = await page.evaluate(() => window.__clickMenu("s2"));
  if (menuOpen.menuHidden !== false || menuOpen.menuButton !== "true") failures.push(`menu did not open: ${JSON.stringify(menuOpen)}`);
  await page.evaluate(() => window.__clickMenuAction("s2", "Rename"));
  const renameModal = await page.evaluate(() => window.__modal());
  if (!renameModal || renameModal.title !== "Rename session" || renameModal.input !== "Deuxième session") failures.push(`rename modal wrong: ${JSON.stringify(renameModal)}`);
  await page.evaluate(() => { window.__modalInput("Titre renommé"); window.__modalClick("Save"); });
  await page.waitForFunction(() => !document.querySelector(".nxa-session-modal"), null, { timeout: 2000 });
  await page.waitForFunction(() => [...document.querySelectorAll(".nxa-session-title")].some(el => el.textContent === "Titre renommé"), null, { timeout: 2000 });
  const callsAfterRename = await page.evaluate(() => window.__calls);
  if (!callsAfterRename.rename.length || callsAfterRename.rename[0].title !== "Titre renommé") failures.push(`rename call wrong: ${JSON.stringify(callsAfterRename.rename)}`);
  await page.evaluate(() => window.__clickMenu("s1"));
  await page.evaluate(() => window.__clickMenuAction("s1", "Delete"));
  const deleteModal = await page.evaluate(() => window.__modal());
  if (!deleteModal || deleteModal.title !== "Delete session" || !deleteModal.message.includes("Première session") || JSON.stringify(deleteModal.buttons) !== JSON.stringify(["Cancel", "Delete"])) {
    failures.push(`delete modal wrong: ${JSON.stringify(deleteModal)}`);
  }
  await page.evaluate(() => window.__modalClick("Cancel"));
  const afterCancel = await page.evaluate(() => ({ modal: !!document.querySelector(".nxa-session-modal"), calls: window.__calls }));
  if (afterCancel.modal || afterCancel.calls.deleted.length) failures.push(`delete cancel failed: ${JSON.stringify(afterCancel)}`);
  await page.evaluate(() => window.__clickMenu("s1"));
  await page.evaluate(() => window.__clickMenuAction("s1", "Delete"));
  await page.evaluate(() => window.__modalClick("Delete"));
  await page.waitForFunction(() => !document.querySelector(".nxa-session-modal") && !document.querySelector('.nxa-session-row[data-session-id="s1"]'), null, { timeout: 2000 });
  const afterDelete = await page.evaluate(() => ({ inspect: window.__inspect(), calls: window.__calls }));
  if (JSON.stringify(afterDelete.calls.deleted) !== JSON.stringify(["s1"])) failures.push(`delete call wrong: ${JSON.stringify(afterDelete.calls)}`);
  if (afterDelete.inspect.rows.length !== 1 || afterDelete.inspect.rows[0].id !== "s2") failures.push(`deleted row still listed or wrong remaining rows: ${JSON.stringify(afterDelete.inspect.rows)}`);
  if (afterDelete.inspect.rows.some(row => row.active)) failures.push(`deleted active session should leave a blank draft, not select another row: ${JSON.stringify(afterDelete.inspect.rows)}`);
  if (!afterDelete.inspect.draftHint) failures.push(`blank draft hint missing after deleting active session: ${JSON.stringify(afterDelete.inspect)}`);
  if (afterDelete.inspect.messages !== 0) failures.push(`deleted session left messages visible: ${JSON.stringify(afterDelete.inspect)}`);
  if (afterDelete.calls.sessionNew !== 0) failures.push("session/new should not be called by row actions");
  // Section accordion: collapsed Sessions must hide its search bar; separator visible.
  await page.mouse.move(0, 0);
  await page.waitForTimeout(160);
  const sectionState = await page.evaluate(() => {
    const section = document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"]');
    const search = section.querySelector(".nxa-session-search");
    const style = getComputedStyle(section);
    const header = section.querySelector(".nxa-sidebar-section-header");
    const content = section.querySelector(".nxa-sidebar-section-content");
    const providers = document.querySelector('#mount .nxa-sidebar-section[data-section="providers"]');
    const providersHeader = providers?.querySelector(".nxa-sidebar-section-header");
    return {
      searchVisibleOpen: Boolean(search && search.getClientRects().length),
      borderTopWidth: style.borderTopWidth,
      borderTopStyle: style.borderTopStyle,
      borderTopColor: style.borderTopColor,
      headerBg: getComputedStyle(header).backgroundColor,
      headerBorderBottomWidth: getComputedStyle(header).borderBottomWidth,
      contentBorderTopWidth: getComputedStyle(content).borderTopWidth,
      providersHeaderBorderBottomWidth: providersHeader ? getComputedStyle(providersHeader).borderBottomWidth : "",
      providersHeaderBg: providersHeader ? getComputedStyle(providersHeader).backgroundColor : "",
      providersCollapsed: providers ? !providers.classList.contains("expanded") : false,
      lastSectionBorderBottomWidth: style.borderBottomWidth,
      hasExpandedClass: document.querySelector("#mount .nxa-sidebar-sections").classList.contains("has-expanded-section"),
      footerBorderTopWidth: getComputedStyle(document.querySelector("#mount .nxa-atelier-sidebar-footer")).borderTopWidth,
    };
  });
  if (!sectionState.searchVisibleOpen) failures.push(`search bar hidden while Sessions is expanded: ${JSON.stringify(sectionState)}`);
  if (parseFloat(sectionState.borderTopWidth || "0") <= 0 || sectionState.borderTopStyle !== "solid") failures.push(`section separator missing: ${JSON.stringify(sectionState)}`);
  if (sectionState.headerBg !== "rgb(13, 21, 30)") failures.push(`expanded section header background should be #0d151e: ${JSON.stringify(sectionState)}`);
  if (sectionState.providersHeaderBg !== "rgb(17, 26, 36)") failures.push(`collapsed section header background should match sidebar: ${JSON.stringify(sectionState)}`);
  if (parseFloat(sectionState.headerBorderBottomWidth || "0") !== 0) failures.push(`header still owns border-bottom: ${JSON.stringify(sectionState)}`);
  if (parseFloat(sectionState.contentBorderTopWidth || "0") <= 0) failures.push(`content wrapper missing header/content border-top: ${JSON.stringify(sectionState)}`);
  if (sectionState.providersCollapsed && parseFloat(sectionState.providersHeaderBorderBottomWidth || "0") !== 0) failures.push(`collapsed upper section leaves header border-bottom (double separator): ${JSON.stringify(sectionState)}`);
  if (!sectionState.hasExpandedClass) failures.push(`expanded section class missing: ${JSON.stringify(sectionState)}`);
  if (parseFloat(sectionState.lastSectionBorderBottomWidth || "0") !== 0) failures.push(`last section bottom border must drop when an expanded section fills above footer: ${JSON.stringify(sectionState)}`);
  if (parseFloat(sectionState.footerBorderTopWidth || "0") <= 0) failures.push(`footer border-top missing: ${JSON.stringify(sectionState)}`);
  await page.locator('#mount .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-head').hover();
  await page.waitForTimeout(160);
  const headerHover = await page.evaluate(() => {
    const header = document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-header');
    const row = document.querySelector('#mount .nxa-session-row');
    return { headerHoverBg: getComputedStyle(header).backgroundColor, rowBg: row ? getComputedStyle(row).backgroundColor : "" };
  });
  if (headerHover.headerHoverBg !== "rgb(22, 33, 46)") failures.push(`active section header hover wrong: ${JSON.stringify(headerHover)}`);
  if (headerHover.rowBg && headerHover.rowBg !== "rgb(17, 26, 36)") failures.push(`session row background should match sidebar: ${JSON.stringify(headerHover)}`);
  await page.evaluate(() => document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-head').click());
  await page.waitForTimeout(40);
  const collapsedSection = await page.evaluate(() => {
    const section = document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"]');
    const search = section.querySelector(".nxa-session-search");
    return {
      expanded: section.classList.contains("expanded"),
      bodyHidden: section.querySelector(".nxa-sidebar-section-body")?.hidden,
      contentHidden: section.querySelector(".nxa-sidebar-section-content")?.hidden,
      searchVisible: Boolean(search && search.getClientRects().length),
      lastSectionBorderBottomWidth: getComputedStyle(section).borderBottomWidth,
      hasExpandedClass: document.querySelector("#mount .nxa-sidebar-sections").classList.contains("has-expanded-section"),
    };
  });
  if (collapsedSection.expanded || !collapsedSection.bodyHidden || !collapsedSection.contentHidden) failures.push(`Sessions section did not collapse structurally: ${JSON.stringify(collapsedSection)}`);
  if (collapsedSection.hasExpandedClass) failures.push(`expanded class should be absent when all sections collapsed: ${JSON.stringify(collapsedSection)}`);
  if (parseFloat(collapsedSection.lastSectionBorderBottomWidth || "0") <= 0) failures.push(`last collapsed section missing bottom border when no section expands: ${JSON.stringify(collapsedSection)}`);
  // Previous section expanded pushes the last (collapsed) section above footer: no double border.
  await page.evaluate(() => document.querySelector('#mount .nxa-sidebar-section[data-section="providers"] .nxa-sidebar-section-head').click());
  await page.waitForTimeout(60);
  const pushedLast = await page.evaluate(() => {
    const sections = document.querySelector("#mount .nxa-sidebar-sections");
    const last = document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"]');
    const footer = document.querySelector("#mount .nxa-atelier-sidebar-footer");
    return {
      providersExpanded: document.querySelector('#mount .nxa-sidebar-section[data-section="providers"]').classList.contains("expanded"),
      sessionsExpanded: last.classList.contains("expanded"),
      hasExpandedClass: sections.classList.contains("has-expanded-section"),
      lastBottomBorderWidth: getComputedStyle(last).borderBottomWidth,
      footerTopBorderWidth: getComputedStyle(footer).borderTopWidth,
      lastBottom: last.getBoundingClientRect().bottom,
      footerTop: footer.getBoundingClientRect().top,
    };
  });
  if (!pushedLast.providersExpanded || pushedLast.sessionsExpanded) failures.push(`providers section should expand alone: ${JSON.stringify(pushedLast)}`);
  if (!pushedLast.hasExpandedClass) failures.push(`has-expanded-section class missing for provider open: ${JSON.stringify(pushedLast)}`);
  if (parseFloat(pushedLast.lastBottomBorderWidth || "0") !== 0) failures.push(`last collapsed section keeps bottom border when pushed above footer (double): ${JSON.stringify(pushedLast)}`);
  if (parseFloat(pushedLast.footerTopBorderWidth || "0") <= 0) failures.push(`footer border missing in pushed case: ${JSON.stringify(pushedLast)}`);
  if (Math.abs(pushedLast.lastBottom - pushedLast.footerTop) > 2) failures.push(`last section not pushed to footer in expanded-before-last case: ${JSON.stringify(pushedLast)}`);
  if (collapsedSection.searchVisible) failures.push(`search bar visible while Sessions collapsed: ${JSON.stringify(collapsedSection)}`);
  await page.evaluate(() => document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-head').click());
  await page.waitForTimeout(40);
  const reopened = await page.evaluate(() => {
    const section = document.querySelector('#mount .nxa-sidebar-section[data-section="sessions"]');
    const search = section.querySelector(".nxa-session-search");
    return {
      expanded: section.classList.contains("expanded"),
      providersExpanded: document.querySelector('#mount .nxa-sidebar-section[data-section="providers"]').classList.contains("expanded"),
      contentHidden: section.querySelector(".nxa-sidebar-section-content")?.hidden,
      searchVisible: Boolean(search && search.getClientRects().length),
      lastBottomBorderWidth: getComputedStyle(section).borderBottomWidth,
    };
  });
  if (!reopened.expanded || reopened.providersExpanded || reopened.contentHidden || !reopened.searchVisible) failures.push(`search bar did not return after reopening Sessions: ${JSON.stringify(reopened)}`);
  if (parseFloat(reopened.lastBottomBorderWidth || "0") !== 0) failures.push(`last expanded section bottom border should drop above footer: ${JSON.stringify(reopened)}`);
  if (failures.length) {
    console.error("CHAT SESSIONS UI FAILURES:\n- " + failures.join("\n- "));
    process.exitCode = 1;
  } else {
    console.log("Chat sessions UI check OK", JSON.stringify({ rows: initial.rows.length, renamed: true, deleted: true }));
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
