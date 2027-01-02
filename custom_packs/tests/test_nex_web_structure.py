"""PRD-037 T02 tests: web pack ownership layout and import integrity."""
from __future__ import annotations
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web"
SHARED = WEB / "shared"
AGENT_SHARED = WEB / "nex_agent" / "shared"
LOADER = WEB / "nex_loader"

PACK_SHARED = {"icons.js", "render-source.js", "styles.js"}
NEX_AGENT_SHARED = {
    "active-atelier.js",
    "atelier-mounts.js",
    "autoscroll.js",
    "compaction.js",
    "composer-attachments.js",
    "context-stats.js",
    "flow-status.js",
    "format.js",
    "http.js",
    "markdown.js",
    "message-view.js",
    "message-actions.js",
    "message-attachments.js",
    "message-nav.js",
    "modal-controls.js",
    "provider-config.js",
    "selection-actions.js",
    "session-turn.js",
    "segments.js",
    "search-bar.js",
    "session-state.js",
    "thinking.js",
    "toast.js",
}

IMPORT_RE = re.compile(r"""(?:from|import)\s+["'](\.{1,2}/[^"']+)["']""")


class WebStructureTests(unittest.TestCase):
    def test_pack_shared_is_strictly_pack_level(self):
        files = {path.name for path in SHARED.glob("*.js")}
        self.assertEqual(files, PACK_SHARED, "web/shared/ must only contain pack-level modules")
        self.assertFalse((SHARED / "workflow-images.js").exists())
        for path in SHARED.glob("*.js"):
            source = path.read_text(encoding="utf-8")
            for target in IMPORT_RE.findall(source):
                resolved = (path.parent / target).resolve()
                self.assertTrue(resolved.is_relative_to(SHARED.resolve()),
                                f"pack-level module {path.name} must not import node module {target}")

    def test_pack_shared_consumed_by_multiple_nodes(self):
        consumers = {name: set() for name in PACK_SHARED}
        for path in WEB.rglob("*.js"):
            if path.parent == SHARED:
                continue
            source = path.read_text(encoding="utf-8")
            for target in IMPORT_RE.findall(source):
                resolved = (path.parent / target).resolve()
                if resolved.parent == SHARED.resolve() and resolved.name in consumers:
                    relative = path.relative_to(WEB)
                    consumers[resolved.name].add(relative.parts[0])
        for name, nodes in consumers.items():
            with self.subTest(module=name, nodes=sorted(nodes)):
                self.assertIn("nex_agent", nodes)
                self.assertIn("nex_loader", nodes)

    def test_node_specific_modules_live_in_their_node(self):
        self.assertEqual({path.name for path in AGENT_SHARED.glob("*.js")}, NEX_AGENT_SHARED)
        for name in NEX_AGENT_SHARED:
            self.assertFalse((SHARED / name).exists(), f"{name} must not stay in web/shared/")
        self.assertTrue((LOADER / "workflow-images.js").is_file())
        self.assertFalse((SHARED / "workflow-images.js").exists())
        # nex_loader must not depend on nex_agent internals.
        for path in LOADER.rglob("*.js"):
            source = path.read_text(encoding="utf-8")
            for target in IMPORT_RE.findall(source):
                resolved = (path.parent / target).resolve()
                self.assertFalse(
                    resolved.is_relative_to((WEB / "nex_agent").resolve()),
                    f"nex_loader must not import nex_agent module: {target}",
                )

    def test_relative_imports_resolve(self):
        checked = 0
        for path in sorted(WEB.rglob("*.js")):
            source = path.read_text(encoding="utf-8")
            for target in IMPORT_RE.findall(source):
                resolved = (path.parent / target).resolve()
                with self.subTest(file=str(path.relative_to(ROOT)), target=target):
                    self.assertTrue(resolved.is_file(), f"unresolved import {target}")
                    self.assertTrue(resolved.is_relative_to(WEB.resolve()))
                checked += 1
        self.assertGreater(checked, 20)

    def test_index_orchestrator_stays_thin(self):
        index = (WEB / "nex_agent" / "index.js").read_text(encoding="utf-8")
        self.assertLessEqual(len(index.splitlines()), 600,
                             "nex_agent/index.js must stay a thin orchestrator (<= 600 lines)")
        self.assertIn("mountPromptAtelier", index)
        self.assertIn("mountModalAteliers", index)
        # Shared helpers own the implementations; ateliers must not re-inline them.
        for path in (WEB / "nex_agent" / "ateliers").glob("*.js"):
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("async function fetchJSON(path, options) {\n  const response = await fetch(path, options);", source)
            self.assertNotIn("function formatDuration(seconds) {\n  if (!Number.isFinite(seconds) || seconds < 0) return \"\";", source)

    def test_dead_symbols_removed(self):
        self.assertNotIn("unregisterAtelier", (WEB / "nex_agent" / "ateliers" / "registry.js").read_text(encoding="utf-8"))
        self.assertNotIn("segmentsSignature", (WEB / "nex_agent" / "shared" / "segments.js").read_text(encoding="utf-8"))

    def test_no_legacy_nex_agent_modules_in_pack_shared(self):
        legacy = NEX_AGENT_SHARED | {"workflow-images.js"}
        for name in legacy:
            self.assertNotIn(f'"shared/{name}"', "\n".join(
                path.read_text(encoding="utf-8")
                for path in (WEB / "nex_agent").rglob("*.js")
            ), f"legacy import shared/{name} still present")


if __name__ == "__main__":
    unittest.main()
