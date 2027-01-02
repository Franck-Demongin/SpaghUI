"""PRD-035 T01 tests: shared message action bar, copy user/LLM, icons."""
from __future__ import annotations
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web"
HELPER = WEB / "nex_agent" / "shared" / "message-actions.js"
CHAT = WEB / "nex_agent" / "ateliers" / "chat.js"
TEMPLATE = WEB / "nex_agent" / "atelier-template.js"
ICONS = WEB / "assets" / "icons"
HEADLESS = Path(__file__).with_name("nex_message_actions_check.mjs")


class MessageActionsTests(unittest.TestCase):
    def test_static_contract(self):
        helper = HELPER.read_text(encoding="utf-8")
        chat = CHAT.read_text(encoding="utf-8")
        template = TEMPLATE.read_text(encoding="utf-8")
        pack_css = (WEB / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            "export async function copyTextToClipboard",
            "export function createMessageActions",
            "ensurePackStyles",
            'iconSvg(action)',
            ".nxa-msg-actions",
            ".nxa-msg-actions-user",
            ".nxa-msg-actions-assistant",
            ".nxa-msg-actions-user,\n.nxa-msg-actions-assistant { justify-content:flex-start; margin-top:var(--nex-space-4); }",
            ".nxa-msg-action",
            ".nxa-msg-action.copied",
            "Copy message",
            "Edit message",
            "Copied",
            "Copy failed",
            "Could not copy message.",
            'role = "assistant"',
            "editDisabledTitle",
            "navigator.clipboard.writeText",
            "background:transparent; border:0;",
            "prefers-reduced-motion:reduce",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, helper + "\n" + pack_css)
        for needle in (
            'from "../shared/message-actions.js"',
            "createMessageActions",
            'role: "user"',
            'role: "assistant"',
            "liveActions",
            "setContent(String(turn.content || \"\"))",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        self.assertIn("bubble.appendChild(actions.element)", chat)
        self.assertIn(".nxa-user-turn .nxa-msg.user { justify-self:end; min-width:160px; max-width:75%; box-sizing:border-box; }", template + "\n" + pack_css)
        self.assertNotIn("appendUserCopy", chat)
        self.assertNotIn(".nxa-msg-edit-actions .nxa-btn", helper + "\n" + pack_css)
        self.assertIn(".nxa-msg-edit-actions { display:flex; align-items:center; justify-content:flex-end; gap:var(--nex-space-6); flex-wrap:wrap; }", helper + "\n" + pack_css)
        self.assertNotIn("copyTextToClipboard", chat)
        self.assertNotIn("nxa-user-copy", template)
        for name in ("copy.svg", "edit.svg"):
            self.assertTrue((ICONS / name).is_file(), f"missing icon asset {name}")
        css = (ICONS / "icons.css").read_text(encoding="utf-8")
        self.assertIn(".nxi-copy", css)
        self.assertIn(".nxi-edit", css)

    def test_headless_message_actions(self):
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
        self.assertEqual(result.returncode, 0, f"message actions check failed:\n{result.stdout}\n{result.stderr}")
        self.assertIn("Message actions check OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
