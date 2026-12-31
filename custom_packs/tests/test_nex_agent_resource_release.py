"""PRD-028 T03 tests: per-model resource release, explicit failures, effective model tracking."""
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    ChatSession,
    ProviderConfigError,
    ProviderFactory,
    ProviderUnavailableError,
    StreamEvent,
    load_providers_config,
)
from custom_packs.nex.nex_agent.providers import resources as R  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

BASALT_SETTINGS = """
[providers]
default = "basalt"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:18081/v1"
default_model = "model-a"
"""

OLLAMA_BASALT_SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "gemma4:e4b"

[providers.basalt]
kind = "basalt"
base_url = "http://127.0.0.1:18081/v1"
default_model = "model-a"
"""


class _FakeRuntime:
    def __init__(self):
        self.stopped = 0
        self._exited = False

    def exited(self):
        return self._exited

    def stop(self):
        self.stopped += 1


class _FakeFactory:
    def __init__(self, catalog):
        self.catalog = catalog
        self.runtimes = {}

    def runtime(self, provider_id):
        return self.runtimes.setdefault(provider_id, _FakeRuntime())

    def _token_for(self, spec):
        return None


def _runtime(folder: Path, factory) -> AgentRuntime:
    path = folder / "settings.toml"
    path.write_text(BASALT_SETTINGS, encoding="utf-8")
    rt = AgentRuntime(
        SessionStore(folder / "sessions"), project_root=folder, env={},
        settings_path_fn=lambda: path,
    )
    rt.factory = lambda: factory
    return rt


class BasaltLoadedModelsTests(unittest.TestCase):
    def test_loaded_models_uses_status_and_legacy_fallback(self):
        payload = {"data": [
            {"id": "a", "status": {"value": "loaded"}},
            {"id": "b", "status": {"value": "unloaded"}},
            {"id": "c", "status": {"value": "loaded"}},
        ]}
        with mock.patch.object(R, "request_json", return_value=payload):
            self.assertEqual(R.basalt_loaded_models("http://x/v1/chat/completions"), ["a", "c"])
        unloaded = {"data": [{"id": "a", "status": {"value": "unloaded"}}]}
        with mock.patch.object(R, "request_json", return_value=unloaded):
            self.assertEqual(R.basalt_loaded_models("http://x/v1/chat/completions"), [])
        legacy = {"data": [{"id": "only"}]}
        with mock.patch.object(R, "request_json", return_value=legacy):
            self.assertEqual(R.basalt_loaded_models("http://x/v1/chat/completions"), ["only"])
        with mock.patch.object(R, "request_json", return_value=None):
            self.assertIsNone(R.basalt_loaded_models("http://x/v1/chat/completions"))


class ReleasePerModelTests(unittest.TestCase):
    def _factory(self, text=BASALT_SETTINGS):
        folder = tempfile.mkdtemp()
        path = Path(folder) / "settings.toml"
        path.write_text(text, encoding="utf-8")
        return _FakeFactory(load_providers_config(path))

    def test_release_all_unloads_each_loaded_model(self):
        with tempfile.TemporaryDirectory() as folder:
            factory = self._factory()
            rt = _runtime(Path(folder), factory)
            calls = []

            def unload(chat_url, name, token=None, timeout=60.0):
                calls.append(name)
                return "unloaded"

            with mock.patch.object(R, "basalt_loaded_models", return_value=["a", "b"]), \
                    mock.patch.object(R, "unload_basalt_model", side_effect=unload):
                result = rt.release(all=True)
            self.assertEqual(calls, ["a", "b"])
            self.assertEqual(result["unloaded_servers"], ["basalt"])
            self.assertEqual(factory.runtime("basalt").stopped, 0)
            self.assertNotIn("errors", result)

    def test_release_all_busy_if_any_model_busy(self):
        with tempfile.TemporaryDirectory() as folder:
            factory = self._factory()
            rt = _runtime(Path(folder), factory)
            with mock.patch.object(R, "basalt_loaded_models", return_value=["a", "b"]), \
                    mock.patch.object(R, "unload_basalt_model", return_value="busy") as unload:
                result = rt.release(all=True)
            self.assertEqual(result["busy_servers"], ["basalt"])
            # Two models x two release passes (busy retried once).
            self.assertEqual(unload.call_count, 4)
            self.assertEqual(factory.runtime("basalt").stopped, 0)

    def test_targeted_release_config_error_is_explicit_not_busy(self):
        with tempfile.TemporaryDirectory() as folder:
            factory = self._factory()
            rt = _runtime(Path(folder), factory)
            rt._touched_local.add(("basalt", "missing-alias"))
            with mock.patch.object(R, "unload_basalt_model",
                                   side_effect=ProviderConfigError("HTTP 404 model not found")):
                result = rt.release()
            self.assertEqual(result["busy_servers"], [])
            self.assertTrue(any("404" in item for item in result.get("errors", [])))
            self.assertEqual(rt._touched_local, set())
            self.assertEqual(factory.runtime("basalt").stopped, 0)

    def test_competing_release_failure_prevents_concurrent_launch(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.toml"
            path.write_text(OLLAMA_BASALT_SETTINGS, encoding="utf-8")
            catalog = load_providers_config(path)
            factory = ProviderFactory(
                catalog, env={}, probe_thinking_enabled=False,
                fetch_json=lambda url, **kw: None,
            )
            factory._adapter_ctx.probe_ok = lambda url: True
            with mock.patch.object(R, "basalt_loaded_models", return_value=["model-a"]), \
                    mock.patch.object(R, "unload_basalt_model", return_value="busy"):
                with self.assertRaises(ProviderConfigError) as ctx:
                    factory.ensure_ready(["ollama"], models_by_provider={"ollama": "gemma4:e4b"})
            self.assertIn("basalt", str(ctx.exception))
            self.assertFalse(factory.runtime("ollama").ensured)


class EffectiveModelTrackingTests(unittest.TestCase):
    def test_effective_model_replaces_requested_pair_in_touched_local(self):
        class EffectiveFactory:
            def __init__(self, catalog):
                self.catalog = catalog

            def resolve(self, *, provider=None, model=None):
                pid = provider or self.catalog.default
                spec = self.catalog.get(pid)
                return pid, (model or "").strip() or spec.default_model or ""

            def validate_model(self, provider_id, model_id):
                return None

            def effective_model(self, provider_id, model_id):
                return "effective-model"

            def build_session(self, handle, *, provider=None, model=None, **kwargs):
                pid, mid = self.resolve(provider=provider, model=model)
                spec = self.catalog.get(pid)
                return ChatSession(url=spec.chat_url, model=mid, **kwargs)

            def ensure_ready(self, provider_ids, *, models_by_provider=None, allow_model_switch=False):
                self.ensured = True

            def stream_fn(self, provider_id):
                return lambda session, message: iter([StreamEvent("content", "ok")])

            def vision_capable(self, provider_id, model_id):
                return True

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "settings.toml"
            path.write_text(OLLAMA_BASALT_SETTINGS, encoding="utf-8")
            catalog = load_providers_config(path)
            factory = EffectiveFactory(catalog)
            rt = AgentRuntime(
                SessionStore(root / "sessions"), project_root=root, env={},
                settings_path_fn=lambda: path,
            )
            rt.factory = lambda: factory
            record = rt.store.new_session(provider="ollama", model="requested-model")
            started = rt.start_turn(record["id"], "hello")
            for _ in range(400):
                state = rt.turn_state(started["turn_id"])
                if state["status"] != "running":
                    break
                time.sleep(0.002)
            self.assertEqual(state["status"], "completed")
            self.assertNotIn(("ollama", "requested-model"), rt._touched_local)
            self.assertIn(("ollama", "effective-model"), rt._touched_local)


if __name__ == "__main__":
    unittest.main()
