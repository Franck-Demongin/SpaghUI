"""Static gates for the nex design tokens (PRD-039)."""
from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "custom_packs" / "nex"
WEB = PACK / "web"
TOKENS = WEB / "assets" / "tokens.css"


def _block(css: str, selector: str) -> str:
    match = re.search(re.escape(selector) + r"\s*\{(.*?)\n\}", css, re.S)
    if not match:
        raise AssertionError(f"block not found: {selector}")
    return match.group(1)


def _keys(block: str) -> list[str]:
    return re.findall(r"(--nex-[a-z0-9-]+)\s*:", block)


class DesignTokensTests(unittest.TestCase):
    def setUp(self):
        self.css = TOKENS.read_text(encoding="utf-8")
        self.dark = _block(self.css, ":root")
        self.light = _block(self.css, ':root[data-theme="light"]')

    def test_categories_present(self):
        for marker in ("color", "typography", "spacing", "layout", "radius",
                       "border", "elevation", "motion", "z-index"):
            self.assertRegex(
                self.css,
                r"/\*[^\n]*\b" + re.escape(marker) + r" --",
                f"missing category {marker}",
            )

    def test_light_palette_parity(self):
        dark = {k for k in _keys(self.dark) if k.startswith("--nex-color-")}
        light = {k for k in _keys(self.light) if k.startswith("--nex-color-")}
        self.assertTrue(dark, "no color tokens defined in :root")
        self.assertEqual(dark, light, "dark/light color token keys differ")
        self.assertTrue(light, "no light color tokens defined")

    def test_all_tokens_unique_and_prefixed(self):
        keys = _keys(self.dark)
        self.assertEqual(len(keys), len(set(keys)), "duplicate token in :root")
        for key in keys:
            self.assertTrue(key.startswith("--nex-"), key)
        for key in _keys(self.light):
            self.assertTrue(key.startswith("--nex-color-"), f"light must only override colors: {key}")

    def test_token_var_references_resolve(self):
        defined = set(_keys(self.dark)) | set(_keys(self.light))
        refs = set(re.findall(r"var\((--nex-[a-z0-9-]+)", self.css))
        self.assertEqual(set(), refs - defined, f"undefined token refs: {sorted(refs - defined)}")

    def test_no_literal_colors_in_pack_css(self):
        for path in WEB.rglob("*.css"):
            if path.resolve() == TOKENS.resolve():
                continue
            css = path.read_text(encoding="utf-8")
            css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
            literals = re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", css)
            self.assertEqual([], literals, f"literal colors in {path.relative_to(ROOT)}")

    def test_no_literal_colors_in_pack_js(self):
        for path in WEB.rglob("*.js"):
            source = path.read_text(encoding="utf-8")
            literals = re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(\s*\d", source)
            self.assertEqual([], literals, f"literal colors in {path.relative_to(ROOT)}")

    def test_no_embedded_style_blocks_in_js(self):
        for path in WEB.rglob("*.js"):
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("style.textContent", source, path.relative_to(ROOT))
            self.assertNotIn("<style", source, path.relative_to(ROOT))

    def test_css_var_references_resolve(self):
        defined = set(_keys(self.dark)) | set(_keys(self.light))
        for path in WEB.rglob("*.css"):
            if path.resolve() == TOKENS.resolve():
                continue
            css = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
            refs = set(re.findall(r"var\((--nex-[a-z0-9-]+)", css))
            self.assertEqual(set(), refs - defined,
                             f"undefined tokens in {path.relative_to(ROOT)}: {sorted(refs - defined)}")
            host_refs = set(re.findall(r"var\(--(?:accent|line|text|muted)\b", css))
            self.assertEqual(set(), host_refs, f"host vars in {path.relative_to(ROOT)}: {sorted(host_refs)}")

    def test_no_typography_literals_in_component_css(self):
        css = (WEB / "assets" / "nex-ui.css").read_text(encoding="utf-8")
        self.assertEqual([], re.findall(r"font-size:\s*\d+px", css))
        self.assertEqual([], re.findall(r"font-weight:\s*\d+", css))
        self.assertIn("prefers-reduced-motion", css)

    def test_style_loader_and_theme_helpers(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required")
        script = Path(__file__).with_name("nex_design_tokens_check.mjs")
        result = subprocess.run([node, "--no-warnings", str(script)], cwd=str(ROOT),
                                capture_output=True, text=True, timeout=30, check=False)
        self.assertEqual(result.returncode, 0, f"{result.stdout}\n{result.stderr}")
        self.assertIn("Design tokens check OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
