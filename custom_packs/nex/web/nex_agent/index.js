// nexAgent node panel + modal editor (vanilla JS, no build, no core changes).
//
// Lifecycle rules:
// - render(panel, context) only builds/updates the compact node card; it never
//   opens or re-opens the modal (redraws/moves/param commits keep it closed or
//   open exactly as the user left it).
// - The modal opens only on the "Open APP" click, or automatically once per
//   workflow run when: prompt is empty, the `prompt` output is wired downstream
//   and the run failed with our NEX_AGENT_EMPTY_PROMPT marker.
import { currentRender, uploadRenderAsset } from "../shared/render-source.js";
import { mountCodeAtelier } from "./ateliers/code.js";
import { createModalShell, renderShellTabs } from "./shell.js";
import { createSelectionBar, selectionStatus } from "./selection-bar.js";
import { getAtelierModule, listAtelierModules, registerAtelier } from "./ateliers/registry.js";
import { createNotifier } from "./notifications.js";
import "./ateliers/chat.js";

registerAtelier({
  id: "prompt", label: "Prompt", order: 1, legacy: true,
  capabilities: { sessions: true, sidebar: false, "attachments.images": true, "attachments.text": false,
    tools: true, "web.search": false, "web.fetch": false, prompt_profiles: true, sandbox: false,
    hitl: false, validation: true, compaction: true, "outputs.finalize": true },
  mount: () => ({}),
});
registerAtelier({
  id: "code", label: "Code", order: 2, legacy: true,
  capabilities: { sessions: true, sidebar: false, "attachments.images": false, "attachments.text": false,
    tools: true, "web.search": false, "web.fetch": false, prompt_profiles: false, sandbox: true,
    hitl: true, validation: true, compaction: true, "outputs.finalize": false },
  mount: (container, api) => mountCodeAtelier(container, api),
});
import { normalizeActiveAtelier } from "./shared/active-atelier.js";
import { renderAssistantMarkdown } from "./shared/markdown.js";
import { createThinkingAccordion, updateThinkingAccordion } from "./shared/thinking.js";
import { displaySegments, hasExplicitSegments, segmentThinkingKey, lastContentIndex, reconcileSegmentNodes } from "./shared/segments.js";
import { createAutoScrollController } from "./shared/autoscroll.js";
import { contextStatsLine } from "./shared/context-stats.js";
import { compactionMarkerText, parseCompactCommand } from "./shared/compaction.js";
import { getActiveSession, setActiveSession } from "./shared/session-state.js";
import { iconSvg } from "../shared/icons.js";

export const replaceFields = true;

const STYLE_ID = "nex-agent-style";
const NODE_STATES = new Map();
const EMPTY_MARKER = "NEX_AGENT_EMPTY_PROMPT";
const POLL_MS = 700;

// One-time compatibility migration for sessions saved with the old nexAgent
// outputs (`text` / `messages_json`) before the single `prompt` output. Runs
// at module import, which core does before restoring the browser session.
function migrateLegacySessions() {
  for (const [storageName, key] of [["localStorage", "spaghui.workflow-session"],
      ["sessionStorage", "spaghui.restart-session"]]) {
    try {
      const storage = window[storageName];
      const raw = storage?.getItem(key);
      if (!raw) continue;
      const data = JSON.parse(raw);
      if (!Array.isArray(data?.tabs)) continue;
      let changed = false;
      const visit = graph => {
        if (!graph || !Array.isArray(graph.nodes)) return;
        const nexIds = new Set();
        for (const node of graph.nodes) {
          if (!node || typeof node !== "object") continue;
          if (node.type === "nex_agent") nexIds.add(node.id);
          if (node.type === "cluster") visit(node.graph);
        }
        if (!nexIds.size) return;
        for (const node of graph.nodes) {
          if (!node || typeof node !== "object" || !node.inputs || typeof node.inputs !== "object") continue;
          for (const [port, ref] of Object.entries(node.inputs)) {
            const link = typeof ref === "string" ? { node: ref, port: "out" } : ref;
            if (!link || typeof link !== "object" || !nexIds.has(link.node) || link.port === "prompt") continue;
            node.inputs[port] = typeof ref === "string" ? { node: link.node, port: "prompt" } : { ...link, port: "prompt" };
            changed = true;
          }
        }
      };
      for (const tab of data.tabs) visit(tab?.graph);
      if (changed) storage.setItem(key, JSON.stringify(data));
    } catch {
      // Storage unavailable/corrupt: leave core recovery behaviour untouched.
    }
  }
}
if (typeof window !== "undefined") migrateLegacySessions();

function ensureStyle() {
  if (document.getElementById(STYLE_ID)) return;
  const style = document.createElement("style");
  style.id = STYLE_ID;
  style.textContent = `
    .nxa-mini { display:grid; gap:6px; font-size:12px; min-width:0; }
    .nxa-top { display:flex; align-items:center; justify-content:space-between; gap:6px; }
    .nxa-title { font-weight:600; color:var(--text,#e2e8f2); }
    .nxa-btn { padding:3px 8px; border:1px solid var(--line,#485970); border-radius:4px;
      background:#202b39; color:var(--text,#e2e8f2); cursor:pointer; font-size:12px; }
    .nxa-btn:hover { border-color:var(--accent,#84efd5); }
    .nxa-btn:disabled { opacity:.45; cursor:default; }
    .nxa-btn.primary { background:#23424a; border-color:var(--accent,#84efd5); }
    .nxa-btn.danger { border-color:#7f4343; color:#fca5a5; }
    .nxa-muted { color:var(--muted,#93a4b8); overflow-wrap:anywhere; }
    .nxa-mini-prompt { font-size:11px; color:#b9c7d6; max-height:48px; overflow:hidden;
      white-space:pre-wrap; overflow-wrap:anywhere; }
    .nxa-backdrop { position:fixed; inset:0; z-index:9000; background:rgba(4,8,14,.72);
      display:none; align-items:center; justify-content:center; padding:18px; }
    .nxa-panel { width:min(980px,96vw); height:min(760px,92vh); display:flex; flex-direction:column;
      background:#141c27; color:#e2e8f2; border:1px solid #3c4d63; border-radius:10px;
      box-shadow:0 18px 48px rgba(0,0,0,.5); overflow:hidden; }
    .nxa-head { display:flex; align-items:center; gap:8px; padding:10px 12px;
      border-bottom:1px solid #2a3849; background:#192331; flex-wrap:wrap; }
    .nxa-head h2 { margin:0; font-size:14px; display:flex; align-items:center; gap:6px; }
    .nxa-version { font-size:10px; font-weight:500; color:#7f90a3; border:1px solid #2a3849;
      border-radius:999px; padding:1px 6px; line-height:1.2; }
    .nxa-version[hidden] { display:none; }
    .nxa-spacer { flex:1; }
    .nxa-config { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:8px;
      padding:10px 12px; border-bottom:1px solid #2a3849; }
    .nxa-config[hidden] { display:none; }
    .nxa-field { display:grid; gap:3px; font-size:11px; color:#a8b8ca; }
    .nxa-field select { background:#0f1620; color:#e2e8f2; border:1px solid #3c4d63;
      border-radius:4px; padding:5px 6px; font-size:12px; min-width:0; }
    .nxa-inputs { border-bottom:1px solid #2a3849; }
    .nxa-inputs-summary { cursor:pointer; padding:7px 12px; font-size:11px; color:#a8b8ca;
      user-select:none; }
    .nxa-inputs-summary:hover { color:#e2e8f2; }
    .nxa-inputs-count { color:#7f90a3; font-size:10px; margin-left:4px; }
    .nxa-inputs-body { display:grid; gap:8px; padding:0 12px 10px; }
    .nxa-field-label { display:flex; justify-content:space-between; align-items:center; gap:6px; }
    .nxa-linked { font-style:normal; color:var(--accent,#84efd5); font-size:10px; }
    .nxa-inputs textarea { background:#0f1620; color:#e2e8f2; border:1px solid #3c4d63;
      border-radius:4px; padding:5px 7px; font-size:12px; line-height:1.35;
      min-height:44px; max-height:110px; overflow-y:auto; resize:vertical;
      font-family:inherit; white-space:pre-wrap; }
    .nxa-inputs textarea:disabled { opacity:.65; cursor:default; }
    .nxa-badges { display:flex; gap:4px; flex-wrap:wrap; padding:8px 12px; font-size:9px; }
    .nxa-badge { padding:1px 5px; border-radius:8px; background:transparent; border:1px solid #2a3a4c;
      color:#7f90a3; opacity:.8; }
    .nxa-badge.ok { border-color:#2c4c45; color:#7cc9ba; }
    .nxa-badge.off { opacity:.38; }
    .nxa-badge.warn { border-color:#7a5a2e; color:#f2c879; opacity:1; }
    .nxa-provider-row { display:flex; gap:4px; align-items:center; }
    .nxa-provider-row select { flex:1 1 auto; min-width:0; }
    .nxa-provider-row .nxa-btn { padding:4px 6px; font-size:11px; }
    .nxa-model-warning { margin:0; padding:6px 12px; background:#332516; border-top:1px solid #7a5a2e;
      border-bottom:1px solid #7a5a2e; color:#f2c879; font-size:11px; line-height:1.35; }
    .nxa-model-warning[hidden] { display:none; }
    .nxa-msgs-wrap { flex:1; min-height:0; position:relative; display:flex; flex-direction:column; }
    .nxa-msgs { flex:1; min-height:0; overflow:auto; padding:12px; display:grid; gap:8px; align-content:start; }
    .nxa-jump-bottom { position:absolute; right:18px; bottom:10px; z-index:2; display:inline-flex;
      align-items:center; gap:4px; padding:4px 10px; border:1px solid #3c4d63; border-radius:14px;
      background:#192331; color:#dce6f2; cursor:pointer; font-size:11px; line-height:1.3;
      box-shadow:0 4px 12px rgba(0,0,0,.35); }
    .nxa-jump-bottom:hover { border-color:var(--accent,#84efd5); color:#eef4fb; }
    .nxa-jump-bottom[hidden] { display:none; }
    .nxa-msg { max-width:86%; min-width:0; padding:8px 10px; border-radius:8px; white-space:pre-wrap;
      overflow-wrap:anywhere; font-size:13px; line-height:1.4; }
    .nxa-msg.user { justify-self:end; background:#22404a; border:1px solid #2f6170; }
    .nxa-msg.assistant { justify-self:start; width:86%; max-width:86%; box-sizing:border-box;
      background:#1b2634; border:1px solid #2e3e52; }
    .nxa-msg .nxa-cot { margin:0; padding:3px; background:#111a24;
      border:1px solid #2a3a4c; border-radius:5px; }
    .nxa-cot > summary { cursor:pointer; list-style:none; padding:5px 9px; font-size:11px;
      font-weight:600; color:#b9c7d6; white-space:nowrap; overflow:hidden;
      text-overflow:ellipsis; user-select:none; }
    .nxa-cot > summary::-webkit-details-marker { display:none; }
    .nxa-cot > summary::before { content:"▸ "; color:#93a4b8; }
    .nxa-cot[open] > summary::before { content:"▾ "; }
    .nxa-cot[open] > summary { border-bottom:1px solid #2a3a4c; }
    .nxa-cot-body { margin:0; padding:8px 10px; max-height:168px; overflow-y:auto;
      overscroll-behavior:contain; font-size:11px; line-height:1.4; color:#93a4b8;
      white-space:pre-wrap; overflow-wrap:anywhere; }
    .nxa-compaction-marker { align-self:center; max-width:86%; margin:2px 0; padding:3px 10px;
      border:1px dashed #3c4d63; border-radius:12px; background:#111a24; color:#93a4b8;
      font-size:10px; line-height:1.35; text-align:center; }
    .nxa-msg .nxa-stats { margin-top:6px; padding-top:4px; border-top:1px dashed #2e3e52;
      font-size:10px; color:#7f90a3; white-space:normal; }
    .nxa-msg-footer { display:flex; justify-content:flex-end; align-items:center; gap:6px;
      margin-top:6px; padding-top:4px; border-top:1px dashed #2e3e52; white-space:normal; }
    .nxa-msg-btn { padding:2px 7px; border:1px solid #3c4d63; border-radius:4px;
      background:#141c27; color:#b9c7d6; cursor:pointer; font-size:10px; line-height:1.3; }
    .nxa-msg-btn:hover { border-color:var(--accent,#84efd5); color:#e2e8f2; }
    .nxa-msg-btn:disabled { opacity:.4; cursor:default; }
    .nxa-msg-attachments { display:flex; flex-wrap:wrap; gap:4px; margin-top:6px; }
    .nxa-msg-attachments a { display:block; line-height:0; }
    .nxa-msg-attachments img { width:52px; height:52px; object-fit:cover; border-radius:4px;
      border:1px solid #3c4d63; background:#0f1620; }
    .nxa-vision-warning { margin:0; padding:6px 12px; background:#332516; border-top:1px solid #7a5a2e;
      border-bottom:1px solid #7a5a2e; color:#f2c879; font-size:11px; line-height:1.35; }
    .nxa-vision-warning[hidden] { display:none; }
    .nxa-attachments { display:flex; flex-wrap:wrap; align-items:center; gap:6px; min-height:26px; }
    .nxa-attachment { display:inline-flex; align-items:center; gap:4px; padding:2px 4px 2px 2px;
      border:1px solid #3c4d63; border-radius:5px; background:#0f1620; color:#b9c7d6;
      font-size:10px; max-width:170px; min-width:0; }
    .nxa-attachment img { width:24px; height:24px; object-fit:cover; border-radius:3px; flex:0 0 auto; }
    .nxa-attachment-name { min-width:0; flex:1 1 auto; max-width:112px; overflow:hidden;
      text-overflow:ellipsis; white-space:nowrap; }
    .nxa-attachment-remove { border:0; background:transparent; color:#fca5a5; cursor:pointer;
      font-size:12px; line-height:1; padding:0 2px; }
    .nxa-attachment-remove:disabled { opacity:.4; cursor:default; }
    .nxa-add-image, .nxa-add-render { font-size:11px; padding:2px 7px; }
    .nxa-file-input { display:none; }
    .nxa-compose.dragover { outline:2px dashed var(--accent,#84efd5); outline-offset:-4px; }
    .nxa-compose { display:flex; gap:8px; padding:10px 12px; border-top:1px solid #2a3849; background:#192331;
      align-items:flex-end; }
    .nxa-pane-prompt .nxa-compose, .nxa-pane-code .nxa-compose { align-items:flex-start; }
    .nxa-live { display:grid; gap:8px; min-width:0; max-width:100%; justify-self:stretch; }
    .nxa-segments { display:grid; gap:8px; min-width:0; white-space:normal; }
    .nxa-content-segment { min-width:0; padding:7px 9px; border:1px solid #28384b; border-radius:6px;
      background:#16202d; white-space:normal; }
    .nxa-content-segment .nxa-md { min-width:0; }
    .nxa-compose-main { flex:1; min-width:0; display:grid; gap:6px; }
    .nxa-compose textarea { width:100%; box-sizing:border-box; line-height:18px; font-size:13px;
      font-family:inherit; min-height:calc(3 * 18px + 18px); max-height:calc(10 * 18px + 18px);
      overflow-y:hidden; resize:none; background:#0f1620;
      color:#e2e8f2; border:1px solid #3c4d63; border-radius:5px; padding:7px 8px; }
    .nxa-action { display:inline-flex; align-items:center; justify-content:center; min-width:34px; }
    .nxa-action .nxa-icon { width:14px; height:14px; display:block; }
    .nxa-action .nxa-icon[hidden] { display:none; }
    .nxa-status { padding:4px 12px; font-size:11px; color:#93a4b8; background:#141c27; min-height:16px; }
    .nxa-status.error { color:#fca5a5; }
    .nxa-status.busy { color:#b9c7d6; }
    .nxa-status.busy::before { content:""; display:inline-block; width:10px; height:10px;
      margin-right:6px; vertical-align:-1px; border:1.5px solid #3c4d63;
      border-top-color:var(--accent,#84efd5); border-radius:50%;
      animation:nxa-spin .8s linear infinite; }
    .nxa-row { display:flex; gap:6px; align-items:center; flex-wrap:wrap; }
    .nxa-sessions { max-width:200px; }
    .nxa-validation-errors { margin:0; padding:8px 12px; max-height:180px; overflow:auto;
      background:#2a1717; border-top:1px solid #7f4343; color:#fca5a5;
      font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:11px;
      white-space:pre-wrap; overflow-wrap:anywhere; }
    .nxa-busy-backdrop { position:fixed; inset:0; z-index:9100; background:rgba(4,8,14,.6);
      display:none; align-items:center; justify-content:center; padding:18px; }
    .nxa-busy-backdrop.open { display:flex; }
    .nxa-busy { min-width:300px; max-width:min(480px,92vw); background:#192331; color:#e2e8f2;
      border:1px solid #3c4d63; border-radius:10px; box-shadow:0 18px 48px rgba(0,0,0,.55);
      padding:16px 18px; display:flex; gap:12px; align-items:flex-start; }
    .nxa-spinner { width:22px; height:22px; border:2px solid #3c4d63; border-top-color:var(--accent,#84efd5);
      border-radius:50%; animation:nxa-spin .8s linear infinite; flex:0 0 auto; margin-top:1px; }
    .nxa-tabs-bar { display:flex; align-items:flex-end; gap:8px; padding:6px 12px 0;
      border-bottom:1px solid #2a3849; background:#141c27; min-width:0; }
    .nxa-tabs { display:flex; gap:4px; align-items:flex-end; padding:0; border-bottom:0;
      background:transparent; min-width:0; overflow:hidden; }
    .nxa-tab { padding:5px 12px; border:1px solid #2a3849; border-bottom:0; border-radius:5px 5px 0 0;
      background:#111a24; color:#93a4b8; cursor:pointer; font-size:12px; }
    .nxa-tab.active { background:#1b2634; color:#e2e8f2; border-color:#3c4d63; }
    .nxa-pane-host { display:flex; flex-direction:column; flex:1 1 auto; min-height:0; min-width:0; overflow:hidden; }
    .nxa-pane { display:flex; flex-direction:column; flex:1; min-height:0; min-width:0; }
    .nxa-pane[hidden] { display:none; }
    .nxa-pane-toolbar { display:flex; gap:6px; align-items:center; flex-wrap:wrap; padding:8px 12px;
      border-bottom:1px solid #2a3849; }
    .nxa-pane-toolbar .nxa-prompt-profile { display:flex; flex-direction:row; align-items:center;
      gap:6px; white-space:nowrap; margin-left:auto; }
    .nxa-pane-toolbar .nxa-prompt-profile select { width:auto; min-width:140px; height:32px; }
    .nxa-code-layout { display:grid; grid-template-columns:minmax(190px,250px) minmax(0,1fr); flex:1; min-height:0; }
    .nxa-code-side { border-right:1px solid #2a3849; display:flex; flex-direction:column; min-height:0; background:#111a24; }
    .nxa-code-section { display:flex; flex-direction:column; min-height:0; }
    .nxa-projects-section { flex:0 0 auto; max-height:32%; border-bottom:1px solid #2a3849; }
    .nxa-explorer-section { flex:1; min-height:0; }
    .nxa-code-bar, .nxa-code-toolbar { display:flex; gap:6px; align-items:center; flex-wrap:wrap; padding:8px 10px;
      border-bottom:1px solid #2a3849; font-size:12px; }
    .nxa-hitl-control { display:inline-flex; align-items:center; gap:3px; }
    .nxa-hitl-control[hidden] { display:none; }
    .nxa-hitl-badge { display:inline-flex; align-items:center; gap:5px; padding:2px 7px;
      border-radius:8px; background:#162131; border:1px solid #3c4d63; color:#b9c7d6;
      font-size:10px; white-space:nowrap; cursor:pointer; font-family:inherit; }
    .nxa-hitl-badge:hover { border-color:var(--accent,#84efd5); }
    .nxa-hitl-badge:disabled { opacity:.55; cursor:default; }
    .nxa-hitl-badge.auto { background:#2a2116; border-color:#7a5a2e; color:#f2d29b; }
    .nxa-hitl-badge:focus-visible, .nxa-hitl-reset:focus-visible {
      outline:2px solid var(--accent,#84efd5); outline-offset:1px; }
    .nxa-hitl-switch { position:relative; width:18px; height:10px; border-radius:6px;
      background:#2a3a4c; display:inline-block; flex:0 0 auto; }
    .nxa-hitl-switch::after { content:""; position:absolute; top:1px; left:1px; width:8px;
      height:8px; border-radius:50%; background:#93a4b8;
      transition:transform .12s ease, background .12s ease; }
    .nxa-hitl-badge.auto .nxa-hitl-switch { background:#7a5a2e; }
    .nxa-hitl-badge.auto .nxa-hitl-switch::after { transform:translateX(8px); background:#f2d29b; }
    .nxa-hitl-reset { border:0; background:transparent; color:#f2d29b; cursor:pointer;
      font-size:13px; line-height:1; padding:1px 3px; border-radius:3px; font-family:inherit; }
    .nxa-hitl-reset:hover { color:#fff; background:rgba(255,255,255,.08); }
    .nxa-hitl-reset:disabled { opacity:.45; cursor:default; }
    .nxa-hitl-reset[hidden] { display:none; }
    .nxa-code-bar strong { margin-right:auto; }
    .nxa-code-projects { overflow:auto; padding:5px 6px; display:grid; gap:3px; align-content:start; }
    .nxa-project-btn { text-align:left; font-size:11px; padding:4px 7px; overflow:hidden; text-overflow:ellipsis;
      white-space:nowrap; }
    .nxa-project-btn.active { border-color:var(--accent,#84efd5); color:#e2e8f2; background:#1b2c36; }
    .nxa-explorer-bar { gap:5px; }
    .nxa-explorer-back { min-width:28px; padding:2px 6px; font-size:14px; }
    .nxa-explorer-loc { flex:1; min-width:0; display:grid; gap:1px; }
    .nxa-explorer-path { font-size:11px; color:#dce6f2; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .nxa-explorer-depth { font-size:9px; color:#7f90a3; }
    .nxa-explorer-refresh { padding:2px 6px; }
    .nxa-code-files { overflow:auto; padding:5px 6px; display:grid; gap:3px; align-content:start; flex:1; min-height:0; }
    .nxa-code-file { text-align:left; font-size:11px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .nxa-code-file.dir { color:#b9e3f5; }
    .nxa-empty { padding:6px; font-size:11px; color:#7f90a3; }
    .nxa-file-viewer { margin:0 12px 8px; border:1px solid #3c4d63; border-radius:6px; background:#0f1620;
      display:flex; flex-direction:column; max-height:38%; min-height:70px; }
    .nxa-file-viewer[hidden] { display:none; }
    .nxa-file-viewer-bar { display:flex; align-items:center; gap:6px; padding:5px 8px; border-bottom:1px solid #2a3849;
      background:#192331; font-size:11px; }
    .nxa-file-viewer-path { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:#b9c7d6; }
    .nxa-file-viewer-close { padding:1px 6px; }
    .nxa-file-viewer-body { margin:0; padding:8px; overflow:auto; font-size:11px; line-height:1.4;
      white-space:pre-wrap; overflow-wrap:anywhere; color:#cbd7e6; }
    .nxa-code-main { display:flex; flex-direction:column; min-width:0; min-height:0; position:relative; }
    .nxa-code-inputs { flex:none; }
    .nxa-code-approval { margin:0 12px 8px; padding:8px 10px; border:1px solid #7a5a2e; border-radius:6px;
      background:#2a2116; color:#f2d29b; display:grid; gap:6px; font-size:12px; }
    .nxa-code-approval[hidden] { display:none; }
    .nxa-approval-title { font-weight:600; }
    .nxa-approval-path { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; color:#e2e8f2; }
    .nxa-approval-preview { margin:0; max-height:120px; overflow:auto; white-space:pre-wrap; overflow-wrap:anywhere;
      font-size:11px; color:#cbd7e6; }
    .nxa-tool-flash { justify-self:start; max-width:100%; min-width:0; padding:2px 7px;
      border:1px dashed #3c4d63; border-radius:4px; background:#111a24; color:#93a4b8;
      font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:10px; line-height:1.35;
      white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .nxa-tool-flash.error { color:#fca5a5; border-color:#7f4343; }
    .nxa-tool-flash.rejected { color:#f2d29b; border-color:#7a5a2e; }
    @keyframes nxa-tool-flash-in { from { opacity:0; transform:translateY(2px); }
      to { opacity:1; transform:none; } }
    .nxa-tool-flash-anim { animation:nxa-tool-flash-in .18s ease-out; }
    @media (prefers-reduced-motion:reduce) { .nxa-tool-flash-anim { animation:none; } }
    .nxa-md { white-space:normal; overflow-wrap:anywhere; min-width:0; max-width:100%; }
    .nxa-md > :first-child { margin-top:0; }
    .nxa-md > :last-child { margin-bottom:0; }
    .nxa-md p { margin:4px 0; }
    .nxa-md h1, .nxa-md h2, .nxa-md h3, .nxa-md h4, .nxa-md h5, .nxa-md h6 {
      margin:8px 0 4px; line-height:1.25; color:#eef4fb; }
    .nxa-md h1 { font-size:18px; }
    .nxa-md h2 { font-size:16px; }
    .nxa-md h3 { font-size:14px; }
    .nxa-md h4, .nxa-md h5, .nxa-md h6 { font-size:13px; }
    .nxa-md ul, .nxa-md ol { margin:4px 0; padding-left:20px; }
    .nxa-md li { margin:2px 0; }
    .nxa-md li > ul, .nxa-md li > ol { margin:2px 0; }
    .nxa-md code { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:11px;
      background:#111a24; border:1px solid #2a3a4c; border-radius:3px; padding:1px 4px; }
    .nxa-md pre { margin:6px 0; padding:8px; background:#0f1620; border:1px solid #2a3a4c;
      border-radius:5px; max-width:100%; min-width:0; overflow-x:auto;
      white-space:pre-wrap; overflow-wrap:anywhere; word-break:break-word; }
    .nxa-md pre code { background:transparent; border:0; padding:0; font-size:11px; }
    .nxa-md blockquote { margin:4px 0; padding:2px 0 2px 9px; border-left:3px solid #3c4d63; color:#b9c7d6; }
    .nxa-md hr { border:0; border-top:1px solid #3a4a5f; margin:8px 0; }
    .nxa-md a { color:#84efd5; text-decoration:underline; }
    .nxa-md .md-table-wrap { overflow-x:auto; margin:6px 0; max-width:100%; }
    .nxa-md table { border-collapse:collapse; font-size:11px; }
    .nxa-md th, .nxa-md td { border:1px solid #34465a; padding:3px 6px; text-align:left; vertical-align:top; }
    .nxa-md th { background:#111a24; }
    .nxa-md .md-pending { white-space:pre-wrap; margin:4px 0; }
    @keyframes nxa-spin { to { transform:rotate(360deg); } }
    .nxa-busy-title { font-weight:600; font-size:13px; margin-bottom:4px; }
    .nxa-busy-msg { font-size:12px; color:#b9c7d6; line-height:1.4; }
    .nxa-busy-elapsed { font-size:10px; color:#7f90a3; margin-top:5px; }
  `;
  document.head.appendChild(style);
}

async function fetchJSON(path, options) {
  const response = await fetch(path, options);
  let data = {};
  try { data = await response.json(); } catch {}
  if (!response.ok || (data && data.error && !("providers" in data))) {
    throw new Error((data && data.error) || `HTTP ${response.status}`);
  }
  return data;
}

function postJSON(path, body) {
  return fetchJSON(path, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function esc(value) {
  return String(value ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function graphSnapshot(state) {
  try { return state.context.getGraphSnapshot(); } catch { return null; }
}

function nodeExists(state) {
  const snapshot = graphSnapshot(state);
  return Boolean(snapshot && (snapshot.nodes || []).some(node => node.id === state.nodeId));
}

function outputConnected(state) {
  const snapshot = graphSnapshot(state);
  if (!snapshot) return false;
  return (snapshot.nodes || []).some(node => Object.values(node.inputs || {}).some(ref =>
    ref && ref.node === state.nodeId && ref.port === "prompt"));
}

function getState(nodeId, context) {
  let state = NODE_STATES.get(nodeId);
  if (!state) {
    state = {
      nodeId, context, params: context.getParams(),
      modal: null, isOpen: false, mini: null,
      providers: null, sessions: [], sessionId: getActiveSession(nodeId, "prompt"),
      session: null, turn: null, configBusy: false, codeBusy: false,
      activeAtelier: normalizeActiveAtelier(null, context.getParams().active_atelier),
      codeAtelier: null, chatAtelier: null, chatBusy: false,
      historySig: "", liveEl: null, liveTurnId: "", liveTimeline: null, liveSegmentNodes: [],
      openThinking: new Set(),
      scroll: null, scrollSession: "",
      polling: null, watcher: null, watchBusy: false, baseline: null,
    pollErrors: 0, releasing: false, compacting: false,
      starting: false, validating: false, busyTimer: null,
      attachments: [], uploading: false, visionBlocked: false,
      inputValues: { source_prompt: "", instructions: "" },
      linked: { source_prompt: false, instructions: false },
    };
    NODE_STATES.set(nodeId, state);
  } else {
    state.context = context;
    state.params = context.getParams();
    if (state.modal && state.params && Object.hasOwn(state.params, "active_atelier")) {
      const requested = normalizeActiveAtelier(state.providers, state.params.active_atelier);
      if (requested && requested !== state.activeAtelier) {
        setAtelierTab(state, requested, { persist: false });
      }
    }
  }
  return state;
}

function setParams(state, changes) {
  state.params = { ...state.params, ...changes };
  try { state.context.setParams(changes); } catch (error) {
    console.warn("nexAgent: could not persist params", error);
  }
  updateMini(state);
}

function updateMini(state) {
  if (!state.mini) return;
  const sid = state.sessionId || "";
  const prov = state.session?.provider || state.providers?.default_provider || "—";
  const model = state.session?.model || "";
  state.mini.status.textContent = sid
    ? `${prov}${model ? " / " + model : ""} · session ${sid.slice(0, 10)}…`
    : `Provider: ${prov}${model ? " / " + model : ""}`;
  const prompt = String(state.params.prompt || "").trim();
  const profile = state.session?.prompt_profile || "text";
  state.mini.prompt.textContent = prompt
    ? `[${profile}] ${prompt}`
    : "Aucun prompt validé — « Open APP » pour chatter puis Valider.";
}

// --- run watcher (only active when prompt empty + prompt output wired) ---

function stopWatcher(state) {
  if (state.watcher) {
    clearInterval(state.watcher);
    state.watcher = null;
  }
  state.baseline = null;
}

function autoRelease(state, keepalive = false) {
  try {
    fetch("/api/nex_agent/release", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ all: false }), keepalive,
    }).catch(() => {});
  } catch {}
}

function cleanupState(state) {
  stopWatcher(state);
  stopRenderPolling(state);
  if (state.busyTimer) { clearInterval(state.busyTimer); state.busyTimer = null; }
  if (state.polling) { clearTimeout(state.polling); state.polling = null; }
  if (state.isOpen) autoRelease(state);
  if (state.codeAtelier?.dispose) state.codeAtelier.dispose();
  if (state.chatAtelier?.dispose) state.chatAtelier.dispose();
  if (state.selectionBar?.dispose) state.selectionBar.dispose();
  state.selectionBar = null;
  if (state.notifier?.destroy) state.notifier.destroy();
  if (state.scroll?.dispose) state.scroll.dispose();
  state.scroll = null;
  if (state.modal?.backdrop) state.modal.backdrop.remove();
  state.isOpen = false;
  NODE_STATES.delete(state.nodeId);
}

function updateWatcher(state) {
  stopWatcher(state);
  const prompt = String(state.params.prompt || "").trim();
  if (state.isOpen || prompt || !nodeExists(state) || !outputConnected(state)) return;
  state.watcher = setInterval(() => pollRunRequirement(state), POLL_MS);
}

async function pollRunRequirement(state) {
  if (state.watchBusy) return;
  if (state.isOpen) { stopWatcher(state); return; }
  if (!nodeExists(state)) { cleanupState(state); return; }
  if (String(state.params.prompt || "").trim() || !outputConnected(state)) {
    stopWatcher(state);
    return;
  }
  state.watchBusy = true;
  try {
    const queue = await fetchJSON("/api/queue");
    const history = Array.isArray(queue.history) ? queue.history : [];
    const ids = new Set(history.map(job => job && job.id));
    if (!state.baseline) {
      // Only runs finishing after watcher start may open the editor (never old failures).
      state.baseline = ids;
      return;
    }
    const marker = `nex_agent [${state.nodeId}]`;
    const fresh = history.filter(job => job && !state.baseline.has(job.id)
      && job.state === "failed" && typeof job.error === "string"
      && job.error.includes(EMPTY_MARKER) && job.error.includes(marker));
    if (fresh.length) {
      state.baseline = ids;
      stopWatcher(state);
      openModal(state, { fromRun: true });
    }
  } catch {
    // Transient queue polling error: keep watching, next tick retries.
  } finally {
    state.watchBusy = false;
  }
}

// --- modal editor ---

function closeModal(state) {
  if (!state) return;
  const wasOpen = state.isOpen;
  hideBusy(state);
  state.isOpen = false;
  stopRenderPolling(state);
  if (state.modal?.backdrop) state.modal.backdrop.style.display = "none";
  if (wasOpen) autoRelease(state);
  updateWatcher(state);
}

function openModal(state, { fromRun = false } = {}) {
  if (!nodeExists(state)) { cleanupState(state); return; }
  ensureStyle();
  if (!state.modal) createModal(state);
  state.isOpen = true;
  state.modal.backdrop.style.display = "flex";
  state.scroll?.reset();
  state.scrollSession = state.sessionId || "";
  state.codeAtelier?.resetScroll?.();
  state.modal.els.panel.focus();
  updateWatcher(state);
  startRenderPolling(state);
  syncControls(state);
  syncInputFields(state);
  renderAttachments(state);
  refreshModal(state);
  if (state.activeAtelier === "code") state.codeAtelier?.setActive?.(true);
  if (state.activeAtelier === "chat") state.chatAtelier?.setActive?.(true);
  if (fromRun) {
    setModalStatus(state, "Le workflow a besoin d'un prompt validé : chattez puis cliquez Valider.", true);
  }
}

function updateVersion(state) {
  const el = state.modal?.shell?.version;
  if (!el) return;
  const version = String(state.providers?.version || "").trim();
  el.textContent = version ? `v${version}` : "";
  el.title = version ? `nexAgent version ${version}` : "";
  el.setAttribute("aria-label", version ? `nexAgent version ${version}` : "");
  el.hidden = !version;
}

function modalEls(state) {
  return state.modal.els;
}

function setModalStatus(state, text, error = false, busy = false) {
  const els = modalEls(state);
  const next = text || "";
  if (els.status.textContent !== next) els.status.textContent = next;
  els.status.classList.toggle("error", Boolean(error));
  els.status.classList.toggle("busy", Boolean(busy));
  els.status.toggleAttribute("aria-busy", Boolean(busy));
  if (!busy) delete els.status.dataset.busyText;
}

function isLocalModel(state) {
  const model = modelEntry(state);
  const provider = providerEntry(state);
  if (!state.providers) return false;
  return Boolean(model ? model.local : provider?.local);
}

function turnStatusText(state) {
  if (state.turn?.compaction?.status === "running") return "Compactage du contexte…";
  if (state.turn?.status === "stopping") return "Stopping…";
  const phase = state.turn?.phase || "loading";
  if (phase === "tool") return state.turn?.current_tool ? `Outil : ${state.turn.current_tool}…` : "Exécution d'outil…";
  if (phase === "thinking") return "Thinking…";
  if (phase === "generating") return "Generating…";
  return isLocalModel(state) ? "Loading model…" : "Waiting for response…";
}

function setBusyStatus(state) {
  const els = modalEls(state);
  const text = turnStatusText(state);
  if (els.status.classList.contains("busy") && els.status.dataset.busyText === text) return;
  setModalStatus(state, text, false, true);
  els.status.dataset.busyText = text;
}

function clearStaleError(state) {
  const els = state.modal?.els;
  if (!els || state.turn) return;
  if (els.status.classList.contains("error")) setModalStatus(state, "");
}

function setValidationErrors(state, text) {
  const els = modalEls(state);
  if (!text) {
    els.errors.hidden = true;
    els.errors.textContent = "";
    return;
  }
  els.errors.textContent = text;
  els.errors.hidden = false;
}

function showBusy(state, profile) {
  const els = modalEls(state);
  if (!els || !els.busyBackdrop) return;
  els.busyTitle.textContent = "Préparation du prompt…";
  els.busyMsg.textContent = profile === "ideogram46_json"
    ? "Nettoyage de la réponse, validation du JSON Ideogram 4.6 et reformatage LLM éventuel. Cela peut prendre plusieurs secondes."
    : "Nettoyage déterministe, validation du format et reformatage LLM éventuel si nécessaire.";
  const started = Date.now();
  els.busyElapsed.textContent = "0.0 s";
  els.busyBackdrop.classList.add("open");
  if (state.busyTimer) clearInterval(state.busyTimer);
  state.busyTimer = setInterval(() => {
    if (els.busyElapsed) els.busyElapsed.textContent = `${((Date.now() - started) / 1000).toFixed(1)} s`;
  }, 100);
}

function hideBusy(state) {
  if (state.busyTimer) { clearInterval(state.busyTimer); state.busyTimer = null; }
  const els = state.modal?.els;
  if (els?.busyBackdrop) els.busyBackdrop.classList.remove("open");
}

function modelSupportsVision(state) {
  const model = modelEntry(state);
  if (!state.providers) return true;
  return Boolean(model?.capabilities?.vision);
}

function sessionHasImages(state) {
  return (state.session?.messages || []).some(message =>
    message && message.role === "user" && Array.isArray(message.attachments) && message.attachments.length);
}

function nextPreviewLabel(state) {
  const labels = new Set(state.attachments.map(item => item.label));
  if (!labels.has("preview.png")) return "preview.png";
  let index = 2;
  while (labels.has(`preview-${index}.png`)) index += 1;
  return `preview-${index}.png`;
}

function startRenderPolling(state) {
  if (state.renderTimer) clearInterval(state.renderTimer);
  state.renderTimer = setInterval(() => {
    if (!state.isOpen) { stopRenderPolling(state); return; }
    syncControls(state);
  }, 700);
}

function stopRenderPolling(state) {
  if (state.renderTimer) {
    clearInterval(state.renderTimer);
    state.renderTimer = null;
  }
}

async function addRenderAttachment(state) {
  if (state.uploading || state.validating) return;
  if (!modelSupportsVision(state)) {
    setModalStatus(state, "Ce modèle ne prend pas en charge les images (vision).", true);
    return;
  }
  if (state.attachments.length >= 4) {
    setModalStatus(state, "Maximum 4 images par message.", true);
    return;
  }
  const render = currentRender(state.context);
  if (!render) {
    setModalStatus(state, "Aucune preview image disponible — lancez le workflow.", true);
    syncControls(state);
    return;
  }
  state.uploading = true;
  syncControls(state);
  try {
    setModalStatus(state, "Ajout de la preview…");
    const data = await uploadRenderAsset(render);
    if (state.attachments.some(item => item.asset === data.asset)) {
      setModalStatus(state, "Cette preview est déjà jointe.");
      return;
    }
    state.attachments.push({
      asset: data.asset, label: nextPreviewLabel(state),
      width: data.width || 0, height: data.height || 0,
    });
    renderAttachments(state);
    setModalStatus(state, "Preview ajoutée aux pièces jointes.");
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  } finally {
    state.uploading = false;
    syncControls(state);
  }
}

function syncControls(state) {
  const els = state.modal?.els;
  if (!els) return;
  const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
  const stopping = state.turn?.status === "stopping";
  const busy = Boolean(turnBusy || state.starting || state.validating || state.uploading || state.compacting);
  const activeBusy = state.activeAtelier === "code"
    ? Boolean(state.codeBusy)
    : (state.activeAtelier === "chat" ? Boolean(state.chatBusy) : turnBusy);
  const configDisabled = Boolean(state.configBusy || activeBusy || state.starting
    || state.validating || state.uploading || state.compacting);
  state.selectionBarDisabled = configDisabled;
  updateSelectionBar(state);
  const selectedModel = modelEntry(state);
  const thinkingValues = Array.isArray(selectedModel?.thinking?.values) ? selectedModel.thinking.values : [];
  if (els.provider) els.provider.disabled = configDisabled;
  if (els.model) els.model.disabled = configDisabled;
  if (els.thinking) els.thinking.disabled = configDisabled || (!thinkingValues.length && !els.thinking.value);
  if (els.profile) els.profile.disabled = configDisabled;
  const vision = modelSupportsVision(state);
  const hasNewImages = state.attachments.length > 0;
  const hasHistoryImages = sessionHasImages(state);
  // New attachments are still refused on non-vision models; historical images
  // are sent as explicit placeholders instead of blocking the conversation.
  const blocked = !vision && hasNewImages;
  state.visionBlocked = blocked;
  const modelBlock = modelBlockReason(state);
  if (els.modelWarning) {
    if (modelBlock) {
      els.modelWarning.hidden = false;
      els.modelWarning.textContent = modelBlock;
    } else {
      els.modelWarning.hidden = true;
      els.modelWarning.textContent = "";
    }
  }
  els.action.dataset.state = turnBusy ? "stop" : "send";
  els.action.disabled = Boolean(state.starting || state.validating || stopping || state.uploading || state.compacting || blocked || (modelBlock && !turnBusy));
  els.action.title = modelBlock && !turnBusy ? modelBlock
    : (blocked ? "Modèle sans vision : images non prises en charge"
      : (turnBusy ? "Arrêter la génération" : "Envoyer (Ctrl+Entrée)"));
  els.action.setAttribute("aria-label", turnBusy ? "Arrêter" : "Envoyer");
  els.iconSend.toggleAttribute("hidden", turnBusy);
  els.iconStop.toggleAttribute("hidden", !turnBusy);
  if (els.releaseBtn) {
    els.releaseBtn.disabled = Boolean(state.releasing || state.starting || state.validating || state.uploading || state.compacting);
    els.releaseBtn.setAttribute("aria-busy", state.releasing ? "true" : "false");
  }
  els.panel.querySelectorAll(".nxa-msg-btn").forEach(button => {
    button.disabled = busy;
  });
  const addDisabled = Boolean(busy || !vision || state.attachments.length >= 4);
  if (els.addImage) els.addImage.disabled = addDisabled;
  if (els.fileInput) els.fileInput.disabled = addDisabled;
  if (els.addRender) {
    const render = currentRender(state.context);
    state.currentRender = render;
    els.addRender.disabled = Boolean(addDisabled || !render);
    els.addRender.title = !render
      ? "Aucune preview image disponible — lancez le workflow"
      : (!vision ? "Modèle sans vision : preview non prise en charge"
        : (state.attachments.length >= 4 ? "Maximum 4 images par message"
          : "Ajouter la preview active du workflow actif"));
  }
  if (els.attachmentList) {
    els.attachmentList.querySelectorAll(".nxa-attachment-remove").forEach(button => {
      button.disabled = busy;
    });
  }
  if (els.visionWarning) {
    if (!vision) {
      els.visionWarning.hidden = false;
      if (blocked) {
        els.visionWarning.textContent = "Ce modèle ne prend pas en charge les images (vision) : retirez les nouvelles images jointes pour envoyer. Les images historiques seront remplacées par un placeholder [image — asset <label>].";
      } else if (hasHistoryImages) {
        els.visionWarning.textContent = "Ce modèle ne prend pas en charge les images (vision) : les images historiques sont remplacées par un placeholder [image — asset <label>].";
      } else {
        els.visionWarning.textContent = "Ce modèle ne prend pas en charge les images (vision) : l'ajout d'image est désactivé.";
      }
    } else {
      els.visionWarning.hidden = true;
      els.visionWarning.textContent = "";
    }
  }
}

async function resolveInputs(state) {
  const fields = ["source_prompt", "instructions"];
  let resolved = {};
  let error = "";
  try {
    if (typeof state.context.resolveParams === "function") {
      resolved = await state.context.resolveParams(fields) || {};
    }
  } catch (caught) {
    error = caught?.message || String(caught);
    resolved = {};
  }
  state.inputError = error;
  for (const key of fields) {
    const connected = Boolean(state.context.isConnected?.(key));
    state.linked[key] = connected;
    const value = connected
      ? (error ? "" : (resolved[key] ?? state.params[key] ?? ""))
      : (state.params[key] ?? state.inputValues?.[key] ?? "");
    state.inputValues[key] = String(value ?? "");
  }
  syncInputFields(state);
  return error;
}

function syncInputFields(state) {
  const els = state.modal?.els;
  if (!els) return;
  const map = {
    source_prompt: [els.sourcePrompt, els.sourceLinked],
    instructions: [els.instructions, els.instructionsLinked],
  };
  for (const [key, [field, badge]] of Object.entries(map)) {
    if (document.activeElement !== field) field.value = state.inputValues?.[key] ?? state.params[key] ?? "";
    const linked = Boolean(state.linked?.[key]);
    field.disabled = linked;
    badge.hidden = !linked;
    const failed = Boolean(linked && state.inputError);
    badge.textContent = failed ? "connecté — résolution impossible" : "connecté au graphe";
    field.title = failed ? state.inputError : "";
  }
  const active = [];
  if (state.linked?.source_prompt) active.push("prompt lié");
  else if (String(state.inputValues?.source_prompt ?? state.params.source_prompt ?? "").trim()) active.push("prompt");
  if (state.linked?.instructions) active.push("instructions liées");
  else if (String(state.inputValues?.instructions ?? state.params.instructions ?? "").trim()) active.push("instructions");
  if (els.inputsCount) els.inputsCount.textContent = active.length ? `(${active.join(", ")})` : "";
}

function bindInputField(state, field, key) {
  let timer = null;
  field.addEventListener("input", () => {
    state.inputValues[key] = field.value;
    syncInputFields(state);
    if (state.linked?.[key]) return;
    clearTimeout(timer);
    timer = setTimeout(() => setParams(state, { [key]: field.value }), 250);
  });
}

function renderAttachments(state) {
  const els = state.modal?.els;
  if (!els?.attachmentList) return;
  els.attachmentList.innerHTML = "";
  for (const [index, item] of state.attachments.entries()) {
    const chip = document.createElement("span");
    chip.className = "nxa-attachment";
    const img = document.createElement("img");
    img.src = `/api/assets/${encodeURIComponent(item.asset)}/preview`;
    img.alt = item.label || "Image jointe";
    const name = document.createElement("span");
    name.className = "nxa-attachment-name";
    name.textContent = item.label || "Image";
    name.title = item.label || item.asset;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "nxa-attachment-remove";
    remove.textContent = "×";
    remove.title = "Retirer l'image";
    remove.setAttribute("aria-label", `Retirer ${item.label || "l'image"}`);
    remove.addEventListener("click", () => {
      if (state.uploading || state.validating) return;
      state.attachments.splice(index, 1);
      renderAttachments(state);
      syncControls(state);
    });
    chip.append(img, name, remove);
    els.attachmentList.appendChild(chip);
  }
  if (els.attachmentsCount) {
    els.attachmentsCount.textContent = state.attachments.length ? `${state.attachments.length}/4` : "";
  }
}

async function uploadFiles(state, files) {
  if (state.uploading) return;
  const list = Array.from(files || []);
  if (!list.length) return;
  if (!modelSupportsVision(state)) {
    setModalStatus(state, "Ce modèle ne prend pas en charge les images (vision).", true);
    return;
  }
  const remaining = 4 - state.attachments.length;
  if (remaining <= 0) {
    setModalStatus(state, "Maximum 4 images par message.", true);
    return;
  }
  if (list.length > remaining) {
    setModalStatus(state, `Maximum 4 images par message (${remaining} place(s) restante(s)).`, true);
    return;
  }
  state.uploading = true;
  syncControls(state);
  let imported = 0;
  try {
    for (const file of list) {
      setModalStatus(state, `Import de ${file.name || "l'image"}…`);
      const data = await fetchJSON("/api/assets", {
        method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file,
      });
      if (!data.asset) throw new Error("Import failed.");
      state.attachments.push({
        asset: data.asset, label: file.name || "image",
        width: data.width || 0, height: data.height || 0,
      });
      imported += 1;
      renderAttachments(state);
      syncControls(state);
    }
    if (imported) setModalStatus(state, `${imported} image(s) ajoutée(s).`);
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  } finally {
    state.uploading = false;
    const els = modalEls(state);
    if (els?.fileInput) els.fileInput.value = "";
    syncControls(state);
  }
}

function providerEntry(state) {
  const els = modalEls(state);
  return (state.providers?.providers || []).find(p => p.id === els.provider.value) || null;
}

function modelEntry(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  return (provider?.models || []).find(m => m.id === els.model.value) || null;
}

function modelEntryForConfig(state, config) {
  const provider = providerList(state).find(item => item.id === String(config?.provider || "")) || null;
  return (provider?.models || []).find(item => item.id === String(config?.model || "")) || null;
}

function providerList(state) {
  return state.providers?.providers || [];
}

function defaultProfileId(state) {
  const profiles = state.providers?.prompt_profiles?.length
    ? state.providers.prompt_profiles
    : [{ id: "text", label: "Text" }];
  return profiles[0]?.id || "text";
}

function defaultsForProvider(state, providerId = "", modelId = "") {
  const providers = providerList(state);
  let provider = String(providerId || state.providers?.default_provider || providers[0]?.id || "");
  if (!providerId && providers.length && !providers.some(item => item.id === provider)) {
    provider = providers[0]?.id || "";
  }
  const entry = providers.find(item => item.id === provider) || null;
  const models = entry?.models || [];
  let model = String(modelId || "");
  if (!model) {
    const declared = String(entry?.default_model || "");
    if (declared && (models.some(item => item.id === declared) || !models.length)) model = declared;
    else model = models[0]?.id || declared || "";
  }
  return {
    provider,
    model,
    thinking: "",
    prompt_profile: defaultProfileId(state),
  };
}

function defaultConfig(state) {
  return defaultsForProvider(state);
}

function configFromSession(state, session) {
  const base = defaultConfig(state);
  if (!session) {
    if (state.activeAtelier === "chat" && state.chatAtelier?.isDraft?.()) {
      const draft = state.chatDraftConfig;
      if (draft && draft.provider) {
        return {
          provider: String(draft.provider || base.provider || ""),
          model: String(draft.model || base.model || ""),
          thinking: draft.thinking != null ? String(draft.thinking) : "",
          prompt_profile: String(draft.prompt_profile || base.prompt_profile || "text"),
        };
      }
    }
    return base;
  }
  const provider = String(session.provider || base.provider || "");
  const fallback = defaultsForProvider(state, provider, session.model || "");
  return {
    provider: provider || fallback.provider,
    model: String(session.model || fallback.model || ""),
    thinking: session.thinking != null ? String(session.thinking) : "",
    prompt_profile: String(session.prompt_profile || base.prompt_profile || "text"),
  };
}

function fillThinking(state, desiredThinking = "") {
  const els = modalEls(state);
  const model = modelEntry(state);
  const thinking = model?.thinking;
  const values = Array.isArray(thinking?.values) ? thinking.values : [];
  const desired = String(desiredThinking || "");
  const options = [["", "Server default"]].concat(values.map(v => [v, v]));
  if (desired && !values.includes(desired)) options.push([desired, `${desired} (indisponible)`]);
  els.thinking.innerHTML = options.map(([value, label]) =>
    `<option value="${esc(value)}">${esc(label)}</option>`).join("");
  els.thinking.value = options.some(([value]) => value === desired) ? desired : "";
  els.thinking.disabled = !values.length && !desired;
}

function renderBadges(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const model = modelEntry(state);
  if (!provider) { els.badges.innerHTML = ""; return; }
  const caps = model?.capabilities || {};
  const items = [
    ["local", Boolean(model ? model.local : provider.local)],
    ["streaming", caps.streaming !== false],
    ["tools", caps.tools !== false],
    ["usage", caps.usage !== false],
    ["seed", Boolean(caps.seed)],
    ["temperature", caps.temperature !== false],
    ["vision", Boolean(caps.vision)],
    ["thinking", Boolean(model?.thinking?.supported)],
    ["key", provider.key_required ? Boolean(provider.key_present) : null],
  ].filter(([, value]) => value !== null);
  const extra = [];
  if (provider.inventory_state && provider.inventory_state !== "ok") {
    extra.push(`<span class="nxa-badge ${provider.inventory_state === "degraded" ? "warn" : "off"}">inventaire: ${esc(inventoryStateLabel(provider.inventory_state))}</span>`);
  }
  if (provider.warning) {
    extra.push(`<span class="nxa-badge warn" title="${esc(provider.warning)}">warning: ${esc(provider.warning)}</span>`);
  }
  if (model?.state && model.state !== "ready") {
    extra.push(`<span class="nxa-badge ${model.state === "failed" ? "off" : "warn"}">état: ${esc(modelStateLabel(model.state))}</span>`);
  }
  if (model?.label && model.label !== model.id) {
    extra.push(`<span class="nxa-badge" title="${esc(model.label)}">label: ${esc(model.label)}</span>`);
  }
  if (model?.provenance) {
    const prov = String(model.provenance);
    const short = prov.split("/").pop() || prov;
    extra.push(`<span class="nxa-badge" title="${esc(prov)}">config: ${esc(short)}</span>`);
  }
  if (model?.error) {
    extra.push(`<span class="nxa-badge off">${esc(model.error)}</span>`);
  }
  if (state.providers?.settings_reload_pending) {
    extra.push(`<span class="nxa-badge warn">settings: rechargement différé</span>`);
  }
  els.badges.innerHTML = items.map(([name, value]) =>
    `<span class="nxa-badge ${value ? "ok" : "off"}">${esc(name)}: ${value ? "yes" : "no"}</span>`).join("")
    + extra.join("")
    + (provider.error ? `<span class="nxa-badge off">${esc(provider.error)}</span>` : "");
}

function modelStateLabel(value) {
  switch (String(value || "")) {
    case "ready": return "prêt";
    case "loading": return "chargement";
    case "unloaded": return "déchargé";
    case "failed": return "échec";
    case "unverified": return "non vérifié (config)";
    case "unknown": return "état inconnu";
    default: return String(value || "");
  }
}

function inventoryStateLabel(value) {
  switch (String(value || "")) {
    case "ok": return "ok";
    case "degraded": return "dégradé";
    case "empty": return "vide";
    case "error": return "erreur";
    default: return String(value || "");
  }
}

function formatModelOption(model) {
  const ident = String(model?.id || "");
  const label = String(model?.label || "");
  const parts = [ident];
  if (label && label !== ident) parts.push(label);
  let text = parts.join(" — ");
  const state = modelStateLabel(model?.state);
  if (state && model?.state && model.state !== "ready") text += ` · ${state}`;
  if (model?.source === "config") text += " · config";
  else if (model?.source === "probe") text += " · probe";
  return text;
}

function modelBlockReason(state) {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const model = modelEntry(state);
  if (!state.providers) return "";
  if (!provider) return "Provider indisponible.";
  const selected = String(els?.model?.value || "");
  if (!selected) return "Aucun modèle sélectionné pour ce provider.";
  if (!model) {
    if (!(provider.models || []).length && provider.error) return provider.error;
    return `Modèle ${selected} indisponible pour ${provider.id}.`;
  }
  if (model.state === "failed" || model.error) {
    return `Modèle ${model.id} en échec${model.error ? ` : ${model.error}` : ""}.`;
  }
  if (provider.inventory_state === "error" && !(provider.models || []).length) {
    return provider.error || `Inventaire indisponible pour ${provider.id}.`;
  }
  return "";
}

function fillModels(state, desiredModel = "") {
  const els = modalEls(state);
  const provider = providerEntry(state);
  const models = provider?.models || [];
  const desired = String(desiredModel || "");
  const options = [];
  if (desired && !models.some(model => model.id === desired)) {
    options.push([desired, `${desired} (indisponible)`]);
  }
  for (const model of models) options.push([model.id, formatModelOption(model)]);
  if (!options.length && provider?.default_model) {
    options.push([provider.default_model, provider.default_model]);
  }
  if (!options.length) options.push(["", "No eligible model"]);
  els.model.innerHTML = options.map(([value, label]) =>
    `<option value="${esc(value)}">${esc(label)}</option>`).join("");
  let selected = desired;
  if (!selected || !options.some(([value]) => value === selected)) {
    const declared = provider?.default_model || "";
    if (declared && options.some(([value]) => value === declared)) selected = declared;
    else selected = options[0][0];
  }
  els.model.value = selected;
  return selected;
}

function paintConfig(state, config) {
  const els = modalEls(state);
  if (!els) return;
  const data = state.providers;
  const providers = providerList(state);
  const desiredProvider = String(config?.provider || "");
  const providerOptions = providers.map(p => {
    const flags = [];
    if (p.inventory_state && p.inventory_state !== "ok") flags.push(inventoryStateLabel(p.inventory_state));
    if (p.error) flags.push("erreur");
    return `<option value="${esc(p.id)}">${esc(p.id)}${p.is_default ? " (default)" : ""}${p.kind && p.kind !== p.id ? ` · ${esc(p.kind)}` : ""}${flags.length ? ` · ${esc(flags.join(", "))}` : ""}</option>`;
  });
  if (desiredProvider && !providers.some(p => p.id === desiredProvider)) {
    providerOptions.push(`<option value="${esc(desiredProvider)}">${esc(desiredProvider)} (indisponible)</option>`);
  }
  els.provider.innerHTML = providerOptions.length ? providerOptions.join("") : `<option value="">No provider configured</option>`;
  const providerIds = Array.from(els.provider.options).map(option => option.value);
  els.provider.value = providerIds.includes(desiredProvider)
    ? desiredProvider : (providerIds[0] || "");
  fillModels(state, config?.model || "");
  fillThinking(state, config?.thinking || "");
  const profiles = data?.prompt_profiles?.length
    ? data.prompt_profiles
    : [{ id: "text", label: "Text" }, { id: "ideogram46_json", label: "Ideogram 4.6 JSON" }];
  const desiredProfile = String(config?.prompt_profile || profiles[0]?.id || "text");
  const profileOptions = profiles.map(p =>
    `<option value="${esc(p.id)}">${esc(p.label || p.id)}</option>`);
  if (desiredProfile && !profiles.some(p => p.id === desiredProfile)) {
    profileOptions.push(`<option value="${esc(desiredProfile)}">${esc(desiredProfile)} (indisponible)</option>`);
  }
  els.profile.innerHTML = profileOptions.join("");
  els.profile.value = desiredProfile;
  state.selectionBarConfig = {
    provider: config?.provider || "",
    model: config?.model || "",
    thinking: config?.thinking || "",
    prompt_profile: config?.prompt_profile || desiredProfile,
  };
  if (state.activeAtelier === "chat" && state.chatAtelier?.isDraft?.()) {
    state.chatDraftConfig = { ...state.selectionBarConfig };
  }
  renderBadges(state);
  updateMini(state);
  updateSelectionBar(state, config);
}

function updateSelectionBar(state, config = null) {
  const bar = state.selectionBar;
  if (!bar) return;
  const pending = Boolean(state.selectionPending && state.selectionPendingConfig);
  const activeConfig = pending
    ? state.selectionPendingConfig
    : (config || state.selectionBarConfig || configFromSession(state, activeAtelierSession(state)));
  const providers = Array.isArray(state.providers?.providers) ? state.providers.providers : [];
  const status = pending
    ? { state: "waiting", title: state.selectionPendingTitle || "Applying selection…" }
    : selectionStatus(state.providers, activeConfig);
  bar.update({
    providers,
    provider: activeConfig.provider || "",
    model: activeConfig.model || "",
    thinking: activeConfig.thinking || "",
    status,
    pending,
    disabled: Boolean(state.selectionBarDisabled),
  });
}

function activeAtelierSession(state) {
  if (state.activeAtelier === "code") return state.codeAtelier?.getSession?.() || null;
  if (state.activeAtelier === "chat") return state.chatAtelier?.getSession?.() || null;
  return state.session;
}

function paintConfigFromActive(state) {
  const config = configFromSession(state, activeAtelierSession(state));
  paintConfig(state, config);
  return config;
}

function readConfigFromControls(state) {
  const els = modalEls(state);
  if (!els) return defaultConfig(state);
  return {
    provider: els.provider.value || "",
    model: els.model.value || "",
    thinking: els.thinking.value || "",
    prompt_profile: els.profile.value || defaultProfileId(state),
  };
}

function appendThinking(container, state, key, text) {
  if (!text) return null;
  const details = createThinkingAccordion({
    key,
    text,
    open: state.openThinking.has(key),
    onToggle: (open) => {
      if (open) state.openThinking.add(key);
      else state.openThinking.delete(key);
    },
  });
  container.appendChild(details);
  if (details.open) updateThinkingAccordion(details, text);
  return details;
}

function formatDuration(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "";
  const totalMs = Math.round(seconds * 1000);
  const ms = String(totalMs % 1000).padStart(3, "0");
  const totalS = Math.floor(totalMs / 1000);
  const s = totalS % 60;
  const m = Math.floor(totalS / 60) % 60;
  const h = Math.floor(totalS / 3600);
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${ms}`;
  if (m > 0) return `${m}:${String(s).padStart(2, "0")}.${ms}`;
  return `${s}.${ms} s`;
}

function statsLine(stats) {
  if (!stats || typeof stats !== "object") return "";
  const parts = [];
  const contextLine = contextStatsLine(stats);
  if (contextLine) parts.push(contextLine);
  if (Number.isFinite(stats.duration_s)) parts.push(`durée ${formatDuration(stats.duration_s)}`);
  const input = stats.prompt_tokens;
  const output = stats.completion_tokens;
  let tokens = `E/S ${input === null || input === undefined ? "—" : input}/${output === null || output === undefined ? "—" : output} tokens`;
  if (stats.completion_estimated) tokens += " (estimé)";
  parts.push(tokens);
  const rate = Number.isFinite(stats.tokens_per_s) ? Number(stats.tokens_per_s).toFixed(1) : "—";
  parts.push(`${rate} tok/s`);
  return parts.join(" · ");
}

function autoGrowInput(state) {
  const el = state.modal?.els?.input;
  if (!el) return;
  const styles = getComputedStyle(el);
  const min = parseFloat(styles.minHeight) || 0;
  const max = parseFloat(styles.maxHeight) || 0;
  el.style.height = "auto";
  const borders = el.offsetHeight - el.clientHeight;
  const desired = Math.max(min, Math.min(max, el.scrollHeight + borders));
  el.style.height = `${desired}px`;
  el.style.overflowY = el.scrollHeight + borders > max ? "auto" : "hidden";
}

async function copyRawResponse(content) {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(content);
      return true;
    }
  } catch {}
  const area = document.createElement("textarea");
  area.value = content;
  area.style.position = "fixed";
  area.style.opacity = "0";
  document.body.appendChild(area);
  area.select();
  let ok = false;
  try { ok = document.execCommand("copy"); } catch {}
  area.remove();
  return ok;
}

function historySignature(state) {
  const messages = state.session?.messages || [];
  const compactions = state.session?.compactions || [];
  return [
    state.session?.id || "",
    messages.length,
    ...messages.map(message => [
      message?.role || "", String(message?.content || "").length,
      String(message?.reasoning || "").length,
      Array.isArray(message?.segments) ? message.segments.length : 0,
      Array.isArray(message?.attachments) ? message.attachments.length : 0,
      message?.stats ? 1 : 0,
    ].join(":")),
    ...compactions.map(compaction => [
      "cmp", compaction?.id || "", Number(compaction?.tokens_before || 0),
      Number(compaction?.tokens_after_est || 0), Number(compaction?.display_index || 0),
    ].join(":")),
  ].join("|");
}

function appendCompactionMarker(container, compaction) {
  const line = compactionMarkerText(compaction);
  if (!line) return;
  const marker = document.createElement("div");
  marker.className = "nxa-compaction-marker";
  marker.dataset.compactionId = String(compaction?.id || "");
  marker.textContent = line;
  container.appendChild(marker);
}

function appendPromptFooter(container, state, raw, buttonsDisabled) {
  const footer = document.createElement("div");
  footer.className = "nxa-msg-footer";
  const copyBtn = document.createElement("button");
  copyBtn.type = "button";
  copyBtn.className = "nxa-msg-btn nxa-copy";
  copyBtn.textContent = "Copier";
  copyBtn.title = "Copier la réponse brute du LLM";
  copyBtn.disabled = buttonsDisabled;
  copyBtn.addEventListener("click", async () => {
    const ok = await copyRawResponse(raw);
    setModalStatus(state, ok ? "Réponse copiée." : "Copie impossible.", !ok);
  });
  const useBtn = document.createElement("button");
  useBtn.type = "button";
  useBtn.className = "nxa-msg-btn nxa-use";
  useBtn.textContent = "Utiliser";
  useBtn.title = "Valider cette réponse et l'écrire dans le nœud";
  useBtn.disabled = buttonsDisabled;
  useBtn.addEventListener("click", () => validatePrompt(state, raw));
  footer.append(copyBtn, useBtn);
  container.appendChild(footer);
  return footer;
}

function appendMessageNode(state, message, buttonsDisabled, index = 0) {
  const div = document.createElement("div");
  div.className = `nxa-msg ${message.role === "user" ? "user" : "assistant"}`;
  if (message.role === "user") {
    div.appendChild(document.createTextNode(message.content || ""));
  } else {
    const profile = message.prompt_profile || state.session?.prompt_profile || "text";
    const segments = displaySegments(message, {
      fallbackContent: String(message.content || ""),
    });
    const explicit = hasExplicitSegments(message);
    const baseKey = `history:${state.session?.id || ""}:${index}`;
    const lastContent = lastContentIndex(segments);
    const timeline = document.createElement("div");
    timeline.className = "nxa-segments";
    segments.forEach((segment, segmentIndex) => {
      if (segment.type === "reasoning") {
        appendThinking(timeline, state,
          segmentThinkingKey(baseKey, segmentIndex, explicit), segment.text);
        return;
      }
      const contentDiv = document.createElement("div");
      contentDiv.className = "nxa-content-segment";
      contentDiv.dataset.segmentType = "content";
      const md = document.createElement("div");
      md.className = "nxa-md";
      renderAssistantMarkdown(md, segment.text, { final: true, profile });
      contentDiv.appendChild(md);
      if (segmentIndex === lastContent) {
        if (message.stats) {
          const stats = document.createElement("div");
          stats.className = "nxa-stats";
          stats.textContent = statsLine(message.stats);
          contentDiv.appendChild(stats);
        }
        appendPromptFooter(contentDiv, state, message.content || "", buttonsDisabled);
      }
      timeline.appendChild(contentDiv);
    });
    div.appendChild(timeline);
  }
  if (message.role === "user" && Array.isArray(message.attachments) && message.attachments.length) {
    const attachments = document.createElement("div");
    attachments.className = "nxa-msg-attachments";
    for (const item of message.attachments) {
      if (!item?.asset) continue;
      const link = document.createElement("a");
      link.href = `/api/assets/${encodeURIComponent(item.asset)}/image`;
      link.target = "_blank";
      link.rel = "noopener";
      const img = document.createElement("img");
      img.src = `/api/assets/${encodeURIComponent(item.asset)}/preview`;
      img.alt = item.label || "Image jointe";
      img.title = item.label || item.asset;
      link.appendChild(img);
      attachments.appendChild(link);
    }
    div.appendChild(attachments);
  }
  return div;
}

function clearLiveMessage(state) {
  if (state.liveEl?.parentNode) state.liveEl.remove();
  state.liveEl = null;
  state.liveTurnId = "";
  state.liveTimeline = null;
  state.liveSegmentNodes = [];
}

function renderMessages(state) {
  const els = modalEls(state);
  const scrollSnapshot = state.scroll?.capture() || null;
  const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
  const buttonsDisabled = Boolean(turnBusy || state.starting || state.validating);
  const signature = historySignature(state);
  if (signature !== state.historySig) {
    els.msgs.replaceChildren();
    clearLiveMessage(state);
    const history = state.session?.messages || [];
    const compactions = state.session?.compactions || [];
    let ordinal = 0;
    for (let index = 0; index < history.length; index += 1) {
      const message = history[index];
      if (message?.role === "tool") continue;
      for (const compaction of compactions) {
        if (Number(compaction?.display_index ?? 0) === ordinal) {
          appendCompactionMarker(els.msgs, compaction);
        }
      }
      ordinal += 1;
      els.msgs.appendChild(appendMessageNode(state, message, buttonsDisabled, index));
    }
    for (const compaction of compactions) {
      if (Number(compaction?.display_index ?? 0) >= ordinal) {
        appendCompactionMarker(els.msgs, compaction);
      }
    }
    state.historySig = signature;
  }
  if (turnBusy) {
    const content = state.turn.content || "…";
    const segments = displaySegments(state.turn, { fallbackContent: content });
    const turnId = state.turn.turn_id || "";
    if (!state.liveEl || state.liveTurnId !== turnId || !state.liveTimeline) {
      if (state.liveEl?.parentNode) state.liveEl.remove();
      state.liveEl = document.createElement("div");
      state.liveEl.className = "nxa-msg assistant";
      state.liveEl.dataset.live = "1";
      const timeline = document.createElement("div");
      timeline.className = "nxa-segments";
      state.liveEl.appendChild(timeline);
      state.liveTimeline = timeline;
      state.liveSegmentNodes = [];
      state.liveTurnId = turnId;
    }
    const timeline = state.liveTimeline;
    const explicit = hasExplicitSegments(state.turn);
    const baseKey = `live:${turnId}`;
    const profile = state.session?.prompt_profile || "text";
    state.liveSegmentNodes = reconcileSegmentNodes(state.liveSegmentNodes, segments, {
      create(segment, segmentIndex) {
        if (segment.type === "reasoning") {
          const details = appendThinking(timeline, state,
            segmentThinkingKey(baseKey, segmentIndex, explicit), segment.text);
          return { type: "reasoning", el: details, text: segment.text };
        }
        const contentDiv = document.createElement("div");
        contentDiv.className = "nxa-content-segment";
        contentDiv.dataset.segmentType = "content";
        const md = document.createElement("div");
        md.className = "nxa-md";
        renderAssistantMarkdown(md, segment.text, { final: false, profile });
        contentDiv.appendChild(md);
        timeline.appendChild(contentDiv);
        return { type: "content", el: contentDiv, md, text: segment.text, statsEl: null };
      },
      update(entry, segment) {
        if (entry.text === segment.text) return;
        entry.text = segment.text;
        if (segment.type === "reasoning") updateThinkingAccordion(entry.el, segment.text);
        else renderAssistantMarkdown(entry.md, segment.text, { final: false, profile });
      },
    });
    const lastLiveContent = lastContentIndex(segments);
    for (let segmentIndex = 0; segmentIndex < state.liveSegmentNodes.length; segmentIndex += 1) {
      const entry = state.liveSegmentNodes[segmentIndex];
      if (entry.type !== "content") continue;
      const keepStats = segmentIndex === lastLiveContent && state.turn.stats;
      if (keepStats) {
        const line = statsLine(state.turn.stats);
        if (!entry.statsEl && line) {
          entry.statsEl = document.createElement("div");
          entry.statsEl.className = "nxa-stats";
          entry.el.appendChild(entry.statsEl);
        }
        if (entry.statsEl && entry.statsEl.textContent !== line) entry.statsEl.textContent = line;
        if (entry.statsEl && !line) { entry.statsEl.remove(); entry.statsEl = null; }
      } else if (entry.statsEl) {
        entry.statsEl.remove();
        entry.statsEl = null;
      }
    }
    if (state.liveEl.parentNode !== els.msgs) els.msgs.appendChild(state.liveEl);
  } else if (state.liveEl || state.liveTurnId) {
    clearLiveMessage(state);
  }
  if (state.scroll) state.scroll.afterRender(scrollSnapshot);
  else els.msgs.scrollTop = els.msgs.scrollHeight;
}

function renderSessions(state) {
  const els = modalEls(state);
  const items = state.sessions || [];
  els.sessions.innerHTML = `<option value="">Sessions (${items.length})…</option>` +
    items.map(item => `<option value="${esc(item.id)}">${esc(item.provider || "?")}/${esc(item.model || "?")} · ${esc((item.preview || "").slice(0, 40))}</option>`).join("");
  if (state.sessionId && items.some(item => item.id === state.sessionId)) {
    els.sessions.value = state.sessionId;
  }
}

async function refreshSessions(state) {
  const sessions = await fetchJSON("/api/nex_agent/prompt/sessions");
  state.sessions = sessions.sessions || [];
  renderSessions(state);
  return state.sessions;
}

async function loadSession(state, id) {
  if (!id) {
    if (state.scrollSession) {
      state.scroll?.reset();
      state.scrollSession = "";
    }
    state.session = null;
    renderMessages(state);
    if (state.activeAtelier === "prompt") paintConfigFromActive(state);
    syncControls(state);
    return;
  }
  const els = modalEls(state);
  if (state.scrollSession !== id) {
    state.scroll?.reset();
    state.scrollSession = id;
  }
  try {
    state.session = await fetchJSON(`/api/nex_agent/prompt/session?id=${encodeURIComponent(id)}`);
    if (state.sessionId !== id) {
      state.sessionId = id;
      setActiveSession(state.nodeId, "prompt", id);
    }
    if (state.activeAtelier === "prompt") paintConfigFromActive(state);
    else updateMini(state);
    renderMessages(state);
    syncControls(state);
  } catch (error) {
    state.session = null;
    if (state.sessionId === id) {
      state.sessionId = "";
      setActiveSession(state.nodeId, "prompt", "");
    }
    if (state.activeAtelier === "prompt") paintConfigFromActive(state);
    renderMessages(state);
    syncControls(state);
    setModalStatus(state, error.message || String(error), true);
  }
}

async function refreshModal(state, options = {}) {
  const refresh = Boolean(options?.refresh);
  const provider = String(options?.provider || "");
  setModalStatus(state, provider && refresh
    ? `Refreshing provider ${provider}…`
    : (refresh ? "Refreshing providers…" : "Loading providers…"));
  try {
    const params = new URLSearchParams();
    if (refresh) params.set("refresh", "1");
    if (provider) params.set("provider", provider);
    const suffix = params.toString() ? `?${params.toString()}` : "";
    const [providers, sessions] = await Promise.all([
      fetchJSON(`/api/nex_agent/providers${suffix}`),
      fetchJSON("/api/nex_agent/prompt/sessions"),
    ]);
    state.providers = providers;
    updateVersion(state);
    state.chatAtelier?.refreshWebTools?.();
    syncModalTabs(state);
    state.sessions = sessions.sessions || [];
    state.sessionId = getActiveSession(state.nodeId, "prompt");
    renderSessions(state);
    state.codeAtelier?.refreshHitl?.();
    const inputError = await resolveInputs(state);
    if (state.sessionId) await loadSession(state, state.sessionId);
    else {
      state.session = null;
      renderMessages(state);
    }
    paintConfigFromActive(state);
    if (inputError) setModalStatus(state, `Entrées liées non résolues : ${inputError}`, true);
    else setModalStatus(state, `Settings: ${providers.settings_path || ""}`);
    syncControls(state);
    updateMini(state);
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  }
}

async function pollTurn(state) {
  if (!state.turn || !state.modal || !document.body.contains(state.modal.backdrop)) return;
  try {
    const turn = await fetchJSON(`/api/nex_agent/prompt/poll?turn_id=${encodeURIComponent(state.turn.turn_id)}`);
    state.pollErrors = 0;
    const busy = turn.status === "running" || turn.status === "stopping";
    if (busy) {
      state.turn = turn;
      syncControls(state);
      renderMessages(state);
      setBusyStatus(state);
      state.polling = setTimeout(() => pollTurn(state), 200);
      return;
    }
    state.polling = null;
    state.turn = null;
    syncControls(state);
    renderMessages(state);
    if (turn.status === "error") setModalStatus(state, turn.error || "Turn failed.", true);
    else if (turn.status === "stopped") setModalStatus(state, "Stopped.");
    else setModalStatus(state, `Done (${turn.model || ""}).`);
    if (turn.session_id && turn.session_id !== state.sessionId) {
      state.sessionId = turn.session_id;
      setActiveSession(state.nodeId, "prompt", turn.session_id);
    }
    await refreshSessions(state).catch(() => {});
    await loadSession(state, turn.session_id || state.sessionId);
  } catch (error) {
    if (!state.turn) {
      state.polling = null;
      syncControls(state);
      setModalStatus(state, error.message || String(error), true);
      return;
    }
    state.pollErrors += 1;
    if (state.pollErrors <= 2) {
      state.polling = setTimeout(() => pollTurn(state), 500);
      setModalStatus(state, "Reconnexion…", true, true);
      return;
    }
    state.pollErrors = 0;
    state.polling = null;
    state.turn = null;
    renderMessages(state);
    syncControls(state);
    setModalStatus(state, error.message || String(error), true);
  }
}

async function runCompact(state, instructions) {
  if (state.compacting) return;
  const els = modalEls(state);
  if (!els) return;
  if (!state.sessionId) {
    setModalStatus(state, "Aucune session de chat.", true);
    return;
  }
  state.compacting = true;
  syncControls(state);
  setModalStatus(state, "Compactage du contexte…", false, true);
  try {
    const result = await postJSON("/api/nex_agent/prompt/compact", {
      session_id: state.sessionId,
      instructions: instructions || "",
    });
    els.input.value = "";
    autoGrowInput(state);
    await loadSession(state, state.sessionId);
    setModalStatus(state,
      `Contexte compacté : ${result.tokens_before} → ${result.tokens_after_est} tokens (≈ −${result.reduction} %)`);
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  } finally {
    state.compacting = false;
    syncControls(state);
  }
}

async function ensurePromptSession(state) {
  if (state.sessionId) {
    if (!state.session) await loadSession(state, state.sessionId);
    if (state.session) return state.session;
  }
  const config = readConfigFromControls(state);
  if (!config.provider) throw new Error("Configure providers in data/nex_agent/settings.toml first.");
  if (!config.model) throw new Error("No eligible model selected for this provider.");
  const modelBlock = modelBlockReason(state);
  if (modelBlock) throw new Error(modelBlock);
  const record = await postJSON("/api/nex_agent/prompt/session/new", {
    provider: config.provider,
    model: config.model,
    thinking: config.thinking || "",
    prompt_profile: config.prompt_profile || defaultProfileId(state),
  });
  state.session = record;
  state.sessionId = record.id;
  setActiveSession(state.nodeId, "prompt", record.id);
  paintConfigFromActive(state);
  await refreshSessions(state).catch(() => {});
  return record;
}

async function sendMessage(state) {
  const els = modalEls(state);
  const text = els.input.value.trim();
  if (!text) { setModalStatus(state, "Write a message first."); return; }
  const compactCommand = parseCompactCommand(text);
  if (compactCommand) {
    await runCompact(state, compactCommand.instructions);
    return;
  }
  const config = readConfigFromControls(state);
  if (!state.sessionId) {
    if (!config.provider) { setModalStatus(state, "Configure providers in data/nex_agent/settings.toml first.", true); return; }
    if (!config.model) { setModalStatus(state, "No eligible model selected for this provider.", true); return; }
  }
  const modelBlock = modelBlockReason(state);
  if (modelBlock) { setModalStatus(state, modelBlock, true); return; }
  await resolveInputs(state);
  if (state.inputError) {
    setModalStatus(state, `Entrées liées non résolues : ${state.inputError}`, true);
    return;
  }
  syncControls(state);
  if (state.visionBlocked) {
    setModalStatus(state, "Ce modèle ne prend pas en charge les images (vision) : retirez les nouvelles images jointes (les images historiques utilisent un placeholder).", true);
    return;
  }
  const sourcePrompt = state.inputValues?.source_prompt ?? state.params.source_prompt ?? "";
  const instructions = state.inputValues?.instructions ?? state.params.instructions ?? "";
  const attachmentPayload = state.attachments.map(item => ({ asset: item.asset, label: item.label || "" }));
  state.starting = true;
  syncControls(state);
  setValidationErrors(state, "");
  setModalStatus(state, "Sending…", false, true);
  try {
    const session = await ensurePromptSession(state);
    const started = await postJSON("/api/nex_agent/prompt/chat", {
      session_id: session.id,
      source_prompt: sourcePrompt, instructions, message: text,
      attachments: attachmentPayload,
    });
    if (started.session_id && started.session_id !== state.sessionId) {
      state.sessionId = started.session_id;
      setActiveSession(state.nodeId, "prompt", started.session_id);
    }
    els.input.value = "";
    autoGrowInput(state);
    const optimisticAttachments = state.attachments.map(item => ({ ...item }));
    state.attachments = [];
    renderAttachments(state);
    state.starting = false;
    state.turn = {
      turn_id: started.turn_id, session_id: started.session_id,
      status: "running", phase: "loading", content: "", reasoning: "",
    };
    state.scroll?.reset();
    if (started.session_id) state.scrollSession = started.session_id;
    syncControls(state);
    state.session = state.session || { id: started.session_id, messages: [] };
    state.session.messages = (state.session.messages || []).concat([
      { role: "user", content: text, attachments: optimisticAttachments },
    ]);
    renderMessages(state);
    syncControls(state);
    setBusyStatus(state);
    if (state.polling) { clearTimeout(state.polling); state.polling = null; }
    state.polling = setTimeout(() => pollTurn(state), 120);
  } catch (error) {
    state.starting = false;
    syncControls(state);
    setModalStatus(state, error.message || String(error), true);
  }
}

async function stopTurn(state) {
  if (!state.turn?.turn_id) return;
  const turnId = state.turn.turn_id;
  const previous = state.turn.status;
  state.turn = { ...state.turn, status: "stopping" };
  syncControls(state);
  setModalStatus(state, "Stopping…", false, true);
  try {
    const result = await postJSON("/api/nex_agent/prompt/stop", { turn_id: turnId });
    if (result && typeof result === "object" && result.status && state.turn?.turn_id === turnId) {
      state.turn = { ...state.turn, ...result };
    }
    const busy = Boolean(state.turn && ["running", "stopping"].includes(state.turn.status));
    if (busy) {
      if (!state.polling) state.polling = setTimeout(() => pollTurn(state), 120);
      syncControls(state);
      renderMessages(state);
      return;
    }
    state.polling = null;
    const stopped = state.turn;
    state.turn = null;
    syncControls(state);
    renderMessages(state);
    setModalStatus(state, "Stopped.");
    if (stopped?.session_id) {
      if (state.sessionId !== stopped.session_id) {
        state.sessionId = stopped.session_id;
        setActiveSession(state.nodeId, "prompt", stopped.session_id);
      }
      await loadSession(state, stopped.session_id);
    }
  } catch (error) {
    if (state.turn?.turn_id === turnId) state.turn = { ...state.turn, status: previous };
    syncControls(state);
    renderMessages(state);
    if (!state.polling) state.polling = setTimeout(() => pollTurn(state), 200);
    setModalStatus(state, error.message || String(error), true);
  }
}

async function validatePrompt(state, content) {
  if (state.validating) return;
  const els = modalEls(state);
  const text = typeof content === "string" ? content : "";
  if (!text || !text.trim()) { setModalStatus(state, "Aucune réponse assistant à valider.", true); return; }
  if (!state.sessionId) { setModalStatus(state, "Aucune session de chat.", true); return; }
  const profile = state.session?.prompt_profile || els.profile.value;
  await resolveInputs(state);
  if (state.inputError) {
    setModalStatus(state, `Entrées liées non résolues : ${state.inputError}`, true);
    return;
  }
  const sourcePrompt = state.inputValues?.source_prompt ?? state.params.source_prompt ?? "";
  const instructions = state.inputValues?.instructions ?? state.params.instructions ?? "";
  state.validating = true;
  syncControls(state);
  setValidationErrors(state, "");
  showBusy(state, profile);
  setModalStatus(state, profile === "ideogram46_json"
    ? "Validation puis reformatage LLM éventuel…" : "Validation…");
  try {
    const result = await postJSON("/api/nex_agent/finalize", {
      session_id: state.sessionId, text, prompt_profile: profile,
      source_prompt: sourcePrompt, instructions,
    });
    if (!result.ok) {
      setValidationErrors(state, result.errors || "Validation failed.");
      const note = result.repair_error
        ? `Reformatage impossible : ${result.repair_error}`
        : (result.repaired ? "Validation échouée après reformatage automatique." : "Validation échouée.");
      setModalStatus(state, note + " Corrige la réponse ou renvoie un message.", true);
      return;
    }
    setParams(state, { prompt: result.prompt });
    const warnings = Array.isArray(result.warnings) ? result.warnings : [];
    setModalStatus(state, warnings.length
      ? "Prompt validé avec avertissements de format non bloquants."
      : (result.repaired ? "Prompt validé après reformatage." : "Prompt validé."));
    state.validating = false;
    syncControls(state);
    closeModal(state);
  } catch (error) {
    setValidationErrors(state, error.message || String(error));
    setModalStatus(state, error.message || String(error), true);
  } finally {
    hideBusy(state);
    state.validating = false;
    syncControls(state);
  }
}

async function newSession(state) {
  const els = modalEls(state);
  if (state.polling) { clearTimeout(state.polling); state.polling = null; }
  state.turn = null;
  const config = readConfigFromControls(state);
  if (!config.provider) { setModalStatus(state, "Configure providers in data/nex_agent/settings.toml first.", true); return; }
  if (!config.model) { setModalStatus(state, "No eligible model selected for this provider.", true); return; }
  const modelBlock = modelBlockReason(state);
  if (modelBlock) { setModalStatus(state, modelBlock, true); return; }
  try {
    const record = await postJSON("/api/nex_agent/prompt/session/new", {
      provider: config.provider,
      model: config.model,
      thinking: config.thinking || "",
      prompt_profile: config.prompt_profile || defaultProfileId(state),
    });
    state.session = record;
    state.sessionId = record.id;
    setActiveSession(state.nodeId, "prompt", record.id);
    state.scroll?.reset();
    state.scrollSession = record.id;
    paintConfigFromActive(state);
    renderMessages(state);
    await refreshSessions(state).catch(() => {});
    syncControls(state);
    setModalStatus(state, "New session started.");
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  }
}

async function deleteSession(state) {
  if (!state.sessionId) return;
  if (!window.confirm("Delete this session?")) return;
  if (state.polling) { clearTimeout(state.polling); state.polling = null; }
  try {
    await postJSON("/api/nex_agent/prompt/session/delete", { session_id: state.sessionId });
    setActiveSession(state.nodeId, "prompt", "");
    state.sessionId = "";
    state.session = null;
    state.turn = null;
    state.scroll?.reset();
    state.scrollSession = "";
    paintConfigFromActive(state);
    renderMessages(state);
    await refreshSessions(state).catch(() => {});
    syncControls(state);
    setModalStatus(state, "Session deleted.");
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  }
}

async function releaseLocal(state) {
  if (state.releasing) return;
  state.releasing = true;
  syncControls(state);
  setModalStatus(state, "Releasing local models…", false, true);
  try {
    const result = await postJSON("/api/nex_agent/release", { all: true });
    const unloaded = (result.release_ollama || []).join(", ") || "none";
    const models = (result.unloaded_servers || []).join(", ") || "none";
    const stopped = (result.stopped_servers || []).join(", ") || "none";
    const busy = (result.busy_servers || []).join(", ") || "none";
    const active = Boolean(state.turn && ["running", "stopping"].includes(state.turn.status));
    if (state.turn && !active) state.turn = null;
    renderMessages(state);
    if (active && !state.polling) state.polling = setTimeout(() => pollTurn(state), 120);
    syncControls(state);
    setModalStatus(state, `Local models unloaded: ${unloaded} · managed models unloaded: ${models} · stopped: ${stopped} · busy: ${busy}`);
  } catch (error) {
    setModalStatus(state, error.message || String(error), true);
  } finally {
    state.releasing = false;
    syncControls(state);
  }
}

function atelierSupportsHitl(state, atelierId = "code") {
  const list = state.providers?.ateliers;
  if (!Array.isArray(list)) return atelierId === "code";
  const found = list.find(item => item?.id === atelierId);
  return Boolean(found?.hitl);
}

function setAtelierTab(state, atelier, { persist = true } = {}) {
  let target = normalizeActiveAtelier(state.providers, atelier);
  const backdrop = state.modal?.backdrop;
  if (backdrop && !backdrop.querySelector(`.nxa-pane[data-atelier="${target}"]`)) {
    // Atelier pane not mounted yet (legacy modal before the new UI): keep the
    // requested value in params untouched and show the legacy Prompt pane.
    if (backdrop.querySelector('.nxa-pane[data-atelier="prompt"]')) target = "prompt";
    persist = false;
  }
  state.activeAtelier = target;
  if (persist && state.params && state.params.active_atelier !== target) {
    setParams(state, { active_atelier: target });
  }
  if (!backdrop) return;
  for (const button of backdrop.querySelectorAll(".nxa-tab")) {
    const active = button.dataset.atelier === target;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", active ? "true" : "false");
  }
  for (const pane of backdrop.querySelectorAll(".nxa-pane")) {
    pane.hidden = pane.dataset.atelier !== target;
  }
  if (target === "code") state.codeAtelier?.setActive?.(true);
  if (target === "chat") state.chatAtelier?.setActive?.(true);
  paintConfigFromActive(state);
  syncControls(state);
}

async function handleSelectorChange(state, kind, override = null) {
  if (state.configBusy) return;
  const els = modalEls(state);
  if (!els) return;
  const before = configFromSession(state, activeAtelierSession(state));
  let next = override && typeof override === "object"
    ? { ...before, ...override }
    : readConfigFromControls(state);
  if (kind === "provider") {
    const fallback = defaultsForProvider(state, next.provider, "");
    next = { ...next, provider: next.provider, model: fallback.model, thinking: "" };
    paintConfig(state, next);
  } else if (kind === "model" || kind === "pair") {
    const model = override ? modelEntryForConfig(state, next) : modelEntry(state);
    const values = Array.isArray(model?.thinking?.values) ? model.thinking.values : [];
    if (next.thinking && !values.includes(next.thinking)) next.thinking = "";
    paintConfig(state, next);
  } else {
    paintConfig(state, next);
  }
  const session = activeAtelierSession(state);
  if (!session) {
    syncControls(state);
    updateMini(state);
    return;
  }
  const codeMode = state.activeAtelier === "code";
  const chatMode = state.activeAtelier === "chat";
  const payload = (codeMode || chatMode)
    ? { provider: next.provider, model: next.model, thinking: next.thinking || "" }
    : {
      provider: next.provider,
      model: next.model,
      thinking: next.thinking || "",
      prompt_profile: next.prompt_profile || defaultProfileId(state),
    };
  state.selectionPending = true;
  state.selectionPendingConfig = { ...next };
  state.selectionPendingTitle = next.model
    ? `Switching to ${next.provider}/${next.model}…`
    : "Applying selection…";
  state.configBusy = true;
  syncControls(state);
  try {
    if (codeMode) {
      await state.codeAtelier?.updateConfig?.(payload);
      state.selectionPending = false;
      state.selectionPendingConfig = null;
      paintConfigFromActive(state);
    } else if (chatMode) {
      await state.chatAtelier?.updateConfig?.(payload);
      state.selectionPending = false;
      state.selectionPendingConfig = null;
      paintConfigFromActive(state);
    } else {
      const record = await postJSON("/api/nex_agent/prompt/session/config", {
        session_id: state.sessionId, ...payload,
      });
      state.selectionPending = false;
      state.selectionPendingConfig = null;
      state.session = record;
      paintConfigFromActive(state);
      refreshSessions(state).catch(() => {});
    }
    clearStaleError(state);
  } catch (error) {
    state.selectionPending = false;
    state.selectionPendingConfig = null;
    paintConfig(state, before);
    if (codeMode) state.codeAtelier?.showStatus?.(error.message || String(error), true);
    else if (chatMode) state.chatAtelier?.showStatus?.(error.message || String(error), true);
    else setModalStatus(state, error.message || String(error), true);
  } finally {
    state.configBusy = false;
    syncControls(state);
  }
}

function applySelectionBarConfig(state, changes) {
  if (state.configBusy) return;
  const isThinkingOnly = Object.hasOwn(changes, "thinking")
    && !Object.hasOwn(changes, "provider") && !Object.hasOwn(changes, "model");
  handleSelectorChange(state, isThinkingOnly ? "thinking" : "pair", changes);
}

function createLegacyPromptPane() {
  const pane = document.createElement("div");
  pane.className = "nxa-pane nxa-pane-prompt";
  pane.dataset.atelier = "prompt";
  pane.setAttribute("role", "tabpanel");
  pane.innerHTML = `        <div class="nxa-pane-toolbar">
          <button type="button" class="nxa-btn nxa-new">New session</button>
          <select class="nxa-btn nxa-sessions" aria-label="Saved sessions"><option value="">Sessions…</option></select>
          <button type="button" class="nxa-btn nxa-delete-session" title="Delete current session">Delete</button>
          <label class="nxa-field nxa-prompt-profile">Prompt profile <select class="nxa-profile"></select></label>
        </div>
        <details class="nxa-inputs">
          <summary class="nxa-inputs-summary">Prompt à améliorer &amp; instructions <span class="nxa-inputs-count"></span></summary>
        <div class="nxa-inputs-body">
          <label class="nxa-field">
            <span class="nxa-field-label">Prompt à améliorer <em class="nxa-linked nxa-source-linked" hidden>connecté au graphe</em></span>
            <textarea class="nxa-source-prompt" rows="2" placeholder="Prompt de départ à améliorer (optionnel)…"></textarea>
          </label>
          <label class="nxa-field">
            <span class="nxa-field-label">Instructions <em class="nxa-linked nxa-instructions-linked" hidden>connecté au graphe</em></span>
            <textarea class="nxa-instructions" rows="2" placeholder="Instructions spécifiques ajoutées au prompt système (optionnel)…"></textarea>
          </label>
        </div>
      </details>
      <div class="nxa-badges nxa-badges"></div>
      <div class="nxa-model-warning" hidden role="alert"></div>
      <div class="nxa-vision-warning" hidden role="alert"></div>
      <div class="nxa-msgs-wrap">
        <div class="nxa-msgs nxa-msgs"></div>
        <button type="button" class="nxa-jump-bottom" aria-label="Rejoindre le dernier message" hidden>↓ Rejoindre le dernier message</button>
      </div>
      <pre class="nxa-validation-errors" hidden></pre>
      <div class="nxa-compose">
        <div class="nxa-compose-main">
          <textarea class="nxa-input" rows="3" placeholder="Ask nexAgent… (Ctrl+Enter to send)"></textarea>
          <div class="nxa-attachments">
            <button type="button" class="nxa-btn nxa-add-image" title="Ajouter une image (PNG, JPEG, WebP)">+ Ajouter une image</button>
            <button type="button" class="nxa-btn nxa-add-render" title="Aucune preview image disponible — lancez le workflow">+ Ajouter la preview</button>
            <input type="file" class="nxa-file-input" accept="image/png,image/jpeg,image/webp" multiple>
            <span class="nxa-muted nxa-attachments-count"></span>
            <div class="nxa-attachment-list" style="display:contents"></div>
          </div>
        </div>
        <div class="nxa-row">
          <button type="button" class="nxa-btn primary nxa-action" title="Envoyer (Ctrl+Entrée)" aria-label="Envoyer"></button>
        </div>
      </div>
        <div class="nxa-status nxa-status" role="status"></div>
`;
  const action = pane.querySelector(".nxa-action");
  const sendIcon = iconSvg("send", { className: "nxa-icon nxa-icon-send" });
  const stopIcon = iconSvg("stop", { className: "nxa-icon nxa-icon-stop" });
  stopIcon.setAttribute("hidden", "");
  action?.append(sendIcon, stopIcon);
  return pane;
}

function syncModalTabs(state) {
  const host = state.modal?.shell?.tabs;
  if (!host) return;
  const payload = Array.isArray(state.providers?.ateliers) && state.providers.ateliers.length
    ? state.providers.ateliers
    : listAtelierModules().map(item => ({ id: item.id, label: item.label }));
  renderShellTabs(host, payload, state.activeAtelier);
}

function createModal(state) {
  const shell = createModalShell();
  const { backdrop } = shell;
  const promptPane = createLegacyPromptPane();
  const codePane = document.createElement("div");
  codePane.className = "nxa-pane nxa-pane-code";
  codePane.dataset.atelier = "code";
  codePane.setAttribute("role", "tabpanel");
  codePane.hidden = true;
  shell.paneHost.append(promptPane, codePane);
  const chatModule = getAtelierModule("chat");
  let chatPane = null;
  if (chatModule?.mount) {
    chatPane = document.createElement("div");
    chatPane.className = "nxa-pane nxa-pane-chat";
    chatPane.dataset.atelier = "chat";
    chatPane.setAttribute("role", "tabpanel");
    chatPane.hidden = true;
    shell.paneHost.append(chatPane);
  }
  document.body.appendChild(backdrop);
  for (const type of ["pointerdown", "mousedown", "wheel", "dblclick", "contextmenu", "keydown"]) {
    backdrop.addEventListener(type, event => event.stopPropagation());
  }
  const els = {
    panel: backdrop.querySelector(".nxa-panel"),
    provider: backdrop.querySelector(".nxa-provider"),
    model: backdrop.querySelector(".nxa-model"),
    thinking: backdrop.querySelector(".nxa-thinking"),
    profile: backdrop.querySelector(".nxa-profile"),
    sourcePrompt: backdrop.querySelector(".nxa-source-prompt"),
    instructions: backdrop.querySelector(".nxa-instructions"),
    sourceLinked: backdrop.querySelector(".nxa-source-linked"),
    instructionsLinked: backdrop.querySelector(".nxa-instructions-linked"),
    inputsCount: backdrop.querySelector(".nxa-inputs-count"),
    badges: backdrop.querySelector(".nxa-badges"),
    modelWarning: backdrop.querySelector(".nxa-model-warning"),
    visionWarning: backdrop.querySelector(".nxa-vision-warning"),
    compose: backdrop.querySelector(".nxa-compose"),
    attachmentList: backdrop.querySelector(".nxa-attachment-list"),
    attachmentsCount: backdrop.querySelector(".nxa-attachments-count"),
    addImage: backdrop.querySelector(".nxa-add-image"),
    addRender: backdrop.querySelector(".nxa-add-render"),
    fileInput: backdrop.querySelector(".nxa-file-input"),
    msgs: backdrop.querySelector(".nxa-msgs"),
    jumpBottom: backdrop.querySelector(".nxa-pane-prompt .nxa-jump-bottom"),
    input: backdrop.querySelector(".nxa-input"),
    action: backdrop.querySelector(".nxa-action"),
    iconSend: backdrop.querySelector(".nxa-icon-send"),
    iconStop: backdrop.querySelector(".nxa-icon-stop"),
    errors: backdrop.querySelector(".nxa-validation-errors"),
    status: backdrop.querySelector(".nxa-status"),
    busyBackdrop: backdrop.querySelector(".nxa-busy-backdrop"),
    busyTitle: backdrop.querySelector(".nxa-busy-title"),
    busyMsg: backdrop.querySelector(".nxa-busy-msg"),
    busyElapsed: backdrop.querySelector(".nxa-busy-elapsed"),
    sessions: backdrop.querySelector(".nxa-sessions"),
    newBtn: backdrop.querySelector(".nxa-new"),
    deleteBtn: backdrop.querySelector(".nxa-delete-session"),
    refreshBtn: backdrop.querySelector(".nxa-refresh"),
    refreshProviderBtn: backdrop.querySelector(".nxa-refresh-provider"),
    releaseBtn: backdrop.querySelector(".nxa-release"),
    closeBtn: backdrop.querySelector(".nxa-close"),
  };
  const selectionBar = createSelectionBar({
    onSelectProviderModel: selection => applySelectionBarConfig(state, {
      provider: selection.provider, model: selection.model,
    }),
    onSelectThinking: value => applySelectionBarConfig(state, { thinking: value }),
  });
  shell.tabsStatus?.appendChild(selectionBar.root);
  state.selectionBar = selectionBar;
  state.modal = { backdrop, els, shell, selectionBar };
  updateVersion(state);
  state.notifier = createNotifier({ document, window });
  selectionBar.update({
    providers: [],
    provider: "",
    model: "",
    thinking: "",
    status: { state: "waiting", title: "Providers not loaded" },
  });
  updateSelectionBar(state);
  state.scroll = createAutoScrollController({ scroller: els.msgs, button: els.jumpBottom });
  const codeLegacy = getAtelierModule("code");
  state.codeAtelier = codeLegacy?.mount
    ? codeLegacy.mount(codePane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        hitl: atelierSupportsHitl(state, "code"),
      }),
      onSessionChange: () => {
        if (state.activeAtelier === "code") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.codeBusy = Boolean(busy);
        syncControls(state);
      },
    })
    : mountCodeAtelier(codePane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        hitl: atelierSupportsHitl(state, "code"),
      }),
      onSessionChange: () => {
        if (state.activeAtelier === "code") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.codeBusy = Boolean(busy);
        syncControls(state);
      },
    });
  if (chatModule?.mount && chatPane) {
    state.chatAtelier = chatModule.mount(chatPane, {
      nodeId: state.nodeId,
      getConfig: () => ({
        ...readConfigFromControls(state),
        local: isLocalModel(state),
        vision: modelSupportsVision(state),
      }),
      getProviders: () => state.providers,
      onSessionChange: (session, meta) => {
        if (meta?.draft && state.activeAtelier === "chat") {
          state.chatDraftConfig = state.selectionBarConfig
            ? { ...state.selectionBarConfig }
            : { ...readConfigFromControls(state) };
        }
        if (state.activeAtelier === "chat") {
          paintConfigFromActive(state);
          syncControls(state);
        }
        updateMini(state);
      },
      onBusyChange: (busy) => {
        state.chatBusy = Boolean(busy);
        syncControls(state);
      },
      notifications: state.notifier,
    });
  }
  shell.tabs.addEventListener("click", event => {
    const button = event.target?.closest?.(".nxa-tab");
    if (button?.dataset?.atelier) setAtelierTab(state, button.dataset.atelier);
  });
  syncModalTabs(state);
  setAtelierTab(state, state.activeAtelier || "prompt", { persist: false });
  els.provider.addEventListener("change", () => handleSelectorChange(state, "provider"));
  els.model.addEventListener("change", () => handleSelectorChange(state, "model"));
  els.thinking.addEventListener("change", () => handleSelectorChange(state, "thinking"));
  els.profile.addEventListener("change", () => handleSelectorChange(state, "profile"));
  bindInputField(state, els.sourcePrompt, "source_prompt");
  bindInputField(state, els.instructions, "instructions");
  els.sessions.addEventListener("change", async () => {
    const id = els.sessions.value;
    if (!id) return;
    if (state.polling) { clearTimeout(state.polling); state.polling = null; }
    state.turn = null;
    state.sessionId = id;
    setActiveSession(state.nodeId, "prompt", id);
    await loadSession(state, id);
    setModalStatus(state, `Loaded session ${id}.`);
  });
  els.action.addEventListener("click", () => {
    const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
    if (turnBusy) stopTurn(state);
    else sendMessage(state);
  });
  els.addImage.addEventListener("click", () => {
    if (els.addImage.disabled) return;
    els.fileInput.click();
  });
  els.addRender.addEventListener("click", () => {
    if (els.addRender.disabled) return;
    addRenderAttachment(state);
  });
  els.fileInput.addEventListener("change", () => {
    uploadFiles(state, els.fileInput.files);
  });
  for (const type of ["dragenter", "dragover"]) {
    els.compose.addEventListener(type, event => {
      if (!event.dataTransfer?.types.includes("Files")) return;
      event.preventDefault();
      event.stopPropagation();
      if (type === "dragover") event.dataTransfer.dropEffect = "copy";
      els.compose.classList.add("dragover");
    });
  }
  els.compose.addEventListener("dragleave", event => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    event.stopPropagation();
    if (!els.compose.contains(event.relatedTarget)) els.compose.classList.remove("dragover");
  });
  els.compose.addEventListener("drop", event => {
    if (!event.dataTransfer?.types.includes("Files")) return;
    event.preventDefault();
    event.stopPropagation();
    els.compose.classList.remove("dragover");
    uploadFiles(state, event.dataTransfer.files);
  });
  els.newBtn.addEventListener("click", () => newSession(state));
  els.deleteBtn.addEventListener("click", () => deleteSession(state));
  els.refreshBtn.addEventListener("click", () => refreshModal(state, { refresh: true }));
  els.refreshProviderBtn?.addEventListener("click", () => {
    const provider = els.provider.value || "";
    refreshModal(state, { refresh: true, provider });
  });
  els.releaseBtn.addEventListener("click", () => releaseLocal(state));
  els.closeBtn.addEventListener("click", () => closeModal(state));
  backdrop.addEventListener("mousedown", event => { if (event.target === backdrop) closeModal(state); });
  backdrop.addEventListener("dragover", event => { if (event.dataTransfer?.types.includes("Files")) event.preventDefault(); });
  backdrop.addEventListener("drop", event => { if (event.dataTransfer?.types.includes("Files")) event.preventDefault(); });
  els.input.addEventListener("input", () => autoGrowInput(state));
  autoGrowInput(state);
  els.input.addEventListener("keydown", event => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      const turnBusy = Boolean(state.turn && (state.turn.status === "running" || state.turn.status === "stopping"));
      if (!turnBusy && !state.starting && !state.validating) sendMessage(state);
    }
  });
}

export function render(panel, context) {
  ensureStyle();
  const state = getState(context.nodeId, context);
  const mini = document.createElement("div");
  mini.className = "nxa-mini";
  mini.innerHTML = `
    <div class="nxa-top">
      <span class="nxa-title">◉ nexAgent</span>
      <button type="button" class="nxa-btn nxa-open">Open APP</button>
    </div>
    <div class="nxa-muted nxa-mini-status">—</div>
    <div class="nxa-mini-prompt"></div>`;
  panel.append(mini);
  state.mini = {
    root: mini,
    status: mini.querySelector(".nxa-mini-status"),
    prompt: mini.querySelector(".nxa-mini-prompt"),
    openBtn: mini.querySelector(".nxa-open"),
  };
  state.mini.openBtn.addEventListener("click", () => openModal(state));
  updateMini(state);
  updateWatcher(state);
  if (state.modal && state.isOpen) resolveInputs(state).catch(() => {});
  context.onDispose(() => {
    // Redraw disposes the panel only; the modal survives in document.body.
    // Deferred cleanup closes it if the node/tab was actually removed.
    setTimeout(() => {
      if (NODE_STATES.get(state.nodeId) === state && !nodeExists(state)) cleanupState(state);
    }, 0);
  });
}

if (typeof window !== "undefined") {
  const sweep = () => {
    for (const state of [...NODE_STATES.values()]) {
      if (!nodeExists(state)) cleanupState(state);
    }
  };
  window.addEventListener("spaghui:workflow-opened", sweep);
  window.addEventListener("spaghui:workflow-dropped", sweep);
  window.addEventListener("pagehide", () => {
    for (const state of NODE_STATES.values()) {
      if (state.isOpen) autoRelease(state, true);
    }
  });
}
