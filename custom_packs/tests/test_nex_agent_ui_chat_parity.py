"""PRD-029 T11 tests: Chat/gabarit visual parity with legacy Prompt/Code panes."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
INDEX = WEB / "index.js"
CHAT = WEB / "ateliers" / "chat.js"
TEMPLATE = WEB / "atelier-template.js"


class ChatVisualParityTests(unittest.TestCase):
    def test_template_uses_legacy_pane_structure_and_classes(self):
        source = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            'class="nxa-pane-toolbar nxa-slot nxa-slot-toolbar"',
            'class="nxa-msgs-wrap"',
            'class="nxa-msgs nxa-atelier-messages"',
            'class="nxa-jump-bottom"',
            'class="nxa-compose nxa-atelier-composer"',
            'class="nxa-compose-main nxa-composer-card"',
            'class="nxa-input nxa-atelier-input"',
            'class="nxa-atelier-attachments nxa-composer-attachments"',
            'class="nxa-composer-field"',
            'class="nxa-slot nxa-slot-composer-extra"',
            'class="nxa-code-bar"',
            'class="nxa-status nxa-atelier-status"',
            "clamp(190px, 24%, 250px)",
            "flex-basis var(--nex-duration-base) var(--nex-ease-sidebar)",
            ".nxa-atelier-template { display:flex; flex:1; min-height:0; min-width:0; }",
            ".nxa-atelier-sidebar { flex:0 0 clamp(190px, 24%, 250px);",
            ".nxa-atelier-sidebar-footer { display:flex; flex-direction:row; align-items:center;",
            "padding:var(--nex-space-6) var(--nex-space-10);",
            ".nxa-atelier-sidebar.collapsed .nxa-atelier-sidebar-footer { flex-direction:column; align-items:flex-start;",
            ".nxa-sidebar-toggle { box-sizing:border-box; width:24px; height:24px; min-width:24px; min-height:24px;",
            ".nxa-pane-chat .nxa-compose { align-items:flex-start; }",
            ".nxa-user-turn { display:grid; justify-items:end; gap:var(--nex-space-3); min-width:0;",
            "margin-right:var(--nex-layout-rail-offset); }",
            ".nxa-user-turn .nxa-msg.user { justify-self:end; min-width:160px; max-width:75%; box-sizing:border-box; }",
            ".nxa-user-turn .nxa-msg.user:not(.nxa-msg-editing) {",
            "max-height:calc(7 * (var(--nex-font-size-13) * var(--nex-line-height-relaxed))",
            "overflow-y:auto; overscroll-behavior:contain; }",
            ".nxa-slot-actions:empty { display:none; }",
            ".nxa-composer-card,",
            "position:relative; gap:var(--nex-space-6); padding:var(--nex-space-8);",
            ".nxa-composer-attachments { display:flex; flex-wrap:wrap; align-items:center;",
            "min-height:calc(var(--nex-space-24) + var(--nex-space-6));",
            "padding-left:var(--nex-space-40); }",
            ".nxa-composer-attachments .nxa-attachment { min-height:calc(var(--nex-space-24) + var(--nex-space-6)); box-sizing:border-box; }",
            ".nxa-composer-field { min-width:0; }",
            ".nxa-composer-field textarea { padding-left:var(--nex-space-40);",
            ".nxa-composer-attach { position:absolute; top:calc(var(--nex-space-8) + var(--nex-space-2)); left:var(--nex-space-14);",
            "border-radius:var(--nex-radius-round);",
            ".nxa-composer-attach:focus-visible",
            ".nxa-composer-attachments:empty { display:none; }",
            ".nxa-atelier-template.sidebar-collapsed .nxa-atelier-sidebar .nxa-code-bar",
            "nxa-sidebar-toggle-icon",
            "elements.sidebarToggle?.classList.toggle(\"collapsed\", collapsed)",
            "transform:rotate(180deg)",
            'root.classList.add("nxa-sidebar-measuring")',
            "prefersReducedMotion()",
            "el.animate(",
            "translate(${dx}px, ${dy}px)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source + pack_css)
        # The ad-hoc layout overrides that diverged from legacy panes are gone.
        self.assertNotIn("width:230px", source + pack_css)
        self.assertNotIn("flex:0 0 230px", source + pack_css)
        self.assertNotIn("border-radius:6px; padding:2px 6px; font-size:11px", source + pack_css)

    def test_chat_uses_composer_badges_sidebar_and_message_attachments(self):
        source = CHAT.read_text(encoding="utf-8")
        shared = "\n".join(
            (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / name).read_text(encoding="utf-8")
            for name in ("composer-attachments.js", "message-actions.js")
        )
        shared_needles = {
            'className = "nxa-attachment"', 'className = "nxa-attachment-open"',
            'className = "nxa-attachment-name"', 'className = "nxa-attachment-remove"',
            "openAttachmentViewer", 'className = "nxa-btn nxa-composer-attach"',
            'className = "nxa-file-input nxa-composer-file-input"',
            "ATTACHMENT_ACCEPT", "classifyAttachmentFiles", "createAttachmentAction",
        }
        for needle in (
            'className = "nxa-session-row"',
            'className = "nxa-session-open"',
            'className = "nxa-empty"',
            'className = "nxa-attachment"',
            'className = "nxa-attachment-open"',
            'className = "nxa-attachment-name"',
            'className = "nxa-attachment-remove"',
            "openAttachmentViewer",
            'className = "nxa-btn nxa-composer-attach"',
            'className = "nxa-file-input nxa-composer-file-input"',
            "ATTACHMENT_ACCEPT",
            "classifyAttachmentFiles",
            "createAttachmentAction",
            "closeAttachmentPopover",
            'from "../shared/message-attachments.js"',
            "attachments: message?.attachments || []",
            "No sessions yet.",
            'label: "New session"',
            'title: "New session"',
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source + shared if needle in shared_needles else source)
        self.assertNotIn("nxa-atelier-chip", source)

    def test_legacy_css_markers_stay_intact(self):
        source = INDEX.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            ".nxa-pane-prompt .nxa-compose, .nxa-pane-code .nxa-compose { align-items:flex-start; }",
            ".nxa-compose { display:flex; gap:var(--nex-space-8); padding:var(--nex-space-10) var(--nex-space-12);",
            ".nxa-attachment { display:inline-flex;",
            ".nxa-attachment-remove { border:0;",
            ".nxa-msg-attachments img { width:52px;",
            ".nxa-pane-toolbar { display:flex; gap:var(--nex-space-6);",
            ".nxa-code-side { border-right:1px solid var(--nex-color-border);",
            ".nxa-project-btn { text-align:left; font-size:var(--nex-font-size-11);",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        for path in (CHAT, TEMPLATE):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
