"""PRD-027 T03 tests: per-model capabilities (Basalt v0.12, context, thinking, vision, Ollama)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.providers import ProviderFactory, load_providers_config  # noqa: E402

SETTINGS = """
[providers]
default = "basalt"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:8081/v1"
directory = "/tmp/nex-agent-no-basalt-dir"
config = "configs/qwen4-stq40.json"
default_model = "qwen4-stq4"
[providers.basalt.capabilities]
seed = true
temperature = true
vision = true
[providers.basalt.capabilities.thinking]
supported = true
values = ["off", "low", "high", "xhigh"]
default = "high"
request_param = "reasoning_effort"
response_field = "reasoning_content"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
[providers.ollama.capabilities]
context_window = 32768
"""


def _factory(fetch, text=SETTINGS):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "settings.toml"
        path.write_text(text, encoding="utf-8")
        catalog = load_providers_config(path)
    return ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)


V12_ENTRY = {
    "id": "muse-stq30",
    "object": "model",
    "status": {"value": "loaded"},
    "meta": {"n_ctx": 131072},
    "context_length": 131072,
    "architecture": {"input_modalities": ["text", "image"], "output_modalities": ["text"]},
    "reasoning": {"supported_efforts": ["none", "low", "high", "xhigh"], "default_effort": "high"},
}


class BasaltCapabilitiesTests(unittest.TestCase):
    def test_v12_models_entry_fills_capabilities_per_model(self):
        def fetch(url, **kwargs):
            if url.endswith("/models"):
                return {"data": [V12_ENTRY]}
            return None
        factory = _factory(fetch)
        models = {m.id: m for m in factory.list_models("basalt")}
        muse = models["muse-stq30"]
        self.assertTrue(muse.capabilities.vision)
        self.assertEqual(muse.capabilities.context_window, 131072)
        self.assertTrue(muse.thinking.supported)
        self.assertEqual(muse.thinking.values, ("off", "low", "high", "xhigh"))
        self.assertEqual(muse.thinking.default, "high")
        self.assertEqual(muse.thinking.source, "probe")
        self.assertEqual(muse.state, "ready")
        # Declared default still available as config fallback.
        self.assertIn("qwen4-stq4", models)

    def test_v12_text_only_and_failed_status_reported(self):
        entries = [dict(V12_ENTRY, id="text-model", name="text-model",
                        architecture={"input_modalities": ["text"]},
                        status={"value": "failed", "error": "engine died"})]
        factory = _factory(lambda url, **kw: {"data": entries} if url.endswith("/models") else None)
        model = {m.id: m for m in factory.list_models("basalt")}["text-model"]
        self.assertFalse(model.capabilities.vision)
        self.assertEqual(model.state, "failed")
        self.assertIn("engine died", model.error or "")

    def test_v11_entry_without_new_fields_falls_back_to_static_config(self):
        factory = _factory(lambda url, **kw: {"data": [{"id": "muse-stq30"}]} if url.endswith("/models") else None)
        model = {m.id: m for m in factory.list_models("basalt")}["muse-stq30"]
        self.assertTrue(model.capabilities.vision)
        self.assertTrue(model.thinking.supported)
        self.assertEqual(model.thinking.values, ("off", "low", "high", "xhigh"))
        self.assertEqual(model.thinking.source, "config")

    def test_configured_context_window_keeps_priority_over_model_probe(self):
        text = SETTINGS.replace(
            "[providers.basalt.capabilities]\nseed = true",
            "[providers.basalt.capabilities]\ncontext_window = 8192\nseed = true",
        )
        factory = _factory(lambda url, **kw: {"data": [V12_ENTRY]} if url.endswith("/models") else None, text)
        model = {m.id: m for m in factory.list_models("basalt")}["muse-stq30"]
        self.assertEqual(model.capabilities.context_window, 8192)

    def test_thinking_and_vision_probes_use_v12_metadata_and_props_model(self):
        calls = []

        def fetch(url, **kwargs):
            calls.append(url)
            if url.endswith("/models"):
                return {"data": [V12_ENTRY]}
            if "/props" in url:
                self.assertIn("model=muse-stq30", url)
                return {"modalities": {"vision": False}}
            return None
        factory = _factory(fetch)
        from custom_packs.nex.nex_agent.providers.adapters import BasaltAdapter
        adapter = BasaltAdapter()
        spec = factory.catalog.get("basalt")
        parsed = adapter.probe_thinking(spec, "muse-stq30", fetch=fetch)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.values, ("off", "low", "high", "xhigh"))
        self.assertTrue(any(url.endswith("/models") for url in calls))

        def fetch_vision(url, **kwargs):
            if url.endswith("/models"):
                return {"data": [{"id": "muse-stq30"}]}
            if "/props" in url:
                self.assertIn("model=muse-stq30", url)
                return {"modalities": {"vision": False}}
            return None
        factory_vision = _factory(fetch_vision)
        # describe_vision prefers the explicit probe result (False) over static config true.
        self.assertFalse(factory_vision.vision_capable("basalt", "muse-stq30"))

    def test_probe_context_prefers_props_model_then_models(self):
        calls = []

        def fetch(url, **kwargs):
            calls.append(url)
            if "/props" in url:
                return {"default_generation_settings": {"n_ctx": 131072}}
            if url.endswith("/models"):
                return {"data": [V12_ENTRY]}
            return None
        factory = _factory(fetch)
        capacity = factory.resolve_context_capacity("basalt", "muse-stq30")
        self.assertEqual(capacity["window"], 131072)
        self.assertEqual(capacity["source"], "probe")
        self.assertTrue(any("/props" in url and "model=muse-stq30" in url for url in calls))

    def test_ollama_inventory_preserves_configured_context_window(self):
        def fetch(url, **kwargs):
            if url.endswith("/api/tags"):
                return {"models": [{"name": "qwen3:8b", "capabilities": ["completion", "tools"]}]}
            return None
        factory = _factory(fetch)
        model = factory.list_models("ollama")[0]
        self.assertEqual(model.capabilities.context_window, 32768)


if __name__ == "__main__":
    unittest.main()
