"""PRD-022 T02 tests: permanent HITL badge, switch and reset cross."""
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
CODE = WEB / "ateliers" / "code.js"


class HitlBadgeUiTests(unittest.TestCase):
    def test_code_has_permanent_badge_switch_and_reset_cross(self):
        source = CODE.read_text(encoding="utf-8")
        for needle in (
            'class="nxa-hitl-control"',
            'class="nxa-hitl-badge strict"',
            'role="switch"',
            'aria-checked="false"',
            'class="nxa-hitl-badge-text"',
            'HITL : strict',
            'HITL : auto-session active',
            'class="nxa-hitl-reset"',
            'aria-label="Désactiver l\'auto-validation de session"',
            'title="Revenir au mode strict"',
            '>×</button>',
            "codeApi.hitl(",
            "async function setHitlMode(enabled)",
            "hitlBusy",
            "function renderHitlIndicator()",
            "refreshHitl() { renderHitlIndicator(); }",
            'els.hitlControl.hidden = !supported;',
            'els.hitlBadge.disabled = locked;',
            'els.hitlReset.hidden = !active;',
            'els.hitlBadge.classList.toggle("auto", active);',
            'els.hitlBadge.setAttribute("aria-checked", active ? "true" : "false");',
            "state.session = {",
            "auto_approve_owned: Boolean(record?.auto_approve_owned),",
            "setHitlMode(!Boolean(state.session?.auto_approve_owned))",
            "setHitlMode(false)",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)
        self.assertNotIn("els.hitlBadge.hidden = !active", source)
        self.assertNotIn("els.hitlBadge.textContent = active", source)
        self.assertIn("HITL : auto-session active — revenir au mode strict", source)
        self.assertIn("Aucune session active.", source)
        self.assertIn("hors sandbox demandent toujours confirmation", source)

    def test_code_badge_uses_atelier_hitl_capability_from_config(self):
        source = CODE.read_text(encoding="utf-8")
        self.assertIn("const supported = config.hitl !== false;", source)
        self.assertIn("els.hitlControl.hidden = !supported;", source)
        self.assertIn("if (!supported) return;", source)

    def test_prompt_passes_hitl_capability_but_has_no_badge(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED
        self.assertIn("function atelierSupportsHitl(state, atelierId = \"code\")", source)
        self.assertIn("hitl: atelierSupportsHitl(state, \"code\")", source)
        self.assertIn("state.codeAtelier?.refreshHitl?.();", source)
        self.assertIn("return Boolean(found?.hitl);", source)
        # The badge markup exists only in the HITL-capable Code atelier.
        self.assertNotIn('class="nxa-hitl-badge', source)
        self.assertNotIn('class="nxa-hitl-control"', source)

    def test_hitl_css_states_and_accessibility(self):
        source = INDEX.read_text(encoding="utf-8") + CORE_SHARED + (ROOT / "custom_packs" / "nex" / "web" / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        for needle in (
            ".nxa-hitl-control { display:inline-flex;",
            ".nxa-hitl-control[hidden] { display:none; }",
            ".nxa-hitl-badge.auto { background:var(--nex-color-bg-warning-soft);",
            ".nxa-hitl-badge:disabled { opacity:.55; cursor:default; }",
            ".nxa-hitl-badge:focus-visible, .nxa-hitl-reset:focus-visible",
            ".nxa-hitl-switch { position:relative;",
            ".nxa-hitl-badge.auto .nxa-hitl-switch::after",
            ".nxa-hitl-reset[hidden] { display:none; }",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, source)


if __name__ == "__main__":
    unittest.main()
