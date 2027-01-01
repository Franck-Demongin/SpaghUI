// Headless layout regression check for the shared modal shell + atelier template.
// Uses the globally installed Playwright when available (skipped otherwise).
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
let playwright;
try {
  playwright = require("playwright");
} catch (error) {
  console.log("SKIP: playwright module not available");
  process.exit(0);
}

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "nex", "web");
const indexSource = fs.readFileSync(path.join(root, "nex_agent", "index.js"), "utf8");
const cssMatch = indexSource.match(/style\.textContent = `([\s\S]*?)`;\s*\n\s*document\.head\.appendChild\(style\);/);
if (!cssMatch) {
  console.error("Could not extract legacy CSS");
  process.exit(2);
}
const legacyCss = cssMatch[1];

const html = `<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="/legacy.css">
</head><body><div id="mount"></div>
<script type="module">
import { createModalShell } from "/nex_agent/shell.js";
import { createAtelierTemplate } from "/nex_agent/atelier-template.js";
const shell = createModalShell();
shell.backdrop.style.display = "flex";
document.getElementById("mount").appendChild(shell.backdrop);
const promptPane = document.createElement("div");
promptPane.className = "nxa-pane nxa-pane-prompt";
promptPane.dataset.atelier = "prompt";
promptPane.innerHTML = '<div class="nxa-msgs-wrap"><div class="nxa-msgs"></div></div><div class="nxa-compose"><div class="nxa-compose-main"><textarea class="nxa-input" rows="3"></textarea></div><button class="nxa-btn primary nxa-action"></button></div><div class="nxa-status"></div>';
const chatPane = document.createElement("div");
chatPane.className = "nxa-pane nxa-pane-chat";
chatPane.dataset.atelier = "chat";
promptPane.hidden = true;
shell.paneHost.append(promptPane, chatPane);
const template = createAtelierTemplate({
  container: chatPane,
  atelier: { id: "chat", label: "Chat" },
  capabilities: {
    sessions: true, sidebar: true, "attachments.images": true,
    "attachments.text": true, tools: true, compaction: true,
  },
});
const mockSection = template.addSidebarSection({
  id: "mock",
  label: "Mock",
  open: false,
  icon: host => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    host.appendChild(svg);
  },
});
const sessionsSection = template.addSidebarSection({
  id: "sessions",
  label: "Sessions",
  open: true,
  icon: host => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    host.appendChild(svg);
  },
});
const footerSlot = chatPane.querySelector(".nxa-slot-sidebar-extra");
const footerIcon = document.createElement("span");
footerIcon.className = "nxa-web-tools-icon active";
footerIcon.textContent = "●";
footerSlot.appendChild(footerIcon);
for (const symbol of ["◆", "⚙"]) {
  const extra = document.createElement("span");
  extra.className = "nxa-footer-icon inactive";
  extra.textContent = symbol;
  footerSlot.appendChild(extra);
}
window.__toggleSection = () => {
  sessionsSection.toggle();
  const out = {
    hidden: sessionsSection.body.hidden,
    expanded: sessionsSection.head.getAttribute("aria-expanded"),
    chevron: sessionsSection.root.querySelector(".nxa-sidebar-section-chevron").textContent,
  };
  sessionsSection.setExpanded(true);
  return out;
};
window.__testAccordion = () => {
  sessionsSection.setExpanded(true);
  const initial = { mock: mockSection.isExpanded(), sessions: sessionsSection.isExpanded() };
  mockSection.setExpanded(true);
  const afterMock = {
    mock: mockSection.isExpanded(), sessions: sessionsSection.isExpanded(),
    sessionsHidden: sessionsSection.body.hidden,
    mockAnimations: mockSection.body.getAnimations ? mockSection.body.getAnimations().length : 0,
  };
  sessionsSection.setExpanded(true);
  const afterSessions = {
    mock: mockSection.isExpanded(), sessions: sessionsSection.isExpanded(),
    mockHidden: mockSection.body.hidden,
  };
  return { initial, afterMock, afterSessions };
};
const rect = selector => {
  const el = document.querySelector(selector);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { top:r.top, bottom:r.bottom, left:r.left, right:r.right, width:r.width, height:r.height };
};
window.__measure = async collapsed => {
  template.setSidebarCollapsed(Boolean(collapsed));
  await new Promise(resolve => setTimeout(resolve, collapsed ? 280 : 30));
  const result = {
    collapsed: Boolean(collapsed),
    panel: rect(".nxa-panel"),
    paneHost: rect(".nxa-pane-host"),
    chatPane: rect(".nxa-pane-chat"),
    template: rect(".nxa-pane-chat .nxa-atelier-template"),
    sidebar: rect(".nxa-pane-chat .nxa-atelier-sidebar"),
    footer: rect(".nxa-pane-chat .nxa-atelier-sidebar-footer"),
    footerIcon: rect(".nxa-pane-chat .nxa-web-tools-icon"),
    footerIcons: [...document.querySelectorAll(".nxa-pane-chat .nxa-atelier-sidebar-footer .nxa-web-tools-icon, .nxa-pane-chat .nxa-atelier-sidebar-footer .nxa-footer-icon")].map(el => {
      const r = el.getBoundingClientRect();
      return { left: r.left, top: r.top, width: r.width, height: r.height };
    }),
    toggle: rect(".nxa-pane-chat .nxa-sidebar-toggle"),
    sectionHead: rect('.nxa-pane-chat .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-head'),
    sectionIcon: rect('.nxa-pane-chat .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-icon'),
    sectionBody: rect('.nxa-pane-chat .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-body'),
    sectionLabel: document.querySelector('.nxa-pane-chat .nxa-sidebar-section[data-section="sessions"] .nxa-sidebar-section-label')?.textContent || "",
    msgsWrap: rect(".nxa-pane-chat .nxa-msgs-wrap"),
    msgs: rect(".nxa-pane-chat .nxa-msgs"),
    compose: rect(".nxa-pane-chat .nxa-compose"),
    status: rect(".nxa-pane-chat .nxa-status"),
  };
  if (!collapsed) {
    chatPane.hidden = true;
    promptPane.hidden = false;
    result.promptMsgsWrap = rect(".nxa-pane-prompt .nxa-msgs-wrap");
    promptPane.hidden = true;
    chatPane.hidden = false;
  }
  return result;
};
window.__ready = true;
</script></body></html>`;

const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  if (urlPath === "/" || urlPath === "/harness.html") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(html);
    return;
  }
  if (urlPath === "/legacy.css") {
    res.writeHead(200, { "Content-Type": "text/css; charset=utf-8" });
    res.end(legacyCss);
    return;
  }
  const target = path.resolve(root, "." + urlPath);
  if (!target.startsWith(root) || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
    res.writeHead(404); res.end("not found"); return;
  }
  const type = target.endsWith(".js") ? "text/javascript; charset=utf-8" : "text/plain; charset=utf-8";
  res.writeHead(200, { "Content-Type": type });
  res.end(fs.readFileSync(target));
});

await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
let browser;
try {
  browser = await playwright.firefox.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(`http://127.0.0.1:${port}/harness.html`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 10000 });
  const m = await page.evaluate(() => window.__measure(false));
  const accordion = await page.evaluate(() => window.__toggleSection());
  const exclusive = await page.evaluate(() => window.__testAccordion());
  const collapsed = await page.evaluate(() => window.__measure(true));
  const failures = [];
  const close = (a, b, tol = 2) => Math.abs(a - b) <= tol;
  if (!m.panel || !m.paneHost || !m.chatPane || !m.template || !m.msgsWrap || !m.compose || !m.status) {
    failures.push("missing measured element");
  } else {
    if (m.paneHost.height < 400) failures.push(`paneHost too short: ${m.paneHost.height}`);
    if (!close(m.chatPane.height, m.paneHost.height)) failures.push(`chat pane does not fill pane host: ${m.chatPane.height} vs ${m.paneHost.height}`);
    if (!close(m.template.height, m.chatPane.height)) failures.push(`template does not fill pane: ${m.template.height} vs ${m.chatPane.height}`);
    if (m.msgsWrap.height < 120) failures.push(`messages area collapsed: ${m.msgsWrap.height}`);
    if (m.msgs.height < 100) failures.push(`messages list collapsed: ${m.msgs.height}`);
    if (m.compose.top < m.msgsWrap.bottom - 2) failures.push("composer overlaps messages area");
    if (m.compose.bottom > m.status.top + 2) failures.push("composer overlaps status");
    if (m.status.bottom > m.panel.bottom) failures.push("status overflows panel");
    if (m.sidebar.height < m.msgsWrap.height) failures.push("sidebar not stretched to template height");
    if (!m.promptMsgsWrap || m.promptMsgsWrap.height < 120) failures.push("legacy Prompt pane messages area collapsed");
    // Sidebar footer/icon geometry: footer stays at the bottom and the web
    // tools icon keeps the same left position when the sidebar collapses.
    if (!m.footer || !m.footerIcon || !collapsed.footer || !collapsed.footerIcon) {
      failures.push("missing sidebar footer/icon measurements");
    } else {
      if (!close(m.footer.bottom, m.sidebar.bottom, 2)) failures.push("footer not at sidebar bottom (open)");
      if (!close(collapsed.footer.bottom, collapsed.sidebar.bottom, 2)) failures.push("footer not at sidebar bottom (collapsed)");
      if (!close(m.footerIcon.left, collapsed.footerIcon.left, 1)) {
        failures.push(`web tools icon moved when collapsing sidebar: ${m.footerIcon.left} -> ${collapsed.footerIcon.left}`);
      }
      if (collapsed.sidebar.width > 45) failures.push(`collapsed sidebar too wide: ${collapsed.sidebar.width}`);
      if (!close(m.toggle.width, 24, 1) || !close(m.toggle.height, 24, 1)) {
        failures.push(`sidebar toggle not square 24px: ${m.toggle.width}x${m.toggle.height}`);
      }
      if (collapsed.toggle && (!close(collapsed.toggle.width, 24, 1) || !close(collapsed.toggle.height, 24, 1))) {
        failures.push(`collapsed toggle not square 24px: ${collapsed.toggle.width}x${collapsed.toggle.height}`);
      }
      if (collapsed.msgsWrap.height < 120) failures.push("messages area collapsed when sidebar collapsed");
      // Sidebar section: accordion on "Sessions", icon under toggle when collapsed.
      if (m.sectionLabel !== "Sessions") failures.push(`section label mismatch: ${m.sectionLabel}`);
      if (!m.sectionHead || !m.sectionIcon || !m.sectionBody) {
        failures.push("missing sidebar section measurements");
      } else {
        if (m.sectionBody.height < 120) failures.push(`section body too short: ${m.sectionBody.height}`);
        if (accordion.hidden !== true || accordion.expanded !== "false" || accordion.chevron !== "▸") {
          failures.push(`section accordion collapse failed: ${JSON.stringify(accordion)}`);
        }
        if (exclusive.initial.mock !== false || exclusive.initial.sessions !== true) {
          failures.push(`section initial state wrong: ${JSON.stringify(exclusive)}`);
        }
        if (exclusive.afterMock.mockAnimations < 1) {
          failures.push(`section open animation missing: ${JSON.stringify(exclusive.afterMock)}`);
        }
        if (exclusive.afterMock.mock !== true || exclusive.afterMock.sessions !== false || exclusive.afterMock.sessionsHidden !== true) {
          failures.push(`exclusive accordion (mock open) failed: ${JSON.stringify(exclusive)}`);
        }
        if (exclusive.afterSessions.mock !== false || exclusive.afterSessions.sessions !== true || exclusive.afterSessions.mockHidden !== true) {
          failures.push(`exclusive accordion (sessions open) failed: ${JSON.stringify(exclusive)}`);
        }
        const openIconCenter = m.sectionIcon.left + m.sectionIcon.width / 2;
        const footerIconCenter = m.footerIcon.left + m.footerIcon.width / 2;
        if (!close(openIconCenter, footerIconCenter, 2)) {
          failures.push(`section icon not aligned with footer icon: ${openIconCenter} vs ${footerIconCenter}`);
        }
        if (!collapsed.sectionIcon || !collapsed.sectionHead) {
          failures.push("collapsed section icon missing");
        } else {
          if (collapsed.sectionIcon.top < m.toggle.bottom - 1) {
            failures.push("collapsed section icon overlaps toggle");
          }
          if (collapsed.footer && collapsed.sectionIcon.bottom > collapsed.footer.top) {
            failures.push("collapsed section icon should stay in the upper sidebar, not the footer");
          }
          const collapsedIconCenter = collapsed.sectionIcon.left + collapsed.sectionIcon.width / 2;
          const collapsedToggleCenter = collapsed.toggle.left + collapsed.toggle.width / 2;
          if (!close(collapsedIconCenter, collapsedToggleCenter, 2)) {
            failures.push(`collapsed section icon not centered under toggle: ${collapsedIconCenter} vs ${collapsedToggleCenter}`);
          }
          if (!close(collapsedIconCenter, collapsed.footerIcon.left + collapsed.footerIcon.width / 2, 2)) {
            failures.push("collapsed section icon not aligned with footer icon");
          }
        }
      }
      const openIcons = m.footerIcons || [];
      const closedIcons = collapsed.footerIcons || [];
      if (openIcons.length !== 3) failures.push(`expected 3 footer icons open, got ${openIcons.length}`);
      else if (!(openIcons[0].left < openIcons[1].left && openIcons[1].left < openIcons[2].left)) {
        failures.push(`footer icons not left-to-right open: ${JSON.stringify(openIcons)}`);
      }
      if (closedIcons.length !== 3) failures.push(`expected 3 footer icons collapsed, got ${closedIcons.length}`);
      else {
        if (!(closedIcons[0].top < closedIcons[1].top && closedIcons[1].top < closedIcons[2].top)) {
          failures.push(`footer icons not stacked vertically collapsed: ${JSON.stringify(closedIcons)}`);
        }
        if (!closedIcons.every(item => Math.abs(item.left - closedIcons[0].left) <= 1)) {
          failures.push("collapsed footer icons not aligned on one column");
        }
      }
    }
  }
  if (failures.length) {
    console.error("LAYOUT FAILURES:\n- " + failures.join("\n- "));
    console.error(JSON.stringify(m, null, 2));
    process.exitCode = 1;
  } else {
    console.log("UI layout check OK", JSON.stringify({
      paneHost: m.paneHost.height, msgsWrap: m.msgsWrap.height,
      composeTop: m.compose.top, statusBottom: m.status.bottom,
      sidebarHeight: m.sidebar.height,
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
