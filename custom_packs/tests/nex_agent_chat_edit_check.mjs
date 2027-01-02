// Headless check (PRD-035 T03): inline user message editing in Chat, keyboard,
// cancel/error handling, truncation + regenerate stream, busy guards.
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
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"><style>
* { box-sizing:border-box; }
button, select, textarea, input { font:inherit; color:inherit; background:#293344; border:1px solid #485970; border-radius:5px; min-height:32px; padding:4px 9px; }
.nxa-btn { padding:3px 8px; border:1px solid var(--line,#485970); border-radius:4px; background:#202b39; color:var(--text,#e2e8f2); cursor:pointer; font-size:12px; }
.nxa-btn:hover { border-color:var(--accent,#84efd5); }
.nxa-btn:disabled { opacity:.45; cursor:default; }
.nxa-btn.primary { background:#23424a; border-color:var(--accent,#84efd5); }
</style></head>
<body style="margin:0;background:#141c27;color:#e2e8f2"><div id="mount" style="height:640px;display:flex"></div>
<script type="module">
import { mountChatAtelier } from "/nex_agent/ateliers/chat.js";
let record = {
  id: "s1", atelier: "chat", title: "Session test", provider: "ollama", model: "m",
  thinking: "", prompt_profile: "text", entries: [], compactions: [], resources: [],
  messages: [
    { role: "user", content: "Première question", attachments: [], entry_id: "u1" },
    { role: "assistant", content: "Première réponse", attachments: [] },
    { role: "user", content: "Deuxième question", attachments: [{ kind: "text", store_key: "k1", label: "note.txt" }], entry_id: "u2" },
    { role: "assistant", content: "Deuxième réponse", attachments: [] },
  ],
};
const editCalls = [];
let editPhase = "idle";
let pollCount = 0;
const notifications = [];
const json = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
window.fetch = async (url, options = {}) => {
  const u = String(url);
  const parsed = new URL(u, "http://local");
  const body = options.body ? JSON.parse(options.body) : {};
  if (parsed.pathname.endsWith("/api/nex_agent/web_tools")) return json({ state: "unconfigured", providers: [] });
  if (parsed.pathname.endsWith("/api/nex_agent/chat/sessions")) {
    return json({ sessions: [{ id: "s1", atelier: "chat", title: "Session test", provider: "ollama", model: "m", updated_at: Date.now() / 1000, message_count: record.messages.length, preview: "" }], total: 1, has_more: false });
  }
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session")) return json(record);
  if (parsed.pathname.endsWith("/api/nex_agent/chat/session/edit")) {
    editCalls.push(body);
    if (String(body.message || "").includes("FAIL")) return json({ error: "Edit rejected." }, 400);
    const index = record.messages.findIndex(m => m.entry_id === body.entry_id);
    if (index < 0) return json({ error: "User message not found in this session." }, 400);
    const target = record.messages[index];
    record = {
      ...record,
      messages: [
        ...record.messages.slice(0, index),
        { role: "user", content: body.message, attachments: target.attachments || [], entry_id: "u2-new" },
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
const chat = mountChatAtelier(mount, {
  nodeId: "n1",
  getConfig: () => ({ provider: "ollama", model: "m", thinking: "", local: false, vision: true }),
  getProviders: () => ({ ateliers: [{ id: "chat", label: "Chat" }], providers: [] }),
  notifications: { notify: (level, text) => notifications.push({ level, text }) },
});
chat.setActive(true);
window.__editCalls = editCalls;
window.__notifications = notifications;
window.__finishEditStream = () => { if (editPhase === "running") editPhase = "completed"; };
window.__inspect = () => {
  const turns = [...mount.querySelectorAll(".nxa-user-turn")];
  const assistantCards = [...mount.querySelectorAll(".nxa-msg.assistant")];
  const editor = mount.querySelector(".nxa-msg-edit-input");
  const save = mount.querySelector(".nxa-msg-edit-save");
  const cancel = mount.querySelector(".nxa-msg-edit-cancel");
  const error = mount.querySelector(".nxa-msg-edit-error");
  const hint = mount.querySelector(".nxa-msg-edit-hint");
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
        editorAttachmentButton: Boolean(turn.querySelector('.nxa-msg-edit-actions [data-action="attachments"]')),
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
    saveLabel: save?.textContent || "",
    saveDisabled: save ? save.disabled : null,
    saveRect: save?.getBoundingClientRect().toJSON() || null,
    saveFont: save ? getComputedStyle(save).fontSize : "",
    savePadding: save ? getComputedStyle(save).padding : "",
    cancelLabel: cancel?.textContent || "",
    cancelDisabled: cancel ? cancel.disabled : null,
    cancelRect: cancel?.getBoundingClientRect().toJSON() || null,
    cancelFont: cancel ? getComputedStyle(cancel).fontSize : "",
    editorPaddingRight: mount.querySelector(".nxa-msg.user.nxa-msg-editing")
      ? getComputedStyle(mount.querySelector(".nxa-msg.user.nxa-msg-editing")).paddingRight : "",
    normalMessagePaddingRight: turns[0]?.querySelector(".nxa-msg.user")
      ? getComputedStyle(turns[0].querySelector(".nxa-msg.user")).paddingRight : "",
    assistantMessagePaddingRight: assistantCards[0] ? getComputedStyle(assistantCards[0]).paddingRight : "",
    editorMaxWidth: mount.querySelector(".nxa-msg.user.nxa-msg-editing")
      ? getComputedStyle(mount.querySelector(".nxa-msg.user.nxa-msg-editing")).maxWidth : "",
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
  if (initial.userTurns[1].attachmentCount !== 1) failures.push(`seed attachment badge missing: ${JSON.stringify(initial.userTurns[1])}`);
  if (initial.userTurns.some(turn => turn.inlineAttachments !== 0)) failures.push(`inline attachments should be removed: ${JSON.stringify(initial.userTurns)}`);
  // Open editor on second user message.
  await page.evaluate(() => window.__clickEdit("u2"));
  await page.waitForSelector(".nxa-msg-edit-input", { timeout: 2000 });
  const opened = await page.evaluate(() => window.__inspect());
  if (opened.editorCount !== 1 || opened.userTurns[1].value !== "Deuxième question") failures.push(`editor did not open prefilled: ${JSON.stringify(opened)}`);
  if (opened.saveLabel !== "Save & regenerate" || opened.cancelLabel !== "Cancel") failures.push(`editor buttons wrong: ${JSON.stringify(opened)}`);
  if (!opened.saveRect || opened.saveRect.height < 30 || !opened.cancelRect || opened.cancelRect.height < 30) failures.push(`editor buttons should use standard node size: ${JSON.stringify({ save: opened.saveRect, cancel: opened.cancelRect })}`);
  if (opened.saveFont !== "12px" || opened.cancelFont !== "12px") failures.push(`editor buttons should use standard font size: ${JSON.stringify({ save: opened.saveFont, cancel: opened.cancelFont })}`);
  if (opened.editorPaddingRight !== "10px") failures.push(`editing card padding should be reset to standard 10px: ${opened.editorPaddingRight}`);
  if (opened.editorMaxWidth !== "75%") failures.push(`editing card max width should be 75%: ${opened.editorMaxWidth}`);
  if (opened.userTurnMarginRight !== "22px") failures.push(`editing user turn should keep external rail margin: ${opened.userTurnMarginRight}`);
  if (!opened.hint.includes("removes later messages") || !opened.hint.includes("regenerates")) failures.push(`editor hint missing: ${opened.hint}`);
  if (opened.activeClass !== "nxa-msg-edit-input") failures.push(`editor should receive focus: ${opened.activeClass}`);
  if (opened.userTurns[0].editDisabled !== true || !opened.userTurns[0].editTitle.includes("Finish editing")) failures.push(`other edit buttons should be disabled during edit: ${JSON.stringify(opened.userTurns[0])}`);
  if (!opened.userTurns[1].editorAttachmentButton) failures.push(`editor should expose attachment button: ${JSON.stringify(opened.userTurns[1])}`);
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
  // Reopen and save with Ctrl+Enter -> mock route + streaming regeneration.
  await page.evaluate(() => window.__clickEdit("u2"));
  await page.waitForSelector(".nxa-msg-edit-input", { timeout: 2000 });
  await page.evaluate(() => window.__setEditorValue("Deuxième question modifiée"));
  await page.evaluate(() => window.__editorKey("Enter", { ctrlKey: true }));
  await page.waitForFunction(() => window.__editCalls.length === 1, null, { timeout: 2000 });
  await page.waitForFunction(() => window.__inspect().liveText.length > 0, null, { timeout: 3000 });
  const calls = await page.evaluate(() => window.__editCalls);
  if (JSON.stringify(calls[0]) !== JSON.stringify({ session_id: "s1", entry_id: "u2", message: "Deuxième question modifiée" })) failures.push(`edit API body wrong: ${JSON.stringify(calls)}`);
  const streaming = await page.evaluate(() => window.__inspect());
  if (streaming.userTurns.length !== 2 || streaming.userTurns[1].text.includes("Deuxième question") === false) failures.push(`edited user not rendered after save: ${JSON.stringify(streaming.userTurns)}`);
  if (!streaming.userTurns[1].text.includes("Deuxième question modifiée")) failures.push(`edited user content wrong: ${JSON.stringify(streaming.userTurns)}`);
  if (streaming.userTurns[1].attachmentCount !== 1) failures.push(`attachments not preserved after edit: ${JSON.stringify(streaming.userTurns[1])}`);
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
  if (!done.userTurns[1].text.includes("Deuxième question modifiée") || done.userTurns[1].attachmentCount !== 1) failures.push(`final edited message lost content/attachments: ${JSON.stringify(done.userTurns[1])}`);
  // Validation error keeps editor open with error and history unchanged; Cancel restores.
  await page.evaluate(() => window.__clickEdit("u1"));
  await page.waitForSelector(".nxa-msg-edit-input", { timeout: 2000 });
  await page.evaluate(() => window.__setEditorValue("FAIL"));
  await page.evaluate(() => window.__clickSave());
  await page.waitForFunction(() => window.__editCalls.length === 2 && window.__inspect().error.includes("Edit rejected"), null, { timeout: 2000 });
  const failed = await page.evaluate(() => window.__inspect());
  if (failed.editorCount !== 1 || failed.userTurns[0].value !== "FAIL") failures.push(`validation error should keep editor/content: ${JSON.stringify(failed)}`);
  if (failed.error !== "Edit rejected." || !failed.status.includes("Edit rejected")) failures.push(`validation error feedback wrong: ${JSON.stringify(failed)}`);
  if (!failed.userTurns[1].text.includes("Deuxième question modifiée")) failures.push(`validation error must not mutate other history: ${JSON.stringify(failed.userTurns)}`);
  const notes = await page.evaluate(() => window.__notifications);
  if (!notes.some(n => n.level === "error" && n.text.includes("Edit rejected"))) failures.push(`validation error notification missing: ${JSON.stringify(notes)}`);
  await page.evaluate(() => window.__clickCancel());
  await page.waitForFunction(() => !window.__inspect().userTurns.some(t => t.hasEditor), null, { timeout: 2000 });
  const restored = await page.evaluate(() => window.__inspect());
  if (!restored.userTurns[0].text.includes("Première question")) failures.push(`cancel after error did not restore message: ${JSON.stringify(restored.userTurns)}`);
  if (failures.length) { console.error("CHAT EDIT FAILURES:\\n- " + failures.join("\\n- ")); process.exitCode = 1; }
  else console.log("Chat edit check OK", JSON.stringify({ users: done.userTurns.length, calls: calls.length, error: failed.error }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
