"""PRD-028 T04 tests: cached/non-blocking provider inventory and targeted refresh."""
import asyncio
import json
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

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent.providers import ProviderFactory, load_providers_config  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402

SETTINGS = """
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
"""


def _catalog(folder: Path):
    path = folder / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    return load_providers_config(path), path


class InventoryCacheTests(unittest.TestCase):
    def test_factory_caches_inventory_and_invalidation_refetches(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog, _path = _catalog(Path(folder))
            calls = []

            def fetch(url, **kwargs):
                calls.append(url)
                if url.endswith("/api/tags"):
                    return {"models": [{"name": "qwen3:8b", "capabilities": ["completion", "tools"]}]}
                return None

            factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False,
                                      fetch_json=fetch, inventory_ttl=30.0)
            first = factory.inventory_models("ollama")
            second = factory.inventory_models("ollama")
            self.assertEqual([m.id for m in first.models], ["qwen3:8b"])
            tags_calls = lambda: [url for url in calls if url.endswith("/api/tags")]
            self.assertEqual(len(tags_calls()), 1)
            self.assertEqual(second, first)
            factory.invalidate_inventory("ollama")
            factory.inventory_models("ollama")
            self.assertEqual(len(tags_calls()), 2)
            factory.invalidate_inventory()
            factory.inventory_models("ollama")
            self.assertEqual(len(tags_calls()), 3)

    def test_inventory_ttl_expires(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog, _path = _catalog(Path(folder))
            calls = []

            def fetch(url, **kwargs):
                calls.append(url)
                if url.endswith("/api/tags"):
                    return {"models": [{"name": "qwen3:8b", "capabilities": ["completion", "tools"]}]}
                return None

            factory = ProviderFactory(catalog, env={}, probe_thinking_enabled=False,
                                      fetch_json=fetch, inventory_ttl=0.01)
            factory.inventory_models("ollama")
            time.sleep(0.02)
            factory.inventory_models("ollama")
            self.assertEqual(len([url for url in calls if url.endswith("/api/tags")]), 2)

    def test_providers_payload_refresh_targets_only_selected_provider(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            catalog, path = _catalog(root)
            calls = []

            def fetch(url, **kwargs):
                calls.append(url)
                if url.endswith("/api/tags"):
                    return {"models": [{"name": "qwen3:8b", "capabilities": ["completion", "tools"]}]}
                return None

            rt = AgentRuntime(
                SessionStore(root / "sessions"), env={},
                settings_path_fn=lambda: path,
                factory_kwargs={"fetch_json": fetch, "inventory_ttl": 30.0},
            )
            rt.providers_payload()
            rt.providers_payload()
            tags_calls = lambda: [url for url in calls if url.endswith("/api/tags")]
            self.assertEqual(len(tags_calls()), 1)
            rt.providers_payload(refresh=True, provider="ollama")
            self.assertEqual(len(tags_calls()), 2)
            rt.providers_payload(refresh=True, provider="other")
            self.assertEqual(len(tags_calls()), 2)


class NonBlockingRouteTests(unittest.TestCase):
    def test_providers_route_runs_inventory_off_event_loop_and_forwards_query(self):
        runtime = mock.Mock()
        runtime.providers_payload.return_value = {"providers": [], "default_provider": "ollama"}
        route_done = {"value": False}

        async def scenario():
            def slow_payload(*, provider=None, refresh=False):
                time.sleep(0.15)
                route_done["value"] = True
                return {"providers": [], "default_provider": "ollama",
                        "provider_arg": provider, "refresh_arg": refresh}

            runtime.providers_payload.side_effect = slow_payload

            async def route_task():
                request = Request(
                    "/api/nex_agent/providers?refresh=1&provider=ollama",
                    b"", {}, headers={},
                )
                return await routes_module.agent_providers(request)

            async def ticker():
                await asyncio.sleep(0.02)
                return route_done["value"]

            with mock.patch.object(routes_module, "get_runtime", return_value=runtime):
                response, done_before_tick = await asyncio.gather(route_task(), ticker())
            return response, done_before_tick

        response, done_before_tick = asyncio.run(scenario())
        self.assertEqual(response.status, 200)
        payload = json.loads(response.body.decode("utf-8"))
        self.assertEqual(payload["provider_arg"], "ollama")
        self.assertTrue(payload["refresh_arg"])
        self.assertFalse(done_before_tick)


if __name__ == "__main__":
    unittest.main()
