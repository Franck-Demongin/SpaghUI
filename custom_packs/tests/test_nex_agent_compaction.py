"""PRD-024 T02: compaction cut, serialization, prompts, guards and entries."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import compaction as C  # noqa: E402
from custom_packs.nex.nex_agent import context as CTX  # noqa: E402
from custom_packs.nex.nex_agent import context_projection as PROJ  # noqa: E402


def _msg(mid, role, content, **extra):
    return {"id": mid, "type": "message", "role": role, "content": content, **extra}


def _tool_call(name, args, call_id="c1"):
    return {"id": call_id, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


def _long_entry(mid, role, chars, **extra):
    return _msg(mid, role, ("x" * chars), **extra)


class CutPointTests(unittest.TestCase):
    def test_never_cuts_at_tool_result_and_preserves_pair(self):
        entries = [
            _long_entry("e1", "user", 4000),
            _msg("e2", "assistant", "I will read", tool_calls=[_tool_call("read_text_file", {"path": "a.txt"})]),
            _msg("e3", "tool", "result " * 300, tool_call_id="c1", tool_name="read_text_file"),
            _long_entry("e4", "assistant", 1600),
            _long_entry("e5", "user", 4000),
            _long_entry("e6", "assistant", 2400),
        ]
        # keep 2000 tokens (~8000 chars): cut must be at a user/assistant entry.
        cut = C.find_cut_point(entries, 2000)
        self.assertIsNotNone(cut)
        cut_index = cut["cut_index"]
        self.assertIn(entries[cut_index]["role"], {"user", "assistant"})
        self.assertEqual(entries[cut_index]["id"], cut["first_kept_entry_id"])
        # The kept suffix never starts with a tool result.
        self.assertNotEqual(entries[cut_index]["role"], "tool")
        # A kept assistant tool call keeps its following tool result.
        if entries[cut_index]["role"] == "assistant" and entries[cut_index].get("tool_calls"):
            self.assertEqual(entries[cut_index + 1]["role"], "tool")

    def test_split_turn_detected_when_cut_inside_user_span(self):
        entries = [
            _long_entry("e1", "user", 2000),
            _long_entry("e2", "assistant", 1200),
            _long_entry("e3", "user", 8000),
            _long_entry("e4", "assistant", 1200),
            _long_entry("e5", "tool", 500, tool_call_id="c1"),
            _long_entry("e6", "assistant", 2400),
        ]
        cut = C.find_cut_point(entries, 800)
        self.assertIsNotNone(cut)
        self.assertTrue(cut["is_split_turn"])
        self.assertEqual(cut["first_kept_entry_id"], entries[cut["cut_index"]]["id"])
        self.assertEqual(cut["messages_to_summarize"][0]["id"], "e1")
        self.assertEqual(cut["turn_prefix_messages"][0]["id"], "e3")

    def test_repeated_compaction_boundary_and_previous_details(self):
        record = {"entries": [
            _long_entry("e1", "user", 4000),
            _msg("e2", "assistant", "read", tool_calls=[_tool_call("read_text_file", {"path": "old.txt"})]),
            _msg("e3", "tool", "x", tool_call_id="c1", tool_name="read_text_file"),
            _long_entry("e4", "assistant", 4000),
            _long_entry("e5", "user", 4000),
            _long_entry("e6", "assistant", 2000),
            {"id": "cmp1", "type": "compaction", "summary": "PREVIOUS", "first_kept_entry_id": "e4",
             "tokens_before": 10000, "details": {"read_files": ["old.txt"], "modified_files": ["mod.py"]}},
        ]}
        plan = C.prepare_compaction(record, window=8192, reason="threshold")
        self.assertIsNotNone(plan)
        self.assertEqual(plan["previous_summary"], "PREVIOUS")
        self.assertIn("old.txt", plan["details"]["read_files"])
        self.assertIn("mod.py", plan["details"]["modified_files"])
        # Active entries start at e4 (previous boundary); earlier entries not re-summarized.
        self.assertTrue(all(item["id"] != "e1" for item in plan["messages_to_summarize"] + plan["turn_prefix_messages"]))

    def test_manual_fallback_on_small_session(self):
        entries = [
            _msg("e1", "user", "hello"),
            _msg("e2", "assistant", "hi there"),
            _msg("e3", "user", "next"),
            _msg("e4", "assistant", "reply"),
        ]
        self.assertIsNone(C.find_cut_point(entries, 5000, allow_manual_fallback=False))
        cut = C.find_cut_point(entries, 5000, allow_manual_fallback=True)
        self.assertIsNotNone(cut)
        self.assertGreaterEqual(cut["cut_index"], 1)
        self.assertTrue(cut["messages_to_summarize"])


class SerializationTests(unittest.TestCase):
    def test_serialize_linear_text_truncates_tool_results_and_omits_thinking(self):
        long_result = "R" * 2500
        entries = [
            _msg("e1", "user", "hello", attachments=[{"asset": "a" * 64, "label": "photo"}]),
            _msg("e2", "assistant", "text answer", reasoning="secret thinking"),
            _msg("e3", "assistant", "", tool_calls=[_tool_call("read_text_file", {"path": "a.py"})]),
            _msg("e4", "tool", long_result, tool_call_id="c1", tool_name="read_text_file"),
        ]
        text = C.serialize_conversation(entries)
        self.assertIn("[User]:", text)
        self.assertIn("asset " + "a" * 64, text)
        self.assertIn("photo", text)
        self.assertIn("[Assistant]: text answer", text)
        self.assertNotIn("secret thinking", text)
        self.assertIn('[Assistant tool calls]: read_text_file(path="a.py")', text)
        self.assertIn("[... 500 more characters truncated]", text)
        self.assertNotIn("R" * 2001, text)

    def test_details_cumulative_and_blocks(self):
        entries = [
            _msg("e1", "user", "look", attachments=[{"asset": "b" * 64, "label": "ref"}]),
            _msg("e2", "assistant", "", tool_calls=[
                _tool_call("read_text_file", {"path": "src/a.py"}, "c1"),
                _tool_call("write_text_file", {"path": "data/out.txt"}, "c2"),
                _tool_call("edit_text_file", {"path": "src/b.py"}, "c3"),
            ]),
        ]
        details = C.extract_details(entries, {"read_files": ["old.py"], "modified_files": []})
        self.assertEqual(details["read_files"], ["old.py", "src/a.py"])
        self.assertEqual(details["modified_files"], ["data/out.txt", "src/b.py"])
        self.assertEqual(details["image_assets"], [{"asset": "b" * 64, "label": "ref"}])
        self.assertEqual([s["tool"] for s in details["steps"]],
                         ["read_text_file", "write_text_file", "edit_text_file"])
        blocks = C.format_details_blocks(details)
        self.assertIn("<read-files>\nold.py\nsrc/a.py\n</read-files>", blocks)
        self.assertIn("<modified-files>\ndata/out.txt\nsrc/b.py\n</modified-files>", blocks)
        self.assertIn("<image-assets>", blocks)
        self.assertIn("<steps>", blocks)


class SummaryGuardTests(unittest.TestCase):
    def test_prompts_initial_update_and_turn_prefix(self):
        entries = [_msg("e1", "user", "hello")]
        system, initial = C.build_compaction_prompt(entries)
        self.assertIn("summarization assistant", system)
        self.assertIn("Use this EXACT format", initial)
        self.assertNotIn("<previous-summary>", initial)
        _, update = C.build_compaction_prompt(entries, previous_summary="OLD", instructions="Focus A")
        self.assertIn("<previous-summary>\nOLD\n</previous-summary>", update)
        self.assertIn("Update the existing structured summary", update)
        self.assertIn("Additional focus: Focus A", update)
        _, prefix = C.build_compaction_prompt(entries, turn_prefix=True)
        self.assertIn("# Instructions", prefix)
        self.assertIn("Original Request", prefix)

    def test_caller_guards(self):
        with self.assertRaises(C.CompactionError):
            C.generate_summary([_msg("e1", "user", "x")], caller=lambda msgs, max_tokens: {
                "text": "partial", "stop_reason": "length"}, window=32768)
        with self.assertRaises(C.CompactionError):
            C.generate_summary([_msg("e1", "user", "x")], caller=lambda msgs, max_tokens: {
                "text": "", "stop_reason": "stop"}, window=32768)
        with self.assertRaises(C.CompactionError):
            C.generate_summary([_msg("e1", "user", "x")], caller=lambda msgs, max_tokens: {
                "text": "x", "stop_reason": "error", "error": "boom"}, window=32768)
        with self.assertRaises(C.CompactionError):
            C.generate_summary([_msg("e1", "user", "x")], caller=lambda msgs, max_tokens: {
                "text": "x", "stop_reason": "stop", "tool_calls": [{"id": "c"}]}, window=32768)
        seen = {}

        def caller(messages, *, max_tokens):
            seen["max_tokens"] = max_tokens
            seen["messages"] = messages
            return {"text": "ok summary", "usage": {"prompt_tokens": 10, "completion_tokens": 5}}

        result = C.generate_summary([_msg("e1", "user", "hello")], caller=caller, window=32768)
        self.assertEqual(result["text"], "ok summary")
        self.assertEqual(seen["max_tokens"], CTX.summary_output_tokens(32768))
        self.assertEqual(seen["messages"][0]["role"], "system")
        self.assertEqual(seen["messages"][1]["role"], "user")


class CompactRecordTests(unittest.TestCase):
    def _caller(self, calls):
        def caller(messages, *, max_tokens):
            calls.append((messages, max_tokens))
            return {
                "text": f"## Goal\nSummary {len(calls)}",
                "usage": {"prompt_tokens": 20, "completion_tokens": 10},
                "stop_reason": "stop",
            }
        return caller

    def test_compact_record_appends_entry_and_reduces_projection(self):
        record = {"id": "s_1", "atelier": "code", "entries": [
            _long_entry("e1", "user", 8000),
            _long_entry("e2", "assistant", 8000),
            _long_entry("e3", "user", 8000),
            _long_entry("e4", "assistant", 8000),
            _long_entry("e5", "user", 8000),
            _long_entry("e6", "assistant", 8000),
        ]}
        calls = []
        result = C.compact_record(record, window=32768, system_prompt="sys",
                                  tools=[], caller=self._caller(calls), reason="manual")
        self.assertIsNotNone(result)
        self.assertTrue(result["ok"])
        self.assertGreater(result["tokens_before"], result["tokens_after_est"])
        self.assertGreater(result["reduction"], 0)
        self.assertEqual(result["usage"], {"prompt_tokens": 20, "completion_tokens": 10})
        compactions = PROJ.derive_compactions(record["entries"])
        self.assertEqual(len(compactions), 1)
        entry = compactions[0]
        self.assertEqual(entry["first_kept_entry_id"], result["first_kept_entry_id"])
        self.assertIn("## Goal", entry["summary"])
        self.assertEqual(entry["tokens_before"], result["tokens_before"])
        self.assertEqual(entry["reason"], "manual")
        # Raw entries stayed intact; projection starts with summary + kept entries.
        self.assertEqual(len(record["entries"]), 7)
        projected = PROJ.projected_messages(record["entries"])
        self.assertIn("Summary 1", projected[0]["content"])

    def test_split_turn_merges_two_summaries(self):
        record = {"id": "s_2", "atelier": "code", "entries": [
            _long_entry("e1", "user", 8000),
            _long_entry("e2", "assistant", 8000),
            _long_entry("e3", "user", 8000),
            _long_entry("e4", "assistant", 8000),
            _long_entry("e5", "assistant", 8000),
        ]}
        calls = []
        # window 20000 -> keep 4000 tokens: cut inside the e3..e5 span at e4.
        result = C.compact_record(record, window=20000, caller=self._caller(calls), reason="threshold")
        self.assertIsNotNone(result)
        self.assertTrue(result["is_split_turn"])
        self.assertEqual(len(calls), 2)
        self.assertIn("**Turn Context (split turn):**", result["summary"])

    def test_multiple_compactions_are_iterative(self):
        record = {"id": "s_3", "atelier": "code", "entries": [
            _long_entry("e1", "user", 8000),
            _long_entry("e2", "assistant", 8000),
            _long_entry("e3", "user", 8000),
            _long_entry("e4", "assistant", 8000),
        ]}
        calls = []
        first = C.compact_record(record, window=32768, caller=self._caller(calls), reason="manual")
        self.assertIsNotNone(first)
        # Add new messages after the first compaction.
        record["entries"].extend([
            _long_entry("e5", "user", 8000),
            _long_entry("e6", "assistant", 8000),
        ])
        second = C.compact_record(record, window=32768, caller=self._caller(calls), reason="threshold")
        if second is not None:
            prompt = calls[-1][0][1]["content"]
            self.assertIn("<previous-summary>", prompt)
            self.assertIn("Summary 1", prompt)
            compactions = PROJ.derive_compactions(record["entries"])
            self.assertEqual(len(compactions), 2)
            # Second boundary does not move before the first compaction's kept boundary.
            first_idx = next(i for i, e in enumerate(record["entries"]) if e["id"] == first["first_kept_entry_id"])
            second_idx = next(i for i, e in enumerate(record["entries"]) if e["id"] == second["first_kept_entry_id"])
            self.assertGreaterEqual(second_idx, first_idx)


if __name__ == "__main__":
    unittest.main()
