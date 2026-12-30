"""PRD-025 T04: Code atelier read_resource(ref) tool."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.ateliers.code import CODE_TOOLS  # noqa: E402
from custom_packs.nex.nex_agent.ateliers.prompt import PromptAtelier  # noqa: E402
from custom_packs.nex.nex_agent.context import TOOL_OUTPUT_SAVE_DIR  # noqa: E402
from custom_packs.nex.nex_agent.tools.registry import ToolError, ToolRegistry  # noqa: E402
from custom_packs.nex.nex_agent.tools.resources import build_resource_tool  # noqa: E402


def _record(root: Path):
    csv_path = root / "data" / "table.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text("name,value\nalpha,1\nbeta,2\n", encoding="utf-8")
    out_dir = root / TOOL_OUTPUT_SAVE_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "tool_1.txt"
    out_path.write_text("saved tool output content\n", encoding="utf-8")
    (root / ".env").write_text("SECRET=1\n", encoding="utf-8")
    asset = "a" * 64
    return {
        "id": "s_1", "atelier": "code", "pinned_resources": [],
        "entries": [
            {"id": "e1", "type": "message", "role": "user", "content": "look",
             "attachments": [{"asset": asset, "label": "photo.png"},
                             {"kind": "csv", "path": "data/table.csv", "label": "table.csv"}]},
            {"id": "e2", "type": "message", "role": "assistant", "content": "",
             "tool_calls": [
                 {"id": "c1", "type": "function",
                  "function": {"name": "read_text_file", "arguments": '{"path":"data/table.csv"}'}},
                 {"id": "c2", "type": "function",
                  "function": {"name": "read_text_file", "arguments": '{"path":".env"}'}},
             ]},
            {"id": "e3", "type": "message", "role": "tool",
             "content": "[... 50 chars omitted — full output saved to "
                        "data/nex_agent/tool_outputs/tool_1.txt (tool read_text_file) ...]",
             "tool_name": "read_text_file", "tool_call_id": "c1"},
        ],
    }


class ReadResourceToolTests(unittest.TestCase):
    def test_code_and_prompt_include_read_resource_only(self):
        self.assertIn("read_resource", CODE_TOOLS)
        self.assertEqual(PromptAtelier.tool_names, ("read_resource",))

    def test_read_file_csv_tool_output_and_asset_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            record = _record(root)
            registry = ToolRegistry([build_resource_tool(root, record)], project_root=root)
            tool = registry.get("read_resource")
            self.assertIsNotNone(tool)
            self.assertFalse(tool.mutating)
            # File / CSV via id or label.
            csv = registry.execute("read_resource", {"ref": "file:data/table.csv"})
            self.assertIn("name,value", csv)
            self.assertIn("alpha,1", csv)
            csv_label = registry.execute("read_resource", {"ref": "table.csv"})
            self.assertEqual(csv_label, csv)
            csv_kind = registry.execute("read_resource", {"ref": "csv:data/table.csv"})
            self.assertIn("beta,2", csv_kind)
            # Saved tool output.
            out = registry.execute("read_resource", {"ref": "tool_output:data/nex_agent/tool_outputs/tool_1.txt"})
            self.assertIn("saved tool output content", out)
            # Image asset returns metadata, never binary.
            meta = registry.execute("read_resource", {"ref": "asset:" + "a" * 64})
            self.assertIn("Image asset photo.png", meta)
            self.assertIn("already present in the active context", meta)
            # Unknown ref / missing file / blacklist rejected.
            with self.assertRaises(ToolError):
                registry.execute("read_resource", {"ref": "nope"})
            with self.assertRaises(ToolError):
                registry.execute("read_resource", {"ref": "file:.env"})
            record["entries"].append({"id": "e9", "type": "message", "role": "assistant", "content": "",
                                      "tool_calls": [{"id": "c9", "type": "function",
                                                      "function": {"name": "read_text_file",
                                                                   "arguments": '{"path":"data/missing.txt"}'}}]})
            with self.assertRaises(ToolError):
                registry.execute("read_resource", {"ref": "file:data/missing.txt"})

    def test_read_resource_uses_compaction_details_and_truncates(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            big = "\n".join(f"{i:03d} " + ("x" * 140) for i in range(120))
            path = root / "data" / "big.csv"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(big, encoding="utf-8")
            record = {
                "id": "s_2", "atelier": "code", "pinned_resources": [],
                "entries": [
                    {"id": "e1", "type": "message", "role": "user", "content": "old"},
                    {"id": "e2", "type": "message", "role": "user", "content": "new"},
                    {"id": "cmp1", "type": "compaction", "summary": "S",
                     "first_kept_entry_id": "e2", "tokens_before": 1000,
                     "details": {"read_files": ["data/big.csv"], "modified_files": [],
                                 "image_assets": [], "steps": []}},
                ],
            }
            registry = ToolRegistry([build_resource_tool(root, record)], project_root=root)
            result = registry.execute("read_resource", {"ref": "file:data/big.csv"}, window=1024)
            self.assertIn("chars omitted", result)
            self.assertIn("full output saved to", result)
            saved_files = list((root / TOOL_OUTPUT_SAVE_DIR).glob("tool_*.txt"))
            self.assertTrue(saved_files)
            self.assertIn("119 ", saved_files[0].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
