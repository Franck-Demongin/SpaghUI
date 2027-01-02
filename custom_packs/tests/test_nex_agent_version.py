"""PRD-039 tests: nexAgent pack-local version file and payload."""
from __future__ import annotations
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.version import VERSION, VERSION_FILE, read_version  # noqa: E402


class NexAgentVersionTests(unittest.TestCase):
    def test_version_file_is_semver_and_matches_constant(self):
        self.assertTrue(VERSION_FILE.is_file())
        raw = VERSION_FILE.read_text(encoding="utf-8").strip()
        self.assertRegex(raw, re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"))
        self.assertEqual(raw, "0.6.1")
        self.assertEqual(VERSION, raw)
        self.assertEqual(read_version(), raw)

    def test_invalid_or_missing_version_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "VERSION"
            path.write_text("not-a-version\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_version(path)
            path.write_text("0.1.0\n", encoding="utf-8")
            self.assertEqual(read_version(path), "0.1.0")
            with self.assertRaises(RuntimeError):
                read_version(Path(folder) / "missing")

    def test_version_exposed_in_runtime_and_source_of_truth_separate_from_root(self):
        runtime = (ROOT / "custom_packs" / "nex" / "nex_agent" / "runtime.py").read_text(encoding="utf-8")
        state = (ROOT / "custom_packs" / "nex" / "nex_agent" / "providers" / "state.py").read_text(encoding="utf-8")
        self.assertIn('"version": VERSION', runtime + state)
        self.assertEqual(VERSION_FILE.parent.name, "nex_agent")
        self.assertNotIn("from app_paths", (ROOT / "custom_packs" / "nex" / "nex_agent" / "version.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
