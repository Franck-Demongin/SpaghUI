// Headless check (PRD-048 / PRD-033): Sessions search integrated in the section
// header (loupe before New session), progressive opening, close on Escape/×/
// loupe, server filtering with debounce, stale guard, pagination/no-match,
// active session/draft preservation and collapsed sidebar handling.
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
const hostCss = fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "spaghui_app", "web", "style.css"), "utf8");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/host.css"><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"></head><body style="margin:0;background:#141c27">
<div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
const now = Date.now() / 1000;
const sessions = [
  { id: "s1", atelier: "chat", title: "Alpha session", provider: "ollama", model: "qwen3:8b", updated_at: now, message_count: 2, preview: "bonjour le monde" },
  { id: "s2", atelier: "chat", title: "Beta session", provider: "basalt", model: "muse-stq30", updated_at: now - 60, message_count: 1, preview: "code python" },
  { id: "s3", atelier: "chat", title: "Gamma alpha", provider: "ollama", model: "lfm3", updated_at: now - 120, message_count: 4, preview: "paysage" },
  { id: "s4", atelier: "chat", title: "Delta", provider: "openai", model: "gpt", updated_at: now - 180, message_count: 3, preview: "montagne" },
];
const records = {
  s1: { id: "s1", atelier: "chat", title: "Alpha session", provider: "ollama", model: "qwen3:8b", thinking: "", prompt_profile: "text", entries: [], messages: [{ role: "user", content: "Message de s1", attachments: [] }, { role: "assistant", content: "Réponse s1", attachments: [] }], compactions: [], resources: [] },
  s2: { id: "s2", atelier: "chat", title: "Beta session", provider: "basalt", model: "muse-stq30", thinking: "", prompt_profile: "text", entries: [], messages: [{ role: "user", content: "Message de s2", attachments: [] }], compactions: [], resources: [] },
  s3: { id: "s3", atelier: "chat", title: "Gamma alpha", provider: "ollama", model: "lfm3", thinking: "", prompt_profile: "text", entries: [], messages: [{ role: "user", content: "Message de s3", attachments: [] }], compactions: [], resources: [] },
  s4: { id: "s4", atelier: "chat", title: "Delta", provider: "openai", model: "gpt", thinking: "", prompt_profile: "text", entries: [], messages: [{ role: "user", content: "Message de s4", attachments: [] }], compactions: [], resources: [] },
};
window.__calls = [];
window.__newCalls = 0;
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const parsed = new URL(u, "http://local");
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/sessions")) {
    const q = (parsed.searchParams.get("q") || "").trim();
    const limit = Number(parsed.searchParams.get("limit") || 30);
    const offset = Number(parsed.searchParams.get("offset") || 0);
    window.__calls.push({ q, limit, offset });
    if (q.includes("slow")) await delay(450);
    const needle = q.casefold ? q.casefold() : q.toLowerCase();
    const filtered = sessions.filter(item => {
      const hay = String(item.title || "").toLowerCase();
      return !needle || needle.split(/\\s+/).every(term => hay.includes(term));
    });
    return json({ sessions: filtered.slice(offset, offset + limit), total: filtered.length, has_more: offset + limit < filtered.length });
  }
  if (u.endsWith("/api/nex_agent/chat/session/new")) { window.__newCalls += 1; return json({ error: "not used" }, 500); }
  if (u.includes("/api/nex_agent/chat/session?id=")) {
    const id = decodeURIComponent(u.split("id=")[1]);
    return records[id] ? json(records[id]) : json({ error: "missing" }, 404);
  }
  return json({});
};
const mount = document.getElementById("mount");
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "qwen3:8b", thinking: "", local: false, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: () => {} },
});
chat.setActive(true);
window.__inspect = () => {
  const section = mount.querySelector(".nxa-sidebar-section[data-section='sessions']");
  const header = section?.querySelector(".nxa-sidebar-section-header");
  const head = header?.querySelector(".nxa-sidebar-section-head");
  const actions = header?.querySelector(".nxa-sidebar-section-actions");
  const searchButton = actions?.querySelector('[data-action="search-sessions"]');
  const newButton = actions?.querySelector('[data-action="new-session"]');
  const zone = header?.querySelector(".nxa-sidebar-section-search");
  const search = zone?.querySelector(".nxa-session-search");
  const input = zone?.querySelector(".nxa-search-bar-input");
  const clear = zone?.querySelector(".nxa-search-bar-clear");
  const icon = zone?.querySelector(".nxa-search-bar-icon");
  const body = section?.querySelector(".nxa-sidebar-section-body");
  const content = section?.querySelector(".nxa-sidebar-section-content");
  const headerRect = header?.getBoundingClientRect();
  const listRect = body?.getBoundingClientRect();
  const buttonRect = searchButton?.getBoundingClientRect();
  const newRect = newButton?.getBoundingClientRect();
  const zoneRect = zone?.getBoundingClientRect();
  const style = el => el ? getComputedStyle(el) : null;
  const rect = el => { const r = el?.getBoundingClientRect(); return r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height } : null; };
  return {
    searchPresent: Boolean(search),
    searchInSidebar: Boolean(search?.closest(".nxa-atelier-sidebar")),
    searchInHeader: Boolean(search?.closest(".nxa-sidebar-section-header")),
    searchInContent: Boolean(search?.closest(".nxa-sidebar-section-content")),
    searchOutsideScrollingList: Boolean(search && !search.closest(".nxa-atelier-sidebar-list")),
    headerClass: header?.className || "",
    searchOpenClass: Boolean(header?.classList.contains("search-open")),
    zoneHidden: Boolean(zone?.hidden),
    searchVisible: Boolean(search && search.getClientRects().length),
    searchDisplay: search ? getComputedStyle(search).display : "",
    headerHeight: headerRect?.height || 0,
    listTop: listRect?.top || 0,
    headerRect: rect(header),
    zoneRect: rect(zone),
    searchButtonPresent: Boolean(searchButton),
    searchButtonVisible: Boolean(searchButton && searchButton.getClientRects().length),
    searchButtonExpanded: searchButton?.getAttribute("aria-expanded") || "",
    searchButtonControls: searchButton?.getAttribute("aria-controls") || "",
    searchButtonLabel: searchButton?.getAttribute("aria-label") || "",
    searchButtonTitle: searchButton?.title || "",
    searchButtonIcon: Boolean(searchButton?.querySelector("svg")),
    searchBeforeNew: Boolean(searchButton && newButton && buttonRect && newRect && buttonRect.left < newRect.left),
    newButtonVisible: Boolean(newButton && newButton.getClientRects().length),
    headVisible: Boolean(head && head.getClientRects().length),
    fieldIconVisible: Boolean(icon && icon.getClientRects().length),
    fieldIconTag: icon?.tagName || "",
    fieldIconLabel: icon?.getAttribute("aria-label") || "",
    fieldIconSvg: Boolean(icon?.querySelector("svg")),
    placeholder: input?.placeholder || "",
    ariaLabel: input?.getAttribute("aria-label") || "",
    value: input?.value || "",
    clearHidden: Boolean(clear?.hidden),
    animationName: zone ? getComputedStyle(zone).animationName : "",
    animationDuration: zone ? getComputedStyle(zone).animationDuration : "",
    inputOutlineStyle: input ? getComputedStyle(input).outlineStyle : "",
    icon: rect(icon),
    inputBox: (() => { const r = input?.getBoundingClientRect(); const s = style(input); return r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height, paddingLeft:s.paddingLeft, paddingRight:s.paddingRight, background:s.backgroundColor, borderRadius:s.borderRadius } : null; })(),
    clearBox: (() => { const r = clear && !clear.hidden ? clear.getBoundingClientRect() : null; const s = style(clear); return r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height, backgroundColor:s.backgroundColor, borderWidth:s.borderTopWidth, borderStyle:s.borderTopStyle } : null; })(),
    rows: [...mount.querySelectorAll(".nxa-session-row")].map(row => ({
      id: row.dataset.sessionId,
      title: row.querySelector(".nxa-session-title")?.textContent || "",
      active: row.querySelector(".nxa-session-open")?.getAttribute("aria-current") === "true",
    })),
    activeCount: mount.querySelectorAll('.nxa-session-row .nxa-session-open[aria-current="true"]').length,
    messages: [...mount.querySelectorAll(".nxa-msg")].map(el => el.textContent),
    emptyText: mount.querySelector(".nxa-empty")?.textContent || "",
    draftHint: Boolean(mount.querySelector(".nxa-session-draft-hint")),
    sectionExpanded: Boolean(section?.classList.contains("expanded")),
    contentVisible: Boolean(content && content.getClientRects().length),
    contentHidden: Boolean(content?.hidden),
    activeClass: document.activeElement?.className || "",
    calls: JSON.parse(JSON.stringify(window.__calls)),
    newCalls: window.__newCalls,
  };
};
window.__clickNew = () => mount.querySelector('[data-action="new-session"]').click();
window.__ready = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  if (urlPath === "/" || urlPath === "/harness.html") { res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }); res.end(html); return; }
  if (urlPath === "/host.css") { res.writeHead(200, { "Content-Type": "text/css; charset=utf-8" }); res.end(hostCss); return; }
  const target = path.resolve(root, "." + urlPath);
  if (!target.startsWith(root) || !fs.existsSync(target) || !fs.statSync(target).isFile()) { res.writeHead(404); res.end("not found"); return; }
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
  await page.waitForSelector('#mount .nxa-session-row[data-session-id="s1"]', { timeout: 3000 });
  const failures = [];
  const initial = await page.evaluate(() => window.__inspect());
  if (!initial.searchPresent || !initial.searchInSidebar) failures.push(`search bar missing from sidebar: ${JSON.stringify(initial)}`);
  if (!initial.searchInHeader || initial.searchInContent || !initial.searchOutsideScrollingList) failures.push(`search bar not in section header / still in content: ${JSON.stringify({ inHeader: initial.searchInHeader, inContent: initial.searchInContent })}`);
  if (!initial.searchButtonPresent || !initial.searchButtonVisible ||!initial.searchButtonIcon || initial.searchButtonLabel !== "Search sessions" || initial.searchButtonTitle !== "Search sessions" || initial.searchButtonExpanded !== "false" || initial.searchButtonControls !== "nxa-sidebar-session-search") failures.push(`search header action missing/wrong: ${JSON.stringify({ present: initial.searchButtonPresent, visible: initial.searchButtonVisible, label: initial.searchButtonLabel, title: initial.searchButtonTitle, expanded: initial.searchButtonExpanded })}`);
  if (!initial.searchBeforeNew || !initial.newButtonVisible || !initial.headVisible) failures.push(`search action order/header wrong: ${JSON.stringify({ beforeNew: initial.searchBeforeNew, newVisible: initial.newButtonVisible, headVisible: initial.headVisible })}`);
  if (!initial.zoneHidden || initial.searchVisible || initial.searchOpenClass) failures.push(`search field should start closed in header: ${JSON.stringify({ hidden: initial.zoneHidden, visible: initial.searchVisible, open: initial.searchOpenClass })}`);
  if (initial.placeholder !== "Search sessions…" || initial.ariaLabel !== "Search sessions" || initial.fieldIconTag !== "BUTTON" || initial.fieldIconLabel !== "Close session search") failures.push(`search labels/icon wrong: ${JSON.stringify({ placeholder: initial.placeholder, aria: initial.ariaLabel, tag: initial.fieldIconTag, iconLabel: initial.fieldIconLabel })}`);
  if (!initial.clearHidden) failures.push("clear button should be hidden initially");
  if (initial.calls[0]?.limit !== 30 || initial.calls[0]?.offset !== 0) failures.push(`initial sessions request not paginated: ${JSON.stringify(initial.calls[0])}`);
  if (initial.activeCount !== 1 || initial.rows.find(r => r.id === "s1")?.active !== true) failures.push(`initial active session wrong: ${JSON.stringify(initial.rows)}`);
  if (!initial.messages.some(text => text.includes("Message de s1"))) failures.push("initial session messages missing");
  // Open header search: progressive animation, loupe inside field, compact header, list does not move.
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  const opened = await page.evaluate(() => window.__inspect());
  if (opened.zoneHidden || !opened.searchVisible || !opened.searchOpenClass || opened.searchButtonExpanded !== "true" || opened.searchButtonVisible || !opened.newButtonVisible || opened.headVisible) failures.push(`header search did not open correctly: ${JSON.stringify({ hidden: opened.zoneHidden, open: opened.searchOpenClass, expanded: opened.searchButtonExpanded, toggleVisible: opened.searchButtonVisible, newVisible: opened.newButtonVisible, headVisible: opened.headVisible })}`);
  if (!opened.activeClass.includes("nxa-search-bar-input")) failures.push(`search input not focused on open: ${JSON.stringify(opened.activeClass)}`);
  if (!opened.fieldIconVisible || opened.fieldIconTag !== "BUTTON" || opened.fieldIconLabel !== "Close session search") failures.push(`field loupe missing/wrong: ${JSON.stringify({ visible: opened.fieldIconVisible, tag: opened.fieldIconTag, label: opened.fieldIconLabel })}`);
  if (!opened.animationName.includes("nxa-model-search-expand") || opened.animationDuration === "0s") failures.push(`header search opening animation missing: ${JSON.stringify({ name: opened.animationName, duration: opened.animationDuration })}`);
  if (Math.abs(opened.headerHeight - initial.headerHeight) > 0.5 || Math.abs(opened.listTop - initial.listTop) > 0.5) failures.push(`header search shifted the list/header: ${JSON.stringify({ before: { header: initial.headerHeight, listTop: initial.listTop }, after: { header: opened.headerHeight, listTop: opened.listTop } })}`);
  if (!opened.sectionExpanded || !opened.contentVisible) failures.push(`opening search toggled/collapsed the section: ${JSON.stringify({ expanded: opened.sectionExpanded, contentVisible: opened.contentVisible })}`);
  if (!opened.inputBox || Math.abs(opened.inputBox.height - 24) > 1 || parseFloat(opened.inputBox.paddingLeft) < 24 || parseFloat(opened.inputBox.paddingRight) < 24) failures.push(`search input sizing/padding wrong: ${JSON.stringify(opened.inputBox)}`);
  if (opened.inputBox?.background !== "rgb(15, 22, 32)" || opened.inputBox?.borderRadius !== "4px") failures.push(`search input core rule override failed: ${JSON.stringify(opened.inputBox)}`);
  if (opened.inputOutlineStyle !== "none") failures.push(`search input focus outline should be removed: ${opened.inputOutlineStyle}`);
  if (!opened.icon || !opened.inputBox || opened.icon.left < opened.inputBox.left - 0.5 || opened.icon.right > opened.inputBox.right + 0.5 || opened.icon.top < opened.inputBox.top - 0.5 || opened.icon.bottom > opened.inputBox.bottom + 0.5) failures.push(`field loupe not inside input: ${JSON.stringify({ icon: opened.icon, input: opened.inputBox })}`);
  const openedTextLeft = opened.inputBox.left + parseFloat(opened.inputBox.paddingLeft || "0") - 1;
  if (opened.icon && opened.icon.right > openedTextLeft) failures.push(`field loupe overlaps input text area: ${JSON.stringify({ iconRight: opened.icon.right, textLeft: openedTextLeft })}`);
  // Clicking field loupe closes search and restores focus to header search action.
  await page.locator("#mount .nxa-sidebar-section-search .nxa-search-bar-icon-button").click();
  await page.waitForTimeout(30);
  const closedByIcon = await page.evaluate(() => window.__inspect());
  if (!closedByIcon.zoneHidden || closedByIcon.searchOpenClass || !closedByIcon.searchButtonVisible || closedByIcon.searchButtonExpanded !== "false" || !closedByIcon.activeClass.includes("nxa-sidebar-section-action")) failures.push(`field loupe did not close search/restore header focus: ${JSON.stringify({ hidden: closedByIcon.zoneHidden, open: closedByIcon.searchOpenClass, expanded: closedByIcon.searchButtonExpanded, active: closedByIcon.activeClass })}`);
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  const input = page.locator("#mount .nxa-sidebar-section-search .nxa-search-bar-input");
  // 1. Search by title (debounced server request), active content preserved.
  await input.fill("alpha");
  await page.waitForFunction(() => window.__calls.some(c => c.q === "alpha"), null, { timeout: 2000 });
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 2, null, { timeout: 2000 });
  const byTitle = await page.evaluate(() => window.__inspect());
  if (JSON.stringify(byTitle.rows.map(r => r.title).sort()) !== JSON.stringify(["Alpha session", "Gamma alpha"])) failures.push(`title search results wrong: ${JSON.stringify(byTitle.rows)}`);
  if (!byTitle.calls.some(c => c.q === "alpha" && c.limit === 30 && c.offset === 0)) failures.push(`search request missing q/limit/offset: ${JSON.stringify(byTitle.calls)}`);
  if (byTitle.clearHidden) failures.push("clear button should be visible with query");
  if (Math.abs((byTitle.inputBox?.width || 0) - (opened.inputBox?.width || 0)) > 1) failures.push(`search input shrinks when clear appears: ${JSON.stringify({ initial: opened.inputBox, withClear: byTitle.inputBox })}`);
  if (!byTitle.clearBox || !byTitle.inputBox || byTitle.clearBox.left < byTitle.inputBox.left || byTitle.clearBox.right > byTitle.inputBox.right) failures.push(`clear button not overlaid inside input: ${JSON.stringify({ input: byTitle.inputBox, clear: byTitle.clearBox })}`);
  if (byTitle.clearBox && (byTitle.clearBox.backgroundColor !== "rgba(0, 0, 0, 0)" || byTitle.clearBox.borderWidth !== "0px" || byTitle.clearBox.borderStyle !== "none")) failures.push(`clear button has background/border: ${JSON.stringify(byTitle.clearBox)}`);
  if (byTitle.clearBox && (Math.abs(byTitle.clearBox.width - 18) > 0.5 || Math.abs(byTitle.clearBox.height - 18) > 0.5)) failures.push(`clear button click zone not square 18 despite core button min-height: ${JSON.stringify(byTitle.clearBox)}`);
  const textSafeRight = (byTitle.inputBox?.right || 0) - parseFloat(byTitle.inputBox?.paddingRight || "0") - 1;
  if (byTitle.clearBox && textSafeRight > byTitle.clearBox.left + 0.5) failures.push(`input text padding-right does not clear overlay button: ${JSON.stringify({ textSafeRight, clearLeft: byTitle.clearBox.left })}`);
  if (!byTitle.messages.some(text => text.includes("Message de s1"))) failures.push(`active session content lost during search: ${JSON.stringify(byTitle.messages)}`);
  if (byTitle.activeCount !== 1 || byTitle.rows.find(row => row.id === "s1")?.active !== true) failures.push(`filtered page changed active session: ${JSON.stringify(byTitle.rows)}`);
  // 2. Provider/model/preview excluded (title only): basalt/qwen3/paysage match nothing; title beta matches.
  await input.fill("basalt");
  await page.waitForFunction(() => document.querySelector("#mount .nxa-empty")?.textContent === "No matching sessions." && document.querySelectorAll("#mount .nxa-session-row").length === 0, null, { timeout: 2000 });
  const providerExcluded = await page.evaluate(() => window.__inspect());
  if (providerExcluded.rows.length !== 0 || providerExcluded.emptyText !== "No matching sessions.") failures.push(`provider/model should not match session search: ${JSON.stringify(providerExcluded)}`);
  if (!providerExcluded.messages.some(text => text.includes("Message de s1"))) failures.push(`active session content lost when filtered out: ${JSON.stringify(providerExcluded.messages)}`);
  await input.fill("paysage");
  await page.waitForTimeout(260);
  const previewExcluded = await page.evaluate(() => window.__inspect());
  if (previewExcluded.rows.length !== 0 || previewExcluded.emptyText !== "No matching sessions.") failures.push(`preview/message content should not match session search: ${JSON.stringify(previewExcluded)}`);
  await input.fill("beta");
  await page.waitForFunction(() => [...document.querySelectorAll("#mount .nxa-session-title")].map(el => el.textContent).join("|") === "Beta session", null, { timeout: 2000 });
  const absentActive = await page.evaluate(() => window.__inspect());
  if (absentActive.activeCount !== 0 || !absentActive.messages.some(text => text.includes("Message de s1"))) failures.push(`active session not preserved when filtered out of page: ${JSON.stringify({ active: absentActive.activeCount, messages: absentActive.messages })}`);
  await input.fill("zzz-absent");
  await page.waitForFunction(() => document.querySelector("#mount .nxa-empty")?.textContent === "No matching sessions.", null, { timeout: 2000 });
  const noMatch = await page.evaluate(() => window.__inspect());
  if (noMatch.rows.length !== 0 || noMatch.emptyText !== "No matching sessions.") failures.push(`no-match state wrong: ${JSON.stringify(noMatch)}`);
  // 2b. Clicking a session row closes search/clears query and reloads full list.
  await input.fill("alpha");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 2, null, { timeout: 2000 });
  await page.locator('#mount .nxa-session-row[data-session-id="s1"] .nxa-session-open').click();
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 4, null, { timeout: 2000 });
  await page.waitForTimeout(30);
  const sessionClick = await page.evaluate(() => window.__inspect());
  if (!sessionClick.zoneHidden || sessionClick.searchOpenClass || sessionClick.value !== "" || !sessionClick.searchButtonVisible || sessionClick.searchButtonExpanded !== "false") failures.push(`session click did not close/clear search: ${JSON.stringify({ hidden: sessionClick.zoneHidden, open: sessionClick.searchOpenClass, value: sessionClick.value, expanded: sessionClick.searchButtonExpanded })}`);
  if (sessionClick.activeCount !== 1 || !sessionClick.messages.some(text => text.includes("Message de s1"))) failures.push(`session click while searching wrong: ${JSON.stringify({ active: sessionClick.activeCount, messages: sessionClick.messages })}`);
  // 3. Clear cross clears and closes the field, refetches full list, focus restored.
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await input.fill("alpha");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 2, null, { timeout: 2000 });
  await page.locator("#mount .nxa-sidebar-section-search .nxa-search-bar-clear").click();
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 4, null, { timeout: 2000 });
  await page.waitForTimeout(30);
  const cleared = await page.evaluate(() => window.__inspect());
  if (!cleared.zoneHidden || cleared.searchOpenClass || cleared.value !== "" || !cleared.clearHidden || !cleared.searchButtonVisible || cleared.searchButtonExpanded !== "false" || !cleared.activeClass.includes("nxa-sidebar-section-action")) failures.push(`clear cross did not close search/restore focus: ${JSON.stringify({ hidden: cleared.zoneHidden, open: cleared.searchOpenClass, value: cleared.value, clearHidden: cleared.clearHidden, expanded: cleared.searchButtonExpanded, active: cleared.activeClass })}`);
  if (!cleared.calls.some(c => c.q === "" && c.offset === 0)) failures.push(`clear did not refetch full list: ${JSON.stringify(cleared.calls)}`);
  // 4. Escape clears and closes; Escape on empty also closes; full list restored.
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await input.fill("alpha");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 2, null, { timeout: 2000 });
  await input.focus();
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 4, null, { timeout: 2000 });
  await page.waitForTimeout(30);
  const escaped = await page.evaluate(() => window.__inspect());
  if (!escaped.zoneHidden || escaped.searchOpenClass || escaped.value !== "" || !escaped.clearHidden || !escaped.searchButtonVisible || !escaped.activeClass.includes("nxa-sidebar-section-action")) failures.push(`Escape did not close/clear search: ${JSON.stringify({ hidden: escaped.zoneHidden, open: escaped.searchOpenClass, value: escaped.value, active: escaped.activeClass })}`);
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await page.keyboard.press("Escape");
  await page.waitForTimeout(30);
  const escapedEmpty = await page.evaluate(() => window.__inspect());
  if (!escapedEmpty.zoneHidden || escapedEmpty.searchOpenClass || !escapedEmpty.searchButtonVisible || !escapedEmpty.activeClass.includes("nxa-sidebar-section-action")) failures.push(`Escape empty did not close search: ${JSON.stringify({ hidden: escapedEmpty.zoneHidden, active: escapedEmpty.activeClass })}`);
  // 5. Stale response ignored: slow request must not overwrite later "beta".
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await input.fill("slow");
  await page.waitForTimeout(260);
  await input.fill("beta");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 1 && document.querySelector("#mount .nxa-session-title")?.textContent === "Beta session", null, { timeout: 2000 });
  await page.waitForTimeout(500);
  const afterStale = await page.evaluate(() => window.__inspect());
  if (afterStale.rows.length !== 1 || afterStale.rows[0].title !== "Beta session") failures.push(`stale response overwrote current search: ${JSON.stringify(afterStale.rows)}`);
  if (!afterStale.calls.some(c => c.q === "slow") || !afterStale.calls.some(c => c.q === "beta")) failures.push(`sequence guard test requests missing: ${JSON.stringify(afterStale.calls)}`);
  // 6. New session click closes search/clears query; draft preserved across reopened search.
  await page.locator('#mount [data-action="new-session"]').click();
  await page.waitForSelector("#mount .nxa-session-draft-hint", { timeout: 1000 });
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 4, null, { timeout: 2000 });
  await page.waitForTimeout(30);
  const newSessionClick = await page.evaluate(() => window.__inspect());
  if (!newSessionClick.zoneHidden || newSessionClick.searchOpenClass || newSessionClick.value !== "" || !newSessionClick.searchButtonVisible || newSessionClick.searchButtonExpanded !== "false") failures.push(`new session did not close/clear search: ${JSON.stringify({ hidden: newSessionClick.zoneHidden, open: newSessionClick.searchOpenClass, value: newSessionClick.value, expanded: newSessionClick.searchButtonExpanded })}`);
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  await input.fill("beta");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 1, null, { timeout: 2000 });
  const draftSearch = await page.evaluate(() => window.__inspect());
  if (!draftSearch.draftHint || draftSearch.rows.length !== 1 || draftSearch.activeCount !== 0 || draftSearch.zoneHidden || !draftSearch.searchOpenClass) failures.push(`draft/search state wrong: ${JSON.stringify({ draft: draftSearch.draftHint, rows: draftSearch.rows, hidden: draftSearch.zoneHidden, open: draftSearch.searchOpenClass })}`);
  if (draftSearch.newCalls !== 0) failures.push("search created a session");
  // 7. Collapsing sidebar closes search/clears timer/focus; expanding leaves field closed with list restored.
  await page.locator("#mount .nxa-sidebar-toggle").click();
  await page.waitForTimeout(260);
  const collapsed = await page.evaluate(() => window.__inspect());
  if (!collapsed.zoneHidden || collapsed.searchOpenClass || collapsed.searchButtonVisible || collapsed.newButtonVisible || collapsed.contentVisible || collapsed.value !== "") failures.push(`search not closed/hidden in collapsed sidebar: ${JSON.stringify({ hidden: collapsed.zoneHidden, open: collapsed.searchOpenClass, toggleVisible: collapsed.searchButtonVisible, contentVisible: collapsed.contentVisible, value: collapsed.value })}`);
  await page.locator("#mount .nxa-sidebar-toggle").click();
  await page.waitForTimeout(260);
  const expanded = await page.evaluate(() => window.__inspect());
  if (!expanded.searchButtonVisible || !expanded.zoneHidden || expanded.searchOpenClass || expanded.searchButtonExpanded !== "false") failures.push(`sidebar expansion did not show closed search action: ${JSON.stringify({ toggleVisible: expanded.searchButtonVisible, hidden: expanded.zoneHidden, open: expanded.searchOpenClass })}`);
  // 8. Collapsing the Sessions section and activating search expands the section first.
  await page.locator('#mount .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-head').click();
  await page.waitForTimeout(40);
  const sectionCollapsed = await page.evaluate(() => window.__inspect());
  if (sectionCollapsed.sectionExpanded || sectionCollapsed.contentVisible) failures.push(`Sessions section did not collapse before search test: ${JSON.stringify({ expanded: sectionCollapsed.sectionExpanded, contentVisible: sectionCollapsed.contentVisible })}`);
  await page.locator('#mount [data-action="search-sessions"]').click();
  await page.waitForSelector("#mount .nxa-sidebar-section-search .nxa-search-bar-input", { timeout: 1000 });
  await page.waitForTimeout(220);
  const sectionOpened = await page.evaluate(() => window.__inspect());
  if (!sectionOpened.sectionExpanded || !sectionOpened.contentVisible || sectionOpened.zoneHidden || !sectionOpened.searchOpenClass) failures.push(`activating search did not open Sessions section: ${JSON.stringify({ expanded: sectionOpened.sectionExpanded, contentVisible: sectionOpened.contentVisible, hidden: sectionOpened.zoneHidden, open: sectionOpened.searchOpenClass })}`);
  if (failures.length) {
    console.error("CHAT SESSION SEARCH FAILURES:\n- " + failures.join("\n- "));
    process.exitCode = 1;
  } else {
    console.log("Chat session search check OK", JSON.stringify({ searched: true, cleared: true, staleGuard: true, draft: true }));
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
