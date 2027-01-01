"""PRD-027 T04 tests: model validation, alias canonicalisation, offline tolerance, defaults."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ProviderConfigError,
    ProviderFactory,
    load_providers_config,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "local-openai"

[providers."local-openai"]
kind = "openai-chat"
base_url = "http://127.0.0.1:9000/v1"
default_model = "model-a"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:8081/v1"
directory = "/tmp/nex-agent-validation-none"
config = "configs/qwen4-stq40.json"
default_model = "qwen4-stq4"
"""


def _catalog(folder: Path, text=SETTINGS):
    path = folder / "settings.toml"
    path.write_text(text, encoding="utf-8")
    return load_providers_config(path)


class ModelValidationTests(unittest.TestCase):
    def test_online_inventory_accepts_known_and_rejects_unknown(self):
        def fetch(url, **kwargs):
            if url.endswith("/models"):
                return {"data": [{"id": "model-a"}, {"id": "model-b"}]}
            return None
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog(Path(folder))
            factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
            self.assertEqual(factory.validate_model("local-openai", "model-b").id, "model-b")
            with self.assertRaises(ProviderConfigError) as ctx:
                factory.validate_model("local-openai", "missing")
            self.assertIn("missing", str(ctx.exception))
            self.assertIn("model-a", str(ctx.exception))

    def test_offline_or_unavailable_inventory_is_permissive(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog(Path(folder))
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                fetch_json=lambda url, **kw: None,
            )
            self.assertIsNone(factory.validate_model("local-openai", "not-checked-offline"))
            self.assertIsNone(factory.validate_model("local-openai", "model-a"))

    def test_degraded_basalt_inventory_still_rejects_unknown_declared_absent(self):
        def fetch(url, **kwargs):
            return None
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog(Path(folder))
            factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
            descriptor = factory.validate_model("basalt", "qwen4-stq4")
            self.assertIsNotNone(descriptor)
            with self.assertRaises(ProviderConfigError):
                factory.validate_model("basalt", "vraiment-inconnu")

    def test_descriptor_label_resolves_to_served_alias(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            configs = base / "configs"
            configs.mkdir()
            (configs / "muse-stq30.json").write_text(
                '{"version": 2, "models": [{"model": "../models/Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50.basalt", "alias": "muse-stq30"}]}',
                encoding="utf-8",
            )
            text = SETTINGS.replace('directory = "/tmp/nex-agent-validation-none"', f'directory = "{base}"')
            catalog = _catalog(base, text)
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                fetch_json=lambda url, **kw: {"data": [{"id": "muse-stq30"}]} if url.endswith("/models") else None,
            )
            descriptor = factory.validate_model(
                "basalt", "Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50"
            )
            self.assertEqual(descriptor.id, "muse-stq30")
            rt = AgentRuntime(
                SessionStore(base / "sessions"), env={},
                settings_path_fn=lambda: base / "settings.toml",
                factory_kwargs={"fetch_json": lambda url, **kw: {"data": [{"id": "muse-stq30"}]} if url.endswith("/models") else None},
            )
            record = rt.new_session(provider="basalt", model="Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50")
            self.assertEqual(record["model"], "muse-stq30")

    def test_default_model_precedence_matches_resolve(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog(Path(folder))
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                model_override="override-model",
            )
            self.assertEqual(factory.resolve(provider="local-openai", model=None),
                             ("local-openai", "override-model"))
            self.assertEqual(factory.default_model_for("local-openai"), "override-model")

    def test_update_session_config_rejects_unknown_live_model(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            path = base / "settings.toml"
            path.write_text(SETTINGS, encoding="utf-8")
            fetch = lambda url, **kw: {"data": [{"id": "model-a"}]} if url.endswith("/models") else None
            rt = AgentRuntime(
                SessionStore(base / "sessions"), env={},
                settings_path_fn=lambda: path,
                factory_kwargs={"fetch_json": fetch},
            )
            record = rt.new_session(provider="local-openai", model="model-a", atelier="prompt")
            with self.assertRaises(ProviderConfigError) as ctx:
                rt.update_session_config(record["id"], atelier="prompt", model="unknown")
            self.assertIn("unknown", str(ctx.exception))

    def test_start_turn_rejects_stale_model_with_live_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            path = base / "settings.toml"
            path.write_text(SETTINGS, encoding="utf-8")
            fetch = lambda url, **kw: {"data": [{"id": "model-a"}]} if url.endswith("/models") else None
            rt = AgentRuntime(
                SessionStore(base / "sessions"), env={},
                settings_path_fn=lambda: path,
                factory_kwargs={"fetch_json": fetch},
            )
            record = rt.store.new_session(provider="local-openai", model="stale-model")
            with self.assertRaises(ProviderConfigError) as ctx:
                rt.start_turn(record["id"], "hello")
            self.assertIn("stale-model", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
