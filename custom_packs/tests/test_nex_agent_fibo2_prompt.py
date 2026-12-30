"""PRD-009 follow-up: FIBO 2.0 VGL output profile and permissive JSON schema."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import prompts as PR  # noqa: E402
from custom_packs.nex.nex_agent.prompt_store import DEFAULT_PROMPTS_ROOT, PromptStore  # noqa: E402
from custom_packs.nex.nex_agent.prompts import PromptValidationError  # noqa: E402

SKILL_VALIDATE = ROOT / ".agents" / "skills" / "fibo2-prompt" / "scripts" / "validate.py"
VALID_T2I = {
    "short_description": "A small red vintage radio on a wooden kitchen table beside a blue mug.",
    "objects": [
        {
            "description": "red vintage radio",
            "location": "left on the table",
            "relationship": "beside the blue mug",
        }
    ],
    "lighting": {"conditions": "soft morning window light", "direction": "left"},
    "aesthetics": {"composition": "centered still life", "color_scheme": "warm wood and red"},
    "style_medium": "photograph",
}
VALID_EDIT = {
    "edit_instruction": "Change <image_1> background to a sunlit garden. Keep the radio unchanged.",
    "structured_caption": {"short_description": "Red radio on a garden table", "style_medium": "photograph"},
}


def run_skill(prompt: str, *args: str):
    return subprocess.run(
        [sys.executable, str(SKILL_VALIDATE), "-s", prompt, *args],
        capture_output=True, text=True,
    )


class Fibo2PromptTests(unittest.TestCase):
    def test_output_is_loaded_from_manifest_with_permissive_schema(self):
        store = PromptStore(DEFAULT_PROMPTS_ROOT, Path(tempfile.mkdtemp()))
        output = store.get_output("fibo2_vgl")
        self.assertFalse(output.strict)
        self.assertTrue(output.structured)
        self.assertEqual(output.schema_path, "schemas/fibo2_vgl.schema.json")
        self.assertEqual(output.model_name, "FIBOVGLPrompt")
        self.assertTrue(output.schema["additionalProperties"])
        payload = [item["id"] for item in PR.profiles_payload()]
        self.assertIn("fibo2_vgl", payload)
        composed = PR.compose_system_prompt("fibo2_vgl", instructions="Use warm light.")
        self.assertIn("Language rules", composed)
        self.assertIn("FIBO 2.0 VGL", composed)
        self.assertIn("Use warm light.", composed)

    def test_valid_t2i_is_normalized_and_accepted_by_skill(self):
        raw = "```json\n" + json.dumps(VALID_T2I) + "\n```"
        result = PR.finalize_prompt("fibo2_vgl", raw)
        self.assertTrue(result["ok"])
        self.assertFalse(result["warnings"])
        data = json.loads(result["prompt"])
        self.assertEqual(data["short_description"], VALID_T2I["short_description"])
        self.assertEqual(PR.validate_prompt("fibo2_vgl", result["prompt"]), result["prompt"])
        skill = run_skill(result["prompt"], "--json", "--t2i")
        self.assertEqual(skill.returncode, 0, skill.stdout + skill.stderr)
        self.assertIn("OK — prompt FIBO 2.0 valide", skill.stdout)

    def test_text_render_and_edit_wrapper_validate(self):
        text_only = {
            "short_description": "Poster on a gallery wall",
            "text_render": [{"text": "BONJOUR"}, {"text": "SPAGHUI"}],
        }
        self.assertTrue(PR.finalize_prompt("fibo2_vgl", json.dumps(text_only))["ok"])
        edit = PR.finalize_prompt("fibo2_vgl", json.dumps(VALID_EDIT))
        self.assertTrue(edit["ok"])
        self.assertFalse(edit["warnings"])
        skill = run_skill(edit["prompt"], "--json", "--images", "1")
        self.assertEqual(skill.returncode, 0, skill.stdout + skill.stderr)

    def test_schema_errors_are_diagnostics_non_blocking_and_pydantic_style(self):
        bad = {
            "short_description": 123,
            "text_render": [{"text": ""}],
            "objects": "not-a-list",
        }
        # Direct validation raises deterministic schema errors.
        with self.assertRaises(PromptValidationError) as ctx:
            PR.validate_prompt("fibo2_vgl", json.dumps(bad))
        message = str(ctx.exception)
        self.assertIn("FIBOVGLPrompt", message)
        self.assertIn("short_description", message)
        self.assertIn("[type=string_type", message)
        self.assertIn("objects", message)
        self.assertIn("text_render.0.text", message)
        # The output is strict=false: finalize keeps the cleaned JSON with warnings.
        result = PR.finalize_prompt("fibo2_vgl", json.dumps(bad))
        self.assertTrue(result["ok"])
        self.assertTrue(result["warnings"])
        self.assertIn("FIBOVGLPrompt", result["warnings"][0])
        self.assertEqual(json.loads(result["prompt"]), bad)

    def test_empty_prompt_and_non_json_are_blocking(self):
        with self.assertRaises(PromptValidationError) as ctx:
            PR.validate_prompt("fibo2_vgl", "   ")
        self.assertIn("string_too_short", str(ctx.exception))
        non_json = PR.finalize_prompt("fibo2_vgl", "just a plain description")
        self.assertFalse(non_json["ok"])
        self.assertIn("Invalid JSON", non_json["errors"])
        self.assertEqual(non_json["warnings"], [])
        self.assertNotIn("prompt", non_json)
        empty = PR.finalize_prompt("fibo2_vgl", "   ")
        self.assertFalse(empty["ok"])
        self.assertIn("string_too_short", empty["errors"])

    def test_malformed_json_is_blocking_even_for_non_strict_profile(self):
        # Regression: a malformed object (missing separator / stray brace) used
        # to be accepted as ok=True with a non-blocking warning, then failed in
        # the downstream FIBO node with "Invalid FIBO JSON at line ...".
        malformed = (
            '{"short_description":"A fluffy kitten pirouette on an ice rink",'
            '"objects":[{"description":"kitten"}'
            '{"aesthetics":{"composition":"wide shot"}}]}'
        )
        result = PR.finalize_prompt("fibo2_vgl", malformed)
        self.assertFalse(result["ok"])
        self.assertIn("Invalid JSON", result["errors"])
        self.assertEqual(result["warnings"], [])
        with self.assertRaises(PromptValidationError) as ctx:
            PR.validate_prompt("fibo2_vgl", malformed)
        self.assertIn("Invalid JSON", str(ctx.exception))
        # Valid JSON with non-strict schema diagnostics stays non-blocking.
        loose = PR.finalize_prompt("fibo2_vgl", json.dumps({"short_description": 123}))
        self.assertTrue(loose["ok"])
        self.assertTrue(loose["warnings"])
        self.assertEqual(json.loads(loose["prompt"]), {"short_description": 123})

    def test_edit_with_images_requires_edit_instruction_at_runtime_skill(self):
        skill = run_skill(json.dumps({"short_description": "Garden"}), "--json", "--images", "1")
        self.assertNotEqual(skill.returncode, 0)
        self.assertIn("edit_instruction", skill.stdout)
        skill = run_skill(json.dumps(VALID_EDIT), "--json", "--t2i")
        self.assertNotEqual(skill.returncode, 0)
        self.assertIn("edit_instruction", skill.stdout)


if __name__ == "__main__":
    unittest.main()
