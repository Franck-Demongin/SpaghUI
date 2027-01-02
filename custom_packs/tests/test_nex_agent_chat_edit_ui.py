"""PRD-035 T03 tests: Chat inline user message edit headless + static contracts."""
from __future__ import annotations
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web"
CHAT = WEB / "nex_agent" / "ateliers" / "chat.js"
ACTIONS = WEB / "nex_agent" / "shared" / "message-actions.js"
HEADLESS = Path(__file__).with_name("nex_agent_chat_edit_check.mjs")


class ChatEditUiTests(unittest.TestCase):
    def test_static_contract(self):
        chat = CHAT.read_text(encoding="utf-8")
        actions = ACTIONS.read_text(encoding="utf-8")
        pack_css = (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        headless = HEADLESS.read_text(encoding="utf-8")
        for needle in (
            "state.editing",
            "editBlockedReason",
            "syncMessageEditActions",
            "userEditorElement",
            "startEdit(message)",
            "cancelEdit()",
            "saveEdit()",
            "chatApi.editSession(",
            "attachments: edit.composer?.payload() || []",
            "createComposerAttachments({",
            "edit.composer?.mount({ badgesHost: attachments, controlsHost: field })",
            "nxa-msg user nxa-msg-editing nxa-composer-card",
            "nxa-atelier-attachments nxa-composer-attachments",
            "disposeEditing",
            "Save & regenerate",
            "Saving removes later messages and regenerates the response.",
            "Finish editing the current message first",
            "Edit unavailable while generating a response",
            "Edit unavailable while the conversation is busy",
            "Ctrl+Enter",
            "entry_id",
        ):
            with self.subTest(needle=needle):
                if needle == "Ctrl+Enter":
                    self.assertIn('event.key === "Enter" && (event.ctrlKey || event.metaKey)', chat)
                else:
                    self.assertIn(needle, chat)
        for needle in (
            "canEdit: !pending && Boolean(message?.entry_id)",
            "onEdit: () => startEdit(message)",
            "state.historySig = \"\"",
            "state.pendingUser = null",
            "template.scroll?.reset()",
            "pollTurn()",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        for needle in (
            ".nxa-msg-edit-input",
            ".nxa-msg-edit-hint",
            ".nxa-msg-edit-error",
            ".nxa-msg-edit-actions",
            ".nxa-msg.user.nxa-msg-editing",
            ".nxa-msg.user.nxa-msg-editing.nxa-composer-card",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, actions + "\n" + pack_css)
        # Editor uses the shared composer control/card and not the legacy read-only paperclip action.
        self.assertNotIn("createAttachmentAction", chat)
        self.assertIn("nxa-composer-file-input", headless)
        self.assertIn('href="/host.css"', headless)
        self.assertIn("spaghui_app", headless)
        self.assertNotIn("min-height:32px", headless.split("<script", 1)[0])
        for needle in ("__clickEdit", "nxa-msg-editing .nxa-composer-file-input", "nxa-attachment-zoom-backdrop", "Maximum 4 attachments reached"):
            with self.subTest(headless_needle=needle):
                self.assertIn(needle, headless)

    def test_headless_chat_edit(self):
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
        self.assertEqual(result.returncode, 0, f"chat edit check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Chat edit check OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
