"""PRD-009 T03 tests: deterministic cleaning, jsonschema validation and finalize route."""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import prompts as PR  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent.prompt_store import DEFAULT_PROMPTS_ROOT, PromptStore  # noqa: E402

VALID_IDEOGRAM = {
    "high_level_description": "A cozy reading room",
    "compositional_deconstruction": {
        "background": "warm wooden room",
        "elements": [{"type": "obj", "desc": "a red armchair"}],
    },
}


class DeterministicCleaningTests(unittest.TestCase):
    def test_text_cleaning_fences_quotes_crlf_and_trailing_space(self):
        raw = '\ufeff  ```\r\n"  a cat\n  on a sofa  "\r\n```  '
        self.assertEqual(PR.clean_prompt_text(raw), "a cat\n  on a sofa")
        self.assertEqual(PR.finalize_prompt("text", "  hello  "),
                         {"ok": True, "prompt": "hello", "warnings": []})
        failed = PR.finalize_prompt("text", "   ")
        self.assertFalse(failed["ok"])
        self.assertIn("TextPrompt", failed["errors"])

    def test_structured_json_extracted_from_preamble_and_fence(self):
        raw = "Here it is:\n```json\n" + json.dumps(VALID_IDEOGRAM) + "\n```\nDone."
        result = PR.finalize_prompt("ideogram46_json", raw)
        self.assertTrue(result["ok"])
        self.assertEqual(json.loads(result["prompt"])["high_level_description"], "A cozy reading room")
        self.assertNotIn("```", result["prompt"])

    def test_jsonschema_errors_are_pydantic_style_with_paths(self):
        bad = {
            "high_level_description": "x",
            "compositional_deconstruction": {
                "background": "",
                "elements": [
                    {"type": "text", "desc": "sign without text"},
                    {"type": "bad", "desc": "d"},
                    {"type": "obj", "desc": "e", "extra": 1},
                ],
            },
        }
        result = PR.finalize_prompt("ideogram46_json", json.dumps(bad))
        self.assertFalse(result["ok"])
        errors = result["errors"]
        self.assertIn("validation errors for Ideogram46Prompt", errors)
        self.assertIn("compositional_deconstruction.background", errors)
        self.assertIn("[type=string_too_short", errors)
        self.assertIn("compositional_deconstruction.elements.0.text", errors)
        self.assertIn("compositional_deconstruction.elements.1.type", errors)
        self.assertIn("Input should be 'obj' or 'text'", errors)
        self.assertIn("[type=literal_error", errors)
        self.assertIn("[type=extra_forbidden", errors)

    def test_non_strict_structured_output_is_non_blocking(self):
        with tempfile.TemporaryDirectory() as folder:
            user = Path(folder)
            (user / "outputs").mkdir()
            (user / "schemas").mkdir()
            (user / "outputs" / "loose.md").write_text("Loose JSON output", encoding="utf-8")
            schema = {"$schema": "https://json-schema.org/draft/2020-12/schema",
                      "type": "object", "required": ["prompt"],
                      "properties": {"prompt": {"type": "string", "minLength": 1}}}
            (user / "schemas" / "loose.schema.json").write_text(json.dumps(schema), encoding="utf-8")
            (user / "manifest.toml").write_text(
                "version = 1\n\n[outputs.loose_json]\nlabel = \"Loose\"\n"
                "file = \"outputs/loose.md\"\nstructured = true\nstrict = false\n"
                "format = \"json\"\nschema = \"schemas/loose.schema.json\"\n",
                encoding="utf-8",
            )
            store = PromptStore(DEFAULT_PROMPTS_ROOT, user)
            previous = PR._STORE
            PR.set_store(store)
            try:
                result = PR.finalize_prompt("loose_json", '```json\n{"wrong": 1}\n```')
                self.assertTrue(result["ok"])
                self.assertEqual(result["prompt"], '{"wrong":1}')
                self.assertTrue(result["warnings"])
                self.assertIn("loose_jsonPrompt", result["warnings"][0])
                self.assertIn("loose_json", store.outputs_payload()[-1]["id"])
            finally:
                PR.set_store(previous)


class FinalizeRouteTests(unittest.TestCase):
    def _call(self, path, body):
        found = routes_module.ROUTES.match("POST", path)
        self.assertIsNotNone(found)
        callback, info = found
        request = Request(path, json.dumps(body).encode("utf-8"), info, headers={})
        result = callback(request)
        if asyncio.iscoroutine(result):
            result = asyncio.run(result)
        return result.status, json.loads(result.body.decode("utf-8"))

    def test_finalize_route_uses_explicit_response_without_llm_cleanup(self):
        stub = mock.Mock()
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call("/api/nex_agent/finalize", {
                "session_id": "s", "text": "  ```\nhello\n```  ", "prompt_profile": "text",
            })
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"ok": True, "prompt": "hello", "repaired": False})
        stub.repair_prompt.assert_not_called()
        stub.last_assistant.assert_not_called()

    def test_finalize_route_repairs_once_only_for_strict_structured(self):
        stub = mock.Mock()
        stub.repair_prompt.return_value = json.dumps(VALID_IDEOGRAM)
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call("/api/nex_agent/finalize", {
                "session_id": "s", "text": '{"high_level_description": "x"}',
                "prompt_profile": "ideogram46_json",
                "source_prompt": "Un chat", "instructions": "Style doux",
            })
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["repaired"])
        self.assertIn("first_errors", payload)
        stub.repair_prompt.assert_called_once()
        kwargs = stub.repair_prompt.call_args.kwargs
        self.assertEqual(kwargs["source_prompt"], "Un chat")
        self.assertEqual(kwargs["instructions"], "Style doux")

    def test_finalize_route_non_strict_invalid_json_repairs_once(self):
        stub = mock.Mock()
        stub.repair_prompt.return_value = json.dumps({"short_description": "A kitten on ice."})
        malformed = '{"short_description":"kitten" "objects":[]}'
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call("/api/nex_agent/finalize", {
                "session_id": "s", "text": malformed, "prompt_profile": "fibo2_vgl",
            })
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["repaired"])
        self.assertEqual(payload["prompt"], '{"short_description":"A kitten on ice."}')
        stub.repair_prompt.assert_called_once()
        self.assertIn("Invalid JSON", stub.repair_prompt.call_args.args[3])

    def test_finalize_route_structured_invalid_no_session_does_not_repair(self):
        stub = mock.Mock()
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call("/api/nex_agent/finalize", {
                "text": '{"high_level_description": "x"}',
                "prompt_profile": "ideogram46_json",
            })
        self.assertEqual(status, 200)
        self.assertFalse(payload["ok"])
        self.assertFalse(payload["repaired"])
        stub.repair_prompt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
