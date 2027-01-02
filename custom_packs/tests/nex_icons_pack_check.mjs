// Headless check (PRD-036 T01): icon helper markup, CSS injection and mask.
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
<body style="margin:0;color:rgb(0,128,0);font-size:20px"><div id="mount"></div>
<script type="module">
import { iconSvg, iconEl, ensureIconStyles, iconUrl, iconStylesUrl } from "/shared/icons.js";
window.__api = { iconSvg, iconEl, ensureIconStyles, iconUrl, iconStylesUrl };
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
  const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const failures = [];
  const result = await page.evaluate(async () => {
    const { iconSvg, iconEl, ensureIconStyles, iconUrl, iconStylesUrl } = window.__api;
    const mount = document.getElementById("mount");
    const first = ensureIconStyles();
    const second = ensureIconStyles();
    const send = iconSvg("send", { className: "probe-send" });
    const search = iconSvg("search", { label: "Search", ariaHidden: false });
    const cssIcon = iconEl("search", { className: "probe-css" });
    mount.append(send, search, cssIcon);
    await new Promise(resolve => {
      const finish = () => resolve();
      if (first.sheet) finish();
      else first.addEventListener("load", finish, { once: true });
      setTimeout(finish, 1500);
    });
    const use = send.querySelector("use");
    const maskEl = cssIcon;
    const maskStyle = getComputedStyle(maskEl);
    const svgStyle = getComputedStyle(send);
    let invalidRejected = false;
    try { iconSvg("../bad"); } catch (error) { invalidRejected = error instanceof TypeError; }
    return {
      sameLink: first === second,
      linkCount: document.querySelectorAll("#nex-icons-style").length,
      linkHref: first.href,
      stylesUrl: iconStylesUrl(),
      sendUrl: iconUrl("send"),
      sendTag: send.tagName,
      sendClass: send.getAttribute("class"),
      sendViewBox: send.getAttribute("viewBox"),
      sendAriaHidden: send.getAttribute("aria-hidden"),
      sendRect: send.getBoundingClientRect().toJSON(),
      useHref: use?.getAttribute("href") || "",
      useBBox: use && typeof use.getBBox === "function" ? (() => { const b = use.getBBox(); return { width: b.width, height: b.height }; })() : null,
      searchRole: search.getAttribute("role"),
      searchLabel: search.getAttribute("aria-label"),
      searchAriaHidden: search.getAttribute("aria-hidden"),
      cssTag: cssIcon.tagName,
      cssClass: cssIcon.className,
      cssAriaHidden: cssIcon.getAttribute("aria-hidden"),
      cssMask: maskStyle.maskImage || maskStyle.webkitMaskImage || "",
      cssRect: maskEl.getBoundingClientRect().toJSON(),
      svgColor: svgStyle.color,
      svgWidth: svgStyle.width,
      sheetRules: first.sheet ? first.sheet.cssRules.length : 0,
      invalidRejected,
    };
  });
  if (!result.sameLink || result.linkCount !== 1) failures.push(`styles link injection not idempotent: ${JSON.stringify(result)}`);
  if (result.linkHref !== result.stylesUrl) failures.push(`styles link href wrong: ${result.linkHref} vs ${result.stylesUrl}`);
  if (!result.sendUrl.endsWith("/assets/icons/send.svg")) failures.push(`send URL wrong: ${result.sendUrl}`);
  if (result.sendTag !== "svg" || !String(result.sendClass).includes("nxi-svg") || !String(result.sendClass).includes("probe-send")) failures.push(`send svg attributes wrong: ${JSON.stringify(result)}`);
  if (result.sendViewBox !== "0 0 24 24" || result.sendAriaHidden !== "true") failures.push(`send svg accessibility/viewBox wrong: ${JSON.stringify(result)}`);
  if (!result.useHref.endsWith("/assets/icons/send.svg#icon-send")) failures.push(`use href wrong: ${result.useHref}`);
  if (!(result.sendRect.width > 0 && result.sendRect.height > 0 && Math.abs(result.sendRect.width - 20) <= 1)) failures.push(`send icon not sized by CSS 1em: ${JSON.stringify(result.sendRect)}`);
  if (result.svgColor !== "rgb(0, 128, 0)") failures.push(`icon color should inherit currentColor: ${result.svgColor}`);
  if (result.searchRole !== "img" || result.searchLabel !== "Search" || result.searchAriaHidden) failures.push(`labeled icon accessibility wrong: ${JSON.stringify(result)}`);
  if (result.cssTag.toUpperCase() !== "SPAN" || !String(result.cssClass).includes("nxi-search") || !String(result.cssClass).includes("probe-css")) failures.push(`iconEl markup wrong: ${JSON.stringify(result)}`);
  if (!result.cssMask.includes("/assets/icons/search.svg")) failures.push(`iconEl CSS mask not resolved to asset: ${result.cssMask}`);
  if (!(result.cssRect.width > 0 && result.cssRect.height > 0 && Math.abs(result.cssRect.width - 20) <= 1)) failures.push(`CSS mask icon not sized 1em: ${JSON.stringify(result.cssRect)}`);
  if (result.sheetRules <= 0) failures.push(`icons.css not loaded: ${result.sheetRules}`);
  if (!result.invalidRejected) failures.push("invalid icon name was not rejected");
  if (failures.length) { console.error("ICONS PACK FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Icons pack check OK", JSON.stringify({ send: result.sendRect.width, css: result.cssRect.width, rules: result.sheetRules }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
