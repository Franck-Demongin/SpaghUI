"""PRD-018 T01 tests: run the Node test suite for the incremental Markdown parser."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

TEST_SCRIPT = Path(__file__).with_name("nex_agent_markdown.test.mjs")


class MarkdownParserTests(unittest.TestCase):
    def test_node_markdown_parser_suite(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is required for Markdown parser tests")
        result = subprocess.run(
            [node, "--no-warnings", str(TEST_SCRIPT)], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(
            result.returncode, 0,
            f"Markdown JS tests failed:\n{result.stdout}\n{result.stderr}",
        )
        self.assertIn("markdown parser tests OK", result.stdout)

    def test_shared_module_has_no_innerhtml_or_external_dependency(self):
        source = (ROOT / "custom_packs" / "nex" / "web" / "nex_agent" / "shared" / "markdown.js").read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", source)
        self.assertIn("export function parseMarkdown", source)
        self.assertIn("export function renderMarkdown", source)
        self.assertIn("export function isSafeLink", source)
        self.assertNotIn("import ", source.splitlines()[0])
        self.assertIn("createTextNode", source)


if __name__ == "__main__":
    unittest.main()
