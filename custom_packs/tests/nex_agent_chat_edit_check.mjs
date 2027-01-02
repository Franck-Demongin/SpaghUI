// Headless check (PRD-035 T03 + PRD-045 T03): inline user message editing in
// Chat with the shared composer card/attachments control, mixed add/remove,
// quota/vision, shared viewer, keyboard, cancel/error handling, truncation +
// regenerate stream. Loads the real host stylesheet so the host button
// min-height/padding cascade is exercised (no inline CSS approximation).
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
const hostCss = fs.readFileSync(path.resolve(root, "..", "..", "..", "spaghui_app", "web", "style.css"), "utf8");
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=", "base64");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/host.css"><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"></head>
<body><div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
let record = {
  id: "s1", atelier: "chat", title: "Session test", provider: "ollama", model: "m",
  thinking: "", prompt_profile: "text", entries: [], compactions: [], resources: [],
  messages: [
    { role: "user", content: "Première question", attachments: [], entry_id: "u1" },
    { role: "assistant", content: "Première réponse", attachments: [] },
    { role: "user", content: "Deuxième question", attachments: [
      { kind: "text", store_key: "k1", label: "note.txt" },
      { asset: "a".repeat(64), label: "photo.png", width: 64, height: 48 },
    ], entry_id: "u2" },
    { role: "assistant", content: "Deuxième réponse", attachments: [] },
  ],
};
const editCalls = [];
const uploadCalls = { assets: [], files: [] };
let editPhase = "idle";
let pollCount = 0;
const notifications = [];
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const parsed = new URL(u, "http://local");
  const body = options.body && typeof options.body === "string" ? (() => { try { return JSON.parse(options.body); } catch { return {}; } })() : {};
  if (parsed.pathname.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/sessions")) {
    return json({ sessions: [{ id: "s1", atelier: "chat", title: "Session test", provider: "ollama", model: "m", updated_at: Date.now() / 1000, message_count: record.messages.length, preview: "" }], total: 1, has_more: false });
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session")) return json(record);
  if (parsed.pathname.endsWith("/api/nex_agent/attachment")) return json({ content: "# Notes\\nContenu du document." });
  if (parsed.pathname.endsWith("/api/assets")) {
    const n = uploadCalls.assets.length + 1;
    uploadCalls.assets.push({ method: options.method, contentType: options.headers?.["Content-Type"] || "", size: options.body?.size || 0 });
    return json({ asset: String(n).padStart(64, "a"), width: 64, height: 48 }, 201);
  }
  if (parsed.pathname.endsWith("/api/files")) {
    const n = uploadCalls.files.length + 1;
    uploadCalls.files.push({ method: options.method, contentType: options.headers?.["Content-Type"] || "", name: options.headers?.["X-File-Name"] || "", size: options.body?.size || 0 });
    return json({ key: String(n).padStart(64, "b") + ".txt" }, 201);
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session/edit")) {
    editCalls.push(body);
    if (String(body.message || "").includes("FAIL")) return json({ error: "Edit rejected." }, 400);
    const index = record.messages.findIndex(m => m.entry_id === body.entry_id);
    if (index < 0) return json({ error: "User message not found in this session." }, 400);
    const target = record.messages[index];
    const attachments = Array.isArray(body.attachments) ? body.attachments : (target.attachments || []);
    record = {
      ...record,
      messages: [
        ...record.messages.slice(0, index),
        { role: "user", content: body.message, attachments, entry_id: body.entry_id + "-edited" },
      ],
    };
    editPhase = "running";
    pollCount = 0;
    return json({ session: record, turn: { turn_id: "t_edit", session_id: "s1", atelier: "chat", status: "running" } });
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/poll")) {
    if (editPhase === "running") {
      pollCount += 1;
      const content = "Réponse régénérée " + "y".repeat(pollCount * 250);
      return json({ turn_id: "t_edit", session_id: "s1", atelier: "chat", status: "running", phase: "generating", content, reasoning: "", segments: [{ type: "content", text: content }], tool_events: [] });
    }
    if (editPhase === "completed") {
      if (!record.messages.some(m => m.role === "assistant" && m.content === "Réponse régénérée")) {
        record = { ...record, messages: [...record.messages, { role: "assistant", content: "Réponse régénérée", attachments: [] }] };
      }
      return json({ turn_id: "t_edit", session_id: "s1", atelier: "chat", status: "completed", phase: "done", content: "Réponse régénérée", segments: [{ type: "content", text: "Réponse régénérée" }], tool_events: [] });
    }
    return json({ turn_id: "t_edit", session_id: "s1", atelier: "chat", status: "completed", phase: "done", content: "", segments: [] });
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/stop")) return json({ turn_id: "t_edit", status: "stopped" });
  return json({});
};
const mount = document.getElementById("mount");
let vision = true;
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m", thinking: "", local: false, vision }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: (level, text) => notifications.push({ level, text }) },
});
chat.setActive(true);
window.__editCalls = editCalls;
window.__uploadCalls = uploadCalls;
window.__notifications = notifications;
window.__setVision = value => { vision = Boolean(value); };
window.__finishEditStream = () => { if (editPhase === "running") editPhase = "completed"; };
const rect = el => {
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height };
};
window.__inspect = () => {
  const turns = [...mount.querySelectorAll(".nxa-user-turn")];
  const assistantCards = [...mount.querySelectorAll(".nxa-msg.assistant")];
  const editor = mount.querySelector(".nxa-msg-edit-input");
  const editorCard = mount.querySelector(".nxa-msg.user.nxa-msg-editing");
  const editorField = editorCard?.querySelector(".nxa-composer-field");
  const editorAttachments = editorCard?.querySelector(".nxa-composer-attachments");
  const editorAttach = editorCard?.querySelector(".nxa-composer-attach");
  const editorFileInput = editorCard?.querySelector('input[type="file"]');
  const editorCount = editorCard?.querySelector(".nxa-chat-attachments-count");
  const editorChips = [...(editorCard?.querySelectorAll(".nxa-attachment") || [])];
  const save = mount.querySelector(".nxa-msg-edit-save");
  const cancel = mount.querySelector(".nxa-msg-edit-cancel");
  const error = mount.querySelector(".nxa-msg-edit-error");
  const hint = mount.querySelector(".nxa-msg-edit-hint");
  const composerCard = mount.querySelector(".nxa-compose-main");
  const composerAttach = mount.querySelector(".nxa-compose-main .nxa-composer-attach");
  const composerInput = mount.querySelector(".nxa-atelier-input");
  return {
    userTurns: turns.map(turn => {
      const edit = turn.querySelector('[data-action="edit"]');
      const copy = turn.querySelector('[data-action="copy"]');
      return {
        entryId: turn.dataset.entryId || "",
        text: turn.querySelector(".nxa-msg.user")?.textContent || "",
        hasEditor: Boolean(turn.querySelector(".nxa-msg-edit-input")),
        value: turn.querySelector(".nxa-msg-edit-input")?.value ?? null,
        editDisabled: edit ? edit.disabled : null,
        editTitle: edit ? edit.title : "",
        hasCopy: Boolean(copy),
        hasEdit: Boolean(edit),
        attachmentCount: Number(turn.querySelector(".nxa-msg-action-attachments .nxa-msg-attachment-badge")?.textContent || 0),
        inlineAttachments: turn.querySelectorAll(".nxa-msg-attachments").length,
        editorSharedAttach: Boolean(turn.querySelector(".nxa-msg-editing .nxa-composer-attach")),
        editorPaperclipAction: Boolean(turn.querySelector(".nxa-msg-editing .nxa-msg-actions .nxa-msg-action-attachments, .nxa-msg-editing .nxa-msg-edit-actions [data-action='attachments']")),
      };
    }),
    assistantActions: assistantCards.map(card => [...card.querySelectorAll(".nxa-msg-action")].map(b => b.dataset.action)),
    userActionsInBubble: turns.every(turn => turn.querySelector(".nxa-msg-actions-user")?.closest(".nxa-msg.user") === turn.querySelector(".nxa-msg.user")),
    assistantActionsInBubble: assistantCards.every(card => card.querySelector(".nxa-msg-actions-assistant")?.closest(".nxa-msg.assistant") === card),
    userActionsJustify: (() => {
      const actions = turns[0]?.querySelector(".nxa-msg-actions-user");
      return actions ? getComputedStyle(actions).justifyContent : "";
    })(),
    shortBubbleWidth: (() => {
      const wrap = document.createElement("div");
      wrap.className = "nxa-user-turn";
      const bubble = document.createElement("div");
      bubble.className = "nxa-msg user";
      bubble.textContent = "Hi!";
      wrap.appendChild(bubble);
      mount.appendChild(wrap);
      const width = bubble.getBoundingClientRect().width;
      wrap.remove();
      return width;
    })(),
    editorCount: mount.querySelectorAll(".nxa-msg-edit-input").length,
    editorDisabled: editor ? editor.disabled : null,
    editorValue: editor?.value ?? null,
    editorCardClass: editorCard?.className || "",
    editorCardRect: rect(editorCard),
    editorFieldRect: rect(editorField),
    editorInputRect: rect(editor),
    editorAttachRect: rect(editorAttach),
    editorBadgesRect: rect(editorAttachments),
    editorAttachDisabled: editorAttach?.disabled ?? null,
    editorAttachTitle: editorAttach?.title || "",
    editorFileInputCount: editorCard?.querySelectorAll('input[type="file"]').length ?? 0,
    editorFileInputClass: editorFileInput?.className || "",
    editorFileInputAccept: editorFileInput?.accept || "",
    editorFileInputMultiple: Boolean(editorFileInput?.multiple),
    editorFileInputDisabled: editorFileInput?.disabled ?? null,
    editorInputPaddingLeft: editor ? getComputedStyle(editor).paddingLeft : "",
    editorInputBorderTopWidth: editor ? getComputedStyle(editor).borderTopWidth : "",
    editorInputOutlineStyle: editor ? getComputedStyle(editor).outlineStyle : "",
    editorInputOutlineWidth: editor ? getComputedStyle(editor).outlineWidth : "",
    editorAttachRadius: editorAttach ? getComputedStyle(editorAttach).borderRadius : "",
    editorCardBorderWidth: editorCard ? getComputedStyle(editorCard).borderTopWidth : "",
    editorBadgesDisplay: editorAttachments ? getComputedStyle(editorAttachments).display : "",
    editorBadgeLabels: editorChips.map(chip => chip.querySelector(".nxa-attachment-name")?.textContent || ""),
    editorBadgeRects: editorChips.map(chip => rect(chip)),
    editorBadgeImages: editorChips.map(chip => Boolean(chip.querySelector("img"))),
    editorPreviewButtons: editorCard?.querySelectorAll(".nxa-attachment-open").length ?? 0,
    editorCountText: editorCount?.textContent || "",
    editorPaddingRight: editorCard ? getComputedStyle(editorCard).paddingRight : "",
    editorMaxWidth: editorCard ? getComputedStyle(editorCard).maxWidth : "",
    editorCardWidth: editorCard ? getComputedStyle(editorCard).width : "",
    composerCardRect: rect(composerCard),
    composerAttachRect: rect(composerAttach),
    composerInputPaddingLeft: composerInput ? getComputedStyle(composerInput).paddingLeft : "",
    saveLabel: save?.textContent || "",
    saveDisabled: save ? save.disabled : null,
    saveRect: rect(save),
    saveFont: save ? getComputedStyle(save).fontSize : "",
    savePadding: save ? getComputedStyle(save).padding : "",
    cancelLabel: cancel?.textContent || "",
    cancelDisabled: cancel ? cancel.disabled : null,
    cancelRect: rect(cancel),
    cancelFont: cancel ? getComputedStyle(cancel).fontSize : "",
    normalMessagePaddingRight: turns[0]?.querySelector(".nxa-msg.user")
      ? getComputedStyle(turns[0].querySelector(".nxa-msg.user")).paddingRight : "",
    assistantMessagePaddingRight: assistantCards[0] ? getComputedStyle(assistantCards[0]).paddingRight : "",
    userTurnMarginRight: turns[0] ? getComputedStyle(turns[0]).marginRight : "",
    userBubbleMaxWidth: turns[0]?.querySelector(".nxa-msg.user")
      ? getComputedStyle(turns[0].querySelector(".nxa-msg.user")).maxWidth : "",
    userBubbleMaxHeight: turns[0]?.querySelector(".nxa-msg.user")
      ? getComputedStyle(turns[0].querySelector(".nxa-msg.user")).maxHeight : "",
    userBubbleOverflowY: turns[0]?.querySelector(".nxa-msg.user")
      ? getComputedStyle(turns[0].querySelector(".nxa-msg.user")).overflowY : "",
    hint: hint?.textContent || "",
    error: error && !error.hidden ? error.textContent : "",
    status: mount.querySelector(".nxa-atelier-status")?.textContent || "",
    liveText: mount.querySelector(".nxa-live")?.textContent || "",
    activeClass: document.activeElement?.className || "",
    activeAction: document.activeElement?.dataset?.action || "",
    jumpHidden: mount.querySelector(".nxa-jump-bottom")?.hidden ?? true,
    calls: JSON.parse(JSON.stringify(window.__editCalls)),
    uploads: JSON.parse(JSON.stringify(window.__uploadCalls)),
    notices: JSON.parse(JSON.stringify(window.__notifications)),
  };
};
window.__clickEdit = entryId => {
  const turn = [...mount.querySelectorAll(".nxa-user-turn")].find(el => el.dataset.entryId === entryId);
  turn?.querySelector('[data-action="edit"]')?.click();
};
window.__setEditorValue = value => {
  const input = mount.querySelector(".nxa-msg-edit-input");
  if (!input) return;
  input.value = value;
  input.dispatchEvent(new Event("input", { bubbles: true }));
};
window.__editorKey = (key, options = {}) => {
  const input = mount.querySelector(".nxa-msg-edit-input");
  input?.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true, ...options }));
};
window.__clickSave = () => mount.querySelector(".nxa-msg-edit-save")?.click();
window.__clickCancel = () => mount.querySelector(".nxa-msg-edit-cancel")?.click();
window.__clearEditorBadges = () => {
  let guard = 0;
  while (mount.querySelector(".nxa-msg-editing .nxa-attachment-remove") && guard < 10) {
    mount.querySelector(".nxa-msg-editing .nxa-attachment-remove").click();
    guard += 1;
  }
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
  if (urlPath.startsWith("/api/assets/") && (urlPath.endsWith("/preview") || urlPath.endsWith("/image"))) {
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
  const page = await browser.newPage({ viewport: { width: 1000, height: 760 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  await page.waitForFunction(() => {
    const info = window.__inspect();
    return info.userTurns.length === 2 && info.userTurns.every(turn => turn.hasEdit && turn.hasCopy) && info.userTurns[0].attachmentCount === 0;
  }, null, { timeout: 4000 });
  const failures = [];
  const near = (a, b, tol = 1.5) => Math.abs(a - b) <= tol;
  const initial = await page.evaluate(() => window.__inspect());
  if (!initial.assistantActions.every(actions => JSON.stringify(actions) === JSON.stringify(["copy"]))) failures.push(`assistant actions should be copy-only: ${JSON.stringify(initial.assistantActions)}`);
  if (initial.userTurns.some(turn => JSON.stringify([turn.hasCopy, turn.hasEdit]) !== JSON.stringify([true, true]))) failures.push(`user actions should be copy+edit: ${JSON.stringify(initial.userTurns)}`);
  if (!initial.userActionsInBubble || !initial.assistantActionsInBubble) failures.push(`actions should be inside the message cards: ${JSON.stringify({ user: initial.userActionsInBubble, assistant: initial.assistantActionsInBubble })}`);
  if (initial.normalMessagePaddingRight !== "10px" || initial.assistantMessagePaddingRight !== "10px") failures.push(`message text padding should be reset to standard 10px: ${JSON.stringify({ user: initial.normalMessagePaddingRight, assistant: initial.assistantMessagePaddingRight })}`);
  if (initial.userTurnMarginRight !== "22px") failures.push(`user turn should be offset by external rail margin: ${initial.userTurnMarginRight}`);
  if (initial.userBubbleMaxWidth !== "75%") failures.push(`user bubble max width should be 75%: ${initial.userBubbleMaxWidth}`);
  if (initial.userBubbleOverflowY !== "auto" || parseFloat(initial.userBubbleMaxHeight) <= 0) failures.push(`user bubble should cap height with auto scroll: ${JSON.stringify({ maxHeight: initial.userBubbleMaxHeight, overflowY: initial.userBubbleOverflowY })}`);
  if (initial.userActionsJustify !== "flex-start") failures.push(`user actions should be left-aligned in card: ${initial.userActionsJustify}`);
  if (initial.shortBubbleWidth < 150) failures.push(`short user bubble should keep a minimum width: ${initial.shortBubbleWidth}`);
  if (initial.userTurns[1].attachmentCount !== 2) failures.push(`seed attachment badge missing: ${JSON.stringify(initial.userTurns[1])}`);
  if (initial.userTurns.some(turn => turn.inlineAttachments !== 0)) failures.push(`inline attachments should be removed: ${JSON.stringify(initial.userTurns)}`);

  // Open editor on second user message with its editable attachments.
  await page.evaluate(() => window.__clickEdit("u2"));
  await page.waitForSelector(".nxa-msg-edit-input", { timeout: 2000 });
  const opened = await page.evaluate(() => window.__inspect());
  if (opened.editorCount !== 1 || opened.userTurns[1].value !== "Deuxième question") failures.push(`editor did not open prefilled: ${JSON.stringify(opened)}`);
  if (opened.saveLabel !== "Save & regenerate" || opened.cancelLabel !== "Cancel") failures.push(`editor buttons wrong: ${JSON.stringify(opened)}`);
  if (!opened.saveRect || opened.saveRect.height < 30 || !opened.cancelRect || opened.cancelRect.height < 30) failures.push(`editor buttons should use standard node size: ${JSON.stringify({ save: opened.saveRect, cancel: opened.cancelRect })}`);
  if (opened.saveFont !== "12px" || opened.cancelFont !== "12px") failures.push(`editor buttons should use standard font size: ${JSON.stringify({ save: opened.saveFont, cancel: opened.cancelFont })}`);
  if (opened.editorCardBorderWidth === "0px") failures.push("editor card has no border");
  if (opened.editorPaddingRight !== "8px") failures.push(`editing card should use shared composer padding 8px: ${opened.editorPaddingRight}`);
  if (opened.editorMaxWidth !== "75%") failures.push(`editing card max width should be 75%: ${opened.editorMaxWidth}`);
  if (opened.userTurnMarginRight !== "22px") failures.push(`editing user turn should keep external rail margin: ${opened.userTurnMarginRight}`);
  if (!opened.hint.includes("removes later messages") || !opened.hint.includes("regenerates")) failures.push(`editor hint missing: ${opened.hint}`);
  if (opened.activeClass !== "nxa-msg-edit-input") failures.push(`editor should receive focus: ${opened.activeClass}`);
  if (opened.userTurns[0].editDisabled !== true || !opened.userTurns[0].editTitle.includes("Finish editing")) failures.push(`other edit buttons should be disabled during edit: ${JSON.stringify(opened.userTurns[0])}`);
  if (!opened.userTurns[1].editorSharedAttach || opened.userTurns[1].editorPaperclipAction) failures.push(`editor should use shared attach control without legacy paperclip action: ${JSON.stringify(opened.userTurns[1])}`);
  if (!opened.editorCardClass.includes("nxa-composer-card") || !opened.editorCardClass.includes("nxa-msg-editing")) failures.push(`editor card shared classes missing: ${opened.editorCardClass}`);
  if (opened.editorFileInputCount !== 1 || !opened.editorFileInputClass.includes("nxa-composer-file-input") || !opened.editorFileInputMultiple) failures.push(`editor single file input wrong: ${JSON.stringify({ count: opened.editorFileInputCount, cls: opened.editorFileInputClass, multiple: opened.editorFileInputMultiple })}`);
  for (const token of ["image/png", "image/jpeg", "image/webp", ".txt", ".md", ".json", ".csv", ".yaml", ".yml", ".xml", ".log"]) {
    if (!opened.editorFileInputAccept.split(",").includes(token)) failures.push(`editor accept missing ${token}: ${opened.editorFileInputAccept}`);
  }
  if (opened.editorBadgeLabels.join("|") !== "note.txt|photo.png" || opened.editorBadgeImages.join("|") !== "false|true") failures.push(`editor initial badges wrong: ${JSON.stringify({ labels: opened.editorBadgeLabels, images: opened.editorBadgeImages })}`);
  if (opened.editorCountText !== "2/4" || opened.editorPreviewButtons !== 2) failures.push(`editor initial counter/viewer wrong: ${JSON.stringify({ count: opened.editorCountText, preview: opened.editorPreviewButtons })}`);
  if (opened.editorInputPaddingLeft !== "40px" || !/50%|13px/.test(opened.editorAttachRadius)) failures.push(`editor field/button styles wrong: ${JSON.stringify({ padding: opened.editorInputPaddingLeft, radius: opened.editorAttachRadius })}`);
  if (opened.editorInputBorderTopWidth !== "0px" || opened.editorInputOutlineStyle !== "none") failures.push(`editor textarea must stay borderless/outline-free on focus (shared card focus only): ${JSON.stringify({ border: opened.editorInputBorderTopWidth, outlineStyle: opened.editorInputOutlineStyle })}`);
  if (!opened.editorCardRect || !opened.editorAttachRect || !opened.editorInputRect || !opened.editorFieldRect || !opened.editorBadgesRect) failures.push("missing editor geometry");
  else {
    if (!(opened.editorAttachRect.width > 0 && opened.editorAttachRect.height > 0 && near(opened.editorAttachRect.width, opened.editorAttachRect.height))) failures.push("editor attach button not square");
    if (!(opened.editorCardRect.left <= opened.editorFieldRect.left + 1 && opened.editorCardRect.right >= opened.editorFieldRect.right - 1)) failures.push("editor field not inside card");
    if (!(opened.editorBadgesRect.bottom <= opened.editorInputRect.top + 1)) failures.push("editor badges should be above textarea");
    const padLeft = parseFloat(opened.editorInputPaddingLeft) || 0;
    if (opened.editorBadgeRects.length && Math.abs(opened.editorBadgeRects[0].left - (opened.editorInputRect.left + padLeft)) > 2) failures.push(`editor badges not aligned above input text: ${JSON.stringify({ badgeLeft: opened.editorBadgeRects[0].left, textStart: opened.editorInputRect.left + padLeft })}`);
    if (opened.editorBadgeRects[0]?.left < opened.editorAttachRect.right + 2) failures.push("editor badges overlap attach button");
    const buttonCenterY = (opened.editorAttachRect.top + opened.editorAttachRect.bottom) / 2;
    const rowCenterY = opened.editorBadgesRect.top + opened.editorBadgesRect.height / 2;
    if (!near(buttonCenterY, rowCenterY, 0.75)) failures.push(`editor attach button not centered on badge row: ${JSON.stringify({ buttonCenterY, rowCenterY })}`);
    for (const badge of opened.editorBadgeRects) {
      const badgeCenterY = (badge.top + badge.bottom) / 2;
      if (!near(badgeCenterY, buttonCenterY, 0.75)) failures.push(`editor badge not vertically centered with attach button: ${JSON.stringify({ buttonCenterY, badgeCenterY })}`);
    }
    // Same geometry as the Chat composer card (padding 8, button 26 inside card).
    if (opened.composerAttachRect && !near(opened.composerAttachRect.width, opened.editorAttachRect.width, 0.75)) failures.push(`editor attach button size differs from composer: ${JSON.stringify({ editor: opened.editorAttachRect, composer: opened.composerAttachRect })}`);
    if (opened.composerInputPaddingLeft && opened.editorInputPaddingLeft !== opened.composerInputPaddingLeft) failures.push(`editor text padding differs from composer: ${JSON.stringify({ editor: opened.editorInputPaddingLeft, composer: opened.composerInputPaddingLeft })}`);
  }

  // Empty save disabled, then valid input enables save.
  await page.evaluate(() => window.__setEditorValue("   "));
  const empty = await page.evaluate(() => window.__inspect());
  if (empty.saveDisabled !== true) failures.push(`save should be disabled for empty content: ${JSON.stringify(empty)}`);
  await page.evaluate(() => window.__setEditorValue("Deuxième question modifiée"));
  const valid = await page.evaluate(() => window.__inspect());
  if (valid.saveDisabled !== false) failures.push(`save should enable with content: ${JSON.stringify(valid)}`);

  // Escape cancels, restores bubble and focuses edit button.
  await page.evaluate(() => window.__editorKey("Escape"));
  await page.waitForFunction(() => !window.__inspect().userTurns.some(t => t.hasEditor), null, { timeout: 2000 });
  const cancelled = await page.evaluate(() => window.__inspect());
  if (!cancelled.userTurns[1].text.startsWith("Deuxième question") || cancelled.activeAction !== "edit" || cancelled.userTurns[0].editDisabled) failures.push(`cancel/restore wrong: ${JSON.stringify(cancelled)}`);

  // Reopen and exercise shared attachments: add mixed image/doc, quota, viewer.
  await page.evaluate(() => window.__clickEdit("u2"));
  await page.waitForSelector(".nxa-msg-edit-input", { timeout: 2000 });
  await page.evaluate(() => window.__setEditorValue("Deuxième question modifiée"));
  await page.locator(".nxa-msg-editing .nxa-composer-file-input").setInputFiles([
    { name: "new.png", mimeType: "image/png", buffer: PNG },
    { name: "added.md", mimeType: "text/markdown", buffer: Buffer.from("# Ajout\n") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-msg-editing .nxa-chat-attachments-count")?.textContent === "4/4", null, { timeout: 3000 });
  const full = await page.evaluate(() => window.__inspect());
  if (full.editorBadgeLabels.join("|") !== "note.txt|photo.png|new.png|added.md") failures.push(`editor add order wrong: ${JSON.stringify(full.editorBadgeLabels)}`);
  if (full.uploads.assets.length !== 1 || full.uploads.files.length !== 1) failures.push(`editor mixed upload endpoints wrong: ${JSON.stringify(full.uploads)}`);
  if (!full.editorAttachDisabled || !full.editorFileInputDisabled || full.editorAttachTitle !== "Maximum 4 attachments reached") failures.push(`editor quota state wrong: ${JSON.stringify({ attach: full.editorAttachDisabled, input: full.editorFileInputDisabled, title: full.editorAttachTitle })}`);
  if (!full.notices.some(n => n.level === "success" && n.text.includes("2 attachment(s) added."))) failures.push(`editor add success notice wrong: ${JSON.stringify({ status: full.status, notices: full.notices })}`);
  if (!near((full.editorAttachRect.top + full.editorAttachRect.bottom) / 2, full.editorBadgesRect.top + full.editorBadgesRect.height / 2, 0.75)) failures.push("editor button not centered after adding badges");
  // Viewer shared: document then image, close with Escape and restore focus.
  await page.locator(".nxa-msg-editing .nxa-attachment-open").nth(2).click();
  await page.waitForSelector(".nxa-attachment-zoom-backdrop", { timeout: 2000 });
  await page.waitForFunction(() => {
    const img = document.querySelector(".nxa-attachment-zoom-img");
    return img && img.complete && img.naturalWidth > 0;
  }, null, { timeout: 2000 });
  const viewerImage = await page.evaluate(() => ({
    label: document.querySelector(".nxa-attachment-zoom")?.getAttribute("aria-label") || "",
    count: document.querySelector(".nxa-attachment-zoom-count")?.textContent || "",
    name: document.querySelector(".nxa-attachment-zoom-name")?.textContent || "",
  }));
  if (!viewerImage.label.startsWith("Image preview: new.png") || viewerImage.count !== "3 / 4" || viewerImage.name !== "new.png") failures.push(`editor image viewer wrong: ${JSON.stringify(viewerImage)}`);
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-attachment-zoom-backdrop"), null, { timeout: 2000 });
  const viewerClosed = await page.evaluate(() => document.activeElement?.classList.contains("nxa-attachment-open") || false);
  if (!viewerClosed) failures.push("editor viewer did not restore focus to badge");
  await page.locator(".nxa-msg-editing .nxa-attachment-open").first().click();
  await page.waitForSelector(".nxa-attachment-zoom-doc-page", { timeout: 2000 });
  await page.waitForFunction(() => document.querySelector(".nxa-attachment-zoom-doc-page")?.textContent.includes("# Notes"), null, { timeout: 2000 });
  const viewerDoc = await page.evaluate(() => ({
    count: document.querySelector(".nxa-attachment-zoom-count")?.textContent || "",
    name: document.querySelector(".nxa-attachment-zoom-name")?.textContent || "",
    doc: document.querySelector(".nxa-attachment-zoom-doc-page")?.textContent || "",
  }));
  if (viewerDoc.count !== "1 / 4" || viewerDoc.name !== "note.txt" || !viewerDoc.doc.includes("# Notes")) failures.push(`editor doc viewer wrong: ${JSON.stringify(viewerDoc)}`);
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-attachment-zoom-backdrop"), null, { timeout: 2000 });

  // Remove existing doc then image; count and disabled state update.
  await page.locator(".nxa-msg-editing .nxa-attachment-remove").first().click();
  await page.waitForFunction(() => document.querySelector(".nxa-msg-editing .nxa-chat-attachments-count")?.textContent === "3/4", null, { timeout: 2000 });
  const removedOne = await page.evaluate(() => window.__inspect());
  if (removedOne.editorBadgeLabels.join("|") !== "photo.png|new.png|added.md") failures.push(`editor remove existing order wrong: ${JSON.stringify(removedOne.editorBadgeLabels)}`);
  if (removedOne.editorAttachDisabled) failures.push("editor attach button stayed disabled below quota");
  await page.locator(".nxa-msg-editing .nxa-attachment-remove").first().click();
  await page.waitForFunction(() => document.querySelector(".nxa-msg-editing .nxa-chat-attachments-count")?.textContent === "2/4", null, { timeout: 2000 });

  // Vision off: mixed picker refuses image but accepts text.
  await page.evaluate(() => window.__setVision(false));
  await page.locator(".nxa-msg-editing .nxa-composer-file-input").setInputFiles([
    { name: "refused.png", mimeType: "image/png", buffer: PNG },
    { name: "vision-ok.txt", mimeType: "text/plain", buffer: Buffer.from("hello") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-msg-editing .nxa-chat-attachments-count")?.textContent === "3/4", null, { timeout: 3000 });
  const noVision = await page.evaluate(() => window.__inspect());
  if (noVision.editorBadgeLabels.join("|") !== "new.png|added.md|vision-ok.txt") failures.push(`editor vision-off labels wrong: ${JSON.stringify(noVision.editorBadgeLabels)}`);
  if (noVision.uploads.assets.length !== 1 || noVision.uploads.files.length !== 2) failures.push(`editor vision-off upload wrong: ${JSON.stringify(noVision.uploads)}`);
  if (!noVision.notices.some(n => n.level === "warning" && n.text.includes("does not support vision") && n.text.includes("refused.png"))) failures.push(`editor vision-off warning wrong: ${JSON.stringify({ status: noVision.status, notices: noVision.notices })}`);
  await page.evaluate(() => window.__setVision(true));

  // Remove added doc, add final image; final edited payload has order/labels.
  await page.locator(".nxa-msg-editing .nxa-attachment-remove").nth(1).click();
  await page.waitForFunction(() => document.querySelector(".nxa-msg-editing .nxa-chat-attachments-count")?.textContent === "2/4", null, { timeout: 2000 });
  await page.locator(".nxa-msg-editing .nxa-composer-file-input").setInputFiles([
    { name: "final.png", mimeType: "image/png", buffer: PNG },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-msg-editing .nxa-chat-attachments-count")?.textContent === "3/4", null, { timeout: 3000 });
  const beforeSave = await page.evaluate(() => window.__inspect());
  if (beforeSave.editorBadgeLabels.join("|") !== "new.png|vision-ok.txt|final.png") failures.push(`editor final labels wrong: ${JSON.stringify(beforeSave.editorBadgeLabels)}`);

  // Save with Ctrl+Enter -> mock route receives edited attachments + stream.
  await page.evaluate(() => window.__editorKey("Enter", { ctrlKey: true }));
  await page.waitForFunction(() => window.__editCalls.length === 1, null, { timeout: 2000 });
  await page.waitForFunction(() => window.__inspect().liveText.length > 0, null, { timeout: 3000 });
  const calls = await page.evaluate(() => window.__editCalls);
  const expectedAttachments = [
    { asset: "a".repeat(63) + "1", label: "new.png" },
    { store_key: "b".repeat(63) + "2" + ".txt", label: "vision-ok.txt" },
    { asset: "a".repeat(63) + "2", label: "final.png" },
  ];
  if (JSON.stringify(calls[0]) !== JSON.stringify({ session_id: "s1", entry_id: "u2", message: "Deuxième question modifiée", attachments: expectedAttachments })) failures.push(`edit API body wrong: ${JSON.stringify(calls)}`);
  const streaming = await page.evaluate(() => window.__inspect());
  if (streaming.userTurns.length !== 2 || !streaming.userTurns[1].text.includes("Deuxième question modifiée")) failures.push(`edited user not rendered after save: ${JSON.stringify(streaming.userTurns)}`);
  if (streaming.userTurns[1].attachmentCount !== 3) failures.push(`new attachments not rendered after edit: ${JSON.stringify(streaming.userTurns[1])}`);
  if (streaming.userTurns[0].editDisabled !== true || !streaming.userTurns[0].editTitle.includes("generating")) failures.push(`edit should be disabled during regenerated stream: ${JSON.stringify(streaming.userTurns[0])}`);
  if (!streaming.assistantActions.some(actions => actions.includes("copy"))) failures.push(`assistant live copy missing: ${JSON.stringify(streaming.assistantActions)}`);
  if (streaming.jumpHidden !== true) failures.push(`sticky should follow regenerated stream (badge hidden): ${JSON.stringify(streaming)}`);

  // Finish regeneration -> final history reloaded, edit enabled again.
  await page.evaluate(() => window.__finishEditStream());
  await page.waitForFunction(() => {
    const info = window.__inspect();
    return info.status === "Done." && !info.liveText && info.userTurns.some(turn => turn.text.includes("Deuxième question modifiée")) && info.userTurns[0].editDisabled === false;
  }, null, { timeout: 4000 });
  const done = await page.evaluate(() => window.__inspect());
  if (done.userTurns.length !== 2 || done.assistantActions.length !== 2) failures.push(`final regenerated history wrong: ${JSON.stringify(done)}`);
  if (!done.userTurns[1].text.includes("Deuxième question modifiée") || done.userTurns[1].attachmentCount !== 3) failures.push(`final edited message lost content/attachments: ${JSON.stringify(done.userTurns[1])}`);

  // Validation error keeps editor open, content and attachments; Cancel restores.
  await page.evaluate(() => window.__clickEdit("u1"));
  await page.waitForSelector(".nxa-msg-edit-input", { timeout: 2000 });
  await page.locator(".nxa-msg-editing .nxa-composer-file-input").setInputFiles([
    { name: "kept.txt", mimeType: "text/plain", buffer: Buffer.from("keep") },
  ]);
  await page.waitForFunction(() => document.querySelector(".nxa-msg-editing .nxa-chat-attachments-count")?.textContent === "1/4", null, { timeout: 3000 });
  await page.evaluate(() => window.__setEditorValue("FAIL"));
  await page.evaluate(() => window.__clickSave());
  await page.waitForFunction(() => window.__editCalls.length === 2 && window.__inspect().error.includes("Edit rejected"), null, { timeout: 2000 });
  const failed = await page.evaluate(() => window.__inspect());
  if (failed.editorCount !== 1 || failed.userTurns[0].value !== "FAIL") failures.push(`validation error should keep editor/content: ${JSON.stringify(failed)}`);
  if (failed.editorBadgeLabels.join("|") !== "kept.txt") failures.push(`validation error should keep editor attachments: ${JSON.stringify(failed.editorBadgeLabels)}`);
  if (failed.error !== "Edit rejected." || failed.status.includes("Edit rejected")) failures.push(`validation error feedback wrong (inline only, not footer): ${JSON.stringify(failed)}`);
  if (!failed.userTurns[1].text.includes("Deuxième question modifiée")) failures.push(`validation error must not mutate other history: ${JSON.stringify(failed.userTurns)}`);
  const notes = await page.evaluate(() => window.__notifications);
  if (notes.some(n => n.text.includes("Edit rejected"))) failures.push(`inline edit validation must not duplicate a toast: ${JSON.stringify(notes)}`);
  await page.evaluate(() => window.__clickCancel());
  await page.waitForFunction(() => !window.__inspect().userTurns.some(t => t.hasEditor), null, { timeout: 2000 });
  const restored = await page.evaluate(() => window.__inspect());
  if (!restored.userTurns[0].text.includes("Première question")) failures.push(`cancel after error did not restore message: ${JSON.stringify(restored.userTurns)}`);

  // Narrow viewport + collapsed sidebar: editor geometry stays inside card.
  await page.evaluate(() => window.__clickEdit("u2-edited"));
  await page.waitForSelector(".nxa-msg-edit-input", { timeout: 2000 });
  await page.setViewportSize({ width: 680, height: 760 });
  await page.locator(".nxa-sidebar-toggle").click();
  await page.waitForTimeout(250);
  const narrow = await page.evaluate(() => window.__inspect());
  if (!narrow.editorCardRect || !narrow.editorAttachRect || !narrow.editorInputRect || !narrow.editorBadgesRect || !narrow.editorFieldRect) failures.push("missing narrow editor measurements");
  else {
    if (narrow.editorCardRect.left < 0 || narrow.editorCardRect.right > 680) failures.push(`editor card overflows narrow viewport: ${JSON.stringify(narrow.editorCardRect)}`);
    if (!(narrow.editorAttachRect.left >= narrow.editorCardRect.left && narrow.editorAttachRect.top >= narrow.editorCardRect.top
      && narrow.editorAttachRect.right <= narrow.editorCardRect.right && narrow.editorAttachRect.bottom <= narrow.editorCardRect.bottom)) failures.push("narrow editor attach button outside card");
    const narrowPadLeft = parseFloat(narrow.editorInputPaddingLeft) || 0;
    if (narrow.editorBadgeRects.length && Math.abs(narrow.editorBadgeRects[0].left - (narrow.editorInputRect.left + narrowPadLeft)) > 2) failures.push("narrow editor badges not aligned above input text");
    const narrowButtonCenterY = (narrow.editorAttachRect.top + narrow.editorAttachRect.bottom) / 2;
    if (narrow.editorBadgesRect && !near(narrowButtonCenterY, narrow.editorBadgesRect.top + narrow.editorBadgesRect.height / 2, 0.75)) failures.push(`narrow editor button not centered on badge row: ${JSON.stringify({ narrowButtonCenterY, rowCenter: narrow.editorBadgesRect.top + narrow.editorBadgesRect.height / 2 })}`);
    for (const badge of narrow.editorBadgeRects) {
      if (!(badge.left >= narrow.editorCardRect.left - 1 && badge.right <= narrow.editorCardRect.right + 1
        && badge.top >= narrow.editorCardRect.top - 1 && badge.bottom <= narrow.editorCardRect.bottom + 1)) failures.push(`narrow editor badge outside card: ${JSON.stringify({ badge, card: narrow.editorCardRect })}`);
      const narrowBadgeCenterY = (badge.top + badge.bottom) / 2;
      if (!near(narrowBadgeCenterY, narrowButtonCenterY, 0.75)) failures.push(`narrow editor badge not centered: ${JSON.stringify({ narrowButtonCenterY, narrowBadgeCenterY })}`);
    }
  }
  if (failures.length) { console.error("CHAT EDIT FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Chat edit check OK", JSON.stringify({ users: done.userTurns.length, calls: calls.length, finalAttachments: beforeSave.editorBadgeLabels.length }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
