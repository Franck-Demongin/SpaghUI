// Headless check (PRD-050 T01): shared Toast stack component/notifier.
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
const hostCss = fs.readFileSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "spaghui_app", "web", "style.css"), "utf8");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/host.css"><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"></head><body style="margin:0;background:#141c27">
<div id="editor" style="position:relative;width:640px;height:360px"></div>
<script type="module">
import { createToastStack } from "/nex_agent/shared/toast.js";
import { createNotifier } from "/nex_agent/notifications.js";
const editor = document.getElementById("editor");
window.__stackBottom = createToastStack({ container: editor, position: "bottom-left", reducedMotion: false, onDismiss: id => window.__stackBottomDismissed.push(id) });
window.__stackBottomDismissed = [];
window.__notifier = createNotifier({ container: editor, position: "top-right", autoDismissMs: { info: 400, success: 400, warning: 400, alert: 400 } });
window.__fast = createNotifier({ container: editor, position: "top-right", autoDismissMs: { info: 80, success: 80, warning: 80, alert: 80 } });
window.__inspect = () => {
  const stack = document.querySelector("#editor .nxa-toast-stack-top-right");
  const editorRect = editor.getBoundingClientRect();
  const itemsScope = "#editor .nxa-toast-stack-top-right .nxa-toast";
  const rect = el => { const r = el?.getBoundingClientRect(); return r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height } : null; };
  const items = [...document.querySelectorAll(itemsScope)].map(el => {
    const style = getComputedStyle(el);
    const close = el.querySelector(".nxa-toast-close");
    const closeStyle = close ? getComputedStyle(close) : null;
    const textEl = el.querySelector(".nxa-toast-text");
    const textStyle = textEl ? getComputedStyle(textEl) : null;
    return {
      id: el.dataset.notificationId || "", level: el.dataset.level || "", text: textEl?.textContent || "",
      role: el.getAttribute("role"), ariaLive: el.getAttribute("aria-live"),
      animationName: style.animationName, animationDuration: style.animationDuration,
      background: style.backgroundColor,
      leaving: el.classList.contains("nxa-toast-leaving"),
      closeLabel: close?.getAttribute("aria-label") || "", closeTag: close?.tagName || "",
      closeStyle: closeStyle ? { width: closeStyle.width, height: closeStyle.height, minHeight: closeStyle.minHeight } : null,
      icon: el.querySelector(".nxa-toast-icon")?.textContent || "",
      textStyle: textStyle ? { lineClamp: textStyle.webkitLineClamp || textStyle.lineClamp || "", overflow: textStyle.overflow, height: textEl.getBoundingClientRect().height, lineHeight: textStyle.lineHeight } : null,
      rect: rect(el),
    };
  });
  return {
    stackClass: stack?.className || "", stackPosition: stack?.dataset.position || "",
    stackRect: rect(stack), editorRect: rect(editor),
    items,
    activeCount: window.__notifier.list().length,
    topOrder: [...document.querySelectorAll("#editor .nxa-toast-stack-top-right .nxa-toast")].map(el => el.dataset.notificationId),
  };
};
window.__bottomInspect = () => {
  const stack = document.querySelector("#editor .nxa-toast-stack");
  const rect = el => { const r = el?.getBoundingClientRect(); return r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height } : null; };
  return {
    exists: Boolean(stack), position: stack?.dataset.position || "", fixed: stack?.classList.contains("nxa-toast-stack-fixed") || false,
    stackRect: rect(stack), editorRect: rect(document.getElementById("editor")),
    order: [...document.querySelectorAll("#editor .nxa-toast")].map(el => el.dataset.notificationId),
    texts: [...document.querySelectorAll("#editor .nxa-toast-text")].map(el => el.textContent),
  };
};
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
  const page = await browser.newPage({ viewport: { width: 1100, height: 760 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const failures = [];
  const info = await page.evaluate(() => {
    const n = window.__notifier;
    n.info("Info message");
    n.success("Success message");
    n.warning("Warning message ".repeat(30));
    n.error("Alert alias message");
    n.alert("Alert message");
    return window.__inspect();
  });
  if (!info.stackClass.includes("nxa-toast-stack-top-right") || info.stackClass.includes("nxa-toast-stack-fixed") || info.stackPosition !== "top-right") failures.push(`editor-relative stack/position wrong: ${JSON.stringify({ cls: info.stackClass, pos: info.stackPosition })}`);
  if (!info.editorRect || !info.stackRect || info.stackRect.top < info.editorRect.top - 0.5 || info.stackRect.top > info.editorRect.top + 18 || info.stackRect.right > info.editorRect.right + 0.5 || info.stackRect.left < info.editorRect.left - 0.5) failures.push(`stack not anchored top-right inside editor: ${JSON.stringify({ stack: info.stackRect, editor: info.editorRect })}`);
  if (info.items.length !== 5) failures.push(`toast count wrong: ${JSON.stringify(info.items)}`);
  if (JSON.stringify(info.topOrder) !== JSON.stringify(["n_5", "n_4", "n_3", "n_2", "n_1"])) failures.push(`top-anchored newest-first order wrong: ${JSON.stringify(info.topOrder)}`);
  const byId = Object.fromEntries(info.items.map(item => [item.id, item]));
  if (byId.n_1.level !== "info" || byId.n_2.level !== "success" || byId.n_3.level !== "warning" || byId.n_4.level !== "alert" || byId.n_5.level !== "alert") failures.push(`levels wrong: ${JSON.stringify(info.items.map(i => [i.id, i.level]))}`);
  if (byId.n_1.role !== "status" || byId.n_1.ariaLive !== "polite" || byId.n_4.role !== "alert" || byId.n_4.ariaLive !== "assertive") failures.push(`roles/aria wrong: ${JSON.stringify({ n1: byId.n_1, n4: byId.n_4 })}`);
  if (byId.n_1.closeTag !== "BUTTON" || byId.n_1.closeLabel !== "Dismiss notification" || !byId.n_1.closeStyle || byId.n_1.closeStyle.width !== "20px" || byId.n_1.closeStyle.height !== "20px" || byId.n_1.closeStyle.minHeight !== "0px") failures.push(`close button wrong: ${JSON.stringify(byId.n_1.closeStyle)}`);
  if (byId.n_1.icon !== "i" || byId.n_2.icon !== "✓" || byId.n_3.icon !== "!" || byId.n_4.icon !== "×") failures.push(`level glyphs wrong: ${JSON.stringify(info.items.map(i => i.icon))}`);
  if (new Set(info.items.map(item => item.background)).size < 4) failures.push(`toast status backgrounds not distinct by level: ${JSON.stringify(info.items.map(i => [i.level, i.background]))}`);
  if (!byId.n_3.textStyle || byId.n_3.textStyle.lineClamp !== "2" || byId.n_3.textStyle.overflow !== "hidden" || byId.n_3.textStyle.height > parseFloat(byId.n_3.textStyle.lineHeight) * 2 + 3) failures.push(`toast text must be clamped to two lines: ${JSON.stringify(byId.n_3.textStyle)}`);
  if (!byId.n_1.animationName.includes("nxa-toast-in") || byId.n_1.animationDuration === "0s") failures.push(`enter animation missing: ${JSON.stringify({ name: byId.n_1.animationName, dur: byId.n_1.animationDuration })}`);
  if (!info.stackRect || info.stackRect.top < 0 || info.stackRect.right > 1100) failures.push(`default top-right stack geometry wrong: ${JSON.stringify(info.stackRect)}`);
  // Close button: immediate leaving state then removal, service list sync.
  const leave = await page.evaluate(async () => {
    const close = document.querySelector('.nxa-toast[data-notification-id="n_4"] .nxa-toast-close');
    close.click();
    await new Promise(resolve => setTimeout(resolve, 20));
    const leavingEl = document.querySelector('.nxa-toast[data-notification-id="n_4"]');
    const snapshot = { leaving: Boolean(leavingEl?.classList.contains("nxa-toast-leaving")), anim: leavingEl ? getComputedStyle(leavingEl).animationName : "", active: window.__notifier.list().length };
    await new Promise(resolve => setTimeout(resolve, 260));
    return { ...snapshot, gone: !document.querySelector('.nxa-toast[data-notification-id="n_4"]') };
  });
  if (!leave.leaving || !leave.anim.includes("nxa-toast-out") || leave.active !== 4 || !leave.gone) failures.push(`manual close/leave animation wrong: ${JSON.stringify(leave)}`);
  // TTL expiry (fast override 80ms) removes toast and active record.
  const expiry = await page.evaluate(async () => {
    window.__fast.info("short lived");
    const added = window.__fast.list().length;
    await new Promise(resolve => setTimeout(resolve, 280));
    const removed = ![...document.querySelectorAll(".nxa-toast-text")].some(el => el.textContent === "short lived");
    return { added, removed, active: window.__fast.list().length };
  });
  if (expiry.added !== 1 || !expiry.removed) failures.push(`ttl expiry wrong: ${JSON.stringify(expiry)}`);
  // Bottom-left in custom container: newest appended at anchor; not fixed; inside editor.
  const bottom = await page.evaluate(() => {
    window.__stackBottom.add({ id: "b1", level: "info", text: "First", durationMs: 0, persistent: true });
    window.__stackBottom.add({ id: "b2", level: "success", text: "Second", durationMs: 0, persistent: true });
    window.__stackBottom.add({ id: "b3", level: "warning", text: "Third", durationMs: 0, persistent: true });
    return window.__bottomInspect();
  });
  if (!bottom.exists || bottom.fixed || bottom.position !== "bottom-left") failures.push(`custom container/position wrong: ${JSON.stringify(bottom)}`);
  if (JSON.stringify(bottom.order) !== JSON.stringify(["b1", "b2", "b3"]) || JSON.stringify(bottom.texts) !== JSON.stringify(["First", "Second", "Third"])) failures.push(`bottom-anchored order wrong: ${JSON.stringify(bottom)}`);
  if (!bottom.stackRect || !bottom.editorRect || bottom.stackRect.left < bottom.editorRect.left || bottom.stackRect.bottom > bottom.editorRect.bottom + 1) failures.push(`bottom-left stack not inside editor: ${JSON.stringify({ stack: bottom.stackRect, editor: bottom.editorRect })}`);
  if (Math.abs(bottom.stackRect.bottom - (bottom.editorRect.bottom - 16)) > 1.5) failures.push(`bottom-left stack not anchored bottom: ${JSON.stringify({ stack: bottom.stackRect, editor: bottom.editorRect })}`);
  // Destroy removes stacks/elements.
  const destroyed = await page.evaluate(() => {
    window.__notifier.destroy();
    window.__fast.destroy();
    window.__stackBottom.destroy();
    return { topGone: !document.querySelector("#editor .nxa-toast-stack-top-right"), bottomGone: !document.querySelector("#editor .nxa-toast-stack-bottom-left") };
  });
  if (!destroyed.topGone || !destroyed.bottomGone) failures.push(`destroy did not remove stacks: ${JSON.stringify(destroyed)}`);
  if (failures.length) { console.error("TOAST FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Toast check OK");
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
