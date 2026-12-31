"""PRD-023 T03: context window capacity config, probes and resolution."""
from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import context as context_usage  # noqa: E402
from custom_packs.nex.nex_agent import providers as P  # noqa: E402
from custom_packs.nex.nex_agent.providers import context_window as cw  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    ChatStats,
    InventoryResult,
    ModelDescriptor,
    StreamEvent,
    ThinkingSpec,
    load_providers_config,
    resolve_capabilities,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:8081/v1"
default_model = "qwen4-stq4"

[providers.polystrata]
kind = "polystrata"
base_url = "http://127.0.0.1:8080/v1"
default_model = "qwen4-test"

[providers."local-openai"]
kind = "openai-chat"
base_url = "http://127.0.0.1:9000/v1"
default_model = "local-model"
"""


def _write(folder: Path, text: str) -> Path:
    path = folder / "settings.toml"
    path.write_text(text, encoding="utf-8")
    return path


class ContextCapacityConfigTests(unittest.TestCase):
    def test_capabilities_context_window_provider_and_model_override(self):
        text = SETTINGS.replace(
            '[providers."local-openai"]\nkind = "openai-chat"\n'
            'base_url = "http://127.0.0.1:9000/v1"\n'
            'default_model = "local-model"',
            '[providers."local-openai"]\nkind = "openai-chat"\n'
            'base_url = "http://127.0.0.1:9000/v1"\n'
            'default_model = "local-model"\n'
            '[providers."local-openai".capabilities]\ncontext_window = 65536\n'
            '[providers."local-openai".models.local-model.capabilities]\ncontext_window = 131072',
        )
        with tempfile.TemporaryDirectory() as folder:
            catalog = load_providers_config(_write(Path(folder), text))
            spec = catalog.get("local-openai")
            self.assertEqual(spec.capabilities.context_window, 65536)
            self.assertEqual(resolve_capabilities(spec, "other").context_window, 65536)
            self.assertEqual(resolve_capabilities(spec, "local-model").context_window, 131072)

    def test_invalid_context_window_rejected(self):
        for value in ("0", "-4", "true", '"big"'):
            text = SETTINGS.replace(
                '[providers."local-openai"]\nkind = "openai-chat"\n'
                'base_url = "http://127.0.0.1:9000/v1"\n'
                'default_model = "local-model"',
                '[providers."local-openai"]\nkind = "openai-chat"\n'
                'base_url = "http://127.0.0.1:9000/v1"\n'
                'default_model = "local-model"\n'
                f'[providers."local-openai".capabilities]\ncontext_window = {value}',
            )
            with self.subTest(value=value), tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(P.ProviderConfigError):
                    load_providers_config(_write(Path(folder), text))

    def test_descriptor_payload_exposes_context_window(self):
        caps = P.CapabilitiesSpec(context_window=32768)
        descriptor = ModelDescriptor(
            id="m", name="m", capabilities=caps, thinking=ThinkingSpec(),
            local=False, eligible_agent=True,
        )
        self.assertEqual(descriptor.as_dict()["capabilities"]["context_window"], 32768)


class ContextCapacityParseTests(unittest.TestCase):
    def test_build_context_capacity_priority_and_sources(self):
        self.assertEqual(cw.build_context_capacity()["window"], 32768)
        self.assertEqual(cw.build_context_capacity()["source"], "default")
        arch_only = cw.build_context_capacity(architecture_context=131072)
        self.assertEqual((arch_only["window"], arch_only["source"]), (131072, "probe"))
        provider = cw.build_context_capacity(architecture_context=131072, provider_context=32768)
        self.assertEqual((provider["window"], provider["source"]), (32768, "probe"))
        configured = cw.build_context_capacity(
            architecture_context=131072, provider_context=32768, configured_context=16384
        )
        self.assertEqual(
            (configured["window"], configured["source"], configured["architecture_context"],
             configured["provider_context"]),
            (16384, "config", 131072, 32768),
        )
        self.assertEqual(cw.build_context_capacity(architecture_context=True)["source"], "default")

    def test_ollama_show_and_ps_parsing(self):
        show = {
            "model_info": {"qwen3.context_length": 131072, "general.architecture": "qwen3"},
            "parameters": "stop [\"<|end|>\"]\nnum_ctx                        32768\n",
        }
        parsed = cw.parse_ollama_show_context(show)
        self.assertEqual(parsed, {"architecture_context": 131072, "provider_context": 32768})
        cloud = {"model_info": {".context_length": 262144}}
        self.assertEqual(cw.parse_ollama_show_context(cloud),
                         {"architecture_context": 262144, "provider_context": None})
        self.assertEqual(cw.parse_ollama_show_context(None),
                         {"architecture_context": None, "provider_context": None})
        ps = {"models": [{"name": "other", "context_length": 4096},
                         {"name": "qwen3:8b", "context_length": 16384}]}
        self.assertEqual(cw.parse_ollama_ps_context(ps, "qwen3:8b"), 16384)
        self.assertIsNone(cw.parse_ollama_ps_context(ps, "missing"))

    def test_props_health_and_models_parsing(self):
        self.assertEqual(
            cw.parse_props_context({"default_generation_settings": {"n_ctx": 262144}}),
            262144,
        )
        self.assertEqual(cw.parse_props_context({"max_model_len": 65536}), 65536)
        self.assertIsNone(cw.parse_props_context({"default_generation_settings": {"n_ctx": 0}}))
        self.assertEqual(cw.parse_health_context({"max_context": 262144}), 262144)
        models = {"data": [
            {"id": "a", "context_length": 8192},
            {"id": "b", "max_model_len": 16384},
            {"id": "c", "limit": {"context": 32768}},
            {"id": "d", "meta": {"n_ctx": 65536}},
        ]}
        self.assertEqual(cw.parse_models_entry_context(models, "a"), 8192)
        self.assertEqual(cw.parse_models_entry_context(models, "b"), 16384)
        self.assertEqual(cw.parse_models_entry_context(models, "c"), 32768)
        self.assertEqual(cw.parse_models_entry_context(models, "d"), 65536)
        self.assertIsNone(cw.parse_models_entry_context(models, "missing"))


class ContextCapacityResolutionTests(unittest.TestCase):
    def test_ollama_probe_resolves_architecture_and_provider_context(self):
        calls = []

        def fetch(url, **kwargs):
            calls.append(url)
            if url.endswith("/api/show"):
                return {
                    "model_info": {"qwen3.context_length": 131072},
                    "parameters": "num_ctx 32768\n",
                }
            if url.endswith("/api/ps"):
                return {"models": []}
            return None

        with tempfile.TemporaryDirectory() as folder:
            catalog = load_providers_config(_write(Path(folder), SETTINGS))
            factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
            capacity = factory.resolve_context_capacity("ollama", "qwen3:8b")
        self.assertEqual(capacity, {
            "window": 32768,
            "architecture_context": 131072,
            "provider_context": 32768,
            "source": "probe",
        })
        # Cached on the second call.
        self.assertEqual(factory.resolve_context_capacity("ollama", "qwen3:8b"), capacity)
        self.assertEqual(len(calls), 2)

    def test_ollama_ps_overrides_modelfile_context(self):
        def fetch(url, **kwargs):
            if url.endswith("/api/show"):
                return {"model_info": {"qwen3.context_length": 131072},
                        "parameters": "num_ctx 32768\n"}
            if url.endswith("/api/ps"):
                return {"models": [{"name": "qwen3:8b", "context_length": 16384}]}
            return None

        with tempfile.TemporaryDirectory() as folder:
            catalog = load_providers_config(_write(Path(folder), SETTINGS))
            factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
            capacity = factory.resolve_context_capacity("ollama", "qwen3:8b")
        self.assertEqual(capacity["provider_context"], 16384)
        self.assertEqual(capacity["window"], 16384)

    def test_cloud_without_num_ctx_uses_architecture(self):
        def fetch(url, **kwargs):
            if url.endswith("/api/show"):
                return {"model_info": {".context_length": 262144}}
            return None

        with tempfile.TemporaryDirectory() as folder:
            catalog = load_providers_config(_write(Path(folder), SETTINGS))
            factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
            capacity = factory.resolve_context_capacity("ollama", "qwen3:8b")
        self.assertEqual(capacity["window"], 262144)
        self.assertEqual(capacity["source"], "probe")
        self.assertIsNone(capacity["provider_context"])

    def test_basalt_uses_props_then_health(self):
        for props, health, expected in [
            ({"default_generation_settings": {"n_ctx": 262144}}, {}, 262144),
            (None, {"max_context": 131072}, 131072),
        ]:
            def fetch(url, **kwargs):
                if "/props" in url:
                    self.assertIn("model=qwen4-stq4", url)
                    return props
                if url.endswith("/health"):
                    return health
                return None
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as folder:
                catalog = load_providers_config(_write(Path(folder), SETTINGS))
                factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
                capacity = factory.resolve_context_capacity("basalt", "qwen4-stq4")
            self.assertEqual(capacity["window"], expected)
            self.assertEqual(capacity["source"], "probe")

    def test_polystrata_props_and_models_fallback(self):
        for props, models, expected in [
            ({"default_generation_settings": {"n_ctx": 65536}}, {}, 65536),
            (None, {"data": [{"id": "qwen4-test", "context_length": 49152}]}, 49152),
        ]:
            def fetch(url, **kwargs):
                if url.endswith("/props"):
                    return props
                if url.endswith("/models"):
                    return models
                return None
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as folder:
                catalog = load_providers_config(_write(Path(folder), SETTINGS))
                factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
                capacity = factory.resolve_context_capacity("polystrata", "qwen4-test")
            self.assertEqual(capacity["window"], expected)
            self.assertEqual(capacity["source"], "probe")

    def test_openai_models_context_and_unknown_default(self):
        def fetch(url, **kwargs):
            if url.endswith("/models"):
                return {"data": [{"id": "local-model", "context_length": 20000}]}
            return None

        with tempfile.TemporaryDirectory() as folder:
            catalog = load_providers_config(_write(Path(folder), SETTINGS))
            factory = P.ProviderFactory(catalog, env={}, require_api_keys=False,
                                        probe_thinking_enabled=False, fetch_json=fetch)
            capacity = factory.resolve_context_capacity("local-openai", "local-model")
        self.assertEqual((capacity["window"], capacity["source"]), (20000, "probe"))

        with tempfile.TemporaryDirectory() as folder:
            catalog = load_providers_config(_write(Path(folder), SETTINGS))
            factory = P.ProviderFactory(catalog, env={}, require_api_keys=False,
                                        probe_thinking_enabled=False, fetch_json=lambda url, **kw: None)
            capacity = factory.resolve_context_capacity("local-openai", "local-model")
        self.assertEqual(capacity, {
            "window": context_usage.DEFAULT_CONTEXT_WINDOW,
            "architecture_context": None,
            "provider_context": None,
            "source": "default",
        })

    def test_configured_context_overrides_probe(self):
        text = SETTINGS.replace(
            '[providers.ollama]\nkind = "ollama-native"\ndefault_model = "qwen3:8b"',
            '[providers.ollama]\nkind = "ollama-native"\ndefault_model = "qwen3:8b"\n'
            '[providers.ollama.capabilities]\ncontext_window = 16384',
        )

        def fetch(url, **kwargs):
            if url.endswith("/api/show"):
                return {"model_info": {"qwen3.context_length": 131072},
                        "parameters": "num_ctx 32768\n"}
            return None

        with tempfile.TemporaryDirectory() as folder:
            catalog = load_providers_config(_write(Path(folder), text))
            factory = P.ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)
            capacity = factory.resolve_context_capacity("ollama", "qwen3:8b")
        self.assertEqual(capacity["window"], 16384)
        self.assertEqual(capacity["source"], "config")
        self.assertEqual(capacity["provider_context"], 32768)


class _ContextFactory:
    """Minimal stub with a fixed context capacity."""

    def __init__(self, catalog, capacity):
        self.catalog = catalog
        self.capacity = capacity

    def token_present(self, provider_id):
        return True

    def resolve(self, *, provider=None, model=None):
        pid = provider or self.catalog.default
        spec = self.catalog.get(pid)
        return pid, (model or "").strip() or spec.default_model or ""

    def build_session(self, handle, *, provider=None, model=None, system_prompt=None,
                      max_history=20, thinking=None, max_tokens=None, tools=None, **kwargs):
        pid, mid = self.resolve(provider=provider, model=model)
        spec = self.catalog.get(pid)
        chat = ChatSession(url=spec.chat_url, model=mid, system_prompt=system_prompt,
                           max_history=max_history, thinking=thinking, max_tokens=max_tokens)
        chat.tools = list(tools or [])
        return chat

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        pass

    def resolve_context_capacity(self, provider_id, model_id):
        return dict(self.capacity)

    def stream_fn(self, provider_id):
        def run(chat_session, message, images=None):
            chat_session.last_tool_calls = []
            yield StreamEvent("content", "done")
            chat_session.last_stats = ChatStats(
                prompt_tokens=42, completion_tokens=3, total_s=0.1,
                estimated_prompt_tokens=50,
            )
        return run

    def runtime(self, provider_id):
        return _FakeRuntime()

    def stop(self):
        pass


class _FakeRuntime:
    def stop(self):
        pass


class RuntimeCapacityTests(unittest.TestCase):
    def test_turn_context_is_resolved_and_persisted(self):
        capacity = {"window": 16384, "architecture_context": 131072,
                    "provider_context": 32768, "source": "probe"}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = _write(root, SETTINGS)
            catalog = load_providers_config(path)
            factory = _ContextFactory(catalog, capacity)
            store = SessionStore(root / "sessions")
            rt = AgentRuntime(store, project_root=root, env={},
                              settings_path_fn=lambda: path)
            rt.factory = lambda: factory
            started = rt.start_turn(rt.new_session(provider="ollama", atelier="prompt")["id"], "hello", atelier="prompt")
            for _ in range(500):
                state = rt.turn_state(started["turn_id"], "prompt")
                if state["status"] in {"completed", "error", "stopped"}:
                    break
                time.sleep(0.004)
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["context"], capacity)
            self.assertEqual(state["stats"]["context"], capacity)
            session = rt.get_session(started["session_id"], "prompt")
            assistant = [m for m in session["messages"] if m["role"] == "assistant"][-1]
            self.assertEqual(assistant["stats"]["context"], capacity)


if __name__ == "__main__":
    unittest.main()
