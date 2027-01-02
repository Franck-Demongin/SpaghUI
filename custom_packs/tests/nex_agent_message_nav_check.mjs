// Headless check (PRD-034): vertical message navigation rail, anchors,
// first/prev/next/last, sticky auto-scroll pause/reactivation and geometry.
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
const indexSource = fs.readFileSync(path.join(root, "nex_agent", "index.js"), "utf8");
const packCss = fs.readFileSync(path.join(root, "assets", "nex-ui.css"), "utf8");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><style>
button, select, textarea, input[type=number], input[type=text], input[type=search] {
  color:inherit; background:#293344; border:1px solid #485970; border-radius:5px; min-height:32px; padding:4px 9px;
}
button:hover { background:#364458; }
* { box-sizing:border-box; }
${packCss}
</style></head><body style="margin:0;background:#141c27">
<div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
const longText = label => label + " " + "contenu de test pour rendre la conversation scrollable. ".repeat(18);
const makeMessages = () => {
  const messages = [];
  for (let i = 1; i <= 6; i += 1) {
    messages.push({ role: "user", content: longText("Question " + i), attachments: [] });
    messages.push({ role: "assistant", content: longText("Réponse " + i), attachments: [] });
  }
  return messages;
};
let record = { id: "s1", atelier: "chat", title: "Longue conversation", provider: "ollama", model: "m", thinking: "", prompt_profile: "text", entries: [], messages: makeMessages(), compactions: [], resources: [] };
const shortRecord = { id: "s2", atelier: "chat", title: "Courte", provider: "ollama", model: "m", thinking: "", prompt_profile: "text", entries: [], messages: [{ role: "user", content: "Court", attachments: [] }], compactions: [], resources: [] };
const sessions = [
  { id: "s1", atelier: "chat", title: "Longue conversation", provider: "ollama", model: "m", updated_at: Date.now() / 1000, message_count: 12, preview: "" },
  { id: "s2", atelier: "chat", title: "Courte", provider: "ollama", model: "m", updated_at: Date.now() / 1000 - 60, message_count: 1, preview: "" },
];
let streamPhase = "idle";
let streamCount = 0;
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const parsed = new URL(u, "http://local");
  const body = options.body ? JSON.parse(options.body) : {};
  if (parsed.pathname.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/sessions")) return json({ sessions, total: sessions.length, has_more: false });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session")) {
    const id = parsed.searchParams.get("id");
    return json(id === "s2" ? shortRecord : record);
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session/config")) return json(record);
  if (parsed.pathname.endsWith("/api/nex_agent/chat/chat")) {
    streamPhase = "running";
    streamCount = 0;
    return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running" });
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/poll")) {
    if (streamPhase === "running") {
      streamCount += 1;
      const content = "Réponse en cours " + "x".repeat(streamCount * 500);
      return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running", phase: "generating", content, reasoning: "", segments: [{ type: "content", text: content }], tool_events: [] });
    }
    return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "completed", phase: "done", content: "Terminé", segments: [{ type: "content", text: "Terminé" }], tool_events: [] });
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/stop")) return json({ turn_id: "t1", status: "stopped" });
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
window.__inspect = () => {
  const scroller = mount.querySelector(".nxa-atelier-messages");
  const wrap = mount.querySelector(".nxa-msgs-wrap");
  const nav = mount.querySelector(".nxa-msg-nav");
  const buttons = [...mount.querySelectorAll(".nxa-msg-nav-btn")];
  const discs = [...mount.querySelectorAll(".nxa-msg-nav-disc")];
  const center = mount.querySelector(".nxa-msg-nav-center");
  const centerDot = mount.querySelector(".nxa-msg-nav-center-dot");
  const navStyle = nav ? getComputedStyle(nav) : null;
  const anchors = [...mount.querySelectorAll(".nxa-user-turn")];
  const jump = mount.querySelector(".nxa-jump-bottom");
  const rect = el => { const r = el?.getBoundingClientRect(); return r ? { top:r.top, bottom:r.bottom, left:r.left, right:r.right, width:r.width, height:r.height } : null; };
  return {
    scrollTop: scroller?.scrollTop || 0,
    scrollHeight: scroller?.scrollHeight || 0,
    clientHeight: scroller?.clientHeight || 0,
    anchorCount: anchors.length,
    assistantCount: mount.querySelectorAll(".nxa-msg.assistant").length,
    railHidden: nav?.hidden ?? true,
    railAriaHidden: nav?.getAttribute("aria-hidden") || "",
    rail: rect(nav),
    wrap: rect(wrap),
    firstUserTurn: rect(anchors[0]),
    firstUserCard: rect(anchors[0]?.querySelector(".nxa-msg.user")),
    firstAssistantCard: rect(mount.querySelector(".nxa-msg.assistant")),
    userTurnMarginRight: anchors[0] ? getComputedStyle(anchors[0]).marginRight : "",
    userCardPaddingRight: anchors[0]?.querySelector(".nxa-msg.user")
      ? getComputedStyle(anchors[0].querySelector(".nxa-msg.user")).paddingRight : "",
    assistantPaddingRight: mount.querySelector(".nxa-msg.assistant")
      ? getComputedStyle(mount.querySelector(".nxa-msg.assistant")).paddingRight : "",
    userCardScroll: (() => {
      const card = anchors[0]?.querySelector(".nxa-msg.user");
      return card ? {
        clientHeight: card.clientHeight,
        scrollHeight: card.scrollHeight,
        overflowY: getComputedStyle(card).overflowY,
      } : null;
    })(),
    jumpHidden: jump?.hidden ?? true,
    jump: rect(jump),
    buttons: buttons.map(b => ({ action: b.dataset.action, disabled: b.disabled, ariaDisabled: b.getAttribute("aria-disabled"), title: b.title, aria: b.getAttribute("aria-label"), rect: rect(b) })),
    discs: discs.map(rect),
    center: rect(center),
    centerDot: rect(centerDot),
    centerTag: center?.tagName || "",
    centerAriaHidden: center?.getAttribute("aria-hidden") || "",
    centerDotBackground: centerDot ? getComputedStyle(centerDot).backgroundColor : "",
    centerDotOpacity: centerDot ? getComputedStyle(centerDot).opacity : "",
    navBackground: navStyle?.backgroundColor || "",
    navBorder: navStyle?.borderTopWidth || "",
    opacity: nav ? getComputedStyle(nav).opacity : "",
    status: mount.querySelector(".nxa-atelier-status")?.textContent || "",
    activeSession: chat.getSession()?.id || "",
  };
};
window.__clickNav = action => mount.querySelector('.nxa-msg-nav-btn[data-action="' + action + '"]').click();
window.__scrollTo = top => {
  const scroller = mount.querySelector(".nxa-atelier-messages");
  scroller.scrollTop = top;
  scroller.dispatchEvent(new Event("scroll"));
};
window.__scrollBottom = () => {
  const scroller = mount.querySelector(".nxa-atelier-messages");
  scroller.scrollTop = scroller.scrollHeight - scroller.clientHeight;
  scroller.dispatchEvent(new Event("scroll"));
};
window.__jumpBottom = () => mount.querySelector(".nxa-jump-bottom").click();
window.__finishStream = () => { streamPhase = "completed"; };
window.__send = text => {
  const input = mount.querySelector(".nxa-atelier-input");
  input.value = text;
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
  const page = await browser.newPage({ viewport: { width: 1100, height: 760 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  await page.waitForFunction(() => {
    const info = window.__inspect();
    return info.anchorCount >= 6 && info.scrollHeight > info.clientHeight + 10;
  }, null, { timeout: 4000 });
  const failures = [];
  const initial = await page.evaluate(() => window.__inspect());
  if (initial.railHidden || initial.railAriaHidden !== "false") failures.push(`rail should be visible on long conversation: ${JSON.stringify(initial)}`);
  if (initial.anchorCount !== 6) failures.push(`expected 6 user-message anchors, got ${initial.anchorCount}`);
  if (initial.assistantCount !== 6) failures.push(`expected 6 assistant replies rendered below user turns, got ${initial.assistantCount}`);
  if (initial.buttons.length !== 4 || JSON.stringify(initial.buttons.map(b => b.action)) !== JSON.stringify(["first", "prev", "next", "last"])) failures.push(`rail buttons wrong: ${JSON.stringify(initial.buttons)}`);
  for (const button of initial.buttons) {
    if (button.title === "" || button.aria === "") failures.push(`button tooltip/aria missing: ${JSON.stringify(button)}`);
    if (!button.rect || Math.abs(button.rect.width - 24) > 1 || Math.abs(button.rect.height - 24) > 1) failures.push(`nav button not square 24px: ${JSON.stringify(button)}`);
  }
  const xs = initial.buttons.map(b => b.rect.left);
  if (!xs.every(x => Math.abs(x - xs[0]) <= 1)) failures.push(`nav buttons not vertically aligned: ${JSON.stringify(xs)}`);
  if (!(initial.buttons[0].rect.top < initial.buttons[1].rect.top && initial.buttons[1].rect.top < initial.buttons[2].rect.top && initial.buttons[2].rect.top < initial.buttons[3].rect.top)) failures.push(`nav buttons not stacked vertically: ${JSON.stringify(initial.buttons.map(b => b.rect.top))}`);
  if (!initial.rail || initial.rail.right > initial.wrap.right + 1) failures.push(`rail overflows messages wrap: ${JSON.stringify({ rail: initial.rail, wrap: initial.wrap })}`);
  if (initial.userTurnMarginRight !== "22px") failures.push(`user turn should reserve external rail offset: ${initial.userTurnMarginRight}`);
  if (!initial.firstUserCard || !initial.rail || initial.firstUserCard.right > initial.rail.left - 2) failures.push(`user card overlaps nav rail: ${JSON.stringify({ card: initial.firstUserCard, rail: initial.rail })}`);
  if (initial.userCardPaddingRight !== "10px") failures.push(`user card text padding should be standard 10px: ${initial.userCardPaddingRight}`);
  if (initial.assistantPaddingRight !== "10px") failures.push(`assistant card padding should be standard 10px: ${initial.assistantPaddingRight}`);
  if (!initial.userCardScroll || initial.userCardScroll.overflowY !== "auto" || initial.userCardScroll.scrollHeight <= initial.userCardScroll.clientHeight) failures.push(`long user card should cap height with internal auto scroll: ${JSON.stringify(initial.userCardScroll)}`);
  const firstButton = initial.buttons.find(b => b.action === "first");
  const prevButton = initial.buttons.find(b => b.action === "prev");
  const nextButton = initial.buttons.find(b => b.action === "next");
  const lastButton = initial.buttons.find(b => b.action === "last");
  if (initial.discs.length !== 2) failures.push(`expected 2 navigation discs (prev/next), got ${initial.discs.length}`);
  for (const disc of initial.discs) {
    if (!disc || disc.width <= 0 || disc.width > 10 || Math.abs(disc.width - disc.height) > 0.5) failures.push(`nav disc should be a small round dot: ${JSON.stringify(disc)}`);
  }
  if (!initial.centerDot || initial.centerDot.width <= initial.discs[0].width || Math.abs(initial.centerDot.width - initial.centerDot.height) > 0.5) failures.push(`center decorative dot should be larger than discs: ${JSON.stringify({ centerDot: initial.centerDot, discs: initial.discs })}`);
  if (initial.centerTag === "BUTTON" || initial.centerAriaHidden !== "true") failures.push(`center dot must be purely decorative: ${JSON.stringify({ tag: initial.centerTag, ariaHidden: initial.centerAriaHidden })}`);
  if (!(firstButton.rect.top < prevButton.rect.top && prevButton.rect.top < initial.center.top && initial.center.top < nextButton.rect.top && nextButton.rect.top < lastButton.rect.top)) failures.push(`rail visual order not symmetric: ${JSON.stringify({ first: firstButton.rect.top, prev: prevButton.rect.top, center: initial.center.top, next: nextButton.rect.top, last: lastButton.rect.top })}`);
  if (initial.navBackground !== "rgba(0, 0, 0, 0)" && initial.navBackground !== "transparent") failures.push(`rail should have no background: ${initial.navBackground}`);
  if (parseFloat(initial.navBorder) !== 0) failures.push(`rail should have no border: ${initial.navBorder}`);
  const dotRgb = (initial.centerDotBackground.match(/\d+/g) || []).map(Number);
  if (!(dotRgb.length >= 3 && dotRgb[1] > dotRgb[0] && dotRgb[1] > dotRgb[2])) failures.push(`center dot should use green accent: ${initial.centerDotBackground}`);
  if (!(parseFloat(initial.centerDotOpacity) > 0 && parseFloat(initial.centerDotOpacity) < 1)) failures.push(`center dot should stay discreet: ${initial.centerDotOpacity}`);
  if (parseFloat(initial.opacity) > 0.6) failures.push(`rail not discreet at rest: ${initial.opacity}`);
  // Hover only changes icon color: no background/border from core button:hover.
  await page.locator('.nxa-msg-nav-btn[data-action="prev"]').hover();
  await page.waitForTimeout(80);
  const hovered = await page.evaluate(() => {
    const button = document.querySelector('.nxa-msg-nav-btn[data-action="prev"]');
    const style = getComputedStyle(button);
    return { background: style.backgroundColor, color: style.color };
  });
  if (hovered.background !== "rgba(0, 0, 0, 0)" && hovered.background !== "transparent") failures.push(`nav hover should not show a background: ${JSON.stringify(hovered)}`);
  if (hovered.color !== "rgb(226, 232, 242)") failures.push(`nav hover should brighten icon color: ${JSON.stringify(hovered)}`);
  await page.mouse.move(0, 0);
  // At load/bottom: sticky active, last disabled.
  if (!initial.jumpHidden) failures.push("jump-bottom badge should be hidden at bottom");
  if (!initial.buttons.find(b => b.action === "last")?.disabled) failures.push("last button should be disabled at bottom");
  // First message -> top, sticky paused; badge stays hidden outside generation.
  await page.evaluate(() => window.__clickNav("first"));
  await page.waitForFunction(() => {
    const info = window.__inspect();
    return info.scrollTop <= 12 && info.buttons.find(b => b.action === "first")?.disabled === true;
  }, null, { timeout: 2500 });
  const first = await page.evaluate(() => window.__inspect());
  if (!first.jumpHidden) failures.push(`jump banner should stay hidden during history navigation: ${JSON.stringify(first)}`);
  if (!first.buttons.find(b => b.action === "prev")?.disabled) failures.push(`prev should be disabled at first: ${JSON.stringify(first.buttons)}`);
  if (!first.buttons.find(b => b.action === "first")?.disabled) failures.push(`first should be disabled at first: ${JSON.stringify(first.buttons)}`);
  if (first.buttons.find(b => b.action === "next")?.disabled) failures.push(`next should be enabled at first: ${JSON.stringify(first.buttons)}`);
  // Next message -> advances to next user message top minus margin.
  await page.evaluate(() => window.__clickNav("next"));
  await page.waitForFunction(() => {
    const info = window.__inspect();
    return info.scrollTop > 20 && info.buttons.find(b => b.action === "prev")?.disabled === false;
  }, null, { timeout: 2500 });
  const next = await page.evaluate(() => window.__inspect());
  if (next.scrollTop <= 20) failures.push(`next navigation wrong: ${JSON.stringify(next)}`);
  if (!next.jumpHidden) failures.push(`jump banner should stay hidden during history navigation (next): ${JSON.stringify(next)}`);
  if (next.buttons.find(b => b.action === "prev")?.disabled) failures.push("prev should be enabled after next");
  // Prev message -> back to top.
  await page.evaluate(() => window.__clickNav("prev"));
  await page.waitForFunction(() => {
    const info = window.__inspect();
    return info.scrollTop <= 12 && info.buttons.find(b => b.action === "prev")?.disabled === true;
  }, null, { timeout: 2500 });
  const prev = await page.evaluate(() => window.__inspect());
  if (prev.scrollTop > 12) failures.push(`prev navigation failed: ${prev.scrollTop}`);
  // Manual scroll to bottom re-enables sticky (jump badge hidden).
  await page.evaluate(() => window.__scrollBottom());
  await page.waitForTimeout(80);
  const manualBottom = await page.evaluate(() => window.__inspect());
  if (!manualBottom.jumpHidden) failures.push(`manual scroll to bottom did not re-enable sticky: ${JSON.stringify(manualBottom)}`);
  // Scroll to top, click last -> bottom + sticky; streaming must keep following bottom.
  await page.evaluate(() => window.__clickNav("first"));
  await page.waitForFunction(() => window.__inspect().scrollTop <= 12, null, { timeout: 2500 });
  await page.evaluate(() => window.__clickNav("last"));
  await page.waitForFunction(() => {
    const info = window.__inspect();
    const distance = info.scrollHeight - info.scrollTop - info.clientHeight;
    return info.jumpHidden && distance <= 2;
  }, null, { timeout: 2500 });
  const last = await page.evaluate(() => window.__inspect());
  if (!last.jumpHidden) failures.push(`last navigation should re-enable sticky: ${JSON.stringify(last)}`);
  await page.evaluate(() => window.__send("Question pendant stream"));
  await page.waitForFunction(() => window.__inspect().anchorCount >= 7, null, { timeout: 3000 });
  await page.waitForTimeout(600);
  const streaming = await page.evaluate(() => window.__inspect());
  const streamDistance = streaming.scrollHeight - streaming.scrollTop - streaming.clientHeight;
  if (streamDistance > 4) failures.push(`auto-scroll did not follow streaming after last: ${JSON.stringify({ distance: streamDistance, scrollTop: streaming.scrollTop, scrollHeight: streaming.scrollHeight, clientHeight: streaming.clientHeight })}`);
  if (!streaming.jumpHidden) failures.push("jump badge should stay hidden while sticky follows stream");
  // Hidden pane during streaming (tab switch/modal reopen): returning snaps to bottom.
  await page.evaluate(() => { mount.style.display = "none"; });
  await page.waitForTimeout(800);
  await page.evaluate(() => { mount.style.display = "flex"; });
  await page.waitForTimeout(400);
  const resumed = await page.evaluate(() => window.__inspect());
  const resumedDistance = resumed.scrollHeight - resumed.scrollTop - resumed.clientHeight;
  if (resumedDistance > 4) failures.push(`returning to hidden streaming chat lost bottom: ${JSON.stringify({ distance: resumedDistance, scrollTop: resumed.scrollTop, scrollHeight: resumed.scrollHeight, clientHeight: resumed.clientHeight })}`);
  if (!resumed.jumpHidden) failures.push("jump badge should stay hidden after returning to streaming chat");
  // Pause during streaming: badge appears to rejoin and follow the active reply.
  await page.evaluate(() => window.__scrollTo(10));
  await page.waitForTimeout(150);
  const pausedStream = await page.evaluate(() => window.__inspect());
  if (pausedStream.jumpHidden) failures.push(`jump badge should appear when paused during streaming: ${JSON.stringify(pausedStream)}`);
  await page.evaluate(() => window.__jumpBottom());
  await page.waitForTimeout(350);
  const rejoined = await page.evaluate(() => window.__inspect());
  const rejoinedDistance = rejoined.scrollHeight - rejoined.scrollTop - rejoined.clientHeight;
  if (rejoinedDistance > 4) failures.push(`jump badge during stream did not follow bottom: ${JSON.stringify({ distance: rejoinedDistance, scrollTop: rejoined.scrollTop, scrollHeight: rejoined.scrollHeight, clientHeight: rejoined.clientHeight })}`);
  if (!rejoined.jumpHidden) failures.push("jump badge should hide again while following the stream");
  // Pause, finish the stream: badge must hide once generation is done (rail takes over).
  await page.evaluate(() => window.__scrollTo(10));
  await page.waitForTimeout(120);
  await page.evaluate(() => window.__finishStream());
  await page.waitForFunction(() => window.__inspect().status === "Done.", null, { timeout: 3000 });
  const donePaused = await page.evaluate(() => window.__inspect());
  if (!donePaused.jumpHidden) failures.push(`jump badge must hide when generation completes: ${JSON.stringify(donePaused)}`);
  // Short conversation -> rail hidden.
  await page.evaluate(() => document.querySelector('.nxa-session-row[data-session-id="s2"] .nxa-session-open').click());
  await page.waitForFunction(() => window.__inspect().activeSession === "s2" && window.__inspect().anchorCount === 1, null, { timeout: 3000 });
  const short = await page.evaluate(() => window.__inspect());
  if (!short.railHidden || short.railAriaHidden !== "true" || (short.rail && short.rail.width > 0) || short.buttons.some(b => !b.disabled)) failures.push(`rail should hide for short conversation: ${JSON.stringify(short)}`);
  if (failures.length) { console.error("MESSAGE NAV FAILURES:\\n- " + failures.join("\\n- ")); process.exitCode = 1; }
  else console.log("Message nav check OK", JSON.stringify({ anchors: initial.anchorCount, railButtons: 4, streamingDistance: streamDistance }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
