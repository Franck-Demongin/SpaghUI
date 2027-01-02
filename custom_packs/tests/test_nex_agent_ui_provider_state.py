"""PRD-028 T05 static UI checks: provenance, alias, state, errors and refresh."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE_SHARED = "\n".join((ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / rel).read_text(encoding="utf-8") for rel in ("shared/provider-config.js", "shared/modal-controls.js", "shared/selection-actions.js", "shared/atelier-mounts.js", "shell.js"))
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

INDEX = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "index.js"
PROMPT = ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "ateliers" / "prompt.js"


class ProviderStateUiTests(unittest.TestCase):
    def test_labels_provenance_state_and_warnings_are_rendered(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        for needle in (
            "function modelStateLabel(value)",
            "function inventoryStateLabel(value)",
            "function formatModelOption(model)",
            "function modelBlockReason(state)",
            "formatModelOption(model)",
            "model.label !== model.id",
            "model.provenance",
            "model.state",
            "model.error",
            "provider.inventory_state",
            "provider.warning",
            "state.providers?.settings_reload_pending",
            "nxa-model-warning",
            "modelWarning",
            'els.modelWarning.hidden = false;',
            'els.modelWarning.textContent = modelBlock;',
            "modelBlock && !turnBusy",
            "Modèle ${selected} indisponible pour ${provider.id}.",
            "en échec",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)

    def test_unavailable_model_blocks_send_with_explicit_message(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        send = source[source.index("async function sendMessage(state)"):]
        send = send[:send.index("async function stopTurn(state)")]
        self.assertIn("const modelBlock = api.modelBlockReason();", send)
        self.assertIn("if (modelBlock) { api.setStatus(modelBlock, true); return; }", send)
        ensure = source[source.index("async function ensurePromptSession(state)"):]
        ensure = ensure[:ensure.index("async function sendMessage(state)")]
        self.assertIn("if (modelBlock) throw new Error(modelBlock);", ensure)

    def test_provider_refresh_uses_targeted_force_refresh_query(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + PROMPT.read_text(encoding="utf-8")
        for needle in (
            "async function refreshModal(state, options = {})",
            'params.set("refresh", "1")',
            'params.set("provider", provider)',
            "fetchJSON(`/api/nex_agent/providers${suffix}`)",
            'refreshModal(state, { refresh: true })',
            'els.refreshProviderBtn?.addEventListener("click", () => {',
            "const provider = els.provider.value || \"\";",
            "refreshModal(state, { refresh: true, provider });",
            "nxa-refresh-provider",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for syntax checks")
        result = subprocess.run(
            [node, "--check", str(INDEX)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
