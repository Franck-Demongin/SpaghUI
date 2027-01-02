"""PRD-046 T01 tests: model metadata from Ollama/PolyStrata/OpenCode adapters."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    CapabilitiesSpec,
    ModelDescriptor,
    ProviderFactory,
    ThinkingSpec,
    load_providers_config,
)

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[providers."opencode-go"]
kind = "opencode"
base_url = "https://opencode.ai/inference/go/openai/v1"
api_key_env = "OPENCODE_API_KEY"
default_model = "deepseek-test"

[providers.polystrata]
kind = "polystrata"
directory = "~/Dev/PolyStrata"
default_model = "qwen4-test"
"""


def _factory(fetch, *, text=SETTINGS, upstream_list=None):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "settings.toml"
        path.write_text(text, encoding="utf-8")
        catalog = load_providers_config(path)
    return ProviderFactory(
        catalog,
        env={"OPENCODE_API_KEY": "k"},
        probe_thinking_enabled=False,
        fetch_json=fetch,
        upstream_list=upstream_list,
    )


class DescriptorMetadataTests(unittest.TestCase):
    def test_descriptor_exposes_optional_metadata_additively(self):
        plain = ModelDescriptor(
            id="m", name="m", capabilities=CapabilitiesSpec(),
            thinking=ThinkingSpec(), local=False,
        ).as_dict()
        self.assertIsNone(plain["size_bytes"])
        self.assertIsNone(plain["parameters"])
        self.assertIsNone(plain["quantization"])
        for key in ("id", "name", "label", "capabilities", "thinking"):
            self.assertIn(key, plain)

        rich = ModelDescriptor(
            id="m", name="m", capabilities=CapabilitiesSpec(context_window=131072),
            thinking=ThinkingSpec(), local=True,
            size_bytes=24166853011, parameters="39.8B", quantization="Q4_K_M",
        ).as_dict()
        self.assertEqual(rich["size_bytes"], 24166853011)
        self.assertEqual(rich["parameters"], "39.8B")
        self.assertEqual(rich["quantization"], "Q4_K_M")
        self.assertEqual(rich["capabilities"]["context_window"], 131072)


class OllamaMetadataTests(unittest.TestCase):
    def test_tags_metadata_without_show_probe(self):
        calls = []

        def fetch(url, **kwargs):
            calls.append(url)
            if url.endswith("/api/tags"):
                return {"models": [{
                    "name": "flint-1.1:latest", "size": 24166853011,
                    "details": {
                        "parameter_size": "39.8B",
                        "quantization_level": "Q4_K_M",
                        "context_length": 262144,
                    },
                    "capabilities": ["completion", "tools", "thinking"],
                }]}
            raise AssertionError(f"unexpected probe: {url}")

        model = _factory(fetch).list_models("ollama")[0]
        self.assertEqual(model.size_bytes, 24166853011)
        self.assertEqual(model.parameters, "39.8B")
        self.assertEqual(model.quantization, "Q4_K_M")
        self.assertEqual(model.capabilities.context_window, 262144)
        self.assertEqual(len(calls), 1)

    def test_show_fallback_fills_missing_metadata(self):
        def fetch(url, **kwargs):
            if url.endswith("/api/tags"):
                return {"models": [{
                    "name": "qwen3:8b",
                    "capabilities": ["completion", "tools"],
                }]}
            if url.endswith("/api/show"):
                self.assertEqual(kwargs.get("data"), {"model": "qwen3:8b"})
                return {
                    "details": {
                        "parameter_size": "8.2B",
                        "quantization_level": "Q4_K_M",
                    },
                    "model_info": {"qwen3.context_length": 131072},
                    "parameters": "num_ctx 32768\n",
                }
            return None

        model = _factory(fetch).list_models("ollama")[0]
        self.assertIsNone(model.size_bytes)
        self.assertEqual(model.parameters, "8.2B")
        self.assertEqual(model.quantization, "Q4_K_M")
        self.assertEqual(model.capabilities.context_window, 32768)

    def test_configured_context_stays_priority_over_tags(self):
        text = SETTINGS.replace(
            "[providers.ollama]\nkind = \"ollama-native\"\ndefault_model = \"qwen3:8b\"",
            "[providers.ollama]\nkind = \"ollama-native\"\ndefault_model = \"qwen3:8b\"\n"
            "[providers.ollama.capabilities]\ncontext_window = 16384",
        )
        def fetch(url, **kwargs):
            if url.endswith("/api/tags"):
                return {"models": [{
                    "name": "qwen3:8b", "size": 1024,
                    "details": {"parameter_size": "8B", "quantization_level": "Q4",
                                "context_length": 262144},
                    "capabilities": ["completion", "tools"],
                }]}
            raise AssertionError(f"unexpected probe: {url}")

        model = _factory(fetch, text=text).list_models("ollama")[0]
        self.assertEqual(model.capabilities.context_window, 16384)


class PolystrataMetadataTests(unittest.TestCase):
    def _write_profile(self, folder: Path, *, display_name="Qwen4 Test",
                       args=None, vision=False):
        profile = folder / "strata-model.json"
        payload = {
            "display_name": display_name,
            "model_name": "qwen4-test",
            "args": args if args is not None else ["--model", "m.gguf", "--max-context", "262144"],
            "vision": {"mmproj": str(folder / "missing.gguf")} if vision else {},
        }
        profile.write_text(json.dumps(payload), encoding="utf-8")
        return profile

    def test_inventory_reads_context_tokens_and_profile_label(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            profile = self._write_profile(root)
            upstream = lambda directory: [{
                "name": "qwen4-test", "component_status": "present",
                "source_config": str(profile), "context_tokens": 65536,
            }]
            factory = _factory(lambda url, **kw: None, upstream_list=upstream)
            model = factory.list_models("polystrata")[0]
        self.assertEqual(model.label, "Qwen4 Test")
        self.assertEqual(model.capabilities.context_window, 65536)
        self.assertIsNone(model.size_bytes)
        self.assertIsNone(model.parameters)
        self.assertIsNone(model.quantization)

    def test_profile_max_context_is_fallback_and_config_wins(self):
        text = SETTINGS.replace(
            "[providers.polystrata]\nkind = \"polystrata\"\ndirectory = \"~/Dev/PolyStrata\"\ndefault_model = \"qwen4-test\"",
            "[providers.polystrata]\nkind = \"polystrata\"\ndirectory = \"~/Dev/PolyStrata\"\n"
            "default_model = \"qwen4-test\"\n[providers.polystrata.capabilities]\ncontext_window = 8192",
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            profile = self._write_profile(root, args=["--max-context=262144"])
            upstream = lambda directory: [{
                "name": "qwen4-test", "component_status": "present",
                "source_config": str(profile),
            }]
            configured = _factory(lambda url, **kw: None, text=text, upstream_list=upstream).list_models("polystrata")[0]
            unconfigured = _factory(lambda url, **kw: None, upstream_list=upstream).list_models("polystrata")[0]
        self.assertEqual(configured.capabilities.context_window, 8192)
        self.assertEqual(unconfigured.capabilities.context_window, 262144)


class OpencodeMetadataTests(unittest.TestCase):
    def test_console_fallback_key_opencode_and_limit_context(self):
        catalogue = {"opencode": {"models": {
            "m1": {
                "id": "m1", "name": "Model One", "type": "chat",
                "api": {"chat-completions": {}},
                "capabilities": {"tools": {"supported": True}},
                "limit": {"context": 200000, "output": 32000},
            },
        }}}
        fetch = lambda url, **kw: catalogue if "console" in url else None
        factory = _factory(fetch)
        model = factory.list_models("opencode-go")[0]
        self.assertEqual(model.id, "m1")
        self.assertEqual(model.name, "Model One")
        self.assertEqual(model.label, "Model One")
        self.assertEqual(model.capabilities.context_window, 200000)
        capacity = factory.resolve_context_capacity("opencode-go", "m1")
        self.assertEqual(capacity["window"], 200000)

    def test_v1_models_fallback_parses_go_metadata(self):
        def fetch(url, **kwargs):
            if "console" in url:
                return None
            if url.endswith("/models"):
                return {"data": [{
                    "id": "deepseek-test", "name": "DeepSeek Test",
                    "type": "chat", "api": {"chat-completions": {}},
                    "capabilities": {
                        "tools": {"supported": True},
                        "vision": {"supported": True},
                    },
                    "modalities": {"input": ["text", "image/png"]},
                    "limit": {"context": 1000000},
                }]}
            return None

        model = _factory(fetch).list_models("opencode-go")[0]
        self.assertEqual(model.id, "deepseek-test")
        self.assertEqual(model.name, "DeepSeek Test")
        self.assertEqual(model.capabilities.context_window, 1000000)
        self.assertTrue(model.capabilities.vision)
        self.assertTrue(model.eligible_agent)


if __name__ == "__main__":
    unittest.main()
