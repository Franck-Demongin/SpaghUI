// Headless check: icons catalog page (grid, search/filter, detail drawer,
// three preview sizes, metadata/usage, SVG copy, no grid layout shift).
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
const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const catalog = path.join(repo, "custom_packs", "nex", "examples", "icons.html");
const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  if (urlPath === "/" || urlPath === "/icons.html") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(fs.readFileSync(catalog));
    return;
  }
  if (urlPath.startsWith("/web/")) {
    const asset = path.join(repo, "custom_packs", "nex", urlPath.slice(1).replace(/^web\//, "web/"));
    if (fs.existsSync(asset) && fs.statSync(asset).isFile()) {
      res.writeHead(200, { "Content-Type": asset.endsWith(".css") ? "text/css; charset=utf-8" : "text/plain; charset=utf-8" });
      res.end(fs.readFileSync(asset));
      return;
    }
  }
  res.writeHead(404); res.end("not found");
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
let browser;
try {
  browser = await playwright.firefox.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 820 } });
  await page.addInitScript(() => {
    window.__copied = "";
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: async text => { window.__copied = text; } },
    });
  });
  await page.goto(`http://127.0.0.1:${port}/icons.html`);
  await page.waitForFunction(() => document.querySelectorAll(".icon-card").length === 46, null, { timeout: 5000 });
  const failures = [];
  // Theme toggle: dark -> light -> persistence on reload -> back to dark.
  const initialTheme = await page.evaluate(() => ({
    theme: document.documentElement.dataset.theme || "",
    bg: getComputedStyle(document.body).backgroundColor,
    label: document.getElementById("themeLabel").textContent,
    pressed: document.getElementById("themeToggle").getAttribute("aria-pressed"),
  }));
  if (initialTheme.theme !== "" || initialTheme.bg !== "rgb(11, 17, 24)" || initialTheme.label !== "Clair" || initialTheme.pressed !== "false") failures.push(`initial dark theme wrong: ${JSON.stringify(initialTheme)}`);
  await page.click("#themeToggle");
  await page.waitForFunction(() => document.documentElement.dataset.theme === "light", null, { timeout: 2000 });
  await page.waitForTimeout(180);
  const light = await page.evaluate(() => {
    const card = document.querySelector(".icon-card");
    return {
      theme: document.documentElement.dataset.theme,
      bg: getComputedStyle(document.body).backgroundColor,
      cardBg: getComputedStyle(card).backgroundColor,
      cardText: getComputedStyle(card.querySelector(".icon-card-name")).color,
      label: document.getElementById("themeLabel").textContent,
      pressed: document.getElementById("themeToggle").getAttribute("aria-pressed"),
      stored: localStorage.getItem("spaghui.icons.theme"),
      sunDisplay: getComputedStyle(document.querySelector(".theme-toggle .icon-sun")).display,
      moonDisplay: getComputedStyle(document.querySelector(".theme-toggle .icon-moon")).display,
    };
  });
  if (light.theme !== "light" || light.bg !== "rgb(243, 246, 250)" || light.cardBg !== "rgb(255, 255, 255)" || light.cardText !== "rgb(29, 41, 54)") failures.push(`light theme colors wrong: ${JSON.stringify(light)}`);
  if (light.label !== "Sombre" || light.pressed !== "true" || light.stored !== "light" || light.sunDisplay !== "none" || light.moonDisplay !== "block") failures.push(`light theme toggle state wrong: ${JSON.stringify(light)}`);
  await page.reload();
  await page.waitForFunction(() => document.querySelectorAll(".icon-card").length === 46, null, { timeout: 5000 });
  const reloadedTheme = await page.evaluate(() => ({
    theme: document.documentElement.dataset.theme || "",
    label: document.getElementById("themeLabel").textContent,
    bg: getComputedStyle(document.body).backgroundColor,
  }));
  if (reloadedTheme.theme !== "light" || reloadedTheme.label !== "Sombre" || reloadedTheme.bg !== "rgb(243, 246, 250)") failures.push(`light theme persistence wrong: ${JSON.stringify(reloadedTheme)}`);
  await page.click("#themeToggle");
  await page.waitForFunction(() => !document.documentElement.dataset.theme, null, { timeout: 2000 });
  await page.waitForTimeout(180);
  const backDark = await page.evaluate(() => ({
    bg: getComputedStyle(document.body).backgroundColor,
    label: document.getElementById("themeLabel").textContent,
    pressed: document.getElementById("themeToggle").getAttribute("aria-pressed"),
    stored: localStorage.getItem("spaghui.icons.theme"),
  }));
  if (backDark.bg !== "rgb(11, 17, 24)" || backDark.label !== "Clair" || backDark.pressed !== "false" || backDark.stored !== "dark") failures.push(`back to dark theme wrong: ${JSON.stringify(backDark)}`);
  const inspectCard = () => page.evaluate(() => {
    const card = document.querySelector(".icon-card");
    const stage = card.querySelector(".icon-stage");
    const svg = stage.querySelector("svg");
    const cr = card.getBoundingClientRect();
    const sr = stage.getBoundingClientRect();
    const vr = svg.getBoundingClientRect();
    return {
      count: document.querySelectorAll(".icon-card").length,
      stats: document.getElementById("stats").textContent,
      cardCenter: cr.left + cr.width / 2,
      stageCenter: sr.left + sr.width / 2,
      stageWidth: sr.width, stageHeight: sr.height, svgWidth: vr.width, svgHeight: vr.height,
      stageTopGap: sr.top - cr.top,
      cardHeight: cr.height,
    };
  });
  const initial = await inspectCard();
  if (initial.count !== 46) failures.push(`expected 46 icon cards, got ${initial.count}`);
  if (!initial.stats.includes("46")) failures.push(`stats count wrong: ${initial.stats}`);
  if (Math.abs(initial.stageWidth - 24) > 1 || Math.abs(initial.stageHeight - 24) > 1 || Math.abs(initial.svgWidth - 24) > 1 || Math.abs(initial.svgHeight - 24) > 1) failures.push(`card icon should be 24x24: ${JSON.stringify(initial)}`);
  if (Math.abs(initial.cardCenter - initial.stageCenter) > 1.5) failures.push(`card icon not centered: ${JSON.stringify(initial)}`);
  if (initial.stageTopGap < 14 || initial.cardHeight < 96) failures.push(`card should have generous margins: ${JSON.stringify(initial)}`);
  // Search + clear.
  await page.fill("#search", "paperclip");
  await page.waitForFunction(() => document.querySelectorAll(".icon-card").length === 1, null, { timeout: 2000 });
  const searched = await page.evaluate(() => ({
    ids: [...document.querySelectorAll(".icon-card")].map(el => el.dataset.id),
    clearHidden: document.getElementById("clearSearch").hidden,
  }));
  if (JSON.stringify(searched.ids) !== JSON.stringify(["paperclip"]) || searched.clearHidden) failures.push(`search failed: ${JSON.stringify(searched)}`);
  await page.click("#clearSearch");
  await page.waitForFunction(() => document.querySelectorAll(".icon-card").length === 46, null, { timeout: 2000 });
  // Scope filters + usage filter.
  for (const [filter, expected] of [["pack", 25], ["legacy", 2], ["core", 21], ["all", 46]]) {
    await page.click(`.filter-chip[data-filter="${filter}"]`);
    await page.waitForFunction(n => document.querySelectorAll(".icon-card").length === n, expected, { timeout: 2000 });
  }
  await page.selectOption("#usageFilter", "nexLoader");
  await page.waitForFunction(() => document.querySelectorAll(".icon-card").length === 3, null, { timeout: 2000 });
  const nexLoaderIds = await page.evaluate(() => [...document.querySelectorAll(".icon-card")].map(el => el.dataset.id));
  if (JSON.stringify(nexLoaderIds) !== JSON.stringify(["gallery", "preview", "upload"])) failures.push(`usage filter failed: ${JSON.stringify(nexLoaderIds)}`);
  await page.selectOption("#usageFilter", "all");
  await page.waitForFunction(() => document.querySelectorAll(".icon-card").length === 46, null, { timeout: 2000 });
  // Open detail drawer on send; grid layout must not shift.
  const before = await page.evaluate(() => ({
    gridWidth: document.getElementById("grid").getBoundingClientRect().width,
    firstCard: document.querySelector(".icon-card").getBoundingClientRect().toJSON(),
  }));
  await page.click('.icon-card[data-id="send"]');
  await page.waitForSelector(".detail-drawer.open", { timeout: 2000 });
  const opened = await page.evaluate(() => {
    const drawer = document.getElementById("drawer");
    const samples = [...document.querySelectorAll("[data-size-preview]")].map(host => {
      const svg = host.querySelector("svg");
      const r = svg?.getBoundingClientRect();
      return { size: host.dataset.sizePreview, width: r?.width || 0, height: r?.height || 0 };
    });
    const meta = [...document.querySelectorAll("#detailMeta dt")].map((dt, i) => [dt.textContent, dt.nextElementSibling?.textContent || ""]);
    const usage = [...document.querySelectorAll("#detailUsage li")].map(el => el.textContent);
    const after = {
      gridWidth: document.getElementById("grid").getBoundingClientRect().width,
      firstCard: document.querySelector(".icon-card").getBoundingClientRect().toJSON(),
    };
    return {
      ariaHidden: drawer.getAttribute("aria-hidden"),
      role: drawer.getAttribute("role"),
      ariaModal: drawer.getAttribute("aria-modal"),
      scrimHidden: document.getElementById("scrim").hidden,
      title: document.getElementById("detailTitle").textContent,
      badges: [...document.querySelectorAll("#detailBadges .badge")].map(el => el.textContent),
      samples,
      meta,
      usage,
      code: document.getElementById("svgCode").textContent,
      activeClass: document.activeElement?.className || "",
      after,
      selected: document.querySelector(".icon-card.selected")?.dataset.id || "",
    };
  });
  if (opened.ariaHidden !== "false" || opened.role !== "dialog" || opened.ariaModal !== "true" || opened.scrimHidden) failures.push(`drawer open state wrong: ${JSON.stringify(opened)}`);
  if (opened.title !== "Envoyer (send)" || opened.selected !== "send" || !opened.badges.includes("Pack nex") || !opened.badges.includes("Legacy")) failures.push(`drawer header/badges wrong: ${JSON.stringify(opened)}`);
  if (!opened.activeClass.includes("drawer-close")) failures.push(`drawer should focus close on open: ${opened.activeClass}`);
  for (const expected of [24, 48, 96]) {
    const sample = opened.samples.find(item => Number(item.size) === expected);
    if (!sample || Math.abs(sample.width - expected) > 1 || Math.abs(sample.height - expected) > 1) failures.push(`size sample ${expected} wrong: ${JSON.stringify(opened.samples)}`);
  }
  const metaMap = Object.fromEntries(opened.meta);
  if (metaMap.ID !== "send" || metaMap.Portée !== "Pack nex" || !metaMap.Fichier.includes("assets/icons/send.svg") || metaMap["Taille initiale"] !== "24 × 24" || metaMap.Legacy !== "Oui") failures.push(`metadata wrong: ${JSON.stringify(metaMap)}`);
  if (!opened.usage.some(text => text.includes("nexAgent"))) failures.push(`usage list wrong: ${JSON.stringify(opened.usage)}`);
  if (!opened.code.includes('<svg') || !opened.code.includes('id="icon-send"')) failures.push(`SVG code snippet wrong: ${opened.code}`);
  if (before.gridWidth !== opened.after.gridWidth || Math.abs(before.firstCard.left - opened.after.firstCard.left) > 0.5 || Math.abs(before.firstCard.width - opened.after.firstCard.width) > 0.5) failures.push(`drawer overlay must not shift grid: ${JSON.stringify({ before, after: opened.after })}`);
  // Copy SVG.
  await page.click("#copySvg");
  await page.waitForFunction(() => window.__copied.includes('<svg'), null, { timeout: 1000 });
  const copied = await page.evaluate(() => ({
    value: window.__copied,
    button: document.getElementById("copySvg").textContent,
    feedback: document.getElementById("copyFeedback").textContent,
  }));
  if (!copied.value.includes('id="icon-send"') || copied.button !== "Copié !" || !copied.feedback.includes("copié")) failures.push(`copy SVG feedback wrong: ${JSON.stringify(copied)}`);
  // Escape closes drawer and restores focus on selected card.
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.getElementById("drawer").classList.contains("open"), null, { timeout: 2000 });
  const closed = await page.evaluate(() => ({
    ariaHidden: document.getElementById("drawer").getAttribute("aria-hidden"),
    scrimHidden: document.getElementById("scrim").hidden,
    selectedFocus: document.activeElement?.dataset?.id || "",
    selectedCount: document.querySelectorAll(".icon-card.selected").length,
  }));
  if (closed.ariaHidden !== "true" || !closed.scrimHidden || closed.selectedFocus !== "send" || closed.selectedCount) failures.push(`drawer close/focus wrong: ${JSON.stringify(closed)}`);
  // Scrim closes too.
  await page.click('.icon-card[data-id="paperclip"]');
  await page.waitForSelector(".detail-drawer.open", { timeout: 2000 });
  await page.click("#scrim", { position: { x: 10, y: 10 } });
  await page.waitForFunction(() => !document.getElementById("drawer").classList.contains("open"), null, { timeout: 2000 });
  if (failures.length) { console.error("ICON CATALOG FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Icon catalog check OK", JSON.stringify({ icons: initial.count, sizes: opened.samples.map(s => s.width), meta: metaMap.ID }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: Playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
