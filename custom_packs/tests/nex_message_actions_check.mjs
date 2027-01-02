// Headless check (PRD-035 T01): shared message action bar, copy feedback,
// edit action gating, icon pack integration and hover style.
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
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"></head>
<body style="margin:0;background:#141c27;color:#e2e8f2"><div id="mount"></div>
<script type="module">
import { createMessageActions, copyTextToClipboard } from "/nex_agent/shared/message-actions.js";
window.__copyTextToClipboard = copyTextToClipboard;
window.__events = { notify: [], edit: 0 };
window.__writeMode = "ok";
window.__copied = null;
Object.defineProperty(navigator, "clipboard", {
  configurable: true,
  value: {
    writeText: async text => {
      if (window.__writeMode === "fail") throw new Error("denied");
      window.__copied = text;
    },
  },
});
window.__api = { createMessageActions };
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
  const page = await browser.newPage({ viewport: { width: 900, height: 600 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const failures = [];
  const setup = await page.evaluate(() => {
    const mount = document.getElementById("mount");
    const { createMessageActions } = window.__api;
    const notify = (level, text) => window.__events.notify.push({ level, text });
    const user = createMessageActions({
      role: "user", content: "Bonjour **monde**", canEdit: true, editDisabled: true,
      onEdit: () => { window.__events.edit += 1; }, notify,
    });
    const assistant = createMessageActions({ role: "assistant", content: "", notify });
    const editEnabled = createMessageActions({
      role: "user", content: "Editable", canEdit: true, editDisabled: false,
      onEdit: () => { window.__events.edit += 1; }, notify,
    });
    window.__refs = { user, assistant, editEnabled };
    mount.append(user.element, assistant.element, editEnabled.element);
    return {
      userTag: user.element.tagName,
      userClass: user.element.className,
      userRole: user.element.dataset.role,
      assistantClass: assistant.element.className,
      userButtons: [...user.element.querySelectorAll("button")].map(b => ({
        action: b.dataset.action, title: b.title, aria: b.getAttribute("aria-label"),
        disabled: b.disabled, rect: b.getBoundingClientRect().toJSON(),
        svg: b.querySelector("svg") ? b.querySelector("use")?.getAttribute("href") || "" : "",
      })),
      assistantButtons: [...assistant.element.querySelectorAll("button")].map(b => b.dataset.action),
      feedbackRole: user.element.querySelector(".nxa-msg-action-feedback")?.getAttribute("role") || "",
      feedbackLive: user.element.querySelector(".nxa-msg-action-feedback")?.getAttribute("aria-live") || "",
      userJustify: getComputedStyle(user.element).justifyContent,
      cssRules: [...document.styleSheets].reduce((n, sheet) => { try { return n + sheet.cssRules.length; } catch { return n; } }, 0),
    };
  });
  if (setup.userTag.toUpperCase() !== "DIV" || !setup.userClass.includes("nxa-msg-actions-user") || setup.userRole !== "user") failures.push(`user actions markup wrong: ${JSON.stringify(setup)}`);
  if (!setup.assistantClass.includes("nxa-msg-actions-assistant")) failures.push(`assistant actions markup wrong: ${JSON.stringify(setup)}`);
  if (JSON.stringify(setup.userButtons.map(b => b.action)) !== JSON.stringify(["copy", "edit"])) failures.push(`user actions order/buttons wrong: ${JSON.stringify(setup.userButtons)}`);
  if (JSON.stringify(setup.assistantButtons) !== JSON.stringify(["copy"])) failures.push(`assistant should only expose copy: ${JSON.stringify(setup.assistantButtons)}`);
  if (setup.userButtons[0].title !== "Copy message" || setup.userButtons[0].aria !== "Copy message" || setup.userButtons[1].title !== "Edit unavailable while the conversation is busy" || setup.userButtons[1].aria !== "Edit unavailable while the conversation is busy") failures.push(`action tooltips/aria wrong: ${JSON.stringify(setup.userButtons)}`);
  if (!setup.userButtons[0].svg.endsWith("/assets/icons/copy.svg#icon-copy")) failures.push(`copy icon asset not used: ${setup.userButtons[0].svg}`);
  if (!setup.userButtons[1].svg.endsWith("/assets/icons/edit.svg#icon-edit")) failures.push(`edit icon asset not used: ${setup.userButtons[1].svg}`);
  if (!setup.userButtons[1].disabled) failures.push("edit should be disabled when editDisabled is true");
  if (!setup.userButtons.every(b => Math.abs(b.rect.width - 24) <= 1 && Math.abs(b.rect.height - 24) <= 1)) failures.push(`action buttons not square 24px: ${JSON.stringify(setup.userButtons)}`);
  if (setup.feedbackRole !== "status" || setup.feedbackLive !== "polite") failures.push(`copy feedback should be a live status: ${JSON.stringify(setup)}`);
  if (setup.userJustify !== "flex-start") failures.push(`user message actions should align left: ${setup.userJustify}`);
  if (setup.cssRules <= 0) failures.push("message actions style not injected");
  const assistantDisabled = await page.evaluate(() => window.__refs.assistant.copyButton.disabled);
  if (!assistantDisabled) failures.push("copy should be disabled when assistant content is empty");
  // Copy user message and transient feedback.
  await page.locator('.nxa-msg-actions-user [data-action="copy"]').first().click();
  await page.waitForFunction(() => window.__copied === "Bonjour **monde**", null, { timeout: 1000 });
  const copied = await page.evaluate(() => {
    const button = window.__refs.user.copyButton;
    const status = window.__refs.user.element.querySelector(".nxa-msg-action-feedback");
    return {
      title: button.title, aria: button.getAttribute("aria-label"),
      copied: button.classList.contains("copied"), status: status.textContent,
    };
  });
  if (copied.title !== "Copied" || copied.aria !== "Copied" || !copied.copied || copied.status !== "Copied") failures.push(`copy success feedback wrong: ${JSON.stringify(copied)}`);
  // Assistant setContent updates copy availability and copies raw markdown.
  await page.evaluate(() => window.__refs.assistant.setContent("Réponse **Markdown**"));
  const assistantEnabled = await page.evaluate(() => !window.__refs.assistant.copyButton.disabled);
  if (!assistantEnabled) failures.push("assistant copy should enable once content arrives");
  await page.locator('.nxa-msg-actions-assistant [data-action="copy"]').click();
  await page.waitForFunction(() => window.__copied === "Réponse **Markdown**", null, { timeout: 1000 });
  // Edit enabled click + disabled state update.
  await page.locator('.nxa-msg-actions-user [data-action="edit"]').nth(1).click();
  const editClicks = await page.evaluate(() => window.__events.edit);
  if (editClicks !== 1) failures.push(`enabled edit should call onEdit once: ${editClicks}`);
  const editState = await page.evaluate(() => {
    const ref = window.__refs.editEnabled;
    ref.setEditState({ disabled: true, title: "Edit unavailable while generating" });
    const before = { disabled: ref.editButton.disabled, title: ref.editButton.title, aria: ref.editButton.getAttribute("aria-label") };
    ref.editButton.click();
    return { before, clicks: window.__events.edit };
  });
  if (!editState.before.disabled || editState.before.title !== "Edit unavailable while generating" || editState.before.aria !== "Edit unavailable while generating" || editState.clicks !== 1) failures.push(`edit state update wrong: ${JSON.stringify(editState)}`);
  // Hover: color only, no background.
  await page.locator('.nxa-msg-actions-user [data-action="copy"]').first().hover();
  await page.waitForTimeout(80);
  const hoverStyle = await page.evaluate(() => {
    const button = window.__refs.user.copyButton;
    const style = getComputedStyle(button);
    return { background: style.backgroundColor, color: style.color };
  });
  if (hoverStyle.background !== "rgba(0, 0, 0, 0)" && hoverStyle.background !== "transparent") failures.push(`action hover should not show background: ${JSON.stringify(hoverStyle)}`);
  if (hoverStyle.color !== "rgb(226, 232, 242)") failures.push(`action hover should brighten icon: ${JSON.stringify(hoverStyle)}`);
  await page.mouse.move(0, 0);
  // Copy failure feedback + notification.
  await page.evaluate(() => {
    window.__writeMode = "fail";
    document.execCommand = () => false;
    window.__refs.assistant.setContent("échec");
  });
  await page.locator('.nxa-msg-actions-assistant [data-action="copy"]').click();
  await page.waitForFunction(() => window.__events.notify.length > 0, null, { timeout: 1000 });
  const failure = await page.evaluate(() => {
    const button = window.__refs.assistant.copyButton;
    const status = window.__refs.assistant.element.querySelector(".nxa-msg-action-feedback");
    return { title: button.title, aria: button.getAttribute("aria-label"), copied: button.classList.contains("copied"), status: status.textContent, notify: window.__events.notify[0] };
  });
  if (failure.title !== "Copy failed" || failure.aria !== "Copy failed" || failure.copied || failure.status !== "Copy failed") failures.push(`copy failure feedback wrong: ${JSON.stringify(failure)}`);
  if (failure.notify.level !== "error" || failure.notify.text !== "Could not copy message.") failures.push(`copy failure notification wrong: ${JSON.stringify(failure.notify)}`);
  // Feedback restores after timeout.
  await page.waitForTimeout(1350);
  const restored = await page.evaluate(() => {
    const button = window.__refs.user.copyButton;
    const status = window.__refs.user.element.querySelector(".nxa-msg-action-feedback");
    return { title: button.title, aria: button.getAttribute("aria-label"), copied: button.classList.contains("copied"), status: status.textContent };
  });
  if (restored.title !== "Copy message" || restored.aria !== "Copy message" || restored.copied || restored.status !== "") failures.push(`copy feedback did not restore: ${JSON.stringify(restored)}`);
  if (failures.length) { console.error("MESSAGE ACTIONS FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Message actions check OK", JSON.stringify({ buttons: setup.userButtons.length, copy: copied.status, failure: failure.status }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
