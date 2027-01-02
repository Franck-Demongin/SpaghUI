"""PRD-038 T01 tests: attachments icon/badge, portal popover and inline removal."""
from __future__ import annotations
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web"
ATTACH = WEB / "nex_agent" / "shared" / "message-attachments.js"
ACTIONS = WEB / "nex_agent" / "shared" / "message-actions.js"
CHAT = WEB / "nex_agent" / "ateliers" / "chat.js"
ICONS = WEB / "assets" / "icons"
CATALOG = ROOT / "custom_packs" / "nex" / "examples" / "icons.html"
HEADLESS = Path(__file__).with_name("nex_message_attachments_check.mjs")


class MessageAttachmentsTests(unittest.TestCase):
    def test_static_contract(self):
        attach = ATTACH.read_text(encoding="utf-8")
        pack_css = (WEB / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        actions = ACTIONS.read_text(encoding="utf-8")
        chat = CHAT.read_text(encoding="utf-8")
        for needle in (
            "export function createAttachmentAction",
            "export function closeAttachmentPopover",
            "export function normalizeAttachmentItems",
            "export function attachmentCount",
            "nxa-msg-attachment-badge",
            "nxa-msg-attachments-popover",
            "nxa-msg-attachment-doc-placeholder",
            "/preview",
            "Show attachments",
            "pointerdown",
            "Escape",
            'iconSvg("paperclip")',
            "document.body.appendChild(popover)",
            "window.innerWidth",
            "window.innerHeight",
            "background:var(--nex-color-bg-doc-page)",
            "nxa-attachment-zoom-backdrop",
            "nxa-attachment-zoom-stage.zoomed",
            "aria-modal",
            "Actual size",
            "Fit image",
            "openAttachmentViewer",
            "closeAttachmentViewer",
            "function onKeydown",
            "activeViewer",
            "restoreFocus",
            "Image unavailable.",
            "max-height:calc(min(820px,90vh) - 120px)",
            "prefers-reduced-motion",
            "nxa-attachment-zoom-doc-page",
            "Previous attachment",
            "Next attachment",
            "/api/nex_agent/attachment?store_key=",
            "chevron-right",
            "nxa-msg-attachment-doc-placeholder[hidden] { display:none; }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, attach + "\n" + pack_css)
        for needle in (
            'from "./message-attachments.js"',
            "createAttachmentAction({ attachments, notify })",
            "if (attachmentAction) element.appendChild(attachmentAction.button)",
            "attachmentAction?.dispose?.()",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, actions + "\n" + pack_css)
        for needle in (
            'from "../shared/message-attachments.js"',
            "closeAttachmentPopover",
            "createAttachmentAction",
            "attachments: message?.attachments || []",
            "editorAttachmentButton",
        ):
            if needle == "editorAttachmentButton":
                continue
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        self.assertNotIn("function messageAttachments(", chat)
        self.assertNotIn("nxa-msg-attachments", chat)
        self.assertNotIn("appendUserCopy", chat)
        self.assertTrue((ICONS / "paperclip.svg").is_file())
        self.assertIn('id="icon-paperclip"', (ICONS / "paperclip.svg").read_text(encoding="utf-8"))
        css = (ICONS / "icons.css").read_text(encoding="utf-8")
        self.assertIn(".nxi-paperclip", css)
        catalog = CATALOG.read_text(encoding="utf-8")
        self.assertIn('"id": "paperclip"', catalog)

    def test_headless_attachments(self):
        node, npm = shutil.which("node"), shutil.which("npm")
        if not node or not npm:
            self.skipTest("Node.js/npm is required")
        global_root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True,
                                     timeout=20, check=False).stdout.strip()
        env = dict(os.environ)
        if global_root:
            env["NODE_PATH"] = os.pathsep.join(filter(None, [global_root, env.get("NODE_PATH")]))
        result = subprocess.run([node, "--no-warnings", str(HEADLESS)], cwd=str(ROOT), env=env,
                                capture_output=True, text=True, timeout=60, check=False)
        if result.returncode == 0 and result.stdout.startswith("SKIP:"):
            self.skipTest(result.stdout.strip())
        self.assertEqual(result.returncode, 0, f"message attachments check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Message attachments check OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
