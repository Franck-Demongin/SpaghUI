// Headless check (PRD-047 T01): shared search bar component behavior/CSS.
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
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><link rel="stylesheet" href="/host.css"><meta charset="utf-8"></head><body style="margin:0">
<div id="mount"></div>
<script type="module">
import { createSearchBar } from "/nex_agent/shared/search-bar.js";
window.__events = { input: [], clear: 0, escape: 0, icon: 0 };
const bar = createSearchBar({
  placeholder: "Search sessions…",
  ariaLabel: "Search sessions",
  clearLabel: "Clear search",
  className: "nxa-session-search",
  debounceMs: 200,
  onInput: value => window.__events.input.push(value),
  onClear: () => { window.__events.clear += 1; },
  onEscapeEmpty: () => { window.__events.escape += 1; },
});
const quick = createSearchBar({
  placeholder: "Filter models…",
  ariaLabel: "Filter models",
  iconLabel: "Close search",
  debounceMs: 0,
  onInput: value => window.__events.input.push("quick:" + value),
  onIconClick: () => { window.__events.icon += 1; },
});
document.getElementById("mount").append(bar.root, quick.root);
window.__bar = bar;
window.__quick = quick;
window.__inspect = () => {
  const root = document.querySelector(".nxa-search-bar");
  const input = root.querySelector(".nxa-search-bar-input");
  const clear = root.querySelector(".nxa-search-bar-clear");
  const icon = root.querySelector(".nxa-search-bar-icon");
  const rect = el => { const r = el?.getBoundingClientRect(); return r ? { left:r.left, right:r.right, top:r.top, bottom:r.bottom, width:r.width, height:r.height } : null; };
  const style = el => el ? getComputedStyle(el) : null;
  return {
    rootClass: root.className,
    childClasses: [...root.children].map(el => el.className),
    iconSvg: Boolean(icon?.querySelector("svg")),
    iconTag: icon?.tagName || "",
    iconAriaHidden: icon?.getAttribute("aria-hidden") || "",
    quickIconTag: document.querySelectorAll(".nxa-search-bar")[1]?.querySelector(".nxa-search-bar-icon")?.tagName || "",
    quickIconLabel: document.querySelectorAll(".nxa-search-bar")[1]?.querySelector(".nxa-search-bar-icon")?.getAttribute("aria-label") || "",
    placeholder: input.placeholder,
    ariaLabel: input.getAttribute("aria-label"),
    autocomplete: input.autocomplete,
    spellcheck: input.spellcheck,
    clearHidden: clear.hidden,
    clearTitle: clear.title,
    clearAria: clear.getAttribute("aria-label"),
    clearText: clear.textContent,
    inputValue: input.value,
    inputRect: rect(input),
    iconRect: rect(icon),
    clearRect: rect(clear),
    inputStyle: (() => { const s = style(input); return s ? { height:s.height, paddingLeft:s.paddingLeft, paddingRight:s.paddingRight, background:s.backgroundColor, borderRadius:s.borderRadius, outlineStyle:s.outlineStyle, borderColor:s.borderTopColor } : null; })(),
    clearStyle: (() => { const s = style(clear); return s ? { width:s.width, height:s.height, background:s.backgroundColor, borderWidth:s.borderTopWidth, borderStyle:s.borderTopStyle } : null; })(),
    activeClass: document.activeElement?.className || "",
    events: JSON.parse(JSON.stringify(window.__events)),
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
  const page = await browser.newPage({ viewport: { width: 900, height: 600 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const failures = [];
  const initial = await page.evaluate(() => window.__inspect());
  if (initial.rootClass !== "nxa-search-bar nxa-session-search") failures.push(`root class wrong: ${initial.rootClass}`);
  if (!initial.iconSvg || !initial.childClasses.includes("nxa-search-bar-icon") || !initial.childClasses.includes("nxa-search-bar-input") || !initial.childClasses.includes("nxa-search-bar-clear")) failures.push(`search bar structure wrong: ${JSON.stringify(initial)}`);
  if (initial.iconTag !== "SPAN" || initial.iconAriaHidden !== "true" || initial.quickIconTag !== "BUTTON" || initial.quickIconLabel !== "Close search") failures.push(`search icon variant wrong: ${JSON.stringify(initial)}`);
  if (initial.placeholder !== "Search sessions…" || initial.ariaLabel !== "Search sessions") failures.push(`labels wrong: ${JSON.stringify(initial)}`);
  if (initial.autocomplete !== "off" || initial.spellcheck !== false) failures.push(`input attributes wrong: ${JSON.stringify(initial)}`);
  if (!initial.clearHidden || initial.clearTitle !== "Clear search" || initial.clearAria !== "Clear search" || initial.clearText !== "×") failures.push(`clear button initial state wrong: ${JSON.stringify(initial)}`);
  if (!initial.inputRect || !initial.iconRect) failures.push(`input/icon missing: ${JSON.stringify(initial)}`);
  if (initial.iconRect.left < initial.inputRect.left - 0.5 || initial.iconRect.right > initial.inputRect.right + 0.5 || initial.iconRect.top < initial.inputRect.top - 0.5 || initial.iconRect.bottom > initial.inputRect.bottom + 0.5) failures.push(`icon not inside input: ${JSON.stringify({ icon: initial.iconRect, input: initial.inputRect })}`);
  if (initial.inputStyle.height !== "28px" || initial.inputStyle.background !== "rgb(15, 22, 32)" || initial.inputStyle.borderRadius !== "4px" || parseFloat(initial.inputStyle.paddingLeft) < 24 || parseFloat(initial.inputStyle.paddingRight) < 32) failures.push(`shared search input CSS wrong: ${JSON.stringify(initial.inputStyle)}`);
  // Debounce: no callback before 200ms, reset on second input, then value.
  await page.evaluate(() => { const el = document.querySelector(".nxa-search-bar-input"); el.focus(); el.value = "a"; el.dispatchEvent(new Event("input", { bubbles: true })); });
  await page.waitForTimeout(80);
  let state = await page.evaluate(() => window.__inspect());
  if (state.events.input.length !== 0) failures.push(`debounce fired too early: ${JSON.stringify(state.events)}`);
  await page.evaluate(() => { const el = document.querySelector(".nxa-search-bar-input"); el.value = "alpha"; el.dispatchEvent(new Event("input", { bubbles: true })); });
  await page.waitForTimeout(120);
  state = await page.evaluate(() => window.__inspect());
  if (state.events.input.length !== 0) failures.push(`debounce reset failed: ${JSON.stringify(state.events)}`);
  await page.waitForTimeout(140);
  state = await page.evaluate(() => window.__inspect());
  if (JSON.stringify(state.events.input) !== JSON.stringify(["alpha"])) failures.push(`debounced input callback wrong: ${JSON.stringify(state.events)}`);
  if (state.clearHidden) failures.push("clear button should show with query");
  // Clear overlays input, square 18, transparent/no border, click clears/focus/callback.
  if (!state.clearRect || state.clearRect.left < state.inputRect.left || state.clearRect.right > state.inputRect.right) failures.push(`clear not overlaid: ${JSON.stringify({ clear: state.clearRect, input: state.inputRect })}`);
  if (state.clearStyle.width !== "18px" || state.clearStyle.height !== "18px" || state.clearStyle.background !== "rgba(0, 0, 0, 0)" || state.clearStyle.borderWidth !== "0px" || state.clearStyle.borderStyle !== "none") failures.push(`clear CSS wrong: ${JSON.stringify(state.clearStyle)}`);
  await page.locator(".nxa-session-search .nxa-search-bar-clear").click();
  state = await page.evaluate(() => window.__inspect());
  if (state.inputValue !== "" || !state.clearHidden || state.events.clear !== 1 || !state.activeClass.includes("nxa-search-bar-input")) failures.push(`clear behavior wrong: ${JSON.stringify(state)}`);
  if (state.inputStyle.outlineStyle !== "none") failures.push(`search input focus outline should be removed: ${JSON.stringify(state.inputStyle)}`);
  // Escape with value clears; Escape empty calls onEscapeEmpty; typing doesn't clear timer wrongly.
  await page.locator(".nxa-session-search .nxa-search-bar-input").fill("beta");
  await page.keyboard.press("Escape");
  state = await page.evaluate(() => window.__inspect());
  if (state.inputValue !== "" || !state.clearHidden || state.events.clear !== 2) failures.push(`Escape with value wrong: ${JSON.stringify(state)}`);
  await page.keyboard.press("Escape");
  state = await page.evaluate(() => window.__inspect());
  if (state.events.escape !== 1) failures.push(`Escape empty callback wrong: ${JSON.stringify(state)}`);
  // Immediate mode calls onInput synchronously; optional icon button triggers onIconClick.
  await page.evaluate(() => { const el = document.querySelectorAll(".nxa-search-bar-input")[1]; el.value = "qwen"; el.dispatchEvent(new Event("input", { bubbles: true })); });
  state = await page.evaluate(() => window.__inspect());
  if (!state.events.input.includes("quick:qwen")) failures.push(`immediate mode failed: ${JSON.stringify(state.events)}`);
  await page.locator(".nxa-search-bar .nxa-search-bar-icon-button").click();
  state = await page.evaluate(() => window.__inspect());
  if (state.events.icon !== 1) failures.push(`icon button click callback failed: ${JSON.stringify(state.events)}`);
  // setValue/emit and dispose cancels timer + listeners.
  const lifecycle = await page.evaluate(async () => {
    const bar = window.__bar;
    const events = window.__events;
    events.input.length = 0;
    bar.setValue("x", { emit: true });
    const afterSet = { value: bar.value(), input: [...events.input] };
    bar.input.value = "pending";
    bar.input.dispatchEvent(new Event("input", { bubbles: true }));
    bar.dispose();
    await new Promise(resolve => setTimeout(resolve, 260));
    bar.input.value = "ignored";
    bar.input.dispatchEvent(new Event("input", { bubbles: true }));
    await new Promise(resolve => setTimeout(resolve, 30));
    return { afterSet, inputAfterDispose: [...events.input] };
  });
  if (JSON.stringify(lifecycle.afterSet.input) !== JSON.stringify(["x"]) || lifecycle.inputAfterDispose.some(v => v === "pending" || v === "ignored")) failures.push(`lifecycle/dispose wrong: ${JSON.stringify(lifecycle)}`);
  if (failures.length) { console.error("SEARCH BAR FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Search bar check OK");
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
