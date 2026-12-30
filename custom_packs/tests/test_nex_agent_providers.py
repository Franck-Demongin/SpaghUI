"""T01 tests: nexAgent provider core (stdlib, no network, no GPU)."""
import io
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import providers as P  # noqa: E402


def _write_settings(folder: Path, text: str) -> Path:
    path = folder / "settings.toml"
    path.write_text(text, encoding="utf-8")
    return path


BASE_TOML = """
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
parallel = 2

[providers."local-openai"]
kind = "openai-chat"
base_url = "http://127.0.0.1:9000/v1"
default_model = "local-model"
"""


class ProviderConfigTests(unittest.TestCase):
    def test_load_all_kinds_and_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _write_settings(Path(folder), BASE_TOML)
            catalog = P.load_providers_config(path)
        self.assertEqual(catalog.default, "ollama")
        ollama = catalog.get("ollama")
        self.assertEqual(ollama.lifecycle, "external")
        self.assertEqual(ollama.base_url, "http://127.0.0.1:11434/v1")
        self.assertTrue(ollama.local)
        self.assertEqual(ollama.capabilities.thinking.request_param, "think")
        poly = catalog.get("polystrata")
        self.assertEqual(poly.lifecycle, "managed")
        self.assertEqual(poly.parallel, 2)
        self.assertEqual(poly.capabilities.thinking.default, "high")
        self.assertEqual(poly.capabilities.thinking.request_param, "reasoning_effort")
        opencode = catalog.get("opencode-go")
        self.assertEqual(opencode.lifecycle, "remote")
        self.assertFalse(opencode.local)
        self.assertEqual(opencode.session_header, "x-opencode-session")
        openai = catalog.get("local-openai")
        self.assertEqual(openai.lifecycle, "remote")
        self.assertTrue(openai.check_models)

    def test_fail_fast_errors(self):
        cases = [
            ('[providers]\ndefault="a"\n[providers.a]\nkind="ollama-native"\nunknown=1\n', "inconnue"),
            ('[providers.a]\nbase_url="http://x/v1"\n', "kind"),
            ('[providers.a]\nkind="unknown"\n', "kind"),
            ('[providers.a]\nkind="openai-chat"\n', "base_url"),
            ('[providers.a]\nkind="ollama-native"\nlifecycle="managed"\ndirectory="/tmp"\nparallel=2\n', "parallel"),
            ('[providers.a]\nkind="openai-chat"\nbase_url="http://x/v1"\nlifecycle="external"\ndirectory="/tmp"\n', "managed"),
            ('[providers]\ndefault="missing"\n[providers.a]\nkind="ollama-native"\n', "inconnu"),
            ('[providers.a]\nkind="ollama-native"\n[providers.a.capabilities]\ntools=false\n', "essentielle"),
        ]
        for text, needle in cases:
            with tempfile.TemporaryDirectory() as folder:
                path = _write_settings(Path(folder), text)
                with self.assertRaises(P.ProviderConfigError) as ctx:
                    P.load_providers_config(path)
            self.assertIn(needle, str(ctx.exception), text)

    def test_missing_file_mentions_example(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(P.ProviderConfigError) as ctx:
                P.load_providers_config(Path(folder) / "absent.toml")
        self.assertIn("settings absent", str(ctx.exception))
        self.assertIn("[providers]", str(ctx.exception))

    def test_model_override_and_local_resolution(self):
        text = BASE_TOML + """
[providers.ollama.models."qwen3:8b".capabilities]
seed = false

[providers.ollama.models."qwen3:8b".capabilities.thinking]
supported = true
values = ["low", "high"]
default = "high"
request_param = "reasoning_effort"
response_field = "reasoning_content"

[providers."local-openai".models."cloud-model"]
local = false
"""
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), text))
        ollama = catalog.get("ollama")
        caps = P.resolve_capabilities(ollama, "qwen3:8b")
        self.assertFalse(caps.seed)
        self.assertEqual(caps.thinking.values, ("low", "high"))
        self.assertTrue(P.resolve_local(ollama, "qwen3:8b"))
        openai = catalog.get("local-openai")
        self.assertFalse(P.resolve_local(openai, "cloud-model"))
        self.assertFalse(P.resolve_local(openai, "other-cloud"))
        self.assertTrue(P.resolve_local(openai, "other"))


class ThinkingTests(unittest.TestCase):
    def test_payload_dialects(self):
        boolean = P.ThinkingSpec(True, ("off", "on"), request_param="think")
        self.assertEqual(P.thinking_payload(boolean, "off"), ("think", False))
        self.assertEqual(P.thinking_payload(boolean, "on"), ("think", True))
        levels = P.ThinkingSpec(True, ("off", "low", "high"), default="high", request_param="reasoning_effort")
        self.assertEqual(P.thinking_payload(levels, "off"), ("reasoning_effort", "none"))
        self.assertEqual(P.thinking_payload(levels, "high"), ("reasoning_effort", "high"))
        self.assertEqual(P.thinking_payload(levels, "low"), ("reasoning_effort", "low"))
        toggle = P.ThinkingSpec(True, ("off", "on"), request_param="thinking")
        self.assertEqual(P.thinking_payload(toggle, "off"), ("thinking", {"type": "disabled"}))
        with self.assertRaises(P.ProviderConfigError):
            P.thinking_payload(levels, "max")
        with self.assertRaises(P.ProviderConfigError):
            P.thinking_payload(levels, "bogus")

    def test_default_thinking_degraded_not_crashing(self):
        levels = P.ThinkingSpec(True, ("off", "low"), default="low", request_param="reasoning_effort")
        decision = P.resolve_thinking_application(
            levels, default_thinking="high", is_default_model=True
        )
        self.assertTrue(decision.degraded)
        self.assertEqual(decision.applied, "low")

    def test_probes_payloads(self):
        spec = P.ProviderSpec(
            provider_id="ollama", base_url="http://127.0.0.1:11434/v1",
            lifecycle="external", kind="ollama-native",
        )
        fetch = mock.Mock(return_value={"capabilities": ["completion", "tools", "thinking"]})
        spec_thinking = P.probe_thinking(spec, "qwen3:v", fetch=fetch)
        self.assertTrue(spec_thinking.supported)
        self.assertEqual(spec_thinking.values, ("off", "on"))
        poly = P.ProviderSpec(
            provider_id="poly", base_url="http://127.0.0.1:8080/v1",
            lifecycle="managed", kind="polystrata",
        )
        fetch = mock.Mock(return_value={"reasoning_effort": {
            "supported_efforts": ["high", "off", "low"], "default_effort": "high"}})
        poly_thinking = P.probe_thinking(poly, "model", fetch=fetch)
        self.assertEqual(poly_thinking.values, ("off", "low", "high"))
        self.assertEqual(poly_thinking.default, "high")


class EnvAndSettingsPathTests(unittest.TestCase):
    def _write(self, path: Path, text: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_env_precedence_chain_including_ai_studio(self):
        from custom_packs.nex.nex_agent.providers import env as env_module
        import os as _os

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            project = root / "project"
            xdg = root / "xdg"
            explicit = root / "explicit.env"
            custom_settings = root / "custom" / "settings.toml"
            custom_settings.parent.mkdir(parents=True)
            custom_settings.write_text("", encoding="utf-8")
            self._write(xdg / "ai-studio" / ".env", "KEY=ai\nAI_ONLY=1\n")
            self._write(custom_settings.parent / ".env", "KEY=sibling\nSIBLING_ONLY=1\n")
            self._write(project / "data" / "nex_agent" / ".env", "KEY=data\nDATA_ONLY=1\n")
            self._write(project / ".env", "KEY=project\nPROJ_ONLY=1\n")
            self._write(explicit, "KEY=explicit\nEXP_ONLY=1\n")
            base_env = {"HOME": str(root), "XDG_CONFIG_HOME": str(xdg)}

            def load(extra):
                with mock.patch.object(env_module, "PROJECT_ROOT", project), \
                        mock.patch.dict(_os.environ, {**base_env, **extra}, clear=True):
                    return env_module.load_env()

            merged = load({"NEX_AGENT_ENV_FILE": str(explicit),
                           "NEX_AGENT_SETTINGS": str(custom_settings)})
            self.assertEqual(merged["KEY"], "explicit")
            for key in ("AI_ONLY", "SIBLING_ONLY", "DATA_ONLY", "PROJ_ONLY", "EXP_ONLY"):
                self.assertEqual(merged[key], "1")
            merged = load({"NEX_AGENT_SETTINGS": str(custom_settings)})
            self.assertEqual(merged["KEY"], "project")
            self.assertEqual(merged["SIBLING_ONLY"], "1")
            (project / ".env").unlink()
            self.assertEqual(load({"NEX_AGENT_SETTINGS": str(custom_settings)})["KEY"], "data")
            (project / "data" / "nex_agent" / ".env").unlink()
            self.assertEqual(load({"NEX_AGENT_SETTINGS": str(custom_settings)})["KEY"], "sibling")
            (custom_settings.parent / ".env").unlink()
            self.assertEqual(load({})["KEY"], "ai")
            merged = load({"KEY": "process", "NEX_AGENT_ENV_FILE": str(explicit)})
            self.assertEqual(merged["KEY"], "process")

    def test_ai_studio_env_file_variable_used_as_explicit_fallback(self):
        from custom_packs.nex.nex_agent.providers import env as env_module
        import os as _os

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            explicit = root / "studio.env"
            self._write(explicit, "KEY=studio\n")
            with mock.patch.object(env_module, "PROJECT_ROOT", root / "project"), \
                    mock.patch.dict(_os.environ, {"HOME": str(root), "XDG_CONFIG_HOME": str(root / "xdg"),
                                                  "AI_STUDIO_ENV_FILE": str(explicit)}, clear=True):
                self.assertEqual(env_module.load_env()["KEY"], "studio")

    def test_default_settings_path_fallbacks(self):
        from custom_packs.nex.nex_agent.providers import config as config_module
        import os as _os

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            project = root / "project"
            xdg = root / "xdg"
            ai_settings = xdg / "ai-studio" / "settings.toml"
            self._write(ai_settings, "[providers]\n[providers.a]\nkind=\"ollama-native\"\n")
            with mock.patch.object(config_module, "PROJECT_ROOT", project), \
                    mock.patch.dict(_os.environ, {"HOME": str(root), "XDG_CONFIG_HOME": str(xdg)}, clear=True):
                self.assertEqual(config_module.default_settings_path(), ai_settings)
                local = project / "data" / "nex_agent" / "settings.toml"
                self._write(local, "")
                self.assertEqual(config_module.default_settings_path(), local)
                override = root / "override.toml"
                with mock.patch.dict(_os.environ, {"HOME": str(root), "XDG_CONFIG_HOME": str(xdg),
                                                   "NEX_AGENT_SETTINGS": str(override)}, clear=True):
                    self.assertEqual(config_module.default_settings_path(), override)


class EndpointUrlTests(unittest.TestCase):
    def test_chat_url_keeps_v1_and_complete_urls(self):
        from custom_packs.nex.nex_agent.providers.http import chat_url, models_url

        self.assertEqual(
            chat_url("https://opencode.ai/inference/go/openai/v1"),
            "https://opencode.ai/inference/go/openai/v1/chat/completions",
        )
        self.assertEqual(
            chat_url("http://127.0.0.1:8080/v1"),
            "http://127.0.0.1:8080/v1/chat/completions",
        )
        self.assertEqual(
            chat_url("http://127.0.0.1:8080/v1/chat/completions"),
            "http://127.0.0.1:8080/v1/chat/completions",
        )
        self.assertEqual(models_url("http://127.0.0.1:8080/v1"), "http://127.0.0.1:8080/v1/models")
        self.assertEqual(models_url("https://x.test/v1/chat/completions"), "https://x.test/v1/models")

    def test_session_urls_per_kind(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        factory = P.ProviderFactory(
            catalog, env={"OPENCODE_API_KEY": "k"}, probe_thinking_enabled=False,
        )
        opencode = factory.build_session("a", provider="opencode-go")
        self.assertEqual(opencode.url, "https://opencode.ai/inference/go/openai/v1/chat/completions")
        poly = factory.build_session("b", provider="polystrata")
        self.assertEqual(poly.url, "http://127.0.0.1:8080/v1/chat/completions")
        ollama = factory.build_session("c", provider="ollama")
        self.assertEqual(ollama.url, "http://127.0.0.1:11434/v1/chat/completions")
        local = factory.build_session("d", provider="local-openai")
        self.assertEqual(local.url, "http://127.0.0.1:9000/v1/chat/completions")


class ChatStatsTests(unittest.TestCase):
    def test_generation_timing_and_estimated_tokens(self):
        stats = P.ChatStats(prompt_tokens=10, completion_tokens=20, ttft_s=1.0, total_s=5.0)
        self.assertFalse(stats.completion_estimated)
        self.assertAlmostEqual(stats.generation_s, 4.0)
        self.assertAlmostEqual(stats.completion_tokens_per_s, 5.0)
        no_ttft = P.ChatStats(prompt_tokens=10, completion_tokens=20, total_s=4.0)
        self.assertAlmostEqual(no_ttft.generation_s, 4.0)
        self.assertAlmostEqual(no_ttft.completion_tokens_per_s, 5.0)
        estimated = P.ChatStats(completion_tokens=3, total_s=2.0, completion_estimated=True)
        self.assertTrue(estimated.completion_estimated)
        import math
        self.assertTrue(math.isnan(P.ChatStats(completion_tokens=3, total_s=None).completion_tokens_per_s))
        self.assertTrue(math.isnan(P.ChatStats(total_s=2.0).completion_tokens_per_s))


class VisionCapabilityTests(unittest.TestCase):
    def test_vision_config_default_false_and_override(self):
        text = BASE_TOML + """
[providers."local-openai".capabilities]
vision = true

[providers.ollama.models."qwen3:8b".capabilities]
vision = true
"""
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), text))
        self.assertFalse(P.CapabilitiesSpec().vision)
        self.assertTrue(catalog.get("local-openai").capabilities.vision)
        self.assertTrue(P.resolve_capabilities(catalog.get("ollama"), "qwen3:8b").vision)
        self.assertFalse(P.resolve_capabilities(catalog.get("ollama"), "other").vision)
        descriptor = P.ModelDescriptor(
            id="x", name="x", capabilities=P.CapabilitiesSpec(vision=True),
            thinking=P.ThinkingSpec(), local=False,
        )
        self.assertTrue(descriptor.as_dict()["capabilities"]["vision"])

    def test_ollama_inventory_and_probe_vision(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        fetch = mock.Mock(return_value={"models": [
            {"name": "qwen3:8b", "capabilities": ["completion", "tools", "vision"]},
            {"name": "plain:1", "capabilities": ["completion", "tools"]},
        ]})
        factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
        models = {m.id: m for m in factory.list_models("ollama")}
        self.assertTrue(models["qwen3:8b"].capabilities.vision)
        self.assertFalse(models["plain:1"].capabilities.vision)
        self.assertTrue(factory.vision_capable("ollama", "qwen3:8b"))
        self.assertFalse(factory.vision_capable("ollama", "plain:1"))

    def test_polystrata_probe_props_and_health_and_profile_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        def fetch(url, **kwargs):
            if url.endswith("/props"):
                return {"modalities": {"vision": True}}
            return None
        factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
        self.assertTrue(factory.vision_capable("polystrata", "qwen4-test"))
        def fetch_false(url, **kwargs):
            if url.endswith("/props"):
                return {"modalities": {"vision": False}}
            return None
        factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch_false)
        self.assertFalse(factory.vision_capable("polystrata", "qwen4-test"))
        def fetch_health(url, **kwargs):
            if url.endswith("/health"):
                return {"images": True}
            return None
        factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch_health)
        self.assertTrue(factory.vision_capable("polystrata", "qwen4-test"))
        # Offline managed profile fallback: vision section with an existing mmproj.
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            exe = base / "strata-vision"
            exe.write_bytes(b"x")
            mmproj = base / "mmproj.gguf"
            mmproj.write_bytes(b"x")
            profile = base / "strata-model.json"
            profile.write_text(__import__("json").dumps({"vision": {"exe": str(exe), "mmproj": str(mmproj)}}), encoding="utf-8")
            factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=lambda *a, **k: None)
            with mock.patch("custom_packs.nex.nex_agent.providers.resources.select_upstream_model", return_value=profile):
                self.assertTrue(factory.vision_capable("polystrata", "qwen4-test"))

    def test_opencode_catalogue_vision_and_explicit_openai(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML + """
[providers."local-openai".capabilities]
vision = true
"""))
        catalogue = {"opencode-go": {"models": {
            "deepseek-test": {
                "id": "deepseek-test", "name": "DeepSeek Test", "type": "chat",
                "api": {"chat-completions": {}},
                "capabilities": {"tools": {"supported": True}, "vision": {"supported": True}},
            },
            "modalities-vision": {
                "id": "modalities-vision", "name": "Modalities Vision", "type": "chat",
                "api": {"chat-completions": {}},
                "capabilities": {"tools": {"supported": True}},
                "modalities": {"input": ["text", "image/png", "image/jpeg"], "output": ["text"]},
            },
            "modalities-text": {
                "id": "modalities-text", "name": "Modalities Text", "type": "chat",
                "api": {"chat-completions": {}},
                "capabilities": {"tools": {"supported": True}},
                "modalities": {"input": ["text"], "output": ["text"]},
            },
        }}}
        fetch = mock.Mock(return_value=catalogue)
        factory = P.ProviderFactory(
            catalog, env={"OPENCODE_API_KEY": "k"}, probe_thinking_enabled=False, fetch_json=fetch,
        )
        models = {m.id: m for m in factory.list_models("opencode-go")}
        self.assertTrue(models["deepseek-test"].capabilities.vision)
        self.assertTrue(models["modalities-vision"].capabilities.vision)
        self.assertFalse(models["modalities-text"].capabilities.vision)
        self.assertTrue(factory.vision_capable("opencode-go", "deepseek-test"))
        self.assertTrue(factory.vision_capable("opencode-go", "modalities-vision"))
        self.assertFalse(factory.vision_capable("opencode-go", "modalities-text"))
        self.assertTrue(factory.vision_capable("local-openai", "local-model"))


class FactoryTests(unittest.TestCase):
    def _catalog(self, text=BASE_TOML):
        with tempfile.TemporaryDirectory() as folder:
            return P.load_providers_config(_write_settings(Path(folder), text))

    def test_resolution_order_and_keys(self):
        catalog = self._catalog()
        factory = P.ProviderFactory(
            catalog, default_model="factory-default",
            env={"OPENCODE_API_KEY": "secret-key"}, probe_thinking_enabled=False,
        )
        self.assertEqual(factory.resolve(provider=None, model=None), ("ollama", "qwen3:8b"))
        self.assertEqual(factory.resolve(provider="ollama", model="m2"), ("ollama", "m2"))
        self.assertTrue(factory.token_present("opencode-go"))
        self.assertFalse(factory.token_present("polystrata"))
        missing = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
        with self.assertRaises(P.ProviderConfigError) as ctx:
            missing._token_for(catalog.get("opencode-go"))
        self.assertIn("OPENCODE_API_KEY", str(ctx.exception))
        self.assertNotIn("secret-key", str(ctx.exception))

    def test_build_session_headers_and_degradations(self):
        catalog = self._catalog()
        factory = P.ProviderFactory(
            catalog, env={"OPENCODE_API_KEY": "k"}, probe_thinking_enabled=False,
        )
        session = factory.build_session(
            "agent", provider="opencode-go", temperature=0.7, seed=42,
            max_history=5,
        )
        self.assertEqual(session.model, "deepseek-test")
        self.assertIsNone(session.temperature)
        self.assertIsNone(session.seed)
        self.assertIn("x-opencode-session", session.extra_headers)
        other = factory.build_session("agent2", provider="opencode-go")
        self.assertNotEqual(
            session.extra_headers["x-opencode-session"],
            other.extra_headers["x-opencode-session"],
        )
        caps = {item.capability for item in factory.degradations()}
        self.assertIn("temperature", caps)
        self.assertIn("seed", caps)
        self.assertIn("thinking", caps)

    def test_thinking_applied_per_dialect(self):
        catalog = self._catalog()
        factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
        session = factory.build_session("a", provider="ollama", thinking="off")
        self.assertIs(session.think, False)
        self.assertEqual(session.thinking, "off")
        session = factory.build_session("b", provider="ollama", thinking="on")
        self.assertIs(session.think, True)

    def test_concurrency_limit_priority(self):
        catalog = self._catalog()
        factory = P.ProviderFactory(
            catalog, env={}, probe_thinking_enabled=False,
            capacity_probe=lambda url: 4,
        )
        self.assertEqual(factory.concurrency_limit("ollama"), 1)
        self.assertEqual(factory.concurrency_limit("polystrata"), 4)
        self.assertEqual(factory.concurrency_limit("local-openai"), 1)


class InventoryTests(unittest.TestCase):
    def _factory(self, catalog, **kwargs):
        return P.ProviderFactory(
            catalog, env={"OPENCODE_API_KEY": "k"}, probe_thinking_enabled=False, **kwargs
        )

    def test_ollama_inventory_filters_non_tool_models(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        fetch = mock.Mock(return_value={"models": [
            {"name": "qwen3:8b", "capabilities": ["completion", "tools", "thinking"]},
            {"name": "embed:1", "capabilities": ["embedding"]},
        ]})
        factory = self._factory(catalog, fetch_json=fetch)
        models = factory.list_models("ollama")
        self.assertEqual([m.id for m in models], ["qwen3:8b"])
        self.assertTrue(models[0].capabilities.thinking.supported)
        self.assertTrue(models[0].eligible_agent)

    def test_openai_inventory_with_config_caps(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        fetch = mock.Mock(return_value={"data": [{"id": "local-model"}]})
        factory = self._factory(catalog, fetch_json=fetch)
        models = factory.list_models("local-openai")
        self.assertEqual([m.id for m in models], ["local-model"])
        self.assertTrue(models[0].eligible_agent)

    def test_opencode_catalogue_filters_non_tool_entries(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        catalogue = {
            "opencode-go": {"models": {
                "deepseek-test": {
                    "id": "deepseek-test", "name": "DeepSeek Test", "type": "chat",
                    "api": {"chat-completions": {}},
                    "capabilities": {
                        "tools": {"supported": True},
                        "temperature": False,
                        "reasoning": {"supported": True, "effort": ["low", "high"],
                                      "default": {"value": "low"}, "toggle": False},
                    },
                },
                "no-tools": {
                    "id": "no-tools", "type": "chat",
                    "api": {"chat-completions": {}},
                    "capabilities": {"tools": {"supported": False}},
                },
                "embed": {"id": "embed", "type": "embedding"},
            }}
        }
        fetch = mock.Mock(return_value=catalogue)
        factory = self._factory(catalog, fetch_json=fetch)
        models = factory.list_models("opencode-go")
        self.assertEqual([m.id for m in models], ["deepseek-test"])
        self.assertEqual(models[0].thinking.values, ("low", "high"))
        self.assertEqual(models[0].thinking.default, "low")

    def test_polystrata_directory_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        upstream = mock.Mock(return_value=[
            {"name": "qwen4-test", "component_status": "present"},
            {"name": "missing", "component_status": "missing"},
        ])
        factory = self._factory(catalog, upstream_list=upstream)
        models = factory.list_models("polystrata")
        self.assertEqual([m.id for m in models], ["qwen4-test"])
        upstream.assert_called_once_with("~/Dev/PolyStrata")


class StreamTests(unittest.TestCase):
    def _session(self, provider="ollama"):
        catalog = None
        with tempfile.TemporaryDirectory() as folder:
            catalog = P.load_providers_config(_write_settings(Path(folder), BASE_TOML))
        factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
        return factory, factory.build_session("t", provider=provider)

    def test_ollama_native_stream_events_and_history(self):
        factory, _ = self._session("ollama")
        session = factory.build_session("t", provider="ollama", thinking="off")
        lines = [
            {"message": {"thinking": "hmm", "content": ""}},
            {"message": {"content": "Bonjour"}},
            {"message": {"content": " !"}, "done": True,
             "prompt_eval_count": 10, "eval_count": 3, "done_reason": "stop"},
        ]
        body = io.BytesIO(b"\n".join(__import__("json").dumps(x).encode() for x in lines) + b"\n")
        payloads = []
        with mock.patch("urllib.request.urlopen", return_value=body) as send:
            events = list(factory.stream_fn("ollama")(session, "Salut"))
            payloads.append(send.call_args.args[0])
        self.assertEqual([(e.phase, e.text) for e in events], [
            ("reasoning", "hmm"), ("content", "Bonjour"), ("content", " !")])
        self.assertEqual(session.history[-1].content, "Bonjour !")
        self.assertEqual(session.last_reasoning, "hmm")
        self.assertEqual(session.last_stats.prompt_tokens, 10)
        self.assertEqual(session.last_stats.completion_tokens, 3)
        self.assertFalse(session.last_stats.completion_estimated)
        self.assertGreater(session.last_stats.completion_tokens_per_s, 0)
        native = __import__("json").loads(payloads[0].data.decode())
        self.assertEqual(native["messages"][-1], {"role": "user", "content": "Salut"})
        self.assertIs(native["think"], False)

    def test_openai_sse_stream_events_tool_calls(self):
        import json
        factory, session = self._session("local-openai")
        chunks = [
            {"choices": [{"delta": {"reasoning_content": "plan"}}]},
            {"choices": [{"delta": {"content": "Hello"}}]},
            {"choices": [{"delta": {"tool_calls": [
                {"index": 0, "id": "call_1", "function": {"name": "run", "arguments": "{\"a\":"}}]}}]},
            {"choices": [{"delta": {"tool_calls": [
                {"index": 0, "function": {"arguments": "1}"}}]}}]},
            {"choices": [{"delta": {}, "finish_reason": "tool_calls"}],
             "usage": {"prompt_tokens": 5, "completion_tokens": 2}},
        ]
        body = io.BytesIO(
            b"".join(b"data: " + json.dumps(c).encode() + b"\n\n" for c in chunks + [])
            + b"data: [DONE]\n\n"
        )

        @contextmanager
        def fake_post_stream(url, payload, **kwargs):
            fake_post_stream.payload = payload
            yield body

        with mock.patch.object(P.client, "post_stream", fake_post_stream):
            events = list(factory.stream_fn("local-openai")(session, "Go"))
        phases = [e.phase for e in events]
        self.assertEqual(phases, ["reasoning", "content", "tool_call", "tool_call"])
        self.assertEqual([e.text for e in events if e.phase == "tool_call"], ['{"a":', "1}"])
        self.assertEqual(session.history[-1].tool_calls[0]["function"]["name"], "run")
        self.assertEqual(session.history[-1].tool_calls[0]["function"]["arguments"], '{"a":1}')
        self.assertEqual(session.last_finish_reason, "tool_calls")
        self.assertEqual(session.last_stats.completion_tokens, 2)
        self.assertFalse(session.last_stats.completion_estimated)
        self.assertIsNotNone(session.last_stats.generation_s)
        self.assertGreater(session.last_stats.completion_tokens_per_s, 0)
        self.assertLessEqual(session.last_stats.generation_s, session.last_stats.total_s)

    def test_openai_sse_tool_call_name_in_empty_arguments_chunk(self):
        import json
        factory, session = self._session("local-openai")
        chunks = [
            {"choices": [{"delta": {"tool_calls": [
                {"index": 0, "id": "call_1", "type": "function",
                 "function": {"name": "get_weather", "arguments": ""}}]}}]},
            {"choices": [{"delta": {"tool_calls": [
                {"index": 0, "function": {"arguments": "{\"city\":"}}]}}]},
            {"choices": [{"delta": {"tool_calls": [
                {"index": 0, "function": {"arguments": "\"Paris\"}"}}]}}]},
            {"choices": [{"delta": {}, "finish_reason": "tool_calls"}],
             "usage": {"prompt_tokens": 11, "completion_tokens": 4}},
        ]
        body = io.BytesIO(
            b"".join(b"data: " + json.dumps(c).encode() + b"\n\n" for c in chunks)
            + b"data: [DONE]\n\n"
        )

        @contextmanager
        def fake_post_stream(url, payload, **kwargs):
            yield body

        with mock.patch.object(P.client, "post_stream", fake_post_stream):
            events = list(factory.stream_fn("local-openai")(session, "Go"))
        tool_events = [e for e in events if e.phase == "tool_call"]
        self.assertEqual(
            [(e.name, e.text) for e in tool_events],
            [("get_weather", ""), ("", '{"city":'), ("", '"Paris"}')],
        )
        self.assertEqual(session.last_tool_calls, [{
            "id": "call_1", "type": "function",
            "function": {"name": "get_weather", "arguments": '{"city":"Paris"}'},
        }])
        self.assertEqual(session.last_finish_reason, "tool_calls")

    def test_openai_sse_without_usage_estimates_completion(self):
        import json
        factory, session = self._session("local-openai")
        chunks = [
            {"choices": [{"delta": {"content": "a"}}]},
            {"choices": [{"delta": {"content": "b"}}]},
            {"choices": [{"delta": {}, "finish_reason": "stop"}]},
        ]
        body = io.BytesIO(b"".join(b"data: " + json.dumps(c).encode() + b"\n\n" for c in chunks)
                          + b"data: [DONE]\n\n")

        @contextmanager
        def fake_post_stream(url, payload, **kwargs):
            yield body

        with mock.patch.object(P.client, "post_stream", fake_post_stream):
            list(factory.stream_fn("local-openai")(session, "Go"))
        self.assertEqual(session.last_stats.completion_tokens, 2)
        self.assertTrue(session.last_stats.completion_estimated)
        self.assertIsNone(session.last_stats.prompt_tokens)

    def test_unsupported_thinking_value_fails_explicitly(self):
        factory, _ = self._session("ollama")
        with self.assertRaises(P.ProviderConfigError):
            factory.build_session("x", provider="ollama", thinking="xhigh")


if __name__ == "__main__":
    unittest.main()
