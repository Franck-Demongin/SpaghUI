"""T02 tests: local resource guardrails (VRAM/Ollama/PolyStrata), mocks only."""
import json
import os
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
    ProviderSpec,
    load_providers_config,
)
from custom_packs.nex.nex_agent.providers import resources as R  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[providers.polystrata]
kind = "polystrata"
directory = "/tmp/does-not-exist-polystrata"
default_model = "qwen4-test"
parallel = 3

[providers."cloud-a"]
kind = "openai-chat"
base_url = "https://example.invalid/v1"
api_key_env = "CLOUD_A_KEY"
default_model = "model-a"
local = false

[providers."cloud-b"]
kind = "openai-chat"
base_url = "https://example.invalid/v1"
api_key_env = "CLOUD_B_KEY"
default_model = "model-b"
local = false
"""


def _catalog():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "settings.toml"
        path.write_text(SETTINGS, encoding="utf-8")
        return load_providers_config(path)


class ExclusivityTests(unittest.TestCase):
    def test_single_local_pair_allowed_with_cloud(self):
        catalog = _catalog()
        factory = ProviderFactory(catalog, env={"CLOUD_A_KEY": "k"}, probe_thinking_enabled=False)
        factory.check_local_exclusivity({
            "a": ("ollama", "qwen3:8b"),
            "b": ("cloud-a", "model-a"),
        })
        factory.check_local_exclusivity({
            "a": ("ollama", "qwen3:8b"),
            "b": ("ollama", "qwen3:8b"),
        })

    def test_two_distinct_local_pairs_rejected(self):
        catalog = _catalog()
        factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
        with self.assertRaises(ProviderConfigError) as ctx:
            factory.check_local_exclusivity({
                "a": ("ollama", "qwen3:8b"),
                "b": ("polystrata", "qwen4-test"),
            })
        message = str(ctx.exception)
        self.assertIn("ollama/qwen3:8b", message)
        self.assertIn("polystrata/qwen4-test", message)
        self.assertIn("a", message)

    def test_cloud_suffix_and_model_local_override(self):
        from custom_packs.nex.nex_agent.providers.config import resolve_local

        catalog = _catalog()
        spec = catalog.get("ollama")
        self.assertFalse(resolve_local(spec, "some-cloud"))
        self.assertTrue(resolve_local(spec, "qwen3:8b"))
        self.assertFalse(resolve_local(catalog.get("cloud-a"), "model-a"))


class OllamaReleaseTests(unittest.TestCase):
    def test_release_sends_empty_generate_with_keep_alive_zero(self):
        calls = []

        def fake_request(url, *, data=None, token=None, timeout=2.0, headers=None):
            calls.append((url, data))
            if url.endswith("/api/ps"):
                return {"models": [{"name": "a:1"}, {"model": "b:2"}, {"name": "a:1"}]}
            return {"done": True}

        with mock.patch.object(R, "request_json", fake_request):
            unloaded = R.release_ollama_models("http://127.0.0.1:11434/v1")
        self.assertEqual(unloaded, ["a:1", "b:2"])
        self.assertEqual(calls[0][0], "http://127.0.0.1:11434/api/ps")
        generates = [c for c in calls if c[0].endswith("/api/generate")]
        self.assertEqual(len(generates), 2)
        for _, data in generates:
            self.assertEqual(data["keep_alive"], 0)
            self.assertEqual(data["prompt"], "")
            self.assertFalse(data["stream"])

    def test_release_one_model_sends_empty_generate_keep_alive_zero(self):
        calls = []

        def fake_request(url, *, data=None, token=None, timeout=2.0, headers=None):
            calls.append((url, data))
            return {"done": True}

        with mock.patch.object(R, "request_json", fake_request):
            ok = R.release_ollama_model("http://127.0.0.1:11434/v1", "qwen3:8b")
        self.assertTrue(ok)
        self.assertEqual(calls[0][0], "http://127.0.0.1:11434/api/generate")
        self.assertEqual(calls[0][1], {"model": "qwen3:8b", "prompt": "", "stream": False, "keep_alive": 0})
        with mock.patch.object(R, "request_json", fake_request):
            self.assertFalse(R.release_ollama_model("http://127.0.0.1:11434/v1", " "))

    def test_release_unavailable_returns_empty(self):
        with mock.patch.object(R, "request_json", return_value=None):
            self.assertEqual(R.release_ollama_models("http://127.0.0.1:11434/v1"), [])


class PolystrataUnloadTests(unittest.TestCase):
    def test_unload_posts_json_and_returns_status(self):
        import io
        import urllib.request

        captured = {}

        def fake_urlopen(request, timeout=60.0):
            captured["url"] = request.full_url
            captured["body"] = request.data
            captured["headers"] = {k.lower(): v for k, v in request.header_items()}
            return io.BytesIO(json.dumps({"status": "unloaded"}).encode())

        with mock.patch.object(urllib.request, "urlopen", fake_urlopen):
            status = R.unload_polystrata_model("http://127.0.0.1:8080/v1")
        self.assertEqual(status, "unloaded")
        self.assertEqual(captured["url"], "http://127.0.0.1:8080/api/models/unload")
        self.assertEqual(captured["body"], b"{}")
        self.assertTrue(captured["headers"]["content-type"].startswith("application/json"))

    def test_unload_maps_busy_and_unavailable(self):
        import io
        import urllib.error
        import urllib.request

        def http_error(code, message):
            def raise_it(request, timeout=60.0):
                raise urllib.error.HTTPError(
                    request.full_url, code, "err", {},
                    io.BytesIO(json.dumps({"error": {"message": message}}).encode()),
                )
            return raise_it

        with mock.patch.object(urllib.request, "urlopen", http_error(409, "busy")):
            self.assertEqual(R.unload_polystrata_model("http://127.0.0.1:8080/v1"), "busy")
        with mock.patch.object(urllib.request, "urlopen", http_error(503, "stuck")):
            with self.assertRaises(ProviderUnavailableError):
                R.unload_polystrata_model("http://127.0.0.1:8080/v1")
        with mock.patch.object(urllib.request, "urlopen", http_error(400, "bad")):
            with self.assertRaises(ProviderConfigError):
                R.unload_polystrata_model("http://127.0.0.1:8080/v1")


class UpstreamTests(unittest.TestCase):
    def _fake_install(self, folder: Path):
        terminal = folder / "terminal"
        terminal.mkdir()
        (terminal / "strata.py").write_text("# stub\n", encoding="utf-8")
        python = terminal / ".venv" / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.write_text("#!/bin/sh\n", encoding="utf-8")
        python.chmod(0o755)
        config = folder / "strata-qwen.json"
        config.write_text("{}", encoding="utf-8")
        return terminal, config

    def test_list_and_select_upstream_models(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            terminal, config = self._fake_install(folder)
            stdout = json.dumps({"models": [
                {"name": "qwen4-test", "id": "cfg1", "source_config": str(config),
                 "component_status": "present"},
                {"name": "missing", "component_status": "missing"},
            ]})
            completed = mock.Mock(returncode=0, stdout=stdout, stderr="")
            with mock.patch.object(R.subprocess, "run", return_value=completed) as run:
                entries = R.list_upstream_models(str(folder))
            self.assertEqual(len(entries), 2)
            args = run.call_args.args[0]
            self.assertIn("models", args)
            self.assertIn("--installed", args)
            self.assertIn("--output", args)
            with mock.patch.object(R.subprocess, "run", return_value=completed):
                selected = R.select_upstream_model(str(folder), "qwen4-test")
                self.assertEqual(selected, config)
                with self.assertRaises(ProviderConfigError) as ctx:
                    R.select_upstream_model(str(folder), "missing")
        self.assertIn("missing", str(ctx.exception))

    def test_upstream_command_contains_profile_port_parallel(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            terminal, config = self._fake_install(folder)
            stdout = json.dumps({"models": [
                {"name": "qwen4-test", "id": "cfg1", "source_config": str(config),
                 "component_status": "present"},
            ]})
            completed = mock.Mock(returncode=0, stdout=stdout, stderr="")
            with mock.patch.object(R.subprocess, "run", return_value=completed):
                cwd, command = R.upstream_command(
                    str(folder), "qwen4-test", "http://127.0.0.1:8080/v1", parallel=3
                )
        self.assertEqual(cwd, terminal)
        self.assertIn("serve", command)
        self.assertIn("--profile", command)
        self.assertIn(str(config), command)
        self.assertIn("--port", command)
        self.assertIn("8080", command)
        self.assertIn("--parallel", command)
        self.assertIn("3", command)
        self.assertIn("--quiet", command)

    def test_managed_polystrata_launch_releases_competing_and_stops_on_mismatch(self):
        catalog = _catalog()
        released = []

        def release_models(spec):
            released.append(spec.provider_id)
            return [spec.provider_id]

        factory = ProviderFactory(
            catalog, env={}, probe_thinking_enabled=False,
            fetch_json=lambda url, **kw: None,
            models_probe=lambda url, token: ["wrong-model"],
            loaded_model_probe=lambda url, token: "wrong-model",
            capacity_probe=lambda url: None,
            release_models=release_models,
        )
        # probe_ok False (initial) then True (after launch) -> managed launch + wait
        with mock.patch("custom_packs.nex.nex_agent.providers.factory.probe_ok",
                        side_effect=[False, True]):
            with mock.patch.object(R, "launch_upstream") as launch:
                with self.assertRaises(ProviderConfigError) as ctx:
                    factory.ensure_ready(["polystrata"], models_by_provider={"polystrata": "qwen4-test"})
        self.assertIn("wrong-model", str(ctx.exception))
        self.assertEqual(released, ["ollama"])
        launch.assert_called_once()
        # mismatch -> runtime stopped
        self.assertFalse(factory.runtime("polystrata").ensured)

    def test_managed_launch_waits_for_readiness_with_bounded_timeout(self):
        from custom_packs.nex.nex_agent.providers import adapters as adapters_module

        catalog = _catalog()
        factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
        process = mock.Mock()
        process.poll.return_value = None
        with mock.patch("custom_packs.nex.nex_agent.providers.factory.probe_ok", return_value=False), \
                mock.patch("custom_packs.nex.nex_agent.providers.resources.upstream_command",
                           return_value=(Path("/tmp"), ["python", "strata.py", "serve"])), \
                mock.patch("custom_packs.nex.nex_agent.providers.factory.subprocess.Popen",
                           return_value=process), \
                mock.patch.object(adapters_module, "READY_TIMEOUT_S", 0.03), \
                mock.patch.object(adapters_module, "POLL_INTERVAL_S", 0.01):
            with self.assertRaises(ProviderUnavailableError) as ctx:
                factory.ensure_ready(["polystrata"], models_by_provider={"polystrata": "qwen4-test"})
        self.assertIn("pas prêt", str(ctx.exception))
        process.terminate.assert_called()
        self.assertFalse(factory.runtime("polystrata").ensured)

    def test_managed_launch_detects_immediate_exit(self):
        catalog = _catalog()
        factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
        process = mock.Mock()
        process.poll.return_value = 1
        with mock.patch("custom_packs.nex.nex_agent.providers.factory.probe_ok", return_value=False), \
                mock.patch("custom_packs.nex.nex_agent.providers.resources.upstream_command",
                           return_value=(Path("/tmp"), ["python", "strata.py", "serve"])), \
                mock.patch("custom_packs.nex.nex_agent.providers.factory.subprocess.Popen",
                           return_value=process):
            with self.assertRaises(ProviderUnavailableError) as ctx:
                factory.ensure_ready(["polystrata"], models_by_provider={"polystrata": "qwen4-test"})
        self.assertIn("arrêté pendant le démarrage", str(ctx.exception))

    def test_external_unreachable_raises_explicit(self):
        catalog = _catalog()
        factory = ProviderFactory(
            catalog, env={}, probe_thinking_enabled=False,
            fetch_json=lambda url, **kw: None,
        )
        with mock.patch("custom_packs.nex.nex_agent.providers.factory.probe_ok", return_value=False):
            with self.assertRaises(ProviderUnavailableError) as ctx:
                factory.ensure_ready(["ollama"])
        self.assertIn("démarrer le service", str(ctx.exception))

    def test_runtime_start_managed_and_stop(self):
        from custom_packs.nex.nex_agent.providers.factory import ProviderRuntime

        spec = ProviderSpec(
            provider_id="managed", base_url="http://127.0.0.1:9999/v1",
            lifecycle="managed", kind="openai-chat",
            command=("python", "-c", "pass"), directory="/tmp",
        )
        runtime = ProviderRuntime(spec)
        process = mock.Mock()
        process.poll.return_value = None
        with mock.patch("custom_packs.nex.nex_agent.providers.factory.subprocess.Popen", return_value=process) as popen:
            runtime.start_managed(spec)
            # Process launched is not the same as verified readiness (PRD-028 T01).
            self.assertEqual(runtime.state, "starting")
            self.assertFalse(runtime.ensured)
            popen.assert_called_once()
            self.assertEqual(popen.call_args.kwargs["env"]["STRATA_EXECV"], "1")
            self.assertEqual(popen.call_args.kwargs["env"]["STRATA_EXIT_WITH_PARENT"], "1")
            runtime.mark_ready(model="m")
            self.assertTrue(runtime.ensured)
        runtime.stop()
        process.terminate.assert_called_once()
        self.assertFalse(runtime.ensured)

    def test_concurrency_limit_uses_max_concurrent_override(self):
        catalog = _catalog()
        catalog = replace(catalog, providers={
            **catalog.providers,
            "ollama": replace(catalog.get("ollama"), max_concurrent=2),
        })
        factory = ProviderFactory(
            catalog, env={}, probe_thinking_enabled=False,
            capacity_probe=lambda url: 8,
        )
        self.assertEqual(factory.concurrency_limit("ollama"), 2)
        self.assertEqual(factory.concurrency_limit("polystrata"), 8)


if __name__ == "__main__":
    unittest.main()
