"""PRD-023 T01: context defaults and local token estimation."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import context  # noqa: E402
from custom_packs.nex.nex_agent.providers.contracts import ChatMessage  # noqa: E402


class ContextDefaultsTests(unittest.TestCase):
    def test_central_defaults(self):
        self.assertEqual(context.DEFAULT_CONTEXT_WINDOW, 32768)
        self.assertEqual(context.ESTIMATED_IMAGE_CHARS, 4800)
        self.assertEqual(context.CHARS_PER_TOKEN, 4)

    def test_estimate_chars_tokens(self):
        self.assertEqual(context.estimate_chars_tokens(0), 0)
        self.assertEqual(context.estimate_chars_tokens(-3), 0)
        self.assertEqual(context.estimate_chars_tokens(1), 1)
        self.assertEqual(context.estimate_chars_tokens(4), 1)
        self.assertEqual(context.estimate_chars_tokens(5), 2)
        self.assertEqual(context.estimate_chars_tokens(400), 100)


class ContextEstimateTests(unittest.TestCase):
    def test_text_messages(self):
        messages = [
            {"role": "system", "content": "a" * 400},
            ChatMessage("user", "b" * 100),
            {"role": "assistant", "content": "c" * 40},
            {"role": "tool", "content": "d" * 80, "tool_call_id": "x"},
        ]
        self.assertAlmostEqual(context.estimate_messages_tokens(messages), 155.0, delta=0.0)

    def test_images_use_fixed_allowance_not_base64_length(self):
        big_data = "data:image/jpeg;base64," + ("A" * 40000)
        message = ChatMessage("user", "look", images=[big_data, big_data])
        tokens = context.estimate_message_tokens(message)
        expected_chars = len("look") + 2 * context.ESTIMATED_IMAGE_CHARS
        self.assertEqual(tokens, context.estimate_chars_tokens(expected_chars))

        payload_message = {
            "role": "user",
            "content": [
                {"type": "text", "text": "look"},
                {"type": "image_url", "image_url": {"url": big_data}},
                {"type": "image_url", "image_url": {"url": big_data}},
            ],
        }
        self.assertEqual(context.estimate_message_tokens(payload_message), tokens)

        ollama_message = {"role": "user", "content": "look", "images": ["A" * 40000, "B" * 40000]}
        self.assertEqual(context.estimate_message_tokens(ollama_message), tokens)

    def test_tool_calls_and_tools_schema(self):
        call = {
            "id": "call_1",
            "type": "function",
            "function": {"name": "read_text_file", "arguments": '{"path":"a.py"}'},
        }
        message = {"role": "assistant", "content": "", "tool_calls": [call]}
        chars = len("read_text_file") + len('{"path":"a.py"}')
        self.assertEqual(context.estimate_message_tokens(message), context.estimate_chars_tokens(chars))

        tools = [{"type": "function", "function": {"name": "read", "parameters": {"type": "object"}}}]
        tokens = context.estimate_tools_tokens(tools)
        self.assertGreater(tokens, 0)
        self.assertEqual(context.estimate_payload_tokens([message], tools=tools),
                         context.estimate_message_tokens(message) + tokens)

    def test_empty_payload(self):
        self.assertEqual(context.estimate_payload_tokens([]), 0)
        self.assertEqual(context.estimate_payload_tokens(None, tools=[]), 0)


class ContextCallRecordTests(unittest.TestCase):
    def test_provider_preferred_over_estimate(self):
        record = context.build_context_call(
            provider_prompt_tokens=812,
            estimated_prompt_tokens=900,
            completion_tokens=64,
            duration_s=1.5, ttft_s=0.4, generation_s=1.1, tokens_per_s=58.2, step=2,
        )
        self.assertEqual(record["provider_prompt_tokens"], 812)
        self.assertEqual(record["estimated_prompt_tokens"], 900)
        self.assertEqual(record["prompt_tokens_source"], "provider")
        self.assertEqual(record["step"], 2)
        self.assertEqual(context.effective_prompt_tokens(record), (812, "provider"))

    def test_absent_provider_falls_back_to_estimate(self):
        record = context.build_context_call(
            provider_prompt_tokens=None, estimated_prompt_tokens=1234,
            completion_tokens=None, completion_estimated=True,
        )
        self.assertEqual(record["prompt_tokens_source"], "estimated")
        self.assertIsNone(record["provider_prompt_tokens"])
        self.assertEqual(context.effective_prompt_tokens(record), (1234, "estimated"))

    def test_unavailable_and_invalid_values(self):
        record = context.build_context_call(
            provider_prompt_tokens=-1, estimated_prompt_tokens=True,
            completion_tokens="7",
        )
        self.assertIsNone(record["provider_prompt_tokens"])
        self.assertIsNone(record["estimated_prompt_tokens"])
        self.assertIsNone(record["completion_tokens"])
        self.assertEqual(record["prompt_tokens_source"], "unavailable")
        self.assertEqual(context.effective_prompt_tokens(record), (None, "unavailable"))


if __name__ == "__main__":
    unittest.main()
