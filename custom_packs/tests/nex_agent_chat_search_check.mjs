// Headless check (PRD-033 T02): fixed search bar in Sessions section,
// server-side filtering with debounce, stale response guard, clear/Escape,
// no-match state, and preservation of active session/draft.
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
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><style>/* simulate core input/button rules */ input[type=text] { color:inherit; background:#293344; border:1px solid #485970; border-radius:5px; min-height:32px; padding:4px 9px; } button { color:inherit; background:#293344; border:1px solid #485970; border-radius:5px; min-height:32px; padding:4px 9px; cursor:pointer; } button:hover { background:#364458; }</style></head><body style="margin:0;background:#141c27">
<div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
const now = Date.now() / 1000;
let sessions = [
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
      const hay = [item.title, item.provider, item.model, item.preview].join(" ").toLowerCase();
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
  const search = mount.querySelector(".nxa-session-search");
  const input = mount.querySelector(".nxa-session-search-input");
  const clear = mount.querySelector(".nxa-session-search-clear");
  const body = mount.querySelector(".nxa-sidebar-section[data-section='sessions'] .nxa-sidebar-section-body");
  return {
    searchPresent: Boolean(search),
    searchInSidebar: Boolean(search?.closest(".nxa-atelier-sidebar")),
    searchOutsideScrollingList: Boolean(search && !search.closest(".nxa-atelier-sidebar-list")),
    searchInCollapsibleContent: Boolean(search && search.closest(".nxa-sidebar-section-content")),
    contentHidden: Boolean(search?.closest(".nxa-sidebar-section-content")?.hidden),
    contentVisible: Boolean(search?.closest(".nxa-sidebar-section-content")?.getClientRects().length),
    searchVisible: Boolean(search && search.getClientRects().length),
    searchBeforeBody: Boolean(search && body && (search.compareDocumentPosition(body) & Node.DOCUMENT_POSITION_FOLLOWING)),
    placeholder: input?.placeholder || "",
    ariaLabel: input?.getAttribute("aria-label") || "",
    value: input?.value || "",
    clearHidden: Boolean(clear?.hidden),
    searchDisplay: search ? getComputedStyle(search).display : "",
    icon: (() => { const el = mount.querySelector(".nxa-session-search-icon"); const r = el?.getBoundingClientRect(); return r ? { left: r.left, right: r.right, top: r.top, bottom: r.bottom, height: r.height } : null; })(),
    inputBox: (() => { const r = input?.getBoundingClientRect(); const style = input ? getComputedStyle(input) : null; return r ? { left: r.left, right: r.right, width: r.width, height: r.height, paddingLeft: style.paddingLeft, paddingRight: style.paddingRight, background: style.backgroundColor, borderRadius: style.borderRadius } : null; })(),
    clearBox: (() => { const r = clear && !clear.hidden ? clear.getBoundingClientRect() : null; const style = clear ? getComputedStyle(clear) : null; return r ? { left: r.left, right: r.right, width: r.width, height: r.height, backgroundColor: style.backgroundColor, borderWidth: style.borderTopWidth, borderStyle: style.borderTopStyle } : null; })(),
    rows: [...mount.querySelectorAll(".nxa-session-row")].map(row => ({
      id: row.dataset.sessionId,
      title: row.querySelector(".nxa-session-title")?.textContent || "",
      active: row.querySelector(".nxa-session-open")?.getAttribute("aria-current") === "true",
    })),
    activeCount: mount.querySelectorAll('.nxa-session-row .nxa-session-open[aria-current="true"]').length,
    messages: [...mount.querySelectorAll(".nxa-msg")].map(el => el.textContent),
    emptyText: mount.querySelector(".nxa-empty")?.textContent || "",
    draftHint: Boolean(mount.querySelector(".nxa-session-draft-hint")),
    calls: JSON.parse(JSON.stringify(window.__calls)),
    newCalls: window.__newCalls,
  };
};
window.__clickNew = () => mount.querySelector('[data-action="new-session"]').click();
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
  await page.waitForSelector('#mount .nxa-session-row[data-session-id="s1"]', { timeout: 3000 });
  const failures = [];
  const initial = await page.evaluate(() => window.__inspect());
  if (!initial.searchPresent || !initial.searchInSidebar) failures.push(`search bar missing from sidebar: ${JSON.stringify(initial)}`);
  if (!initial.searchOutsideScrollingList || !initial.searchBeforeBody || !initial.searchInCollapsibleContent) failures.push(`search bar not fixed above list inside collapsible content: ${JSON.stringify(initial)}`);
  if (initial.placeholder !== "Search sessions…" || initial.ariaLabel !== "Search sessions") failures.push(`search labels wrong: ${JSON.stringify(initial)}`);
  if (!initial.clearHidden) failures.push("clear button should be hidden initially");
  if (!initial.icon || !initial.inputBox) failures.push(`search icon/input missing: ${JSON.stringify(initial)}`);
  else {
    if (initial.icon.left < initial.inputBox.left - 0.5 || initial.icon.right > initial.inputBox.right + 0.5) failures.push(`search icon not inside input field: ${JSON.stringify({ icon: initial.icon, input: initial.inputBox })}`);
    if (initial.icon.top < initial.inputBox.top - 0.5 || initial.icon.bottom > initial.inputBox.bottom + 0.5) failures.push(`search icon not vertically inside input field: ${JSON.stringify({ icon: initial.icon, input: initial.inputBox })}`);
    const textLeft = initial.inputBox.left + 1 + parseFloat(initial.inputBox.paddingLeft || "0");
    if (initial.icon.right > textLeft - 1) failures.push(`search icon overlaps input text area: ${JSON.stringify({ iconRight: initial.icon.right, textLeft })}`);
  }
  if (parseFloat(initial.inputBox?.paddingLeft || "0") < 24) failures.push(`search input left padding too small for icon: ${initial.inputBox?.paddingLeft}`);
  if (initial.inputBox?.background !== "rgb(15, 22, 32)" || initial.inputBox?.borderRadius !== "4px" || Math.abs((initial.inputBox?.height || 0) - 28) > 1) failures.push(`search input core rule override failed: ${JSON.stringify(initial.inputBox)}`);
  if (parseFloat(initial.inputBox?.paddingRight || "0") < 32) failures.push(`search input right padding too small for overlay clear button: ${initial.inputBox?.paddingRight}`);
  if (initial.calls[0]?.limit !== 30 || initial.calls[0]?.offset !== 0) failures.push(`initial sessions request not paginated: ${JSON.stringify(initial.calls[0])}`);
  if (initial.activeCount !== 1 || initial.rows.find(r => r.id === "s1")?.active !== true) failures.push(`initial active session wrong: ${JSON.stringify(initial.rows)}`);
  if (!initial.messages.some(text => text.includes("Message de s1"))) failures.push("initial session messages missing");
  const input = page.locator("#mount .nxa-session-search-input");
  // 1. Search by title (debounced server request), active content preserved.
  await input.fill("alpha");
  await page.waitForFunction(() => window.__calls.some(c => c.q === "alpha"), null, { timeout: 2000 });
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 2, null, { timeout: 2000 });
  const byTitle = await page.evaluate(() => window.__inspect());
  if (JSON.stringify(byTitle.rows.map(r => r.title).sort()) !== JSON.stringify(["Alpha session", "Gamma alpha"])) failures.push(`title search results wrong: ${JSON.stringify(byTitle.rows)}`);
  if (!byTitle.calls.some(c => c.q === "alpha" && c.limit === 30 && c.offset === 0)) failures.push(`search request missing q/limit/offset: ${JSON.stringify(byTitle.calls)}`);
  if (byTitle.clearHidden) failures.push("clear button should be visible with query");
  if (Math.abs((byTitle.inputBox?.width || 0) - (initial.inputBox?.width || 0)) > 1) failures.push(`search input shrinks when clear appears: ${JSON.stringify({ initial: initial.inputBox, withClear: byTitle.inputBox })}`);
  if (!byTitle.clearBox || !byTitle.inputBox || byTitle.clearBox.left < byTitle.inputBox.left || byTitle.clearBox.right > byTitle.inputBox.right) failures.push(`clear button not overlaid inside input: ${JSON.stringify({ input: byTitle.inputBox, clear: byTitle.clearBox })}`);
  if (byTitle.clearBox && (byTitle.clearBox.backgroundColor !== "rgba(0, 0, 0, 0)" || byTitle.clearBox.borderWidth !== "0px" || byTitle.clearBox.borderStyle !== "none")) failures.push(`clear button has background/border: ${JSON.stringify(byTitle.clearBox)}`);
  if (byTitle.clearBox && (Math.abs(byTitle.clearBox.width - 18) > 0.5 || Math.abs(byTitle.clearBox.height - 18) > 0.5)) failures.push(`clear button click zone not square 18 despite core button min-height: ${JSON.stringify(byTitle.clearBox)}`);
  const textSafeRight = (byTitle.inputBox?.right || 0) - parseFloat(byTitle.inputBox?.paddingRight || "0") - 1;
  if (byTitle.clearBox && textSafeRight > byTitle.clearBox.left + 0.5) failures.push(`input text padding-right does not clear overlay button: ${JSON.stringify({ textSafeRight, clearLeft: byTitle.clearBox.left })}`);
  if (byTitle.icon.right > byTitle.inputBox.left + 1 + parseFloat(byTitle.inputBox.paddingLeft || "0") - 1) failures.push(`icon overlaps text area with query: ${JSON.stringify({ icon: byTitle.icon, input: byTitle.inputBox })}`);
  if (!byTitle.messages.some(text => text.includes("Message de s1"))) failures.push(`active session content lost during search: ${JSON.stringify(byTitle.messages)}`);
  if (byTitle.activeCount !== 1 || byTitle.rows.find(row => row.id === "s1")?.active !== true) failures.push(`filtered page changed active session: ${JSON.stringify(byTitle.rows)}`);
  // 2. Provider/model search + preview search + no result.
  await input.fill("basalt");
  await page.waitForFunction(() => [...document.querySelectorAll("#mount .nxa-session-title")].map(el => el.textContent).join("|") === "Beta session", null, { timeout: 2000 });
  const absentActive = await page.evaluate(() => window.__inspect());
  if (absentActive.activeCount !== 0 || !absentActive.messages.some(text => text.includes("Message de s1"))) failures.push(`active session not preserved when filtered out of page: ${JSON.stringify({ active: absentActive.activeCount, messages: absentActive.messages })}`);
  await input.fill("paysage");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 1 && document.querySelector("#mount .nxa-session-title")?.textContent === "Gamma alpha", null, { timeout: 2000 });
  await input.fill("zzz-absent");
  await page.waitForFunction(() => document.querySelector("#mount .nxa-empty")?.textContent === "No matching sessions.", null, { timeout: 2000 });
  const noMatch = await page.evaluate(() => window.__inspect());
  if (noMatch.rows.length !== 0 || noMatch.emptyText !== "No matching sessions.") failures.push(`no-match state wrong: ${JSON.stringify(noMatch)}`);
  // 3. Clear button resets list and hides itself.
  await page.locator("#mount .nxa-session-search-clear").click();
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 4, null, { timeout: 2000 });
  const cleared = await page.evaluate(() => window.__inspect());
  if (cleared.value !== "" || !cleared.clearHidden) failures.push(`clear search failed: ${JSON.stringify({ value: cleared.value, hidden: cleared.clearHidden })}`);
  if (!cleared.calls.some(c => c.q === "" && c.offset === 0)) failures.push(`clear did not refetch full list: ${JSON.stringify(cleared.calls)}`);
  // 4. Escape clears query and restores full list.
  await input.fill("alpha");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 2, null, { timeout: 2000 });
  await input.focus();
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 4, null, { timeout: 2000 });
  const escaped = await page.evaluate(() => window.__inspect());
  if (escaped.value !== "" || !escaped.clearHidden) failures.push(`Escape did not clear search: ${JSON.stringify({ value: escaped.value, hidden: escaped.clearHidden })}`);
  // 5. Stale response ignored: slow request must not overwrite later "beta".
  await input.fill("slow");
  await page.waitForTimeout(260);
  await input.fill("beta");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 1 && document.querySelector("#mount .nxa-session-title")?.textContent === "Beta session", null, { timeout: 2000 });
  await page.waitForTimeout(500);
  const afterStale = await page.evaluate(() => window.__inspect());
  if (afterStale.rows.length !== 1 || afterStale.rows[0].title !== "Beta session") failures.push(`stale response overwrote current search: ${JSON.stringify(afterStale.rows)}`);
  if (!afterStale.calls.some(c => c.q === "slow") || !afterStale.calls.some(c => c.q === "beta")) failures.push(`sequence guard test requests missing: ${JSON.stringify(afterStale.calls)}`);
  // 6. Clear, then draft preserved across search.
  await page.locator("#mount .nxa-session-search-clear").click();
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 4, null, { timeout: 2000 });
  await page.evaluate(() => window.__clickNew());
  await page.waitForSelector("#mount .nxa-session-draft-hint", { timeout: 1000 });
  await input.fill("beta");
  await page.waitForFunction(() => document.querySelectorAll("#mount .nxa-session-row").length === 1, null, { timeout: 2000 });
  const draftSearch = await page.evaluate(() => window.__inspect());
  if (!draftSearch.draftHint || draftSearch.rows.length !== 1 || draftSearch.activeCount !== 0) failures.push(`draft/search state wrong: ${JSON.stringify(draftSearch)}`);
  if (draftSearch.newCalls !== 0) failures.push("search created a session");
  // 7. Search bar hidden when sidebar collapsed.
  await page.locator("#mount .nxa-sidebar-toggle").click();
  await page.waitForTimeout(260);
  const collapsed = await page.evaluate(() => window.__inspect());
  if (collapsed.searchVisible || collapsed.contentVisible) failures.push(`search bar visible in collapsed sidebar: ${JSON.stringify({ visible: collapsed.searchVisible, contentVisible: collapsed.contentVisible })}`);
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
