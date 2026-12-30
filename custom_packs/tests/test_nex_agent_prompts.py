"""T04 tests: prompt profiles, strict deterministic validation, repair, validate route."""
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

VALID_IDEOGRAM = {
    "high_level_description": "A cozy reading room",
    "style_description": {"lighting": "warm"},
    "compositional_deconstruction": {
        "background": "warm wooden room with a large window",
        "elements": [
            {"type": "obj", "desc": "a red armchair", "color_palette": ["#aa0000"]},
            {"type": "text", "text": "READ", "desc": "neon sign"},
        ],
    },
}


class PromptValidationTests(unittest.TestCase):
    def test_profiles_payload_and_system_prompts(self):
        profiles = PR.profiles_payload()
        self.assertEqual([p["id"] for p in profiles], ["text", "ideogram46_json", "fibo2_vgl"])
        self.assertIn("JSON", PR.system_prompt_for("ideogram46_json"))
        self.assertTrue(PR.system_prompt_for("text"))
        with self.assertRaises(ValueError):
            PR.get_profile("missing")
        with self.assertRaises(ValueError):
            PR.system_prompt_for("missing")

    def test_prompt_language_rules_explicit_for_text_and_json_profiles(self):
        base = PR.default_store().bundle().system_base
        for needle in (
            "When producing a generative prompt",
            "write the prompt itself in English",
            "including when it is formatted as JSON",
            "Ideogram 4.6, FIBO 2.0 / VGL",
            "never the generated prompt content language",
            "Visible on-image text",
        ):
            with self.subTest(system=needle):
                self.assertIn(needle, base)
        for profile in ("text", "ideogram46_json", "fibo2_vgl"):
            text = PR.system_prompt_for(profile)
            with self.subTest(profile=profile):
                self.assertIn("English", text)
                self.assertIn("unless the user explicitly asks for the prompt itself in another language"
                              if profile == "text" else "unless the user explicitly asks for the prompt itself in another language", text)
        self.assertIn("visible on-image text", PR.system_prompt_for("ideogram46_json").lower())
        self.assertIn("text_render", PR.system_prompt_for("fibo2_vgl"))
        self.assertIn("English", PR.repair_prompt_text("ideogram46_json", "bad", "error"))

    def test_compose_system_prompt_variants(self):
        base = PR.default_store().bundle().system_base
        output = PR.system_prompt_for("text")
        self.assertEqual(PR.compose_system_prompt("text"), base + "\n\n" + output)
        self.assertEqual(PR.compose_system_prompt("text", instructions="  ", source_prompt=" "),
                         base + "\n\n" + output)
        with_instructions = PR.compose_system_prompt("text", instructions="Sois concis.")
        self.assertIn("User instructions", with_instructions)
        self.assertIn("Sois concis.", with_instructions)
        self.assertTrue(with_instructions.startswith(base))
        self.assertLess(with_instructions.index("Sois concis."), with_instructions.index(output))
        with_source = PR.compose_system_prompt("text", source_prompt="Un chat dans une cuisine.")
        self.assertIn("Source prompt to improve", with_source)
        self.assertIn("Un chat dans une cuisine.", with_source)
        both = PR.compose_system_prompt("ideogram46_json", instructions="Respecte le style.",
                                        source_prompt="Un chat.")
        self.assertIn("User instructions", both)
        self.assertIn("Source prompt to improve", both)
        self.assertIn("Ideogram 4.6", both)

    def test_text_profile_validation_and_pydantic_error(self):
        self.assertEqual(PR.validate_prompt("text", "  a cat  "), "a cat")
        with self.assertRaises(PR.PromptValidationError) as ctx:
            PR.validate_prompt("text", "   ")
        message = str(ctx.exception)
        self.assertIn("1 validation error for TextPrompt", message)
        self.assertIn("[type=string_too_short", message)
        self.assertIn("input_type=str", message)
        self.assertEqual(str(ctx.exception), ctx.exception.formatted)

    def test_ideogram_valid_is_normalized(self):
        raw = "Here is the prompt:\n```json\n" + json.dumps(VALID_IDEOGRAM) + "\n```\nDone."
        normalized = PR.validate_prompt("ideogram46_json", raw)
        data = json.loads(normalized)
        self.assertEqual(data["high_level_description"], "A cozy reading room")
        self.assertEqual(data["style_description"], {"lighting": "warm"})
        elements = data["compositional_deconstruction"]["elements"]
        self.assertEqual(elements[0], {"type": "obj", "desc": "a red armchair", "color_palette": ["#aa0000"]})
        self.assertEqual(elements[1]["text"], "READ")
        self.assertEqual(PR.validate_prompt("ideogram46_json", normalized), normalized)

    def test_ideogram_errors_are_deterministic_and_pydantic_style(self):
        bad = {
            "high_level_description": "x",
            "compositional_deconstruction": {
                "background": "",
                "elements": [
                    {"type": "text", "desc": "sign without text"},
                    {"type": "bad", "desc": "d"},
                ],
            },
        }
        raw = json.dumps(bad)
        texts = []
        for _ in range(2):
            with self.assertRaises(PR.PromptValidationError) as ctx:
                PR.validate_prompt("ideogram46_json", raw)
            texts.append(str(ctx.exception))
        self.assertEqual(texts[0], texts[1])
        message = texts[0]
        self.assertIn("validation errors for Ideogram46Prompt", message)
        self.assertIn("compositional_deconstruction.background", message)
        self.assertIn("[type=string_too_short", message)
        self.assertIn("compositional_deconstruction.elements.0.text", message)
        self.assertIn("compositional_deconstruction.elements.1.type", message)
        self.assertIn("Input should be 'obj' or 'text'", message)
        self.assertIn("[type=literal_error", message)

    def test_ideogram_missing_and_invalid_json(self):
        with self.assertRaises(PR.PromptValidationError) as ctx:
            PR.validate_prompt("ideogram46_json", json.dumps({"high_level_description": "x"}))
        message = str(ctx.exception)
        self.assertIn("compositional_deconstruction", message)
        self.assertIn("[type=missing", message)
        with self.assertRaises(PR.PromptValidationError) as ctx:
            PR.validate_prompt("ideogram46_json", "not json")
        self.assertIn("[type=json_invalid", str(ctx.exception))
        with self.assertRaises(PR.PromptValidationError) as ctx:
            PR.validate_prompt("ideogram46_json", '{"high_level_description": "x"')
        self.assertIn("[type=json_invalid", str(ctx.exception))

    def test_repair_prompt_text_contains_errors_and_previous(self):
        text = PR.repair_prompt_text("ideogram46_json", "bad answer", "1 validation error for Ideogram46Prompt")
        self.assertIn("1 validation error for Ideogram46Prompt", text)
        self.assertIn("bad answer", text)
        self.assertIn("JSON", text)


class ValidateRouteTests(unittest.TestCase):
    def _call(self, body):
        path = "/api/nex_agent/validate"
        found = routes_module.ROUTES.match("POST", path)
        self.assertIsNotNone(found)
        callback, info = found
        request = Request(path, json.dumps(body).encode("utf-8"), info, headers={})
        result = callback(request)
        if asyncio.iscoroutine(result):
            result = asyncio.run(result)
        return result.status, json.loads(result.body.decode("utf-8"))

    def test_valid_text_route_no_repair(self):
        stub = mock.Mock()
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": "  hello  ", "prompt_profile": "text",
            })
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"ok": True, "prompt": "hello", "repaired": False})
        stub.repair_prompt.assert_not_called()

    def test_empty_text_route_does_not_repair(self):
        stub = mock.Mock()
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": "   ", "prompt_profile": "text",
            })
        self.assertEqual(status, 200)
        self.assertFalse(payload["ok"])
        self.assertIn("1 validation error for TextPrompt", payload["errors"])
        stub.repair_prompt.assert_not_called()

    def test_valid_ideogram_route_no_repair(self):
        stub = mock.Mock()
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": json.dumps(VALID_IDEOGRAM),
                "prompt_profile": "ideogram46_json",
            })
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertFalse(payload["repaired"])
        stub.repair_prompt.assert_not_called()

    def test_invalid_ideogram_repairs_once_and_succeeds(self):
        stub = mock.Mock()
        stub.repair_prompt.return_value = json.dumps(VALID_IDEOGRAM)
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": '{"high_level_description": "x"}',
                "prompt_profile": "ideogram46_json",
            })
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["repaired"])
        self.assertIn("first_errors", payload)
        self.assertEqual(json.loads(payload["prompt"])["high_level_description"], "A cozy reading room")
        stub.repair_prompt.assert_called_once()
        call = stub.repair_prompt.call_args.args
        self.assertEqual(call[0], "s")
        self.assertEqual(call[1], "ideogram46_json")
        self.assertIn("validation error", call[3])

    def test_repair_route_forwards_source_prompt_and_instructions(self):
        stub = mock.Mock()
        stub.repair_prompt.return_value = json.dumps(VALID_IDEOGRAM)
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": '{"high_level_description": "x"}',
                "prompt_profile": "ideogram46_json",
                "source_prompt": "Un chat", "instructions": "Style doux",
            })
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        kwargs = stub.repair_prompt.call_args.kwargs
        self.assertEqual(kwargs["source_prompt"], "Un chat")
        self.assertEqual(kwargs["instructions"], "Style doux")

    def test_invalid_ideogram_after_repair_still_invalid(self):
        stub = mock.Mock()
        stub.repair_prompt.return_value = "still not valid"
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": '{"high_level_description": "x"}',
                "prompt_profile": "ideogram46_json",
            })
        self.assertEqual(status, 200)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["repaired"])
        self.assertNotIn("prompt", payload)
        self.assertIn("Ideogram46Prompt", payload["errors"])
        stub.repair_prompt.assert_called_once()

    def test_repair_error_returns_first_validation_errors(self):
        stub = mock.Mock()
        stub.repair_prompt.side_effect = RuntimeError("provider down")
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": '{"high_level_description": "x"}',
                "prompt_profile": "ideogram46_json",
            })
        self.assertEqual(status, 200)
        self.assertFalse(payload["ok"])
        self.assertFalse(payload["repaired"])
        self.assertIn("provider down", payload["repair_error"])
        self.assertIn("Ideogram46Prompt", payload["errors"])

    def test_missing_text_uses_last_assistant(self):
        stub = mock.Mock()
        stub.last_assistant.return_value = "last answer"
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "prompt_profile": "text",
            })
        self.assertEqual(status, 200)
        self.assertEqual(payload["prompt"], "last answer")
        stub.last_assistant.assert_called_once_with("s")

    def test_unknown_profile_is_rejected(self):
        stub = mock.Mock()
        with mock.patch.object(routes_module, "get_runtime", return_value=stub):
            status, payload = self._call({
                "session_id": "s", "text": "x", "prompt_profile": "nope",
            })
        self.assertEqual(status, 400)
        self.assertIn("Unknown prompt profile", payload["error"])


if __name__ == "__main__":
    unittest.main()
