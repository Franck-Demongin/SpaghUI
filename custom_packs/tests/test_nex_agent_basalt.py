"""PRD-012 tests: Basalt provider config, offline inventory, unload/release/busy."""
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from dataclasses import replace
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent import process as node_process  # noqa: E402
from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    ModelDescriptor,
    ProviderConfigError,
    ProviderFactory,
    ProviderUnavailableError,
    StreamEvent,
    ThinkingSpec,
    load_providers_config,
    resolve_capabilities,
)
from custom_packs.nex.nex_agent.providers import resources as R  # noqa: E402
from custom_packs.nex.nex_agent.providers import adapters as adapters_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import factory as factory_module  # noqa: E402
from custom_packs.nex.nex_agent import runtime as runtime_module  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

BASALT_TOML = """
[providers]
default = "basalt"

[providers.basalt]
kind = "basalt"
directory = "~/Dev/Basalt"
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
"""


def _catalog(text=BASALT_TOML):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "settings.toml"
        path.write_text(text, encoding="utf-8")
        return load_providers_config(path)


def _install(folder: Path):
    binary = folder / "engine" / "bin" / "basalt"
    binary.parent.mkdir(parents=True)
    binary.write_text("#!/bin/sh\n", encoding="utf-8")
    binary.chmod(0o755)
    config = folder / "configs" / "qwen4-stq40.json"
    config.parent.mkdir(parents=True)
    config.write_text("{}", encoding="utf-8")
    text = BASALT_TOML.replace(
        'directory = "~/Dev/Basalt"', f'directory = "{folder}"'
    )
    path = folder / "settings.toml"
    path.write_text(text, encoding="utf-8")
    return binary, config, path


class _FakeRuntime:
    def __init__(self):
        self.stopped = []

    def stop(self):
        self.stopped.append(True)


class _FakeFactory:
    def __init__(self, catalog, *, stream=None):
        self.catalog = catalog
        self.stream = stream
        self.runtimes = {}
        self.ensured = []

    def runtime(self, provider_id):
        return self.runtimes.setdefault(provider_id, _FakeRuntime())

    def token_present(self, provider_id):
        return False

    def _token_for(self, spec):
        return None

    def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
        self.ensured.append((list(provider_ids), dict(models_by_provider or {})))

    def resolve(self, *, provider=None, model=None):
        pid = provider or self.catalog.default
        spec = self.catalog.get(pid)
        mid = (model or "").strip() or spec.default_model or ""
        if not mid:
            raise ProviderConfigError("modèle vide")
        return pid, mid

    def build_session(self, handle, *, provider=None, model=None, system_prompt=None,
                      max_history=20, thinking=None, max_tokens=None, **kwargs):
        pid, mid = self.resolve(provider=provider, model=model)
        spec = self.catalog.get(pid)
        return ChatSession(
            url=spec.chat_url, model=mid, system_prompt=system_prompt,
            max_history=max_history, thinking=thinking, max_tokens=max_tokens,
        )

    def stream_fn(self, provider_id):
        def run(chat_session, message):
            return self.stream(chat_session, message)
        return run

    def vision_capable(self, provider_id, model_id):
        return True


def _runtime_with_factory(folder: Path, factory):
    rt = AgentRuntime(
        SessionStore(folder / "sessions"),
        env={},
        settings_path_fn=lambda: folder / "settings.toml",
    )
    rt.factory = lambda: factory
    return rt


class BasaltConfigTests(unittest.TestCase):
    def test_kind_defaults_and_capabilities(self):
        catalog = _catalog()
        spec = catalog.get("basalt")
        self.assertEqual(spec.kind, "basalt")
        self.assertEqual(spec.lifecycle, "managed")
        self.assertEqual(spec.base_url, "http://127.0.0.1:8081/v1")
        self.assertEqual(spec.probe_url, "http://127.0.0.1:8081/health")
        self.assertEqual(spec.capacity_url, "http://127.0.0.1:8081/props")
        self.assertTrue(spec.local)
        self.assertFalse(spec.check_models)
        self.assertEqual(spec.session_header, "x-session-id")
        self.assertEqual(spec.config, "configs/qwen4-stq40.json")
        self.assertEqual(spec.directory, "~/Dev/Basalt")
        caps = resolve_capabilities(spec, "qwen4-stq4")
        self.assertTrue(caps.vision)
        self.assertTrue(caps.seed)
        self.assertEqual(caps.thinking.values, ("off", "low", "high", "xhigh"))

    def test_config_key_reserved_to_managed_basalt(self):
        cases = [
            ('[providers.a]\nkind="basalt"\nlifecycle="external"\nconfig="c.json"\n', "config"),
            ('[providers.a]\nkind="openai-chat"\nbase_url="http://x/v1"\nconfig="c.json"\n', "config"),
        ]
        for text, needle in cases:
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "settings.toml"
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(ProviderConfigError) as ctx:
                    load_providers_config(path)
            self.assertIn(needle, str(ctx.exception), text)

    def test_offline_inventory_falls_back_to_config_model(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            configs = base / "configs"
            configs.mkdir()
            (configs / "qwen4-stq40.json").write_text(json.dumps({
                "version": 2,
                "models": [{
                    "model": "../models/Qwen4-35B-A3B-STQ-4.000bpw-24GB.basalt",
                    "alias": "qwen4-stq4", "vision": "dynamic",
                }],
            }), encoding="utf-8")
            text = BASALT_TOML.replace('directory = "~/Dev/Basalt"', f'directory = "{base}"')
            catalog = _catalog(text)
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                fetch_json=lambda url, **kw: None,
            )
            result = factory.inventory_models("basalt")
        self.assertIsNone(result.error)
        self.assertTrue(result.degraded)
        self.assertIn("injoignable", result.warning or "")
        self.assertEqual([m.id for m in result.models], ["qwen4-stq4"])
        model = result.models[0]
        self.assertEqual(model.source, "config")
        self.assertEqual(model.state, "unverified")
        self.assertIn("qwen4-stq40.json", model.provenance or "")
        self.assertTrue(model.local)
        self.assertTrue(model.capabilities.vision)
        self.assertTrue(model.eligible_agent)

    def test_online_inventory_merges_discovered_config_models(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            configs = base / "configs"
            configs.mkdir()
            (configs / "qwen4-stq40.json").write_text(json.dumps({
                "version": 2,
                "models": [{
                    "model": "../models/Qwen4-35B-A3B-STQ-4.000bpw-24GB.basalt",
                    "alias": "qwen4-stq4",
                }],
            }), encoding="utf-8")
            (configs / "muse-stq30.json").write_text(json.dumps({
                "version": 2,
                "models": [{
                    "model": "../models/Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50.basalt",
                    "alias": "muse-stq30", "max-context": 131072, "vision": "dynamic",
                }],
            }), encoding="utf-8")
            (configs / "muse-stq30.totals.json").write_text(json.dumps({"requests": 23}), encoding="utf-8")
            text = BASALT_TOML.replace('directory = "~/Dev/Basalt"', f'directory = "{base}"')
            catalog = _catalog(text)
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                fetch_json=lambda url, **kw: {"data": [{"id": "qwen4-stq4"}]} if url.endswith("/models") else None,
            )
            result = factory.inventory_models("basalt")
        self.assertIsNone(result.error)
        self.assertFalse(result.degraded)
        models = {m.id: m for m in result.models}
        self.assertEqual(sorted(models), ["muse-stq30", "qwen4-stq4"])
        self.assertEqual(models["qwen4-stq4"].source, "probe")
        self.assertEqual(models["qwen4-stq4"].state, "ready")
        self.assertIn("qwen4-stq40.json", models["qwen4-stq4"].provenance or "")
        self.assertEqual(models["muse-stq30"].source, "config")
        self.assertEqual(models["muse-stq30"].state, "unverified")
        self.assertEqual(models["muse-stq30"].capabilities.context_window, 131072)
        self.assertIn("Muse-Glimmer-1.5", models["muse-stq30"].label or "")


class BasaltDiscoveryTests(unittest.TestCase):
    def _fixture(self, folder: Path):
        binary = folder / "engine" / "bin" / "basalt"
        binary.parent.mkdir(parents=True)
        binary.write_text("#!/bin/sh\n", encoding="utf-8")
        binary.chmod(0o755)
        configs = folder / "configs"
        configs.mkdir()
        (configs / "qwen4-stq40.json").write_text(json.dumps({
            "version": 2,
            "models": [{
                "model": "../models/Qwen4-35B-A3B-STQ-4.000bpw-24GB.basalt",
                "alias": "qwen4-stq4", "max-context": 262144,
            }],
        }), encoding="utf-8")
        (configs / "muse-stq30.json").write_text(json.dumps({
            "version": 2,
            "models": [{
                "model": "../models/Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50.basalt",
                "alias": "muse-stq30", "max-context": 131072, "vision": "dynamic",
            }],
        }), encoding="utf-8")
        (configs / "multi.json").write_text(json.dumps({
            "version": 2,
            "models": [
                {"model": "../models/a.basalt", "alias": "alpha"},
                {"model": "../models/b.basalt", "alias": "beta"},
            ],
        }), encoding="utf-8")
        (configs / "muse-stq30.totals.json").write_text(json.dumps({"requests": 2}), encoding="utf-8")
        (configs / "broken.json").write_text("{not json", encoding="utf-8")
        text = BASALT_TOML.replace('directory = "~/Dev/Basalt"', f'directory = "{folder}"')
        path = folder / "settings.toml"
        path.write_text(text, encoding="utf-8")
        return load_providers_config(path), binary, configs

    def test_config_discovery_reads_valid_configs_and_ignores_noise(self):
        from custom_packs.nex.nex_agent.providers import resources as R2
        with tempfile.TemporaryDirectory() as folder:
            catalog, _binary, configs = self._fixture(Path(folder))
            spec = catalog.get("basalt")
            entries = R2.basalt_config_models(spec)
            paths = {entry.config_path.name for entry in entries}
            self.assertEqual(paths, {"qwen4-stq40.json", "muse-stq30.json", "multi.json"})
            aliases = sorted(entry.alias for entry in entries)
            self.assertEqual(aliases, ["alpha", "beta", "muse-stq30", "qwen4-stq4"])
            muse = next(entry for entry in entries if entry.alias == "muse-stq30")
            self.assertEqual(muse.max_context, 131072)
            self.assertTrue(muse.vision)
            self.assertEqual(muse.config_path, configs / "muse-stq30.json")
            self.assertTrue(muse.matches("Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50"))
            self.assertIsNone(next(entry for entry in entries if entry.alias == "alpha").vision)

    def test_launch_resolves_config_by_model_alias_or_file(self):
        from custom_packs.nex.nex_agent.providers import resources as R2
        with tempfile.TemporaryDirectory() as folder:
            catalog, binary, configs = self._fixture(Path(folder))
            spec = catalog.get("basalt")
            cwd, command = R2.basalt_launch_command(spec, "muse-stq30")
            self.assertEqual(cwd, Path(folder) / "engine")
            self.assertEqual(command, [
                str(binary), "serve", "--config", str(configs / "muse-stq30.json"), "--port", "8081",
            ])
            _cwd, file_command = R2.basalt_launch_command(spec, "muse-stq30")
            self.assertEqual(file_command, command)
            _cwd, qwen_command = R2.basalt_launch_command(spec, "qwen4-stq4")
            self.assertIn(str(configs / "qwen4-stq40.json"), qwen_command)
            with self.assertRaises(ProviderConfigError) as ctx:
                R2.basalt_launch_command(spec, "absent")
            self.assertIn("absent", str(ctx.exception))
            self.assertIn("muse-stq30", str(ctx.exception))

    def test_launch_command_override_still_wins(self):
        from custom_packs.nex.nex_agent.providers import resources as R2
        with tempfile.TemporaryDirectory() as folder:
            catalog, _binary, _configs = self._fixture(Path(folder))
            spec = replace(catalog.get("basalt"), command=("/bin/true", "serve"))
            self.assertIsNone(R2.basalt_config_for_launch(spec, "muse-stq30"))
            cwd, command = R2.basalt_launch_command(spec, "muse-stq30")
            self.assertEqual(cwd, Path(folder))
            self.assertEqual(command, ["/bin/true", "serve"])


class BasaltUnloadTests(unittest.TestCase):
    def test_unload_posts_model_name_and_returns_status(self):
        captured = {}

        def fake_urlopen(request, timeout=60.0):
            captured["url"] = request.full_url
            captured["body"] = request.data
            captured["headers"] = {k.lower(): v for k, v in request.header_items()}
            return io.BytesIO(json.dumps({"status": "unloaded"}).encode())

        with mock.patch.object(urllib.request, "urlopen", fake_urlopen):
            status = R.unload_basalt_model("http://127.0.0.1:8081/v1", "qwen4-stq4", token="secret")
        self.assertEqual(status, "unloaded")
        self.assertEqual(captured["url"], "http://127.0.0.1:8081/v1/unload")
        self.assertEqual(json.loads(captured["body"]), {"model": "qwen4-stq4"})
        self.assertEqual(captured["headers"]["authorization"], "Bearer secret")

        with mock.patch.object(urllib.request, "urlopen", lambda request, timeout=60.0: io.BytesIO(
                json.dumps({"status": "not loaded"}).encode())):
            self.assertEqual(R.unload_basalt_model("http://127.0.0.1:8081/v1", "qwen4-stq4"), "not loaded")
        with mock.patch.object(urllib.request, "urlopen", lambda request, timeout=60.0: io.BytesIO(b"{}")):
            self.assertEqual(R.unload_basalt_model("http://127.0.0.1:8081/v1", ""), "unloaded")

    def test_unload_maps_busy_unavailable_and_config_errors(self):
        def http_error(code, message):
            def raise_it(request, timeout=60.0):
                raise urllib.error.HTTPError(
                    request.full_url, code, "err", {},
                    io.BytesIO(json.dumps({"error": {"message": message}}).encode()),
                )
            return raise_it

        with mock.patch.object(urllib.request, "urlopen", http_error(409, "busy")):
            self.assertEqual(R.unload_basalt_model("http://127.0.0.1:8081/v1", "qwen4-stq4"), "busy")
        with mock.patch.object(urllib.request, "urlopen", http_error(503, "stuck")):
            with self.assertRaises(ProviderUnavailableError):
                R.unload_basalt_model("http://127.0.0.1:8081/v1", "qwen4-stq4")
        with mock.patch.object(urllib.request, "urlopen", http_error(400, "bad")):
            with self.assertRaises(ProviderConfigError):
                R.unload_basalt_model("http://127.0.0.1:8081/v1", "qwen4-stq4")
        with mock.patch.object(urllib.request, "urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaises(ProviderUnavailableError):
                R.unload_basalt_model("http://127.0.0.1:8081/v1", "qwen4-stq4")


class BasaltReleaseTests(unittest.TestCase):
    def test_release_all_dispatches_basalt_unload_and_keeps_server(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog()
            factory = _FakeFactory(catalog)
            rt = _runtime_with_factory(Path(folder), factory)
            with mock.patch.object(R, "basalt_loaded_models", return_value=["qwen4-stq4"]), \
                    mock.patch.object(R, "unload_basalt_model", return_value="unloaded") as unload, \
                    mock.patch.object(R, "unload_polystrata_model") as poly_unload:
                result = rt.release(all=True)
            unload.assert_called_once()
            self.assertEqual(unload.call_args.args[1], "qwen4-stq4")
            poly_unload.assert_not_called()
            self.assertEqual(result["unloaded_servers"], ["basalt"])
            self.assertEqual(result["stopped_servers"], [])
            self.assertEqual(factory.runtime("basalt").stopped, [])

    def test_targeted_release_keeps_busy_pair_for_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog()
            factory = _FakeFactory(catalog)
            rt = _runtime_with_factory(Path(folder), factory)
            rt._touched_local.add(("basalt", "qwen4-stq4"))
            with mock.patch.object(R, "unload_basalt_model", return_value="busy"):
                busy = rt.release()
            self.assertEqual(busy["busy_servers"], ["basalt"])
            self.assertIn(("basalt", "qwen4-stq4"), rt._touched_local)
            self.assertEqual(factory.runtime("basalt").stopped, [])
            with mock.patch.object(R, "unload_basalt_model", return_value="unloaded"):
                done = rt.release()
            self.assertEqual(done["unloaded_servers"], ["basalt"])
            self.assertNotIn(("basalt", "qwen4-stq4"), rt._touched_local)

    def test_release_all_busy_keeps_touched_pair_and_reports(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog()
            factory = _FakeFactory(catalog)
            rt = _runtime_with_factory(Path(folder), factory)
            rt._touched_local.add(("basalt", "qwen4-stq4"))
            with mock.patch.object(R, "basalt_loaded_models", return_value=["qwen4-stq4"]), \
                    mock.patch.object(R, "unload_basalt_model", return_value="busy"):
                result = rt.release(all=True)
            self.assertEqual(result["busy_servers"], ["basalt"])
            self.assertIn(("basalt", "qwen4-stq4"), rt._touched_local)

    def test_workflow_release_cancels_active_turn_then_retries(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog()

            def slow_stream(chat_session, message):
                for _ in range(200):
                    time.sleep(0.01)
                    yield StreamEvent("content", "x")

            factory = _FakeFactory(catalog, stream=slow_stream)
            rt = _runtime_with_factory(Path(folder), factory)
            record = rt.new_session(provider="basalt", model="qwen4-stq4")
            started = rt.start_turn(record["id"], "hi")
            turn_id = started["turn_id"]
            for _ in range(200):
                if rt.turn_state(turn_id)["content"]:
                    break
                time.sleep(0.005)
            with mock.patch.object(runtime_module, "_DEFAULT_RUNTIME", rt), \
                    mock.patch.object(R, "unload_basalt_model", side_effect=["busy", "unloaded"]) as unload:
                result = runtime_module.release_local_resources()
            self.assertEqual(unload.call_count, 2)
            self.assertEqual(result["unloaded_servers"], ["basalt"])
            self.assertEqual(rt.turn_state(turn_id)["status"], "stopped")
            self.assertNotIn(("basalt", "qwen4-stq4"), rt._touched_local)

    def test_workflow_release_busy_raises_explicit_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = _catalog()
            factory = _FakeFactory(catalog)
            rt = _runtime_with_factory(Path(folder), factory)
            rt._touched_local.add(("basalt", "qwen4-stq4"))
            with mock.patch.object(runtime_module, "_DEFAULT_RUNTIME", rt), \
                    mock.patch.object(R, "unload_basalt_model", return_value="busy"):
                with self.assertRaises(ValueError) as ctx:
                    runtime_module.release_local_resources()
            self.assertIn("NEX_AGENT_RELEASE_BUSY", str(ctx.exception))
            self.assertIn("basalt", str(ctx.exception))
            self.assertIn(("basalt", "qwen4-stq4"), rt._touched_local)

    def test_node_process_propagates_release_busy_marker(self):
        with mock.patch("custom_packs.nex.nex_agent.release_local_resources",
                        side_effect=ValueError("NEX_AGENT_RELEASE_BUSY: basalt")):
            with self.assertRaises(ValueError) as ctx:
                node_process({"prompt": "validated"})
        self.assertIn("NEX_AGENT_RELEASE_BUSY", str(ctx.exception))


class BasaltLifecycleTests(unittest.TestCase):
    def test_launch_command_from_directory_config_and_port(self):
        with tempfile.TemporaryDirectory() as folder:
            binary, config, settings = _install(Path(folder))
            catalog = load_providers_config(settings)
            spec = catalog.get("basalt")
            cwd, command = R.basalt_launch_command(spec)
        self.assertEqual(cwd, Path(folder) / "engine")
        self.assertEqual(command, [
            str(binary), "serve", "--config", str(config), "--port", "8081",
        ])

    def test_launch_command_errors_are_explicit(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            binary, config, settings = _install(folder)
            spec = load_providers_config(settings).get("basalt")
            missing_config = replace(spec, config=None)
            with self.assertRaises(ProviderConfigError) as ctx:
                R.basalt_launch_command(missing_config)
            self.assertIn("config", str(ctx.exception))
            bad_config = replace(spec, config="configs/absent.json")
            with self.assertRaises(ProviderConfigError) as ctx:
                R.basalt_launch_command(bad_config)
            self.assertIn("introuvable", str(ctx.exception))
            binary.unlink()
            with self.assertRaises(ProviderUnavailableError) as ctx:
                R.basalt_launch_command(spec)
            self.assertIn("introuvable", str(ctx.exception))
            no_dir = replace(spec, directory=None, command=None)
            with self.assertRaises(ProviderConfigError):
                R.basalt_launch_command(no_dir)

    def test_supervisor_command_wraps_original(self):
        wrapped = R.supervisor_command(["/bin/basalt", "serve"], parent_pid=1234)
        self.assertEqual(wrapped[0], sys.executable)
        self.assertTrue(wrapped[1].endswith("basalt_supervisor.py"))
        self.assertEqual(wrapped[2], "1234")
        self.assertEqual(wrapped[3:], ["/bin/basalt", "serve"])

    def test_managed_basalt_starts_on_demand_waits_loaded_and_logs(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            binary, config, settings = _install(folder)
            catalog = load_providers_config(settings)
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                fetch_json=lambda url, **kw: {"loaded": True} if url.endswith("/health") else None,
            )
            process = mock.Mock()
            process.poll.return_value = None
            with mock.patch.object(factory_module, "PROJECT_ROOT", folder), \
                    mock.patch.object(factory_module, "probe_ok", side_effect=[False, True]), \
                    mock.patch.object(factory_module.subprocess, "Popen", return_value=process) as popen, \
                    mock.patch.object(factory_module.atexit, "register") as atexit_register:
                factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
                runtime = factory.runtime("basalt")
                self.assertTrue(runtime.ensured)
                args = popen.call_args.args[0]
                self.assertEqual(args[:3], [sys.executable, str(Path(R.__file__).with_name("basalt_supervisor.py")), str(os.getpid())])
                self.assertEqual(args[3:], [
                    str(binary), "serve", "--config", str(config), "--port", "8081",
                ])
                self.assertEqual(popen.call_args.kwargs["cwd"], str(folder / "engine"))
                self.assertTrue((folder / "data" / "nex_agent" / "basalt.log").is_file())
                atexit_register.assert_called_once()
                runtime.stop()
            process.terminate.assert_called_once()
            self.assertFalse(runtime.ensured)

    def test_managed_basalt_reuses_running_server_without_spawn(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            _binary, _config, settings = _install(folder)
            catalog = load_providers_config(settings)

            def fetch(url, **kwargs):
                if url.endswith("/health"):
                    return {"service": "basalt", "model": "qwen4-stq4", "loaded": True}
                if url.endswith("/models"):
                    return {"data": [{"id": "qwen4-stq4", "status": {"value": "loaded"}}]}
                return None

            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False, fetch_json=fetch,
            )
            with mock.patch.object(factory_module, "probe_ok", return_value=True), \
                    mock.patch.object(factory_module.subprocess, "Popen") as popen:
                factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
            popen.assert_not_called()
            runtime = factory.runtime("basalt")
            self.assertTrue(runtime.ensured)
            self.assertEqual(runtime.loaded_model, "qwen4-stq4")
            runtime.stop()
            self.assertTrue(runtime.ensured is False or runtime._process is None)

    def test_managed_basalt_launch_timeout_stops_process(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            _binary, _config, settings = _install(folder)
            catalog = load_providers_config(settings)
            factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
            process = mock.Mock()
            process.poll.return_value = None
            with mock.patch.object(factory_module, "PROJECT_ROOT", folder), \
                    mock.patch.object(factory_module, "probe_ok", return_value=False), \
                    mock.patch.object(factory_module.subprocess, "Popen", return_value=process), \
                    mock.patch.object(factory_module.atexit, "register"), \
                    mock.patch.object(adapters_module, "READY_TIMEOUT_S", 0.03), \
                    mock.patch.object(adapters_module, "POLL_INTERVAL_S", 0.01):
                with self.assertRaises(ProviderUnavailableError) as ctx:
                    factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
            self.assertIn("pas prêt", str(ctx.exception))
            process.terminate.assert_called_once()
            self.assertFalse(factory.runtime("basalt").ensured)

    def test_managed_basalt_detects_immediate_exit(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            _binary, _config, settings = _install(folder)
            catalog = load_providers_config(settings)
            factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False)
            process = mock.Mock()
            process.poll.return_value = 1
            with mock.patch.object(factory_module, "PROJECT_ROOT", folder), \
                    mock.patch.object(factory_module, "probe_ok", return_value=False), \
                    mock.patch.object(factory_module.subprocess, "Popen", return_value=process), \
                    mock.patch.object(factory_module.atexit, "register"):
                with self.assertRaises(ProviderUnavailableError) as ctx:
                    factory.ensure_ready(["basalt"], models_by_provider={"basalt": "qwen4-stq4"})
            self.assertIn("arrêté pendant le démarrage", str(ctx.exception))
            self.assertFalse(factory.runtime("basalt").ensured)

    def test_managed_basalt_waits_loaded_then_fails_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            _binary, _config, settings = _install(folder)
            catalog = load_providers_config(settings)
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                fetch_json=lambda url, **kw: {"loaded": False} if url.endswith("/health") else None,
            )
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
            self.assertIn("pas chargé", str(ctx.exception))
            process.terminate.assert_called_once()
            self.assertFalse(factory.runtime("basalt").ensured)

    def test_supervisor_stops_child_on_sigterm(self):
        with tempfile.TemporaryDirectory() as folder:
            pidfile = Path(folder) / "child.pid"
            child_code = (
                "import os, time\n"
                f"open({str(pidfile)!r}, 'w').write(str(os.getpid()))\n"
                "time.sleep(30)\n"
            )
            supervisor = Path(R.__file__).with_name("basalt_supervisor.py")
            proc = subprocess.Popen(
                [sys.executable, str(supervisor), str(os.getpid()),
                 sys.executable, "-c", child_code],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                deadline = time.monotonic() + 3
                while not pidfile.is_file() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(pidfile.is_file())
                child_pid = int(pidfile.read_text(encoding="utf-8"))
                proc.terminate()
                proc.wait(timeout=8)
                gone = False
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline:
                    try:
                        os.kill(child_pid, 0)
                    except ProcessLookupError:
                        gone = True
                        break
                    time.sleep(0.02)
                self.assertTrue(gone, "child still alive after supervisor stop")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
