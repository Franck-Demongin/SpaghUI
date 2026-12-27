"""PRD-009 T01 tests: externalized prompt store, manifests, overrides and schemas."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.prompt_store import (  # noqa: E402
    DEFAULT_PROMPTS_ROOT,
    PromptStore,
    PromptStoreError,
    render_template,
)
from custom_packs.nex.nex_agent import prompts as PR  # noqa: E402


class PromptStoreTests(unittest.TestCase):
    def test_default_bundle_and_manifest_source_of_truth(self):
        store = PromptStore(DEFAULT_PROMPTS_ROOT, Path(tempfile.mkdtemp()) / "none")
        bundle = store.bundle()
        self.assertIn("Language rules", bundle.system_base)
        self.assertIn("language of their message", bundle.system_base)
        self.assertEqual(list(bundle.outputs), ["text", "ideogram46_json", "fibo2_vgl"])
        payload = store.outputs_payload()
        self.assertEqual([item["id"] for item in payload], ["text", "ideogram46_json", "fibo2_vgl"])
        self.assertEqual(payload[1]["label"], "Ideogram 4.6 JSON")
        self.assertTrue(payload[1]["structured"])
        self.assertTrue(payload[1]["strict"])
        self.assertFalse(payload[0]["structured"])
        ideogram = store.get_output("ideogram46_json")
        self.assertEqual(ideogram.schema_path, "schemas/ideogram46.schema.json")
        self.assertEqual(ideogram.schema["title"], "Ideogram46Prompt")
        self.assertEqual(ideogram.model_name, "Ideogram46Prompt")
        self.assertEqual(store.get_task("repair").id, "repair")
        self.assertIn("{{errors}}", store.get_task("repair").text)
        with self.assertRaises(ValueError):
            store.get_output("missing")
        with self.assertRaises(ValueError):
            store.get_task("missing")

    def test_compose_order_base_instructions_output_source(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PromptStore(DEFAULT_PROMPTS_ROOT, Path(folder))
            text = PR.compose_system_prompt(
                "text", instructions="Keep it concise.", source_prompt="A cat.",
                store=store,
            )
            base = store.bundle().system_base
            instructions = store.bundle().templates["instructions"]
            output = store.get_output("text").text
            source = store.bundle().templates["source_prompt"]
            self.assertTrue(text.startswith(base))
            self.assertIn("User instructions", text)
            self.assertIn("Keep it concise.", text)
            self.assertIn(output, text)
            self.assertIn("Source prompt to improve", text)
            self.assertIn("A cat.", text)
            self.assertLess(text.index(base), text.index("Keep it concise."))
            self.assertLess(text.index("Keep it concise."), text.index(output))
            self.assertLess(text.index(output), text.index("A cat."))
            self.assertEqual(PR.compose_system_prompt("text", store=store),
                             base + "\n\n" + output)
            self.assertNotIn(instructions, PR.compose_system_prompt("text", store=store))

    def test_override_content_by_same_relative_path_without_user_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            user = Path(folder)
            override = user / "system" / "agent.md"
            override.parent.mkdir(parents=True)
            override.write_text("CUSTOM BASE PROMPT", encoding="utf-8")
            store = PromptStore(DEFAULT_PROMPTS_ROOT, user)
            bundle = store.bundle()
            self.assertEqual(bundle.system_base, "CUSTOM BASE PROMPT")
            self.assertFalse(bundle.warnings)
            # Reload without restarting when the override changes.
            override.write_text("UPDATED BASE PROMPT", encoding="utf-8")
            self.assertEqual(store.bundle().system_base, "UPDATED BASE PROMPT")

    def test_user_manifest_merges_by_id_and_adds_output(self):
        with tempfile.TemporaryDirectory() as folder:
            user = Path(folder)
            (user / "outputs").mkdir()
            (user / "schemas").mkdir()
            (user / "outputs" / "ideogram46_json.md").write_text("USER JSON INSTRUCTIONS", encoding="utf-8")
            (user / "outputs" / "custom.md").write_text("CUSTOM OUTPUT", encoding="utf-8")
            schema = {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "type": "object",
                "required": ["prompt"],
                "properties": {"prompt": {"type": "string"}},
            }
            (user / "schemas" / "custom.schema.json").write_text(json.dumps(schema), encoding="utf-8")
            (user / "manifest.toml").write_text(
                "version = 1\n\n"
                "[outputs.ideogram46_json]\n"
                'label = "Ideogram custom"\n'
                'file = "outputs/ideogram46_json.md"\n'
                "structured = false\n"
                "strict = false\n\n"
                "[outputs.custom]\n"
                'label = "Custom"\n'
                'file = "outputs/custom.md"\n'
                "structured = true\n"
                "strict = false\n"
                'format = "json"\n'
                'schema = "schemas/custom.schema.json"\n',
                encoding="utf-8",
            )
            store = PromptStore(DEFAULT_PROMPTS_ROOT, user)
            bundle = store.bundle()
            self.assertEqual(list(bundle.outputs), ["text", "ideogram46_json", "fibo2_vgl", "custom"])
            self.assertEqual(bundle.outputs["ideogram46_json"].text, "USER JSON INSTRUCTIONS")
            self.assertEqual(bundle.outputs["ideogram46_json"].label, "Ideogram custom")
            self.assertEqual(bundle.outputs["custom"].schema_path, "schemas/custom.schema.json")
            self.assertFalse(bundle.outputs["custom"].strict)

    def test_undeclared_user_md_is_ignored_with_diagnostic(self):
        with tempfile.TemporaryDirectory() as folder:
            user = Path(folder)
            (user / "outputs").mkdir()
            (user / "outputs" / "unknown.md").write_text("orphan", encoding="utf-8")
            bundle = PromptStore(DEFAULT_PROMPTS_ROOT, user).bundle()
            self.assertTrue(any("Ignored undeclared prompt file: outputs/unknown.md" in w
                                for w in bundle.warnings))

    def test_invalid_prompt_files_and_paths_fail_explicitly(self):
        with tempfile.TemporaryDirectory() as folder:
            default = Path(folder) / "default"
            shutil.copytree(DEFAULT_PROMPTS_ROOT, default)
            store = PromptStore(default, Path(folder) / "user")
            # empty file
            (default / "outputs" / "text.md").write_text("   \n", encoding="utf-8")
            with self.assertRaises(PromptStoreError):
                store.bundle()
            # non UTF-8
            (default / "outputs" / "text.md").write_bytes(b"\xff\xfe")
            with self.assertRaises(PromptStoreError):
                store.bundle()
            # too large
            (default / "outputs" / "text.md").write_text("x" * (256 * 1024 + 1), encoding="utf-8")
            with self.assertRaises(PromptStoreError):
                store.bundle()
            # path traversal in manifest
            (default / "outputs" / "text.md").write_text("ok", encoding="utf-8")
            manifest = (default / "manifest.toml").read_text(encoding="utf-8")
            (default / "manifest.toml").write_text(
                manifest.replace('file = "outputs/text.md"', 'file = "../escape.md"'),
                encoding="utf-8",
            )
            with self.assertRaises(PromptStoreError):
                PromptStore(default, Path(folder) / "user").bundle()

    def test_non_md_and_invalid_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            default = Path(folder) / "default"
            shutil.copytree(DEFAULT_PROMPTS_ROOT, default)
            (default / "outputs" / "text.txt").write_text("txt", encoding="utf-8")
            manifest = (default / "manifest.toml").read_text(encoding="utf-8")
            (default / "manifest.toml").write_text(
                manifest.replace('file = "outputs/text.md"', 'file = "outputs/text.txt"'),
                encoding="utf-8",
            )
            with self.assertRaises(PromptStoreError):
                PromptStore(default, Path(folder) / "user").bundle()
            (default / "manifest.toml").write_text(manifest + "\nunknown_key = 1\n", encoding="utf-8")
            with self.assertRaises(PromptStoreError):
                PromptStore(default, Path(folder) / "user").bundle()
            (default / "manifest.toml").write_text("version = 2\n", encoding="utf-8")
            with self.assertRaises(PromptStoreError):
                PromptStore(default, Path(folder) / "user").bundle()

    def test_placeholder_validation_and_invalid_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            default = Path(folder) / "default"
            shutil.copytree(DEFAULT_PROMPTS_ROOT, default)
            task = default / "tasks" / "repair.md"
            task.write_text("Unknown {{nope}}", encoding="utf-8")
            with self.assertRaises(PromptStoreError):
                PromptStore(default, Path(folder) / "user").bundle()
            task.write_text("Unclosed {{errors", encoding="utf-8")
            with self.assertRaises(PromptStoreError):
                PromptStore(default, Path(folder) / "user").bundle()
            shutil.copy(DEFAULT_PROMPTS_ROOT / "tasks" / "repair.md", task)
            schema = default / "schemas" / "ideogram46.schema.json"
            schema.write_text(json.dumps({"type": "not-a-type"}), encoding="utf-8")
            with self.assertRaises(PromptStoreError):
                PromptStore(default, Path(folder) / "user").bundle()


    def test_default_system_prompts_are_english_with_user_language_rule(self):
        bundle = PromptStore(DEFAULT_PROMPTS_ROOT, Path(tempfile.mkdtemp())).bundle()
        self.assertIn("Language rules", bundle.system_base)
        self.assertIn("language of their message", bundle.system_base)
        self.assertIn("write the prompt itself in English", bundle.system_base)
        self.assertIn("When one or more images are attached", bundle.system_base)
        self.assertIn("Output profile", bundle.outputs["text"].text)
        self.assertIn("Output profile", bundle.outputs["ideogram46_json"].text)

    def test_override_output_keeps_hierarchy_order(self):
        with tempfile.TemporaryDirectory() as folder:
            user = Path(folder)
            (user / "outputs").mkdir()
            (user / "outputs" / "text.md").write_text("CUSTOM OUTPUT LAYER", encoding="utf-8")
            store = PromptStore(DEFAULT_PROMPTS_ROOT, user)
            text = PR.compose_system_prompt(
                "text", instructions="User layer.", source_prompt="Data layer.", store=store
            )
            base = store.bundle().system_base
            self.assertTrue(text.startswith(base))
            self.assertLess(text.index("User layer."), text.index("CUSTOM OUTPUT LAYER"))
            self.assertLess(text.index("CUSTOM OUTPUT LAYER"), text.index("Data layer."))

    def test_repair_task_externalized_with_schema_and_single_pass_values(self):
        with tempfile.TemporaryDirectory() as folder:
            store = PromptStore(DEFAULT_PROMPTS_ROOT, Path(folder))
            text = PR.repair_prompt_text(
                "ideogram46_json", "previous {{errors}}", "1 validation error", store=store
            )
            self.assertIn("ideogram46_json", text)
            self.assertIn("1 validation error", text)
            self.assertIn("high_level_description", text)
            self.assertIn("previous {{errors}}", text)
            self.assertNotIn("Unknown placeholder", text)

    def test_render_template_single_pass_does_not_expand_values(self):
        rendered = render_template(
            "A={{a}} B={{b}}", {"a": "{{b}}", "b": "value"}
        )
        self.assertEqual(rendered, "A={{b}} B=value")


if __name__ == "__main__":
    unittest.main()
