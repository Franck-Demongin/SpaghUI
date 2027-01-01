"""PRD-028 T01 tests: verifiable server/model lifecycle and ensure_ready(desired)."""
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ProviderConfigError,
    ProviderFactory,
    ProviderUnavailableError,
    load_providers_config,
)
from custom_packs.nex.nex_agent.providers import adapters as adapters_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import factory as factory_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import resources as R  # noqa: E402

BASALT_TOML = """
[providers]
default = "basalt"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:18081/v1"
directory = "{folder}"
config = "configs/qwen4-stq40.json"
default_model = "qwen4-stq4"

"""

POLY_TOML = """
[providers]
default = "polystrata"

[providers.polystrata]
kind = "polystrata"
base_url = "http://127.0.0.1:18080/v1"
directory = "/tmp/nex-agent-no-polystrata"
default_model = "model-a"
"""


def _install(folder: Path, settings_text=None):
    binary = folder / "engine" / "bin" / "basalt"
    binary.parent.mkdir(parents=True)
    binary.write_text("#!/bin/sh\n", encoding="utf-8")
    binary.chmod(0o755)
    config = folder / "configs" / "qwen4-stq40.json"
    config.parent.mkdir(parents=True)
    config.write_text("{}", encoding="utf-8")
    path = folder / "settings.toml"
    text = settings_text if settings_text is not None else BASALT_TOML.replace("{folder}", str(folder))
    path.write_text(text, encoding="utf-8")
    return path, binary, config


def _factory(settings: Path, fetch):
    catalog = load_providers_config(settings)
    return ProviderFactory(catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch)


class BasaltLifecycleStateTests(unittest.TestCase):
    def test_foreign_service_is_not_accepted_as_basalt(self):
        with tempfile.TemporaryDirectory() as folder:
            settings, _binary, _config = _install(Path(folder))
            fetch = lambda url, **kw: (
                {"service": "something-else", "status": "ok"}
                if url.endswith("/health") else None
            )
            factory = _factory(settings, fetch)
            with mock.patch.object(factory_module, "probe_ok", return_value=True):
                with self.assertRaises(ProviderUnavailableError) as ctx:
                    factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
            self.assertIn("pas un serveur Basalt", str(ctx.exception))
            self.assertFalse(factory.runtime("basalt").ensured)

    def test_running_server_missing_desired_model_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            settings, _binary, _config = _install(Path(folder))

            def fetch(url, **kwargs):
                if url.endswith("/health"):
                    return {"service": "basalt", "model": "qwen4-stq4", "loaded": True}
                if url.endswith("/models"):
                    return {"data": [{"id": "qwen4-stq4", "status": {"value": "loaded"}}]}
                return None

            factory = _factory(settings, fetch)
            with mock.patch.object(factory_module, "probe_ok", return_value=True):
                with self.assertRaises(ProviderConfigError) as ctx:
                    factory.ensure_ready(["basalt"], models_by_provider={"basalt": "muse-stq30"})
            message = str(ctx.exception)
            self.assertIn("muse-stq30", message)
            self.assertIn("qwen4-stq4", message)
            self.assertFalse(factory.runtime("basalt").ensured)

    def test_owned_process_crash_is_relaunched(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            settings, _binary, _config = _install(folder)

            def fetch(url, **kwargs):
                if url.endswith("/health"):
                    return {"service": "basalt", "model": "qwen4-stq4", "loaded": True}
                if url.endswith("/models"):
                    return {"data": [{"id": "qwen4-stq4", "status": {"value": "loaded"}}]}
                return None

            factory = _factory(settings, fetch)
            first, second = mock.Mock(), mock.Mock()
            first.poll.return_value = None
            second.poll.return_value = None
            with mock.patch.object(factory_module, "PROJECT_ROOT", folder), \
                    mock.patch.object(factory_module, "probe_ok",
                                      side_effect=[False, True, False, True]), \
                    mock.patch.object(factory_module.subprocess, "Popen",
                                      side_effect=[first, second]) as popen, \
                    mock.patch.object(factory_module.atexit, "register"):
                factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
                runtime = factory.runtime("basalt")
                self.assertTrue(runtime.ensured)
                self.assertEqual(runtime.loaded_model, "qwen4-stq4")
                # Simulate the owned process dying between turns.
                first.poll.return_value = 1
                self.assertTrue(runtime.exited())
                factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
                self.assertEqual(popen.call_count, 2)
                self.assertTrue(runtime.ensured)
                runtime.stop()
                second.terminate.assert_called_once()

    def test_ensure_ready_reports_server_start_then_model_load_stages(self):
        with tempfile.TemporaryDirectory() as folder:
            settings, _binary, _config = _install(Path(folder))
            folder = Path(folder)

            def fetch(url, **kwargs):
                if url.endswith("/health"):
                    return {"service": "basalt", "model": "qwen4-stq4", "loaded": True}
                if url.endswith("/models"):
                    return {"data": [{"id": "qwen4-stq4", "status": {"value": "loaded"}}]}
                return None

            factory = _factory(settings, fetch)
            stages = []
            process = mock.Mock()
            process.poll.return_value = None
            with mock.patch.object(factory_module, "PROJECT_ROOT", folder), \
                    mock.patch.object(factory_module, "probe_ok", side_effect=[False, True]), \
                    mock.patch.object(factory_module.subprocess, "Popen", return_value=process), \
                    mock.patch.object(factory_module.atexit, "register"):
                factory.ensure_ready(
                    ["basalt"], models_by_provider={"basalt": "qwen4-stq4"},
                    on_stage=stages.append,
                )
                factory.runtime("basalt").stop()
            self.assertEqual(stages, ["starting_server", "loading_model"])

    def test_wait_loaded_requires_target_model_when_server_reports_other(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            settings, _binary, _config = _install(folder)

            def fetch(url, **kwargs):
                if url.endswith("/health"):
                    return {"service": "basalt", "model": "other", "loaded": True}
                if url.endswith("/models"):
                    return {"data": [{"id": "other", "status": {"value": "loaded"}}]}
                return None

            factory = _factory(settings, fetch)
            process = mock.Mock()
            process.poll.return_value = None
            with mock.patch.object(factory_module, "PROJECT_ROOT", folder), \
                    mock.patch.object(factory_module, "probe_ok", side_effect=[False, True]), \
                    mock.patch.object(factory_module.subprocess, "Popen", return_value=process), \
                    mock.patch.object(factory_module.atexit, "register"), \
                    mock.patch.object(adapters_module, "READY_TIMEOUT_S", 0.03), \
                    mock.patch.object(adapters_module, "POLL_INTERVAL_S", 0.01):
                with self.assertRaises(ProviderUnavailableError) as ctx:
                    factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
            self.assertIn("qwen4-stq4", str(ctx.exception))
            self.assertFalse(factory.runtime("basalt").ensured)

    def test_runtime_state_exposes_loaded_model_and_invalidates_on_exit(self):
        with tempfile.TemporaryDirectory() as folder:
            settings, _binary, _config = _install(Path(folder))
            catalog = load_providers_config(settings)
            rt = factory_module.ProviderRuntime(catalog.get("basalt"))
            self.assertEqual(rt.state, "idle")
            rt.mark_starting()
            self.assertEqual(rt.state, "starting")
            self.assertFalse(rt.ensured)
            rt.mark_ready(model="qwen4-stq4", identity={"service": "basalt"},
                          served_models=["qwen4-stq4"])
            self.assertTrue(rt.ensured)
            self.assertEqual(rt.loaded_model, "qwen4-stq4")
            self.assertEqual(rt.served_models, ("qwen4-stq4",))
            rt.mark_failed("boom")
            self.assertFalse(rt.ensured)
            self.assertEqual(rt.last_error, "boom")


class PolystrataSwitchTests(unittest.TestCase):
    def test_switch_is_refused_without_flag_and_applied_with_flag(self):
        with tempfile.TemporaryDirectory() as folder:
            settings, _binary, _config = _install(Path(folder), POLY_TOML)
            catalog = load_providers_config(settings)
            loaded = iter(["model-a", "model-b"])
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                loaded_model_probe=lambda url, token: next(loaded, None),
            )
            with mock.patch.object(factory_module, "probe_ok", return_value=True):
                with self.assertRaises(ProviderConfigError) as ctx:
                    factory.ensure_ready(["polystrata"],
                                         models_by_provider={"polystrata": "model-b"})
                self.assertIn("model-a", str(ctx.exception))
                self.assertIn("model-b", str(ctx.exception))
                self.assertFalse(factory.runtime("polystrata").ensured)
                loaded = iter(["model-a", "model-b"])
                factory._loaded_model_probe = lambda url, token: next(loaded, None)
                factory._adapter_ctx.loaded_model_probe = factory._loaded_model_probe
                with mock.patch.object(R, "switch_polystrata_model") as switch:
                    factory.ensure_ready(
                        ["polystrata"], models_by_provider={"polystrata": "model-b"},
                        allow_model_switch=True,
                    )
                switch.assert_called_once()
                self.assertEqual(switch.call_args.args[1], "model-b")
            self.assertTrue(factory.runtime("polystrata").ensured)
            self.assertEqual(factory.effective_model("polystrata", "model-b"), "model-b")


if __name__ == "__main__":
    unittest.main()
