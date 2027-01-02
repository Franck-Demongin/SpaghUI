// Headless check (PRD-044 T02): Chat composer card with badges above the field,
// circular attach button centered on the badge row, single mixed picker, quota,
// shared attachment viewer and upload rules. Loads the host stylesheet too so the
// real button min-height/padding cascade is exercised.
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
const hostCss = fs.readFileSync(path.resolve(root, "..", "..", "..", "spaghui_app", "web", "style.css"), "utf8");
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=", "base64");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/host.css"><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"></head>
<body style="margin:0;background:#141c27"><div id="mount" style="height:700px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
window.__calls = { assets: [], files: [], chat: [] };
window.__notices = [];
window.__vision = true;
let session = null;
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  if (u.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (u.includes("/api/nex_agent/chat/sessions")) return json({ sessions: [], total: 0, has_more: false });
  if (u.endsWith("/api/nex_agent/chat/session/new")) {
    session = { id: "s1", atelier: "chat", title: "Test", provider: "ollama", model: "m", messages: [], entries: [], compactions: [], resources: [] };
    return json(session);
  }
  if (u.includes("/api/nex_agent/chat/session?id=")) return json(session || { id: "s1", atelier: "chat", messages: [], entries: [], compactions: [], resources: [] });
  if (u.endsWith("/api/nex_agent/chat/chat")) {
    window.__calls.chat.push(JSON.parse(options.body || "{}"));
    return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "running" });
  }
  if (u.includes("/api/nex_agent/chat/poll")) {
    if (session) {
      session.messages = [
        { role: "user", content: "Question", attachments: [] },
        { role: "assistant", content: "Réponse", attachments: [] },
      ];
    }
    return json({ turn_id: "t1", session_id: "s1", atelier: "chat", status: "completed", content: "Réponse", segments: [{ type: "content", text: "Réponse" }] });
  }
  if (u.endsWith("/api/nex_agent/chat/stop")) return json({ turn_id: "t1", status: "stopping" });
  if (u.includes("/api/nex_agent/attachment?")) return json({ content: "# Notes\\nContenu du document." });
  if (u.endsWith("/api/assets")) {
    const n = window.__calls.assets.length + 1;
    window.__calls.assets.push({ method: options.method, contentType: options.headers?.["Content-Type"] || "", size: options.body?.size || 0 });
    return json({ asset: String(n).padStart(64, "a"), width: 64, height: 48 }, 201);
  }
  if (u.endsWith("/api/files")) {
    const n = window.__calls.files.length + 1;
    window.__calls.files.push({
      method: options.method,
      contentType: options.headers?.["Content-Type"] || "",
      name: options.headers?.["X-File-Name"] || "",
      size: options.body?.size || 0,
    });
    return json({ key: String(n).padStart(64, "b") + ".txt" }, 201);
  }
  return json({});
};
const mount = document.getElementById("mount");
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m", thinking: "", local: false, vision: window.__vision }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: (level, text) => window.__notices.push({ level, text }) },
});
window.__chat = chat;
window.__resetCalls = () => {
  window.__calls.assets = [];
  window.__calls.files = [];
  window.__calls.chat = [];
  window.__notices = [];
};
window.__setVision = value => { window.__vision = Boolean(value); };
window.__clearBadges = () => {
  let guard = 0;
  while (mount.querySelector(".nxa-attachment-remove") && guard < 10) {
    mount.querySelector(".nxa-attachment-remove").click();
    guard += 1;
  }
};
window.__send = text => {
  const input = mount.querySelector(".nxa-atelier-input");
  input.value = text;
  input.dispatchEvent(new Event("input", { bubbles: true }));
  mount.querySelector(".nxa-atelier-action").click();
};
const rect = el => {
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height };
};
window.__metrics = () => {
  const compose = mount.querySelector(".nxa-compose");
  const card = mount.querySelector(".nxa-compose-main");
  const field = mount.querySelector(".nxa-composer-field");
  const button = mount.querySelector(".nxa-composer-attach");
  const input = mount.querySelector(".nxa-atelier-input");
  const badges = mount.querySelector(".nxa-atelier-attachments");
  const count = mount.querySelector(".nxa-chat-attachments-count");
  const action = mount.querySelector(".nxa-atelier-action");
  const chips = [...mount.querySelectorAll(".nxa-attachment")];
  return {
    compose: rect(compose),
    card: rect(card),
    field: rect(field),
    button: rect(button),
    input: rect(input),
    badges: rect(badges),
    action: rect(action),
    buttonCount: mount.querySelectorAll(".nxa-composer-attach").length,
    oldButtons: mount.querySelectorAll(".nxa-chat-add-image, .nxa-chat-add-text, .nxa-add-image").length,
    fileInputCount: mount.querySelectorAll('input[type="file"]').length,
    fileInputClass: mount.querySelector('input[type="file"]')?.className || "",
    accept: mount.querySelector('input[type="file"]')?.accept || "",
    multiple: Boolean(mount.querySelector('input[type="file"]')?.multiple),
    inputPaddingLeft: input ? getComputedStyle(input).paddingLeft : "",
    buttonRadius: button ? getComputedStyle(button).borderRadius : "",
    cardBorderWidth: card ? getComputedStyle(card).borderTopWidth : "",
    badgesDisplay: badges ? getComputedStyle(badges).display : "",
    previewButtons: mount.querySelectorAll(".nxa-attachment-open").length,
    badgeLabels: chips.map(chip => chip.querySelector(".nxa-attachment-name")?.textContent || ""),
    badgeRects: chips.map(chip => rect(chip)),
    badgeImages: chips.map(chip => Boolean(chip.querySelector("img"))),
    countText: count?.textContent || "",
    status: mount.querySelector(".nxa-atelier-status")?.textContent || "",
    calls: JSON.parse(JSON.stringify(window.__calls)),
    notices: JSON.parse(JSON.stringify(window.__notices)),
    fileInputDisabled: mount.querySelector('input[type="file"]')?.disabled || false,
    attachDisabled: button?.disabled || false,
    attachTitle: button?.title || "",
  };
};
window.__ready = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  if (urlPath === "/" || urlPath === "/harness.html") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }); res.end(html); return;
  }
  if (urlPath === "/host.css") {
    res.writeHead(200, { "Content-Type": "text/css; charset=utf-8" }); res.end(hostCss); return;
  }
  if (urlPath.includes("/api/assets/") && (urlPath.endsWith("/preview") || urlPath.endsWith("/image"))) {
    res.writeHead(200, { "Content-Type": "image/png" }); res.end(PNG); return;
  }
  const target = path.resolve(root, "." + urlPath);
  if (!target.startsWith(root) || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
    res.writeHead(404); res.end("not found"); return;
  }
  const type = target.endsWith(".js") ? "text/javascript; charset=utf-8"
    : target.endsWith(".css") ? "text/css; charset=utf-8"
    : target.endsWith(".svg") ? "image/svg+xml" : "text/plain; charset=utf-8";
  res.writeHead(200, { "Content-Type": type });
  res.end(fs.readFileSync(target));
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
let browser;
try {
  browser = await playwright.firefox.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1200, height: 900 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const failures = [];
  const near = (a, b, tol = 1.5) => Math.abs(a - b) <= tol;

  // 1. Initial structure and geometry: single round "+" in the card, hidden
  // empty badge row above the field.
  const initial = await page.evaluate(() => window.__metrics());
  if (initial.buttonCount !== 1 || initial.oldButtons !== 0 || initial.fileInputCount !== 1) {
    failures.push(`single attach control expected: ${JSON.stringify(initial)}`);
  }
  if (!initial.fileInputClass.includes("nxa-composer-file-input") || !initial.multiple) {
    failures.push(`single file input class/multiple wrong: ${JSON.stringify(initial)}`);
  }
  for (const token of ["image/png", "image/jpeg", "image/webp", ".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".xml", ".log"]) {
    if (!initial.accept.split(",").includes(token)) failures.push(`accept missing ${token}: ${initial.accept}`);
  }
  if (!initial.button || !initial.input || !initial.card || !initial.field) failures.push("missing composer elements");
  else {
    if (!(initial.button.left >= initial.input.left && initial.button.top >= initial.input.top
      && initial.button.right <= initial.input.right && initial.button.bottom <= initial.input.bottom)) {
      failures.push(`attach button not inside input field: ${JSON.stringify({ button: initial.button, input: initial.input })}`);
    }
    if (!(initial.button.left < initial.input.left + initial.input.width * 0.25 && initial.button.top < initial.input.top + initial.input.height * 0.5)) {
      failures.push(`attach button not top-left in field: ${JSON.stringify({ button: initial.button, input: initial.input })}`);
    }
    if (near(initial.button.width, initial.button.height) === false) failures.push("attach button not square");
    if (!/50%|13px/.test(initial.buttonRadius)) failures.push(`attach button not round: ${initial.buttonRadius}`);
    const padLeft = parseFloat(initial.inputPaddingLeft) || 0;
    if (padLeft < initial.button.right - initial.input.left + 4) {
      failures.push(`textarea padding-left too small for button: ${initial.inputPaddingLeft}`);
    }
    const initialButtonCenterY = (initial.button.top + initial.button.bottom) / 2;
    if (!near(initialButtonCenterY, initial.input.top + 16, 1.5)) {
      failures.push(`attach button not aligned with first text line (empty): ${JSON.stringify({ initialButtonCenterY, expected: initial.input.top + 16 })}`);
    }
    if (!(initial.card.left <= initial.field.left + 1 && initial.card.right >= initial.field.right - 1
      && initial.card.top <= initial.field.top && initial.card.bottom >= initial.field.bottom - 1)) {
      failures.push("field not inside composer card");
    }
    if (!(initial.button.left >= initial.card.left && initial.button.top >= initial.card.top
      && initial.button.right <= initial.card.right && initial.button.bottom <= initial.card.bottom)) {
      failures.push("attach button outside composer card");
    }
    if (initial.cardBorderWidth === "0px") failures.push("composer card has no border");
    if (!(initial.action.left >= initial.card.right - 1)) failures.push("send button overlaps card");
    if (initial.badgesDisplay !== "none") failures.push(`empty badge row should be hidden: ${initial.badgesDisplay}`);
  }
  if (initial.countText !== "") failures.push(`count should be hidden/empty at 0: ${initial.countText}`);

  // 2. Mixed selection through the single picker: image + markdown + text.
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "photo.png", mimeType: "image/png", buffer: PNG },
    { name: "notes.md", mimeType: "text/markdown", buffer: Buffer.from("# Notes\n") },
    { name: "journal.txt", mimeType: "text/plain", buffer: Buffer.from("hello") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-chat-attachments-count")?.textContent === "3/4", null, { timeout: 3000 });
  const mixed = await page.evaluate(() => window.__metrics());
  if (mixed.countText !== "3/4") failures.push(`mixed count wrong: ${mixed.countText}`);
  if (JSON.stringify(mixed.badgeLabels) !== JSON.stringify(["photo.png", "notes.md", "journal.txt"])) {
    failures.push(`badge order wrong: ${JSON.stringify(mixed.badgeLabels)}`);
  }
  if (JSON.stringify(mixed.badgeImages) !== JSON.stringify([true, false, false])) {
    failures.push(`badge image thumbnails wrong: ${JSON.stringify(mixed.badgeImages)}`);
  }
  if (mixed.calls.assets.length !== 1 || mixed.calls.files.length !== 2) {
    failures.push(`mixed upload endpoints wrong: ${JSON.stringify(mixed.calls)}`);
  }
  if (mixed.calls.assets.some(call => call.method !== "POST" || !call.contentType.includes("application/octet-stream"))) {
    failures.push(`asset upload headers wrong: ${JSON.stringify(mixed.calls.assets)}`);
  }
  if (mixed.calls.files.some(call => call.method !== "POST" || !call.contentType.includes("application/octet-stream") || !call.name)) {
    failures.push(`file upload headers wrong: ${JSON.stringify(mixed.calls.files)}`);
  }
  if (!mixed.badgeRects.length || !mixed.card || !mixed.input || !mixed.badges || !mixed.button) failures.push("missing mixed geometry");
  else {
    if (!(mixed.badges.bottom <= mixed.input.top + 1)) failures.push("badges should be above the textarea");
    const initialOffset = { top: initial.button.top - initial.card.top, left: initial.button.left - initial.card.left };
    const mixedOffset = { top: mixed.button.top - mixed.card.top, left: mixed.button.left - mixed.card.left };
    if (!near(mixedOffset.top, initialOffset.top) || !near(mixedOffset.left, initialOffset.left)) {
      failures.push(`attach button moved when badges appeared: ${JSON.stringify({ initialOffset, mixedOffset })}`);
    }
    if (!(mixed.button.left >= mixed.card.left && mixed.button.top >= mixed.card.top
      && mixed.button.right <= mixed.card.right && mixed.button.bottom <= mixed.card.bottom)) {
      failures.push("attach button outside card with badges");
    }
    const padLeft = parseFloat(mixed.inputPaddingLeft) || 0;
    if (Math.abs(mixed.badgeRects[0].left - (mixed.input.left + padLeft)) > 2) {
      failures.push(`badges not aligned above input text start: ${JSON.stringify({ badgeLeft: mixed.badgeRects[0].left, textStart: mixed.input.left + padLeft })}`);
    }
    if (mixed.badgeRects[0].left < mixed.button.right + 2) failures.push("badges overlap attach button");
    const mixedButtonCenterY = (mixed.button.top + mixed.button.bottom) / 2;
    const badgeRowCenterY = mixed.badges.top + mixed.badges.height / 2;
    if (!near(mixedButtonCenterY, badgeRowCenterY, 0.75)) {
      failures.push(`attach button not centered on badge row: ${JSON.stringify({ mixedButtonCenterY, badgeRowCenterY })}`);
    }
    for (const rect of mixed.badgeRects) {
      const badgeCenterY = (rect.top + rect.bottom) / 2;
      if (!near(badgeCenterY, mixedButtonCenterY, 0.75)) {
        failures.push(`badge not vertically centered with attach button: ${JSON.stringify({ mixedButtonCenterY, badgeCenterY })}`);
      }
    }
    for (const rect of mixed.badgeRects) {
      if (!(rect.left >= mixed.card.left - 1 && rect.right <= mixed.card.right + 1
        && rect.top >= mixed.card.top - 1 && rect.bottom <= mixed.card.bottom + 1)) {
        failures.push(`badge outside composer card: ${JSON.stringify({ rect, card: mixed.card })}`);
      }
    }
    if (mixed.badgesDisplay === "none") failures.push("badge row should be visible with attachments");
  }
  if (!mixed.notices.some(n => n.level === "success" && n.text === "3 attachment(s) added.") || mixed.status !== "") failures.push(`mixed success toast/flow wrong: ${JSON.stringify({ status: mixed.status, notices: mixed.notices })}`);

  // 2b. Composer badges open the same attachment viewer as message attachments
  // (image zoom + document page + Escape/focus restore).
  if (mixed.previewButtons !== 3) failures.push(`composer preview buttons missing: ${mixed.previewButtons}`);
  await page.locator(".nxa-attachment-open").first().click();
  await page.waitForSelector(".nxa-attachment-zoom-backdrop", { timeout: 2000 });
  await page.waitForFunction(() => {
    const img = document.querySelector(".nxa-attachment-zoom-img");
    return img && img.complete && img.naturalWidth > 0;
  }, null, { timeout: 2000 });
  const viewerImage = await page.evaluate(() => ({
    dialogRole: document.querySelector(".nxa-attachment-zoom")?.getAttribute("role") || "",
    ariaModal: document.querySelector(".nxa-attachment-zoom")?.getAttribute("aria-modal") || "",
    ariaLabel: document.querySelector(".nxa-attachment-zoom")?.getAttribute("aria-label") || "",
    count: document.querySelector(".nxa-attachment-zoom-count")?.textContent || "",
    name: document.querySelector(".nxa-attachment-zoom-name")?.textContent || "",
    src: document.querySelector(".nxa-attachment-zoom-img")?.getAttribute("src") || "",
    toggle: Boolean(document.querySelector(".nxa-attachment-zoom-toggle")),
  }));
  if (viewerImage.dialogRole !== "dialog" || viewerImage.ariaModal !== "true") failures.push(`composer viewer dialog attrs wrong: ${JSON.stringify(viewerImage)}`);
  if (!viewerImage.ariaLabel.startsWith("Image preview: photo.png") || viewerImage.count !== "1 / 3" || viewerImage.name !== "photo.png") {
    failures.push(`composer image viewer header wrong: ${JSON.stringify(viewerImage)}`);
  }
  if (!viewerImage.toggle) failures.push("composer image viewer zoom toggle missing");
  if (!/^\/api\/assets\/a{63}1\/image$/.test(viewerImage.src)) failures.push(`composer image viewer src wrong: ${viewerImage.src}`);
  await page.locator('.nxa-attachment-zoom [data-action="next"]').click();
  await page.waitForSelector(".nxa-attachment-zoom-doc-page", { timeout: 2000 });
  await page.waitForFunction(() => document.querySelector(".nxa-attachment-zoom-doc-page")?.textContent.includes("# Notes"), null, { timeout: 2000 });
  const viewerDoc = await page.evaluate(() => ({
    count: document.querySelector(".nxa-attachment-zoom-count")?.textContent || "",
    name: document.querySelector(".nxa-attachment-zoom-name")?.textContent || "",
    doc: document.querySelector(".nxa-attachment-zoom-doc-page")?.textContent || "",
    toggleDisabled: Boolean(document.querySelector(".nxa-attachment-zoom-toggle")?.disabled),
    navPrevDisabled: Boolean(document.querySelector('.nxa-attachment-zoom [data-action="previous"]')?.disabled),
  }));
  if (viewerDoc.count !== "2 / 3" || viewerDoc.name !== "notes.md" || !viewerDoc.doc.includes("# Notes")) {
    failures.push(`composer doc viewer wrong: ${JSON.stringify(viewerDoc)}`);
  }
  if (!viewerDoc.toggleDisabled || viewerDoc.navPrevDisabled) failures.push(`composer doc viewer controls wrong: ${JSON.stringify(viewerDoc)}`);
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-attachment-zoom-backdrop"), null, { timeout: 2000 });
  const viewerClosed = await page.evaluate(() => ({
    focused: document.activeElement?.classList.contains("nxa-attachment-open") || false,
  }));
  if (!viewerClosed.focused) failures.push("composer viewer did not restore focus to badge");

  // 3. Remove one badge updates count and labels.
  await page.locator(".nxa-attachment-remove").first().click();
  await page.waitForFunction(() => document.querySelector(".nxa-chat-attachments-count")?.textContent === "2/4", null, { timeout: 2000 });
  const removed = await page.evaluate(() => window.__metrics());
  if (JSON.stringify(removed.badgeLabels) !== JSON.stringify(["notes.md", "journal.txt"])) {
    failures.push(`remove badge order wrong: ${JSON.stringify(removed.badgeLabels)}`);
  }
  if (removed.attachDisabled) failures.push("attach button stayed disabled below quota");

  // 4. Limits: remaining slots and max reached (supported files only).
  await page.evaluate(() => { window.__resetCalls(); window.__clearBadges(); });
  await page.waitForFunction(() => !document.querySelector(".nxa-chat-attachments-count"), null, { timeout: 2000 });
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "a.txt", mimeType: "text/plain", buffer: Buffer.from("a") },
    { name: "b.txt", mimeType: "text/plain", buffer: Buffer.from("b") },
    { name: "c.txt", mimeType: "text/plain", buffer: Buffer.from("c") },
    { name: "d.txt", mimeType: "text/plain", buffer: Buffer.from("d") },
    { name: "e.txt", mimeType: "text/plain", buffer: Buffer.from("e") },
  ]);
  await page.waitForFunction(() => window.__notices.some(n => n.level === "warning" && n.text.includes("Maximum 4")), null, { timeout: 2000 });
  const overLimit = await page.evaluate(() => window.__metrics());
  if (overLimit.calls.files.length !== 0 || overLimit.calls.assets.length !== 0) {
    failures.push(`over-limit batch should not upload: ${JSON.stringify(overLimit.calls)}`);
  }
  if (!overLimit.notices.some(n => n.level === "warning" && n.text.includes("4 slot(s) left"))) failures.push(`over-limit warning wrong: ${JSON.stringify(overLimit.notices)}`);
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "a.txt", mimeType: "text/plain", buffer: Buffer.from("a") },
    { name: "b.txt", mimeType: "text/plain", buffer: Buffer.from("b") },
    { name: "c.txt", mimeType: "text/plain", buffer: Buffer.from("c") },
    { name: "d.txt", mimeType: "text/plain", buffer: Buffer.from("d") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-chat-attachments-count")?.textContent === "4/4", null, { timeout: 3000 });
  const full = await page.evaluate(() => window.__metrics());
  if (full.calls.files.length !== 4) failures.push(`limit-4 upload count wrong: ${JSON.stringify(full.calls)}`);
  if (!full.attachDisabled || !full.fileInputDisabled) failures.push(`attach control not disabled at quota 4: ${JSON.stringify({ attach: full.attachDisabled, fileInput: full.fileInputDisabled })}`);
  if (full.attachTitle !== "Maximum 4 attachments reached") failures.push(`quota tooltip wrong: ${full.attachTitle}`);
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "e.txt", mimeType: "text/plain", buffer: Buffer.from("e") },
  ]);
  await page.waitForFunction(() => window.__notices.some(n => n.level === "warning" && n.text.endsWith("Maximum 4 attachments per message.")), null, { timeout: 2000 });
  const maxed = await page.evaluate(() => window.__metrics());
  if (maxed.calls.files.length !== 0) failures.push("max-reached batch should not upload");

  // 5. Unsupported files are refused explicitly without blocking supported files.
  await page.evaluate(() => { window.__resetCalls(); window.__clearBadges(); });
  await page.waitForFunction(() => !document.querySelector(".nxa-chat-attachments-count"), null, { timeout: 2000 });
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "doc.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4") },
    { name: "ok.png", mimeType: "image/png", buffer: PNG },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-chat-attachments-count")?.textContent === "1/4", null, { timeout: 3000 });
  const unsupported = await page.evaluate(() => window.__metrics());
  if (unsupported.calls.assets.length !== 1 || unsupported.calls.files.length !== 0) {
    failures.push(`unsupported mixed endpoints wrong: ${JSON.stringify(unsupported.calls)}`);
  }
  if (!unsupported.notices.some(notice => notice.level === "warning" && notice.text.includes("doc.pdf") && notice.text.includes("refused unsupported"))) {
    failures.push(`unsupported warning wrong/missing: ${JSON.stringify({ status: unsupported.status, notices: unsupported.notices })}`);
  }
  await page.evaluate(() => { window.__resetCalls(); window.__clearBadges(); });
  await page.waitForFunction(() => !document.querySelector(".nxa-chat-attachments-count"), null, { timeout: 2000 });
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "doc.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-1.4") },
  ]);
  await page.waitForFunction(() => window.__notices.some(n => n.level === "warning" && n.text.includes("Unsupported attachment")), null, { timeout: 2000 });
  const onlyUnsupported = await page.evaluate(() => window.__metrics());
  if (onlyUnsupported.calls.assets.length || onlyUnsupported.calls.files.length) failures.push("unsupported file was uploaded");

  // 6. Vision off: mixed selection refuses image but accepts text.
  await page.evaluate(() => { window.__setVision(false); window.__resetCalls(); window.__clearBadges(); });
  await page.waitForFunction(() => !document.querySelector(".nxa-chat-attachments-count"), null, { timeout: 2000 });
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "photo.png", mimeType: "image/png", buffer: PNG },
    { name: "notes.txt", mimeType: "text/plain", buffer: Buffer.from("hello") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-chat-attachments-count")?.textContent === "1/4", null, { timeout: 3000 });
  const noVision = await page.evaluate(() => window.__metrics());
  if (JSON.stringify(noVision.badgeLabels) !== JSON.stringify(["notes.txt"])) {
    failures.push(`vision-off mixed labels wrong: ${JSON.stringify(noVision.badgeLabels)}`);
  }
  if (noVision.calls.assets.length !== 0 || noVision.calls.files.length !== 1) {
    failures.push(`vision-off mixed endpoints wrong: ${JSON.stringify(noVision.calls)}`);
  }
  if (!noVision.notices.some(n => n.level === "warning" && n.text.includes("does not support vision") && n.text.includes("photo.png"))) {
    failures.push(`vision-off mixed warning wrong: ${JSON.stringify({ status: noVision.status, notices: noVision.notices })}`);
  }
  await page.evaluate(() => { window.__resetCalls(); window.__clearBadges(); });
  await page.waitForFunction(() => !document.querySelector(".nxa-chat-attachments-count"), null, { timeout: 2000 });
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "photo.png", mimeType: "image/png", buffer: PNG },
  ]);
  await page.waitForFunction(() => window.__notices.some(n => n.level === "warning" && n.text.includes("remove image attachments to send")), null, { timeout: 2000 });
  const noVisionOnly = await page.evaluate(() => window.__metrics());
  if (noVisionOnly.calls.assets.length !== 0) failures.push("vision-off image was uploaded");
  if (!noVisionOnly.notices.some(n => n.level === "warning" && n.text.includes("This model does not support vision"))) failures.push(`vision-off image warning wrong: ${JSON.stringify(noVisionOnly.notices)}`);

  // 7. Send with mixed attachments forwards payload and clears composer.
  await page.evaluate(() => { window.__setVision(true); window.__resetCalls(); window.__clearBadges(); });
  await page.waitForFunction(() => !document.querySelector(".nxa-chat-attachments-count"), null, { timeout: 2000 });
  await page.evaluate(() => window.__resetCalls());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "photo.png", mimeType: "image/png", buffer: PNG },
    { name: "note.txt", mimeType: "text/plain", buffer: Buffer.from("hello") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-chat-attachments-count")?.textContent === "2/4", null, { timeout: 3000 });
  await page.evaluate(() => window.__send("Avec pieces jointes"));
  await page.waitForFunction(() => window.__calls.chat.length >= 1, null, { timeout: 3000 });
  const sent = await page.evaluate(() => window.__metrics());
  const payload = sent.calls.chat[0] || {};
  const attachments = payload.attachments || [];
  if (attachments.length !== 2) failures.push(`send attachments count wrong: ${JSON.stringify(payload)}`);
  if (!/^a{63}1$/.test(attachments[0]?.asset || "") || attachments[0]?.label !== "photo.png") {
    failures.push(`send image payload wrong: ${JSON.stringify(attachments)}`);
  }
  if (!attachments[1]?.store_key || attachments[1]?.label !== "note.txt") {
    failures.push(`send text payload wrong: ${JSON.stringify(attachments)}`);
  }
  if (sent.badgeLabels.length !== 0 || sent.countText !== "") failures.push(`composer not cleared after send: ${JSON.stringify(sent.badgeLabels)}`);
  await page.waitForFunction(() => !window.__chat.isBusy(), null, { timeout: 3000 });

  // 8. Narrow viewport + collapsed sidebar: geometry stays inside composer card.
  await page.setViewportSize({ width: 680, height: 760 });
  await page.evaluate(() => window.__clearBadges());
  await page.locator(".nxa-composer-file-input").setInputFiles([
    { name: "photo.png", mimeType: "image/png", buffer: PNG },
    { name: "long-document-name-for-wrap.md", mimeType: "text/markdown", buffer: Buffer.from("# doc") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-chat-attachments-count")?.textContent === "2/4", null, { timeout: 3000 });
  await page.locator(".nxa-sidebar-toggle").click();
  await page.waitForTimeout(250);
  const narrow = await page.evaluate(() => window.__metrics());
  if (!narrow.card || !narrow.button || !narrow.input || !narrow.compose) failures.push("missing narrow measurements");
  else {
    if (narrow.card.left < narrow.compose.left - 1 || narrow.card.right > narrow.compose.right + 1) {
      failures.push(`card overflows composer narrow: ${JSON.stringify({ card: narrow.card, compose: narrow.compose })}`);
    }
    if (!(narrow.button.left >= narrow.card.left && narrow.button.top >= narrow.card.top
      && narrow.button.right <= narrow.card.right && narrow.button.bottom <= narrow.card.bottom)) {
      failures.push("narrow attach button outside card");
    }
    const narrowPadLeft = parseFloat(narrow.inputPaddingLeft) || 0;
    if (narrow.badgeRects.length && Math.abs(narrow.badgeRects[0].left - (narrow.input.left + narrowPadLeft)) > 2) {
      failures.push("narrow badges not aligned above input text start");
    }
    const narrowButtonCenterY = (narrow.button.top + narrow.button.bottom) / 2;
    if (narrow.badges && !near(narrowButtonCenterY, narrow.badges.top + narrow.badges.height / 2, 0.75)) {
      failures.push(`narrow attach button not centered on badge row: ${JSON.stringify({ narrowButtonCenterY, rowCenter: narrow.badges.top + narrow.badges.height / 2 })}`);
    }
    for (const rect of narrow.badgeRects) {
      if (!(rect.left >= narrow.card.left - 1 && rect.right <= narrow.card.right + 1
        && rect.top >= narrow.card.top - 1 && rect.bottom <= narrow.card.bottom + 1)) {
        failures.push(`narrow badge outside card: ${JSON.stringify({ rect, card: narrow.card })}`);
      }
      const narrowBadgeCenterY = (rect.top + rect.bottom) / 2;
      if (!near(narrowBadgeCenterY, narrowButtonCenterY, 0.75)) {
        failures.push(`narrow badge not vertically centered with attach button: ${JSON.stringify({ narrowButtonCenterY, narrowBadgeCenterY })}`);
      }
    }
    if (!(narrow.action.left >= narrow.card.right - 1)) failures.push("narrow send button overlaps card");
  }

  if (failures.length) {
    console.error("COMPOSER ATTACHMENTS FAILURES:\n- " + failures.join("\n- "));
    process.exitCode = 1;
  } else {
    console.log("Chat composer attachments check OK", JSON.stringify({
      mixedCount: mixed.countText, badgeLabels: mixed.badgeLabels,
      button: initial.button, inputPaddingLeft: initial.inputPaddingLeft,
    }));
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
