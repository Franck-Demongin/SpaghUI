"""PRD-036 T01 tests: centralized nex SVG icon pack assets, CSS and helper."""
from __future__ import annotations
import json
import os
import re
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "custom_packs" / "nex" / "web"
ICONS = WEB / "assets" / "icons"
CSS = ICONS / "icons.css"
HELPER = WEB / "shared" / "icons.js"
HELPER_TEST = Path(__file__).with_name("nex_icons_helper.test.mjs")
HEADLESS = Path(__file__).with_name("nex_icons_pack_check.mjs")

ICON_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class IconsPackTests(unittest.TestCase):
    def _node_env(self) -> dict[str, str]:
        node, npm = shutil.which("node"), shutil.which("npm")
        if not node or not npm:
            self.skipTest("Node.js/npm is required")
        global_root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True,
                                     timeout=20, check=False).stdout.strip()
        env = dict(os.environ)
        if global_root:
            env["NODE_PATH"] = os.pathsep.join(filter(None, [global_root, env.get("NODE_PATH")]))
        return env

    def _run_node(self, script: Path, check_output: str | None = None) -> None:
        node = shutil.which("node")
        env = self._node_env()
        result = subprocess.run([node, "--no-warnings", str(script)], cwd=str(ROOT), env=env,
                                capture_output=True, text=True, timeout=60, check=False)
        if result.returncode == 0 and result.stdout.startswith("SKIP:"):
            self.skipTest(result.stdout.strip())
        self.assertEqual(result.returncode, 0, f"{script.name} failed:\n{result.stdout}\n{result.stderr}")
        if check_output:
            self.assertIn(check_output, result.stdout)

    def test_assets_follow_pack_conventions(self):
        self.assertTrue(ICONS.is_dir(), "icon assets directory missing")
        self.assertTrue((ICONS / "README.md").is_file(), "icon pack README missing")
        self.assertTrue(CSS.is_file(), "icons.css missing")
        svgs = sorted(ICONS.glob("*.svg"))
        self.assertGreaterEqual(len(svgs), 2)
        css = CSS.read_text(encoding="utf-8")
        css_classes = set(re.findall(r"\.nxi-([a-z0-9-]+)\s*\{", css)) - {"svg"}
        stems = set()
        for path in svgs:
            stem = path.stem
            stems.add(stem)
            self.assertRegex(stem, ICON_NAME, f"invalid icon filename: {path.name}")
            source = path.read_text(encoding="utf-8")
            root = ET.fromstring(source)
            self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
            self.assertEqual(root.attrib.get("id"), f"icon-{stem}")
            self.assertEqual(root.attrib.get("viewBox"), "0 0 24 24")
            self.assertNotIn("width", root.attrib)
            self.assertNotIn("height", root.attrib)
            if 'fill="none"' in source:
                self.assertIn('stroke="currentColor"', source)
            else:
                self.assertIn('fill="currentColor"', source)
            lower = source.lower().replace('http://www.w3.org/2000/svg', "")
            for forbidden in ("<script", "<foreignobject", "<image", "onload=", "onclick=", "javascript:", "http://", "https://"):
                self.assertNotIn(forbidden, lower, f"forbidden content {forbidden!r} in {path.name}")
            self.assertIn(f'.nxi-{stem} {{ -webkit-mask-image:url("./{stem}.svg"); mask-image:url("./{stem}.svg"); }}', css)
        self.assertEqual(css_classes, stems, "icons.css classes must match SVG assets")

    def test_helper_contract_and_gate(self):
        helper = HELPER.read_text(encoding="utf-8")
        for needle in (
            "export function iconName",
            "export function iconUrl",
            "export function iconStylesUrl",
            "export function ensureIconStyles",
            "export function iconSvg",
            "export function iconEl",
            'use.setAttribute("href",',
            'link.rel = "stylesheet"',
            "nex-icons-style",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, helper)
        for forbidden in ("<path", "<circle", "<rect", "createElementNS(SVG_NS, \"path\")"):
            self.assertNotIn(forbidden, helper)

    def test_catalog_lists_all_icons_and_ui_structure(self):
        catalog = (ROOT / "custom_packs" / "nex" / "examples" / "icons.html").read_text(encoding="utf-8")
        self.assertIn("custom_packs/nex/web/assets/icons/", catalog)
        self.assertNotIn("GALLERY_ICON", catalog)
        match = re.search(r"const ICONS = (\[.*?\]);\n", catalog, re.S)
        self.assertIsNotNone(match, "catalog icon data missing")
        icons = json.loads(match.group(1))
        by_id = {item["id"]: item for item in icons}
        self.assertEqual(sum(1 for item in icons if item["scope"] == "core"), 21)
        self.assertEqual(sum(1 for item in icons if item["scope"] == "pack"), len(list(ICONS.glob("*.svg"))))
        for path in sorted(ICONS.glob("*.svg")):
            with self.subTest(icon=path.stem):
                self.assertIn(path.stem, by_id)
                item = by_id[path.stem]
                self.assertEqual(item["scope"], "pack")
                self.assertEqual(item["origin"], "Asset SVG")
                self.assertIn(f"custom_packs/nex/web/assets/icons/{path.stem}.svg", item["file"])
                self.assertTrue(item["svg"].lstrip().startswith("<svg"))
        for needle in (
            "const ICONS =",
            'class="icon-grid"',
            "grid-template-columns:repeat(auto-fill, minmax(112px, 1fr))",
            "width:24px; height:24px; margin:0 auto 15px;",
            'id="drawer"',
            'class="detail-drawer"',
            'id="themeToggle" class="theme-toggle"',
            ':root[data-theme="light"]',
            "spaghui.icons.theme",
            "function applyTheme(theme, persist = true)",
            "--bg: var(--nex-color-bg-root);",
            "../web/assets/tokens.css",
            "Passer en mode clair",
            "Passer en mode sombre",
            "position:fixed; top:0; right:0;",
            'id="scrim" class="drawer-scrim"',
            'id="search"',
            'class="filter-chip"',
            'data-filter="legacy"',
            'id="usageFilter"',
            'data-size-preview="24"',
            'data-size-preview="48"',
            'data-size-preview="96"',
            "Copier le SVG",
            "detailUsage",
            "detailMeta",
            "prefers-reduced-motion:reduce",
            "Échap",
            "aria-modal=\"true\"",
        ):
            if needle == "Échap":
                self.assertIn('event.key === "Escape"', catalog)
            else:
                with self.subTest(needle=needle):
                    self.assertIn(needle, catalog)

    def test_no_inline_icon_paths_in_pack_consumers(self):
        helper = HELPER.resolve()
        consumers = sorted(
            path for root in (WEB / "nex_agent", WEB / "nex_loader")
            for path in root.rglob("*.js")
            if path.resolve() != helper
        )
        self.assertTrue(consumers)
        for path in consumers:
            source = path.read_text(encoding="utf-8")
            for needle in ("<path ", "<circle ", "<rect ", "createElementNS", 'setAttribute("d"'):
                with self.subTest(path=str(path.relative_to(ROOT)), needle=needle):
                    self.assertNotIn(needle, source)

    def test_node_helper_suite(self):
        self._run_node(HELPER_TEST, "icons helper tests OK")

    def test_headless_icons_render(self):
        self._run_node(HEADLESS, "Icons pack check OK")

    def test_headless_catalog_page(self):
        self._run_node(Path(__file__).with_name("nex_icons_catalog_check.mjs"), "Icon catalog check OK")


if __name__ == "__main__":
    unittest.main()
