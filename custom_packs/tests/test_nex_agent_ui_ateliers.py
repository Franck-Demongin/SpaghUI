"""PRD-017 T03 tests: atelier tabs and isolated Code workspace UI."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

WEB = ROOT / "custom_packs" / "nex" / "web" / "nex_agent"
INDEX = WEB / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"
CODE = WEB / "ateliers" / "code.js"
SHELL = WEB / "shell.js"
SESSION_TURN = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "session-turn.js"


class AtelierTabsStaticTests(unittest.TestCase):
    def test_shared_modal_has_prompt_and_code_tabs(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        shell = SHELL.read_text(encoding="utf-8")
        self.assertIn('from "./ateliers/code.js"', source)
        self.assertIn('from "./shell.js"', source)
        self.assertIn('class="nxa-tabs"', shell)
        self.assertIn("renderShellTabs", shell)
        self.assertIn("button.dataset.atelier", shell)
        self.assertIn('promptPane.dataset.atelier = "prompt"', source)
        self.assertIn('codePane.dataset.atelier = "code"', source)
        self.assertIn("setAtelierTab", source)
        self.assertIn("mountCodeAtelier", source)
        self.assertIn("nxa-pane-code", source)
        # Prompt behavior stays in the existing index module.
        self.assertIn('promptApi.chat({', source)
        self.assertIn("attachmentPayload", source)
        self.assertIn("p.kind !== p.id", source)
        self.assertIn(".nxa-pane-prompt .nxa-compose, .nxa-pane-code .nxa-compose { align-items:flex-start; }", source)
        self.assertIn(".nxa-live { display:grid", source)
        self.assertIn('from "../shared/markdown.js"', source)
        self.assertIn('from "../shared/segments.js"', source)
        self.assertIn("renderAssistantMarkdown(md, segment.text", source)
        self.assertIn("displaySegments(", source)
        self.assertIn("nxa-segments", source)
        self.assertIn("historySignature", source)
        self.assertIn(".nxa-md", source)
        self.assertIn("overflow-wrap:anywhere; word-break:break-word", source)
        self.assertIn("Copier la réponse brute du LLM", source)
        self.assertIn(".nxa-tool-flash", source)
        self.assertIn("@keyframes nxa-tool-flash-in", source)
        self.assertIn(".nxa-tool-flash.error", source)
        self.assertIn("width:86%; max-width:86%; box-sizing:border-box", source)
        self.assertIn(".nxa-msg .nxa-cot { margin:0; padding:var(--nex-space-3);", source)
        self.assertIn("padding:var(--nex-space-5) var(--nex-space-9);", source)
        self.assertIn("padding:var(--nex-space-8) var(--nex-space-10);", source)
        self.assertNotIn(".nxa-tool-card", source)
        self.assertNotIn("border:1px dashed #3c4d63; border-radius:5px; overflow:hidden", source)

    def test_code_atelier_has_own_sessions_turn_composer_and_approval(self):
        source = CODE.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "format.js").read_text(encoding="utf-8") + SESSION_TURN.read_text(encoding="utf-8")
        for needle in (
            "/api/nex_agent/${atelier}/sessions",
            "/api/nex_agent/${atelier}/session",
            "/api/nex_agent/${atelier}/session/new",
            "/api/nex_agent/${atelier}/chat",
            "/api/nex_agent/${atelier}/poll",
            "/api/nex_agent/${atelier}/stop",
            "/api/nex_agent/${atelier}/approval",
            "/api/nex_agent/code/projects",
            "/api/nex_agent/code/projects/tree",
            "/api/nex_agent/code/projects/file",
            "nxa-explorer-back",
            "Profondeur ",
            "nxa-file-viewer",
            "Accepter ponctuellement",
            "Accepter et auto-valider pour la session",
            "Refuser",
            "nxa-code-action",
            "nxa-code-input",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotIn("/api/nex_agent/chat", source)
        self.assertNotIn("/api/nex_agent/sessions", source)
        # Stop/stopping must keep polling and return the hand on terminal errors.
        self.assertIn('["running", "stopping", "awaiting_confirmation"]', source)
        self.assertIn('nxa-icon-send', source)
        self.assertIn('nxa-icon-stop', source)
        self.assertIn('state.turn = { ...state.turn, status: "stopping" }', source)
        self.assertIn("state.turn = null", source)
        self.assertIn("approvalKey", source)
        self.assertIn('from "../shared/markdown.js"', source)
        self.assertIn('from "../shared/segments.js"', source)
        self.assertIn("renderAssistantMarkdown(md, segment.text", source)
        self.assertIn("displaySegments(", source)
        self.assertIn("nxa-segments", source)
        self.assertIn("historySignature", source)
        self.assertIn("approvalAwaiting", source)
        self.assertIn("closest(\"button[data-decision]\")", source)
        self.assertIn("function turnStatusText", source)
        self.assertIn('phase === "tool"', source)
        self.assertIn("current_tool", source)
        self.assertIn("Chargement du modèle…", source)
        self.assertIn("Génération…", source)
        self.assertIn("nxa-hitl-badge", source)
        self.assertIn("renderHitlIndicator", source)
        self.assertIn("HITL : auto-session active", source)
        self.assertIn("function selectProject", source)
        self.assertIn("function backDirectory", source)
        self.assertNotIn("nxa-code-preview", source)
        self.assertIn("nxa-tool-flash", source)
        self.assertIn("ephemeralToolInfo", source)
        self.assertIn("toolFlashText", source)
        self.assertIn("createToolFlash", source)
        self.assertIn("updateToolFlash", source)
        self.assertIn("tool_call: ", source)
        self.assertIn("— erreur", source)
        self.assertIn("— refusé", source)
        self.assertNotIn("appendToolCard", source)
        self.assertNotIn("openTools", source)
        self.assertNotIn("nxa-tool-card", source)
        self.assertIn("function appendThinking", source)
        self.assertIn("from \"../shared/thinking.js\"", source)
        self.assertIn("openThinking", source)
        self.assertIn("reconcileSegmentNodes(state.liveSegmentNodes, segments", source)
        self.assertIn("lastContentIndex(segments)", source)
        self.assertIn("function statsLine", source)
        self.assertIn("appendStats(entry.el, state.turn.stats)", source)
        self.assertIn("appendStats(contentDiv, message.stats)", source)
        self.assertIn("nxa-live", source)


if __name__ == "__main__":
    unittest.main()
