"""PRD-025 T03 static UI checks: compacted resources actions (Prompt + Code)."""
from __future__ import annotations

import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

WEB = ROOT / "custom_packs" / "nex" / "web"
INDEX = WEB / "nex_agent" / "index.js"
CODE = WEB / "nex_agent" / "ateliers" / "code.js"


class ResourceUiTests(unittest.TestCase):
    def test_prompt_and_code_render_resource_actions(self):
        index = INDEX.read_text(encoding="utf-8")
        code = CODE.read_text(encoding="utf-8")
        for source in (index, code):
            self.assertIn("Réinjecter", source)
            self.assertIn("Épingler", source)
            self.assertIn("Dépingle", source)
            self.assertIn("nxa-pinned-resources", source)
            self.assertIn("nxa-resource-btn", source)
            self.assertIn("Ressources épinglées (hors compaction)", source)
            self.assertIn("appendPinnedStrip", source)
            self.assertIn("restoreResource", source)
            self.assertIn("togglePinResource", source)
            self.assertIn("session/resources/pin", source)
            self.assertIn("session/resources/restore", source)
            self.assertIn("state.session?.resources", source)
            self.assertIn("resource.compaction_ids", source)
            self.assertIn("resourceActionsDisabled", source)
        self.assertIn("/api/nex_agent/prompt/session/resources/restore", index)
        self.assertIn("/api/nex_agent/prompt/session/resources/pin", index)
        self.assertIn("/api/nex_agent/code/session/resources/restore", code)
        self.assertIn("/api/nex_agent/code/session/resources/pin", code)
        # Prompt reuses the existing attachment flow (no re-upload).
        self.assertIn("state.attachments.push({", index)
        self.assertIn("renderAttachments(state);", index)
        self.assertIn("Référence insérée dans le champ de saisie.", index)
        self.assertIn("Référence insérée dans le champ de saisie.", code)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for syntax checks")
        for path in (INDEX, CODE):
            with self.subTest(path=path.name):
                result = subprocess.run(
                    [node, "--check", str(path)], cwd=str(ROOT),
                    capture_output=True, text=True, timeout=30, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
