"""PRD-023 T06: local provider switch release and robust release()."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import runtime as runtime_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ProviderConfigError,
    ProviderUnavailableError,
    ProviderFactory,
    load_providers_config,
)
from custom_packs.nex.nex_agent.providers import resources as R  # noqa: E402
from custom_packs.nex.nex_agent.providers.adapters import (  # noqa: E402
    BasaltAdapter,
    OllamaNativeAdapter,
    PolystrataAdapter,
)
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "gemma4:e4b"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:8081/v1"
default_model = "qwen4-stq4"

[providers.polystrata]
kind = "polystrata"
base_url = "http://127.0.0.1:8080/v1"
default_model = "qwen4-test"
"""


def _catalog():
    folder = tempfile.mkdtemp()
    path = Path(folder) / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    return load_providers_config(path)


class _Ctx:
    def __init__(self):
        self.released = []
        self.local_released = []

    def token_for(self, spec):
        return None

    def release_competing(self, provider_id):
        self.released.append(provider_id)

    def release_local_models(self, spec):
        self.local_released.append(spec.provider_id)

    def probe_ok(self, url):
        return True


class _Runtime:
    def __init__(self):
        self.ensured = False
        self.ready = False

    def mark_ready(self):
        self.ensured = True
        self.ready = True


class _FakeProviderRuntime:
    def __init__(self, provider_id):
        self.provider_id = provider_id
        self.stopped = []
        self._exited = False

    def exited(self):
        return self._exited

    def stop(self):
        self.stopped.append(True)


class _FakeFactory:
    def __init__(self, catalog):
        self.catalog = catalog
        self._runtimes = {}

    def runtime(self, provider_id):
        return self._runtimes.setdefault(provider_id, _FakeProviderRuntime(provider_id))

    def _token_for(self, spec):
        return None


def _runtime(folder: Path, factory) -> AgentRuntime:
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    rt = AgentRuntime(SessionStore(folder / "sessions"), project_root=folder, env={},
                      settings_path_fn=lambda: path)
    rt.factory = lambda: factory
    return rt


class OllamaModelsKeepTests(unittest.TestCase):
    def test_release_ollama_models_keep_skips_target(self):
        payload = {"models": [{"name": "old:1"}, {"name": "gemma4:e4b"}]}
        released = []
        with mock.patch.object(R, "request_json", return_value=payload), \
                mock.patch.object(R, "release_ollama_model",
                                  side_effect=lambda base, name, timeout=2.0: released.append(name) or True):
            result = R.release_ollama_models("http://127.0.0.1:11434/v1", keep="gemma4:e4b")
        self.assertEqual(result, ["old:1"])
        self.assertEqual(released, ["old:1"])


class CompetingReleaseTests(unittest.TestCase):
    def test_managed_adapters_release_competing_models_refuse_when_busy(self):
        catalog = _catalog()
        ctx = _Ctx()
        with mock.patch.object(R, "basalt_loaded_models", return_value=["qwen4-stq4"]), \
                mock.patch.object(R, "unload_basalt_model", return_value="unloaded") as basalt_unload:
            BasaltAdapter().release_competing_resources(catalog.get("basalt"), ctx)
        self.assertEqual(basalt_unload.call_args.args[1], "qwen4-stq4")
        with mock.patch.object(R, "unload_polystrata_model", return_value="busy") as poly_unload:
            with self.assertRaises(ProviderConfigError):
                PolystrataAdapter().release_competing_resources(catalog.get("polystrata"), ctx)
        poly_unload.assert_called_once()
        # Reachable server refusing/failing unload must not be swallowed.
        with mock.patch.object(R, "basalt_loaded_models", return_value=["qwen4-stq4"]), \
                mock.patch.object(R, "unload_basalt_model",
                                  side_effect=ProviderUnavailableError("down")):
            with self.assertRaises(ProviderUnavailableError):
                BasaltAdapter().release_competing_resources(catalog.get("basalt"), ctx)
        # Unreachable server has nothing to release: best-effort no error.
        ctx_down = _Ctx()
        ctx_down.probe_ok = lambda url: False
        with mock.patch.object(R, "unload_basalt_model") as unused:
            BasaltAdapter().release_competing_resources(catalog.get("basalt"), ctx_down)
        unused.assert_not_called()

    def test_ollama_local_ensure_ready_releases_competing_and_other_models(self):
        catalog = _catalog()
        spec = catalog.get("ollama")
        adapter = OllamaNativeAdapter()
        ctx = _Ctx()
        runtime = _Runtime()
        with mock.patch.object(R, "release_ollama_models", return_value=["old:1"]) as release_models:
            adapter.ensure_ready(spec, runtime, desired_model="gemma4:e4b",
                                 allow_model_switch=False, ctx=ctx)
        self.assertEqual(ctx.released, ["ollama"])
        release_models.assert_called_once_with(spec.base_url, timeout=2.0, keep="gemma4:e4b")
        self.assertTrue(runtime.ready)

    def test_ollama_cloud_target_does_not_release_local_models(self):
        catalog = _catalog()
        spec = catalog.get("ollama")
        adapter = OllamaNativeAdapter()
        ctx = _Ctx()
        runtime = _Runtime()
        with mock.patch.object(R, "release_ollama_models") as release_models:
            adapter.ensure_ready(spec, runtime, desired_model="deepseek-v4.1-flash:cloud",
                                 allow_model_switch=False, ctx=ctx)
        self.assertEqual(ctx.released, [])
        release_models.assert_not_called()
        self.assertTrue(runtime.ready)

    def test_factory_switch_basalt_to_ollama_local_unloads_basalt(self):
        catalog = _catalog()
        factory = ProviderFactory(catalog, env={}, require_api_keys=False, probe_thinking_enabled=False)
        with mock.patch.object(R, "basalt_loaded_models", return_value=["qwen4-stq4"]), \
                mock.patch.object(R, "unload_basalt_model", return_value="unloaded") as unload, \
                mock.patch.object(R, "unload_polystrata_model", return_value="unloaded"), \
                mock.patch.object(R, "release_ollama_models", return_value=[]) as ollama_release, \
                mock.patch("custom_packs.nex.nex_agent.providers.adapters.wait_until_ready"):
            factory._adapter_ctx.probe_ok = lambda url: True
            factory.ensure_ready(["ollama"], models_by_provider={"ollama": "gemma4:e4b"})
        unload.assert_called_once()
        self.assertEqual(unload.call_args.args[1], "qwen4-stq4")
        ollama_release.assert_called_once()


class ReleaseRobustnessTests(unittest.TestCase):
    def test_release_all_cancels_active_turns_and_retries_busy(self):
        catalog = _catalog()
        factory = _FakeFactory(catalog)
        with tempfile.TemporaryDirectory() as folder:
            rt = _runtime(Path(folder), factory)
            with mock.patch.object(rt, "cancel_active_turns") as cancel, \
                    mock.patch.object(R, "release_ollama_models", return_value=[]), \
                    mock.patch.object(R, "basalt_loaded_models", return_value=["qwen4-stq4"]), \
                    mock.patch.object(R, "unload_basalt_model", side_effect=["busy", "unloaded"]) as unload, \
                    mock.patch.object(R, "unload_polystrata_model", return_value="not loaded"):
                result = rt.release(all=True)
        self.assertGreaterEqual(cancel.call_count, 1)
        self.assertEqual(unload.call_count, 2)
        self.assertIn("basalt", result["unloaded_servers"])
        self.assertEqual(result["busy_servers"], [])

    def test_unreachable_managed_server_is_not_busy(self):
        catalog = _catalog()
        factory = _FakeFactory(catalog)
        with tempfile.TemporaryDirectory() as folder:
            rt = _runtime(Path(folder), factory)
            with mock.patch.object(R, "release_ollama_models", return_value=[]), \
                    mock.patch.object(R, "basalt_loaded_models", return_value=None), \
                    mock.patch.object(R, "unload_basalt_model",
                                      side_effect=ProviderUnavailableError("down")), \
                    mock.patch.object(R, "unload_polystrata_model", return_value="unloaded"), \
                    mock.patch("custom_packs.nex.nex_agent.providers.http.probe_ok", return_value=False), \
                    mock.patch.object(rt, "cancel_active_turns"):
                result = rt.release(all=True)
        self.assertIn("basalt", result["unloaded_servers"])
        self.assertEqual(result["busy_servers"], [])
        self.assertEqual(result["stopped_servers"], [])

    def test_targeted_release_retries_busy_once(self):
        catalog = _catalog()
        factory = _FakeFactory(catalog)
        with tempfile.TemporaryDirectory() as folder:
            rt = _runtime(Path(folder), factory)
            rt._touched_local.add(("basalt", "qwen4-stq4"))
            with mock.patch.object(rt, "cancel_active_turns") as cancel, \
                    mock.patch.object(R, "unload_basalt_model", side_effect=["busy", "unloaded"]) as unload:
                result = rt.release()
        self.assertEqual(unload.call_count, 2)
        self.assertGreaterEqual(cancel.call_count, 1)
        self.assertEqual(result["unloaded_servers"], ["basalt"])
        self.assertEqual(rt._touched_local, set())


if __name__ == "__main__":
    unittest.main()
