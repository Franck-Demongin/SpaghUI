// Headless check (PRD-038 T01): paperclip action + badge + portal popover list
// (image preview thumbnails, white document placeholder), message action order.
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
const PNG = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=", "base64");
const html = `<!doctype html><html><head><link rel="stylesheet" href="/assets/tokens.css"><link rel="stylesheet" href="/assets/nex-ui.css"><meta charset="utf-8"></head>
<body style="margin:0;background:#141c27;color:#e2e8f2"><div id="mount" style="height:500px;display:flex;align-items:flex-end"></div>
<script type="module">
import { createAttachmentAction, closeAttachmentPopover, attachmentCount } from "/nex_agent/shared/message-attachments.js";
import { createMessageActions } from "/nex_agent/shared/message-actions.js";
const image = { asset: "demo", label: "photo.png", width: 800, height: 600, mime: "image/png" };
const doc = { kind: "text", store_key: "a".repeat(64) + ".txt", label: "notes.txt", size: 2048, mime: "text/plain" };
const broken = { asset: "b" + "1".repeat(63), label: "missing.png" };
window.__api = { createAttachmentAction, closeAttachmentPopover, attachmentCount, createMessageActions, image, doc, broken };
window.__ready = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  if (urlPath === "/" || urlPath === "/harness.html") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }); res.end(html); return;
  }
  if (urlPath === "/api/nex_agent/attachment") {
    res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ store_key: "test", content: "# Notes\nContenu du document de test.", size: 42 }));
    return;
  }
  if (urlPath.includes("/api/assets/") && (urlPath.endsWith("/preview") || urlPath.endsWith("/image"))) {
    if (urlPath.includes("b1111")) { res.writeHead(404); res.end("not found"); return; }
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
  const page = await browser.newPage({ viewport: { width: 1000, height: 620 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const failures = [];
  const setup = await page.evaluate(() => {
    const { createAttachmentAction, createMessageActions, image, doc, broken } = window.__api;
    const mount = document.getElementById("mount");
    const action = createAttachmentAction({ attachments: [image, doc] });
    const second = createAttachmentAction({ attachments: [image] });
    const userBar = createMessageActions({ role: "user", content: "Question", attachments: [image, doc], canEdit: true });
    const assistantBar = createMessageActions({ role: "assistant", content: "Réponse", attachments: [doc] });
    const noAttach = createMessageActions({ role: "assistant", content: "Sans pièce jointe" });
    const brokenAction = createAttachmentAction({ attachments: [broken] });
    mount.append(action.button, second.button, userBar.element, assistantBar.element, noAttach.element, brokenAction.button);
    window.__refs = { action, second, userBar, assistantBar, noAttach, brokenAction };
    return {
      buttonClass: action.button.className,
      buttonAction: action.button.dataset.action,
      ariaExpanded: action.button.getAttribute("aria-expanded"),
      ariaHaspopup: action.button.getAttribute("aria-haspopup"),
      tooltip: action.button.title,
      aria: action.button.getAttribute("aria-label"),
      badge: action.button.querySelector(".nxa-msg-attachment-badge")?.textContent || "",
      badgeBg: getComputedStyle(action.button.querySelector(".nxa-msg-attachment-badge")).backgroundColor,
      badgeRect: action.button.querySelector(".nxa-msg-attachment-badge")?.getBoundingClientRect().toJSON() || null,
      buttonRect: action.button.getBoundingClientRect().toJSON(),
      icon: action.button.querySelector("use")?.getAttribute("href") || "",
      userOrder: [...userBar.element.querySelectorAll("button")].map(b => b.dataset.action),
      assistantOrder: [...assistantBar.element.querySelectorAll("button")].map(b => b.dataset.action),
      noAttachOrder: [...noAttach.element.querySelectorAll("button")].map(b => b.dataset.action),
      nullWhenEmpty: createAttachmentAction({ attachments: [] }) === null,
      count: window.__api.attachmentCount([image, doc, { foo: 1 }]),
      userBadge: userBar.element.querySelector(".nxa-msg-attachment-badge")?.textContent || "",
    };
  });
  if (!setup.buttonClass.includes("nxa-msg-action-attachments") || setup.buttonAction !== "attachments") failures.push(`attachment button markup wrong: ${JSON.stringify(setup)}`);
  if (setup.ariaExpanded !== "false" || setup.ariaHaspopup !== "dialog" || setup.tooltip !== "Show attachments (2)" || setup.aria !== "Show attachments (2)") failures.push(`attachment button aria/tooltip wrong: ${JSON.stringify(setup)}`);
  if (setup.badge !== "2") failures.push(`attachment count badge wrong: ${setup.badge}`);
  if (setup.badgeBg !== "rgb(132, 239, 213)") failures.push(`attachment badge should use accent color: ${setup.badgeBg}`);
  if (setup.badgeRect && setup.badgeRect.right <= setup.buttonRect.right) failures.push(`attachment badge should sit outside button corner without covering icon: ${JSON.stringify({ badge: setup.badgeRect, button: setup.buttonRect })}`);
  if (setup.badgeRect && setup.badgeRect.top >= setup.buttonRect.top) failures.push(`attachment badge should sit above button corner: ${JSON.stringify({ badge: setup.badgeRect, button: setup.buttonRect })}`);
  if (!setup.icon.endsWith("/assets/icons/paperclip.svg#icon-paperclip")) failures.push(`paperclip icon asset not used: ${setup.icon}`);
  if (JSON.stringify(setup.userOrder) !== JSON.stringify(["attachments", "copy", "edit"])) failures.push(`attachment button should precede copy/edit: ${JSON.stringify(setup.userOrder)}`);
  if (JSON.stringify(setup.assistantOrder) !== JSON.stringify(["attachments", "copy"])) failures.push(`assistant action order wrong: ${JSON.stringify(setup.assistantOrder)}`);
  if (JSON.stringify(setup.noAttachOrder) !== JSON.stringify(["copy"])) failures.push(`no-attachment message should not expose attachment button: ${JSON.stringify(setup.noAttachOrder)}`);
  if (setup.nullWhenEmpty !== true || setup.count !== 2 || setup.userBadge !== "2") failures.push(`attachment helpers wrong: ${JSON.stringify(setup)}`);
  // Open popover: portal in body, image thumbnail + white doc placeholder.
  await page.locator('.nxa-msg-action-attachments').first().click();
  await page.waitForSelector(".nxa-msg-attachments-popover", { timeout: 2000 });
  await page.waitForFunction(() => {
    const img = document.querySelector(".nxa-msg-attachments-popover img");
    return img && img.complete && img.naturalWidth > 0;
  }, null, { timeout: 2000 });
  const opened = await page.evaluate(() => {
    const pop = document.querySelector(".nxa-msg-attachments-popover");
    const items = [...pop.querySelectorAll(".nxa-msg-attachment-item")];
    const doc = items[1];
    const placeholder = doc?.querySelector(".nxa-msg-attachment-doc-placeholder");
    const rect = pop.getBoundingClientRect();
    const button = window.__refs.action.button;
    return {
      inBody: pop.parentElement === document.body,
      inMount: document.getElementById("mount").contains(pop),
      ariaExpanded: button.getAttribute("aria-expanded"),
      ariaControls: button.getAttribute("aria-controls"),
      popId: pop.id,
      role: pop.getAttribute("role"),
      ariaLabel: pop.getAttribute("aria-label"),
      head: pop.querySelector(".nxa-msg-attachments-head")?.textContent || "",
      items: items.length,
      firstTag: items[0]?.querySelector(".nxa-msg-attachment-thumb")?.tagName || "",
      imgSrc: items[0]?.querySelector("img")?.getAttribute("src") || "",
      firstName: items[0]?.querySelector(".nxa-msg-attachment-name")?.textContent || "",
      firstSub: items[0]?.querySelector(".nxa-msg-attachment-sub")?.textContent || "",
      docPlaceholder: Boolean(placeholder),
      docThumbTag: doc?.querySelector(".nxa-msg-attachment-thumb")?.tagName || "",
      docBg: placeholder ? getComputedStyle(placeholder).backgroundColor : "",
      imageFallbackHidden: (() => {
        const fallback = items[0]?.querySelector(".nxa-msg-attachment-doc-placeholder");
        return fallback ? getComputedStyle(fallback).display === "none" : null;
      })(),
      docName: doc?.querySelector(".nxa-msg-attachment-name")?.textContent || "",
      docSub: doc?.querySelector(".nxa-msg-attachment-sub")?.textContent || "",
      links: pop.querySelectorAll("a").length,
      rect: { left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom },
      viewport: { width: window.innerWidth, height: window.innerHeight },
    };
  });
  if (!opened.inBody || opened.inMount) failures.push(`popover should be a body portal: ${JSON.stringify(opened)}`);
  if (opened.ariaExpanded !== "true" || opened.ariaControls !== opened.popId || opened.role !== "dialog" || opened.ariaLabel !== "Attachments") failures.push(`popover accessibility/association wrong: ${JSON.stringify(opened)}`);
  if (!opened.head.includes("Attachments (2)") || opened.items !== 2 || opened.links !== 0) failures.push(`popover list structure wrong: ${JSON.stringify(opened)}`);
  if (opened.firstTag.toUpperCase() !== "BUTTON" || opened.imgSrc !== "/api/assets/demo/preview" || opened.firstName !== "photo.png" || opened.firstSub !== "Image · 800 × 600") failures.push(`image row wrong: ${JSON.stringify(opened)}`);
  if (!opened.docPlaceholder || opened.docBg !== "rgb(255, 255, 255)" || opened.docName !== "notes.txt" || opened.docSub !== "TXT · 2 KB") failures.push(`document placeholder row wrong: ${JSON.stringify(opened)}`);
  if (opened.docThumbTag.toUpperCase() !== "BUTTON") failures.push(`document thumbnail should be clickable: ${JSON.stringify(opened)}`);
  if (opened.imageFallbackHidden !== true) failures.push(`image fallback placeholder must stay hidden: ${JSON.stringify(opened)}`);
  if (opened.rect.left < 0 || opened.rect.top < 0 || opened.rect.right > opened.viewport.width + 1 || opened.rect.bottom > opened.viewport.height + 1) failures.push(`popover outside viewport: ${JSON.stringify(opened)}`);
  // Clicking another attachment button closes the first (one popover max).
  await page.evaluate(() => window.__refs.second.button.click());
  await page.waitForFunction(() => document.querySelectorAll(".nxa-msg-attachments-popover").length === 1, null, { timeout: 2000 });
  const single = await page.evaluate(() => ({
    count: document.querySelectorAll(".nxa-msg-attachments-popover").length,
    firstExpanded: window.__refs.action.button.getAttribute("aria-expanded"),
    secondExpanded: window.__refs.second.button.getAttribute("aria-expanded"),
  }));
  if (single.count !== 1 || single.firstExpanded !== "false" || single.secondExpanded !== "true") failures.push(`only one popover should be open: ${JSON.stringify(single)}`);
  // Image thumbnail opens the zoom dialog; toggle zoom, focus trap, Escape restore.
  await page.evaluate(() => window.__refs.action.button.click());
  await page.waitForSelector(".nxa-msg-attachments-popover", { timeout: 2000 });
  await page.locator(".nxa-msg-attachments-popover .nxa-msg-attachment-thumb-image").click();
  await page.waitForSelector(".nxa-attachment-zoom-backdrop", { timeout: 2000 });
  const zoomOpened = await page.evaluate(() => {
    const dialog = document.querySelector(".nxa-attachment-zoom");
    const img = dialog?.querySelector(".nxa-attachment-zoom-img");
    const backdrop = document.querySelector(".nxa-attachment-zoom-backdrop");
    const rect = dialog?.getBoundingClientRect();
    return {
      role: dialog?.getAttribute("role") || "",
      modal: dialog?.getAttribute("aria-modal") || "",
      ariaLabel: dialog?.getAttribute("aria-label") || "",
      src: img?.getAttribute("src") || "",
      alt: img?.getAttribute("alt") || "",
      popoverStillOpen: Boolean(document.querySelector(".nxa-msg-attachments-popover")),
      activeClass: document.activeElement?.className || "",
      dialogRect: rect ? { left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom } : null,
      viewport: { width: window.innerWidth, height: window.innerHeight },
      backdropInBody: backdrop?.parentElement === document.body,
      toggleLabel: dialog?.querySelector(".nxa-attachment-zoom-toggle")?.getAttribute("aria-label") || "",
      toggleIcon: dialog?.querySelector(".nxa-attachment-zoom-toggle use")?.getAttribute("href") || "",
      toggleWidth: dialog?.querySelector(".nxa-attachment-zoom-toggle")?.getBoundingClientRect().width || 0,
    };
  });
  if (zoomOpened.role !== "dialog" || zoomOpened.modal !== "true" || zoomOpened.ariaLabel !== "Image preview: photo.png") failures.push(`zoom dialog accessibility wrong: ${JSON.stringify(zoomOpened)}`);
  if (zoomOpened.src !== "/api/assets/demo/image" || zoomOpened.alt !== "photo.png" || !zoomOpened.backdropInBody) failures.push(`zoom image/backdrop wrong: ${JSON.stringify(zoomOpened)}`);
  if (!zoomOpened.popoverStillOpen || !zoomOpened.activeClass.includes("nxa-attachment-zoom-close")) failures.push(`zoom focus/popover state wrong: ${JSON.stringify(zoomOpened)}`);
  if (zoomOpened.toggleLabel !== "Actual size" || !zoomOpened.toggleIcon.endsWith("/assets/icons/actual-size.svg#icon-actual-size") || Math.abs(zoomOpened.toggleWidth - 24) > 1) failures.push(`zoom toggle icon initial state wrong: ${JSON.stringify(zoomOpened)}`);
  if (!zoomOpened.dialogRect || zoomOpened.dialogRect.left < 0 || zoomOpened.dialogRect.top < 0 || zoomOpened.dialogRect.right > zoomOpened.viewport.width + 1 || zoomOpened.dialogRect.bottom > zoomOpened.viewport.height + 1) failures.push(`zoom dialog outside viewport: ${JSON.stringify(zoomOpened)}`);
  // Zoom toggle + image click toggles fit/actual size.
  await page.locator(".nxa-attachment-zoom-toggle").click();
  const zoomed = await page.evaluate(() => {
    const stage = document.querySelector(".nxa-attachment-zoom-stage");
    const toggle = document.querySelector(".nxa-attachment-zoom-toggle");
    return { zoomed: stage.classList.contains("zoomed"), aria: toggle.getAttribute("aria-label"), title: toggle.title, icon: toggle.querySelector("use")?.getAttribute("href") || "", width: toggle.getBoundingClientRect().width };
  });
  if (!zoomed.zoomed || zoomed.aria !== "Fit image" || zoomed.title !== "Fit image" || !zoomed.icon.endsWith("/assets/icons/fit.svg#icon-fit")) failures.push(`zoom toggle in wrong: ${JSON.stringify(zoomed)}`);
  if (Math.abs(zoomed.width - zoomOpened.toggleWidth) > 0.5 || Math.abs(zoomed.width - 24) > 1) failures.push(`zoom toggle width flickered: ${JSON.stringify({ before: zoomOpened.toggleWidth, after: zoomed.width })}`);
  await page.evaluate(() => document.querySelector(".nxa-attachment-zoom-img").click());
  const unzoomed = await page.evaluate(() => {
    const toggle = document.querySelector(".nxa-attachment-zoom-toggle");
    return {
      zoomed: document.querySelector(".nxa-attachment-zoom-stage").classList.contains("zoomed"),
      aria: toggle.getAttribute("aria-label"),
      icon: toggle.querySelector("use")?.getAttribute("href") || "",
      width: toggle.getBoundingClientRect().width,
    };
  });
  if (unzoomed.zoomed || unzoomed.aria !== "Actual size" || !unzoomed.icon.endsWith("/assets/icons/actual-size.svg#icon-actual-size") || Math.abs(unzoomed.width - 24) > 1) failures.push(`zoom image click toggle wrong: ${JSON.stringify(unzoomed)}`);
  // Focus trap: Tab from close wraps to toggle; Shift+Tab wraps back.
  await page.locator(".nxa-attachment-zoom-close").focus();
  await page.keyboard.press("Tab");
  const trap1 = await page.evaluate(() => ({ cls: document.activeElement?.className || "", action: document.activeElement?.dataset?.action || "" }));
  await page.keyboard.press("Shift+Tab");
  const trap2 = await page.evaluate(() => document.activeElement?.className || "");
  if (!trap1.cls.includes("nxa-attachment-zoom-nav") || !trap2.includes("nxa-attachment-zoom-close")) failures.push(`zoom focus trap wrong: ${JSON.stringify({ trap1, trap2 })}`);
  // Escape closes zoom only and restores focus to the thumbnail, popover stays open.
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-attachment-zoom-backdrop"), null, { timeout: 2000 });
  const zoomClosed = await page.evaluate(() => ({
    popoverOpen: Boolean(document.querySelector(".nxa-msg-attachments-popover")),
    activeClass: document.activeElement?.className || "",
  }));
  if (!zoomClosed.popoverOpen || !zoomClosed.activeClass.includes("nxa-msg-attachment-thumb-image")) failures.push(`zoom escape/focus restore wrong: ${JSON.stringify(zoomClosed)}`);
  // Backdrop click closes zoom and restores focus too.
  await page.locator(".nxa-msg-attachments-popover .nxa-msg-attachment-thumb-image").click();
  await page.waitForSelector(".nxa-attachment-zoom-backdrop", { timeout: 2000 });
  await page.mouse.click(4, 4);
  await page.waitForFunction(() => !document.querySelector(".nxa-attachment-zoom-backdrop"), null, { timeout: 2000 });
  const backdropClosed = await page.evaluate(() => ({
    popoverOpen: Boolean(document.querySelector(".nxa-msg-attachments-popover")),
    activeClass: document.activeElement?.className || "",
  }));
  if (!backdropClosed.popoverOpen || !backdropClosed.activeClass.includes("nxa-msg-attachment-thumb-image")) failures.push(`zoom backdrop close/focus wrong: ${JSON.stringify(backdropClosed)}`);
  // Document opens in the same viewer, with previous/next attachment navigation.
  await page.evaluate(() => window.__api.closeAttachmentPopover());
  await page.evaluate(() => window.__refs.action.button.click());
  await page.waitForSelector(".nxa-msg-attachments-popover", { timeout: 2000 });
  await page.locator(".nxa-msg-attachments-popover .nxa-msg-attachment-thumb-doc").click();
  await page.waitForSelector(".nxa-attachment-zoom-doc-page", { timeout: 2000 });
  await page.waitForFunction(() => document.querySelector(".nxa-attachment-zoom-doc-page")?.textContent.includes("# Notes"), null, { timeout: 2000 });
  const docViewer = await page.evaluate(() => {
    const dialog = document.querySelector(".nxa-attachment-zoom");
    const pageEl = document.querySelector(".nxa-attachment-zoom-doc-page");
    const prev = dialog?.querySelector('[data-action="previous"]');
    const next = dialog?.querySelector('[data-action="next"]');
    const toggle = dialog?.querySelector(".nxa-attachment-zoom-toggle");
    return {
      ariaLabel: dialog?.getAttribute("aria-label") || "",
      count: dialog?.querySelector(".nxa-attachment-zoom-count")?.textContent || "",
      content: pageEl?.textContent || "",
      pageBg: pageEl ? getComputedStyle(pageEl).backgroundColor : "",
      prevDisabled: prev?.disabled,
      nextDisabled: next?.disabled,
      toggleHidden: toggle?.hidden,
      toggleDisabled: toggle?.disabled,
      toggleDisplay: toggle ? getComputedStyle(toggle).display : "",
      toggleRect: toggle?.getBoundingClientRect().toJSON() || null,
      nextRect: next?.getBoundingClientRect().toJSON() || null,
      closeRect: dialog?.querySelector(".nxa-attachment-zoom-close")?.getBoundingClientRect().toJSON() || null,
      hasImg: Boolean(dialog?.querySelector(".nxa-attachment-zoom-img")),
      prevIcon: prev?.querySelector("use")?.getAttribute("href") || "",
      nextIcon: next?.querySelector("use")?.getAttribute("href") || "",
      barOrder: [...(dialog?.querySelector(".nxa-attachment-zoom-bar")?.children || [])].map(el => {
        if (el.classList.contains("nxa-attachment-zoom-name")) return "name";
        if (el.classList.contains("nxa-attachment-zoom-count")) return "count";
        if (el.dataset?.action === "previous") return "prev";
        if (el.dataset?.action === "next") return "next";
        if (el.classList.contains("nxa-attachment-zoom-toggle")) return "toggle";
        if (el.classList.contains("nxa-attachment-zoom-close")) return "close";
        return "other";
      }),
      headerRightAligned: (() => {
        const bar = dialog?.querySelector(".nxa-attachment-zoom-bar");
        const close = dialog?.querySelector(".nxa-attachment-zoom-close");
        if (!bar || !close) return false;
        const br = bar.getBoundingClientRect();
        const cr = close.getBoundingClientRect();
        return Math.abs(br.right - cr.right) < 60;
      })(),
    };
  });
  if (docViewer.ariaLabel !== "Document preview: notes.txt" || docViewer.count !== "2 / 2" || !docViewer.content.includes("Contenu du document")) failures.push(`document viewer content wrong: ${JSON.stringify(docViewer)}`);
  if (docViewer.pageBg !== "rgb(255, 255, 255)" || docViewer.hasImg || docViewer.toggleHidden || !docViewer.toggleDisabled || docViewer.toggleDisplay === "none" || !docViewer.toggleRect) failures.push(`document viewer layout wrong: ${JSON.stringify(docViewer)}`);
  if (docViewer.prevDisabled !== false || docViewer.nextDisabled !== true) failures.push(`document viewer navigation bounds wrong: ${JSON.stringify(docViewer)}`);
  if (!docViewer.prevIcon.endsWith("/assets/icons/chevron-left.svg#icon-chevron-left") || !docViewer.nextIcon.endsWith("/assets/icons/chevron-right.svg#icon-chevron-right")) failures.push(`viewer nav icons wrong: ${JSON.stringify(docViewer)}`);
  if (JSON.stringify(docViewer.barOrder) !== JSON.stringify(["name", "prev", "count", "next", "toggle", "close"])) failures.push(`viewer header order wrong: ${JSON.stringify(docViewer.barOrder)}`);
  if (!docViewer.headerRightAligned) failures.push(`viewer controls should be concentrated on the right: ${JSON.stringify(docViewer)}`);
  // Previous -> image, Next -> document; Arrow keys also navigate.
  await page.locator('.nxa-attachment-zoom [data-action="previous"]').click();
  await page.waitForSelector(".nxa-attachment-zoom-img", { timeout: 2000 });
  const navImage = await page.evaluate(() => {
    const dialog = document.querySelector(".nxa-attachment-zoom");
    return {
      ariaLabel: dialog?.getAttribute("aria-label") || "",
      count: dialog?.querySelector(".nxa-attachment-zoom-count")?.textContent || "",
      src: dialog?.querySelector(".nxa-attachment-zoom-img")?.getAttribute("src") || "",
      toggleHidden: dialog?.querySelector(".nxa-attachment-zoom-toggle")?.hidden,
      toggleDisabled: dialog?.querySelector(".nxa-attachment-zoom-toggle")?.disabled,
      toggleRect: dialog?.querySelector(".nxa-attachment-zoom-toggle")?.getBoundingClientRect().toJSON() || null,
      nextRect: dialog?.querySelector('[data-action="next"]')?.getBoundingClientRect().toJSON() || null,
      closeRect: dialog?.querySelector(".nxa-attachment-zoom-close")?.getBoundingClientRect().toJSON() || null,
      prevDisabled: dialog?.querySelector('[data-action="previous"]')?.disabled,
      nextDisabled: dialog?.querySelector('[data-action="next"]')?.disabled,
    };
  });
  if (navImage.ariaLabel !== "Image preview: photo.png" || navImage.count !== "1 / 2" || navImage.src !== "/api/assets/demo/image" || navImage.toggleHidden || navImage.toggleDisabled || !navImage.prevDisabled || navImage.nextDisabled) failures.push(`previous attachment navigation wrong: ${JSON.stringify(navImage)}`);
  const sameRect = (a, b) => a && b && Math.abs(a.left - b.left) <= 1 && Math.abs(a.top - b.top) <= 1 && Math.abs(a.width - b.width) <= 1 && Math.abs(a.height - b.height) <= 1;
  if (!sameRect(docViewer.toggleRect, navImage.toggleRect) || !sameRect(docViewer.nextRect, navImage.nextRect) || !sameRect(docViewer.closeRect, navImage.closeRect)) failures.push(`viewer controls must not move between document and image: ${JSON.stringify({ doc: docViewer, image: navImage })}`);
  await page.keyboard.press("ArrowRight");
  await page.waitForSelector(".nxa-attachment-zoom-doc-page", { timeout: 2000 });
  const navDoc = await page.evaluate(() => document.querySelector(".nxa-attachment-zoom-count")?.textContent || "");
  if (navDoc !== "2 / 2") failures.push(`next attachment keyboard navigation wrong: ${navDoc}`);
  await page.keyboard.press("ArrowLeft");
  await page.waitForSelector(".nxa-attachment-zoom-img", { timeout: 2000 });
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-attachment-zoom-backdrop"), null, { timeout: 2000 });
  await page.evaluate(() => window.__api.closeAttachmentPopover());
  // Narrow viewport keeps popover and zoom within bounds.
  await page.setViewportSize({ width: 360, height: 560 });
  await page.waitForTimeout(100);
  const narrow = await page.evaluate(() => {
    window.__api.closeAttachmentPopover();
    window.__refs.second.button.click();
    const pop2 = document.querySelector(".nxa-msg-attachments-popover");
    const r2 = pop2?.getBoundingClientRect();
    return {
      popover: r2 ? { left: r2.left, top: r2.top, right: r2.right, bottom: r2.bottom } : null,
      viewport: { width: window.innerWidth, height: window.innerHeight },
    };
  });
  if (!narrow.popover || narrow.popover.left < 0 || narrow.popover.top < 0 || narrow.popover.right > narrow.viewport.width + 1 || narrow.popover.bottom > narrow.viewport.height + 1) failures.push(`narrow popover outside viewport: ${JSON.stringify(narrow)}`);
  await page.evaluate(() => document.querySelector(".nxa-msg-attachments-popover .nxa-msg-attachment-thumb-image")?.click());
  await page.waitForSelector(".nxa-attachment-zoom-backdrop", { timeout: 2000 });
  const narrowZoom = await page.evaluate(() => {
    const dialog = document.querySelector(".nxa-attachment-zoom");
    const r = dialog?.getBoundingClientRect();
    return {
      rect: r ? { left: r.left, top: r.top, right: r.right, bottom: r.bottom } : null,
      viewport: { width: window.innerWidth, height: window.innerHeight },
    };
  });
  if (!narrowZoom.rect || narrowZoom.rect.left < 0 || narrowZoom.rect.top < 0 || narrowZoom.rect.right > narrowZoom.viewport.width + 1 || narrowZoom.rect.bottom > narrowZoom.viewport.height + 1) failures.push(`narrow zoom outside viewport: ${JSON.stringify(narrowZoom)}`);
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-attachment-zoom-backdrop"), null, { timeout: 2000 });
  await page.evaluate(() => window.__api.closeAttachmentPopover());
  await page.setViewportSize({ width: 1000, height: 620 });
  // Reopen for existing Escape/outside/broken tests below.
  await page.evaluate(() => window.__refs.second.button.click());
  await page.waitForSelector(".nxa-msg-attachments-popover", { timeout: 2000 });
  // Escape closes popover and restores focus on the attachment button.
  await page.keyboard.press("Escape");
  await page.waitForFunction(() => !document.querySelector(".nxa-msg-attachments-popover"), null, { timeout: 2000 });
  const closed = await page.evaluate(() => ({
    count: document.querySelectorAll(".nxa-msg-attachments-popover").length,
    activeAction: document.activeElement?.dataset?.action || "",
    expanded: window.__refs.second.button.getAttribute("aria-expanded"),
  }));
  if (closed.count !== 0 || closed.expanded !== "false" || closed.activeAction !== "attachments") failures.push(`escape close/focus wrong: ${JSON.stringify(closed)}`);
  // Outside pointerdown closes; image error falls back to white placeholder.
  await page.evaluate(() => window.__refs.action.button.click());
  await page.waitForSelector(".nxa-msg-attachments-popover", { timeout: 2000 });
  await page.mouse.click(5, 5);
  await page.waitForFunction(() => !document.querySelector(".nxa-msg-attachments-popover"), null, { timeout: 2000 });
  await page.evaluate(() => window.__refs.brokenAction.button.click());
  await page.waitForSelector(".nxa-msg-attachments-popover", { timeout: 2000 });
  await page.waitForFunction(() => {
    const thumb = document.querySelector(".nxa-msg-attachments-popover .nxa-msg-attachment-thumb");
    return thumb?.classList.contains("broken") && thumb.disabled;
  }, null, { timeout: 2000 });
  const broken = await page.evaluate(() => {
    const thumb = document.querySelector(".nxa-msg-attachments-popover .nxa-msg-attachment-thumb");
    const fallback = thumb.querySelector(".nxa-msg-attachment-doc-placeholder");
    return { disabled: thumb.disabled, fallbackHidden: fallback.hidden, bg: getComputedStyle(fallback).backgroundColor };
  });
  if (!broken.disabled || broken.fallbackHidden || broken.bg !== "rgb(255, 255, 255)") failures.push(`broken image fallback wrong: ${JSON.stringify(broken)}`);
  await page.evaluate(() => window.__api.closeAttachmentPopover());
  if (failures.length) { console.error("ATTACHMENTS FAILURES:\n- " + failures.join("\n- ")); process.exitCode = 1; }
  else console.log("Message attachments check OK", JSON.stringify({ items: opened.items, order: setup.userOrder, badge: setup.badge }));
} catch (error) {
  if (String(error).includes("Executable doesn't exist") || String(error).includes("No such file")) console.log("SKIP: playwright browser not installed");
  else { console.error(error); process.exitCode = 2; }
} finally {
  if (browser) await browser.close().catch(() => {});
  server.close();
}
