"""PRD-029 T09 tests: Chat atelier UI v1 (static, offline)."""
from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
CHAT = WEB / "ateliers" / "chat.js"
TEMPLATE = WEB / "atelier-template.js"
COMPOSER = WEB / "shared" / "composer-attachments.js"
REGISTRY = WEB / "ateliers" / "registry.js"
INDEX = WEB / "index.js"
SESSION_TURN = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "session-turn.js"


class ChatUiTests(unittest.TestCase):
    def test_chat_registers_module_with_capabilities_and_template(self):
        source = CHAT.read_text(encoding="utf-8")
        for needle in (
            'from "../atelier-template.js"',
            'from "./registry.js"',
            'from "../shared/session-state.js"',
            "createAtelierTemplate({",
            "registerAtelier({",
            'id: "chat"',
            "order: 0",
            "CHAT_CAPABILITIES",
            '"attachments.text": true',
            "sidebar: true",
            "prompt_profiles: false",
            "sandbox: false",
            "hitl: false",
            "validation: false",
            'slots: ["composer-extra"]',
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)

    def test_chat_uses_scoped_endpoints_for_sessions_config_turn_and_compaction(self):
        source = CHAT.read_text(encoding="utf-8")
        session_source = SESSION_TURN.read_text(encoding="utf-8")
        self.assertIn('createSessionApi("chat")', source)
        for endpoint in (
            "/api/nex_agent/${atelier}/sessions",
            "/api/nex_agent/${atelier}/session?id=",
            "/api/nex_agent/${atelier}/session/new",
            "/api/nex_agent/${atelier}/session/config",
            "/api/nex_agent/${atelier}/session/delete",
            "/api/nex_agent/${atelier}/chat",
            "/api/nex_agent/${atelier}/poll?turn_id=",
            "/api/nex_agent/${atelier}/stop",
            "/api/nex_agent/${atelier}/compact",
        ):
            with self.subTest(endpoint=endpoint):
                self.assertIn(endpoint, session_source)
        for forbidden in ("/api/nex_agent/prompt", "/api/nex_agent/code", "/approval",
                          "valider", "Valider"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)
        # PRD-026 ownership: chat sessions keyed per atelier/node, config projected from session.
        self.assertIn('getActiveSession(nodeId, "chat")', source)
        self.assertIn('setActiveSession(nodeId, "chat"', source)
        self.assertIn("chatApi.updateConfig(", source)
        self.assertIn("getSession: () => state.session", source)
        self.assertIn("onSessionChange?.(state.session)", source)
        self.assertIn("getSession: () => state.session", source)

    def test_attachments_images_and_text_upload_with_limits_and_chips(self):
        chat_source = CHAT.read_text(encoding="utf-8")
        composer_source = COMPOSER.read_text(encoding="utf-8")
        source = chat_source + composer_source
        for needle in (
            '"/api/assets"',
            '"/api/files"',
            "ATTACHMENT_ACCEPT",
            ".txt",
            ".md",
            ".json",
            ".csv",
            ".yaml",
            ".yml",
            ".xml",
            ".log",
            "text/plain",
            'X-File-Name',
            "MAX_ATTACHMENTS = 4",
            "Maximum ${MAX_ATTACHMENTS} attachments per message",
            "kind: \"text\", store_key: data.key",
            "attachmentPayload()",
            "return { store_key: item.store_key",
            "renderAttachments()",
            "Remove attachment",
            "does not support vision",
            "classifyAttachmentFiles",
            "nxa-btn nxa-composer-attach",
            "nxa-file-input nxa-composer-file-input",
            "nxa-chat-attachments-count",
            'attach.setAttribute("aria-label", "Add attachments")',
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        for forbidden in (
            "nxa-chat-add-image", "nxa-chat-add-text",
            "nxa-chat-image-input", "nxa-chat-text-input",
            "+ Add image", "+ Add text file", ".pdf",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)

    def test_conversation_rendering_tools_compaction_and_notifications(self):
        source = CHAT.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "message-view.js").read_text(encoding="utf-8")
        for needle in (
            "renderAssistantMarkdown",
            "displaySegments",
            "createThinkingAccordion",
            "contextStatsLine",
            "statsLine",
            "compactionMarkerText",
            "parseCompactCommand",
            "nxa-compaction-marker",
            "tool_call:",
            "tools_capable === false",
            "notify(\"warning\"",
            "notify(\"alert\"",
            "context compacted",
            "reconnecting",
            "state.pollErrors",
            "template.scroll",
            "pendingUser: null",
            "state.pendingUser = {",
            "attachments: state.attachments.map(item => ({ ...item }))",
            "renderMessages();",
            "bubble.dataset.pending = \"1\"",
            "userTurnElement(state.pendingUser, { pending: true })",
            "function attachmentSignature(items)",
            "function hasUserMessage(messages, pending)",
            "state.pendingUser = null;",
            "createMessageActions",
            "shared/message-actions.js",
            "userTurnElement",
            'role: "user"',
            'role: "assistant"',
        ):
            with self.subTest(needle=needle):
                lowered = needle in {"context compacted", "reconnecting"}
                self.assertIn(needle, source.lower() if lowered else source)
        # English-first new UI strings.
        for french in ("Ajouter une image", "Contexte compacté", "Aucune session",
                       "Envoyer", "Arrêter", "Nouvelle session", "Supprimer"):
            with self.subTest(french=french):
                self.assertNotIn(french, source)

    def test_flow_status_and_toast_routing_contracts(self):
        chat = CHAT.read_text(encoding="utf-8")
        template = TEMPLATE.read_text(encoding="utf-8")
        composer = COMPOSER.read_text(encoding="utf-8")
        flow = (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "flow-status.js").read_text(encoding="utf-8")
        for needle in (
            "export const FLOW_PHASES",
            "export function createFlowStatus",
            'root.classList.add("nxa-flow-status")',
            "root.toggleAttribute(\"aria-busy\", Boolean(current.busy))",
            'root.dataset.phase = String(current.phase || "idle")',
            "export function turnStatusText",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, flow + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "format.js").read_text(encoding="utf-8"))
        for needle in (
            "function setFlowStatus(text, busy = false, phase = \"idle\")",
            "template.setFlowStatus({ label: text || \"\", busy: Boolean(busy), phase: phase || \"idle\" })",
            "notify(\"alert\"",
            "notify(\"success\"",
            "notify(\"info\"",
            "setFlowStatus(\"Done.\", false, \"done\")",
            "setFlowStatus(\"Stopped.\", false, \"stopped\")",
            "setFlowStatus(\"Reconnecting…\", true, \"reconnecting\")",
            "turn.phase === \"prefill\"",
            "setFlowStatus(\"Saving edited message…\", true, \"activity\")",
            "notify(\"alert\", error.message || String(error))",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        self.assertNotIn('notify("error"', chat)
        self.assertNotIn("setStatus(edit.error, true)", chat)
        for needle in (
            'createFlowStatus(elements.status)',
            'setFlowStatus,',
            'nxa-slot-notifications',
        ):
            if needle == 'nxa-slot-notifications':
                self.assertNotIn(needle, template)
            else:
                self.assertIn(needle, template)
        self.assertIn('setStatus: setActivityStatus', chat)
        self.assertIn('notify("alert", error.message || String(error))', composer)

    def test_index_mounts_chat_and_wires_notifications_and_config(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED
        for needle in (
            'import "./ateliers/chat.js"',
            'from "./notifications.js"',
            "createNotifier({ document, container: state.modal.shell.paneHost, position: \"top-right\" })",
            'getAtelierModule("chat")',
            "nxa-pane nxa-pane-chat",
            "state.chatAtelier = chatModule.mount(chatPane",
            "notifications: state.notifier",
            'if (state.activeAtelier === "chat") return state.chatAtelier?.getSession?.() || null;',
            "state.chatAtelier?.updateConfig?.(payload)",
            'if (target === "chat") state.chatAtelier?.setActive?.(true);',
            "state.chatBusy = Boolean(busy)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotIn("/api/nex_agent/chat", source)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        for path in (CHAT, TEMPLATE, REGISTRY, INDEX):
            with self.subTest(path=path.name):
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
