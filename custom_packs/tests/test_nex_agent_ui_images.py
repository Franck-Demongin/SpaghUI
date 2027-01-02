"""PRD-010 T04 static UI checks for the editor image selector."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

JS = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"


class ImageSelectorStaticTests(unittest.TestCase):
    def test_browser_file_input_under_compose_and_no_tkinter_picker(self):
        source = JS.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        self.assertIn('type="file"', source)
        self.assertIn('class="nxa-file-input"', source)
        self.assertIn('accept="image/png,image/jpeg,image/webp"', source)
        self.assertIn("Ajouter une image", source)
        self.assertIn("nxa-compose-main", source)
        self.assertNotIn("/api/assets/pick", source)
        self.assertIn("promptApi.chat({", source)
        self.assertIn("attachments: attachmentPayload", source)
        self.assertIn("Maximum 4 images par message", source)

    def test_add_render_button_and_current_render_detection(self):
        source = JS.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        shared = (ROOT / "custom_packs" / "nex" / "web" / "shared" / "render-source.js").read_text(encoding="utf-8")
        self.assertIn("nxa-add-render", source)
        self.assertIn("+ Ajouter la preview", source)
        self.assertIn("Ajouter la preview active du workflow actif", source)
        self.assertIn('from "../shared/render-source.js"', source)
        self.assertIn("currentRender(state.context)", source)
        self.assertIn("uploadRenderAsset(render)", source)
        self.assertIn("currentEditorTab", shared)
        self.assertIn("currentRender", shared)
        self.assertIn("tab.previews", shared)
        self.assertIn("tab.viewer", shared)
        self.assertIn("Aucune preview image disponible", source)
        self.assertIn("addRenderAttachment", source)
        self.assertIn("preview.png", source)
        self.assertIn("startRenderPolling", source)
        self.assertIn("stopRenderPolling", source)
        self.assertIn("POST", source)  # existing asset upload
        self.assertIn("/api/assets", shared)

    def test_vision_blocking_and_history_thumbnails(self):
        source = JS.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        self.assertIn("modelSupportsVision", source)
        self.assertIn("visionWarning", source)
        self.assertIn("ne prend pas en charge les images (vision)", source)
        self.assertIn("nxa-msg-attachments", source)
        self.assertIn('"/api/assets"', source)

    def test_busy_status_spinner_and_phase_labels(self):
        source = JS.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8") + (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "format.js").read_text(encoding="utf-8")
        self.assertIn(".nxa-status.busy::before", source)
        self.assertIn("nxa-spin", source)
        self.assertIn("setBusyStatus", source)
        self.assertIn("turnStatusText", source)
        self.assertIn("Loading model…", source)
        self.assertIn("Waiting for response…", source)
        self.assertIn("Thinking…", source)
        self.assertIn("Generating…", source)
        self.assertIn('sharedTurnStatusText(state.turn, {', source)
        self.assertIn('setModalStatus(state, text, false, true)', source)


if __name__ == "__main__":
    unittest.main()
