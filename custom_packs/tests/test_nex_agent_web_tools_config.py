"""PRD-030 T01 tests: web tool config, catalogue, secrets, status and route."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402
from custom_packs.nex.nex_agent.providers.config import load_providers_config  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402
from custom_packs.nex.nex_agent.web_tools import (  # noqa: E402
    WebToolAdapter,
    WebToolAdapterFactory,
    WebToolConfigError,
    WebToolError,
    build_web_tools_payload,
    load_web_tools_config,
)

BASE_PROVIDERS = '''
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"
'''

WEB_TOOLS = '''
[web_tools]
default_search = "ollama"
default_fetch = "tavily"

[web_tools.ollama]
kind = "ollama"
api_key_env = "OLLAMA_API_KEY"
timeout_s = 12
max_results = 4
max_fetch_chars = 5000
[web_tools.ollama.capabilities]
search = true
fetch = false

[web_tools.tavily]
kind = "tavily"
api_key_env = "TAVILY_API_KEY"
[web_tools.tavily.capabilities]
search = false
fetch = true
'''


class DummyAdapter(WebToolAdapter):
    kind = "dummy"

    def search(self, spec, query, *, max_results, token=None):
        return []

    def fetch(self, spec, url, *, max_chars, token=None):
        return {"url": url, "title": "", "content": ""}


def _settings(root: Path, text: str) -> Path:
    path = root / "settings.toml"
    path.write_text(text, encoding="utf-8")
    return path


def _factory_all() -> WebToolAdapterFactory:
    factory = WebToolAdapterFactory()
    for kind in ("ollama", "tavily"):
        factory.register(kind, lambda http_post=None, _k=kind: DummyAdapter(http_post=http_post))
    return factory


class WebToolsConfigTests(unittest.TestCase):
    def test_loads_section_and_resolves_defaults_and_fallbacks(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _settings(Path(folder), BASE_PROVIDERS + WEB_TOOLS)
            catalog = load_web_tools_config(path)
            self.assertTrue(catalog.present)
            self.assertEqual(sorted(catalog.providers), ["ollama", "tavily"])
            self.assertEqual(catalog.default_search, "ollama")
            self.assertEqual(catalog.default_fetch, "tavily")
            self.assertEqual(catalog.resolve("search").id, "ollama")
            self.assertEqual(catalog.resolve("fetch").id, "tavily")
            spec = catalog.get("ollama")
            self.assertEqual(spec.base_url, "https://ollama.com")
            self.assertEqual(spec.timeout_s, 12.0)
            self.assertEqual(spec.max_results, 4)
            self.assertEqual(spec.max_fetch_chars, 5000)
            self.assertEqual(spec.endpoint("search"), "https://ollama.com/api/web_search")
            self.assertEqual(catalog.get("tavily").endpoint("fetch"), "https://api.tavily.com/extract")
            self.assertEqual(catalog.get("tavily").api_key_env, "TAVILY_API_KEY")
            self.assertEqual(catalog.get("tavily").max_results, 5)
            # LLM providers still load from the same file (isolation).
            providers = load_providers_config(path)
            self.assertEqual(providers.default, "ollama")

            fallback_text = BASE_PROVIDERS + '''
[web_tools.first]
kind = "ollama"
[web_tools.first.capabilities]
search = true
[web_tools.second]
kind = "tavily"
api_key_env = "TAVILY_API_KEY"
[web_tools.second.capabilities]
search = true
fetch = true
'''
            path2 = _settings(Path(folder), fallback_text)
            catalog2 = load_web_tools_config(path2)
            self.assertEqual(catalog2.resolve("search").id, "first")
            self.assertEqual(catalog2.resolve("fetch").id, "second")
            self.assertEqual(catalog2.get("first").base_url, "https://ollama.com")

    def test_missing_section_is_unconfigured_and_payload_is_safe(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _settings(Path(folder), BASE_PROVIDERS)
            payload = build_web_tools_payload(path=path, env={}, adapter_factory=_factory_all())
            self.assertEqual(payload["state"], "unconfigured")
            self.assertEqual(payload["providers"], [])
            self.assertIsNone(payload["error"])
            self.assertIsNone(payload["search_provider"])

    def test_status_keys_states_and_secret_never_exposed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _settings(Path(folder), BASE_PROVIDERS + WEB_TOOLS)
            secret = "sk-super-secret-value"
            env = {"OLLAMA_API_KEY": secret, "TAVILY_API_KEY": "tavily-secret"}
            payload = build_web_tools_payload(path=path, env=env, adapter_factory=_factory_all())
            self.assertEqual(payload["state"], "ready")
            self.assertEqual(payload["search_provider"], "ollama")
            self.assertEqual(payload["fetch_provider"], "tavily")
            serialized = json.dumps(payload)
            self.assertNotIn(secret, serialized)
            self.assertNotIn("tavily-secret", serialized)
            by_id = {item["id"]: item for item in payload["providers"]}
            self.assertEqual(by_id["ollama"]["state"], "ready")
            self.assertTrue(by_id["ollama"]["key_present"])
            self.assertEqual(by_id["ollama"]["capabilities"], {"search": True, "fetch": False})
            self.assertEqual(by_id["tavily"]["state"], "ready")
            self.assertTrue(by_id["tavily"]["key_required"])
            self.assertEqual(by_id["tavily"]["api_key_env"], "TAVILY_API_KEY")

            missing = build_web_tools_payload(path=path, env={}, adapter_factory=_factory_all())
            by_id = {item["id"]: item for item in missing["providers"]}
            self.assertEqual(by_id["ollama"]["state"], "missing_key")
            self.assertEqual(by_id["tavily"]["state"], "missing_key")
            self.assertFalse(by_id["ollama"]["key_present"])
            self.assertIn("OLLAMA_API_KEY", by_id["ollama"]["error"])
            self.assertIn("TAVILY_API_KEY", by_id["tavily"]["error"])
            self.assertEqual(missing["state"], "missing_key")

            no_adapter = build_web_tools_payload(
                path=path, env=env, adapter_factory=WebToolAdapterFactory())
            self.assertEqual(no_adapter["state"], "unavailable")
            self.assertTrue(all(item["state"] == "unavailable" for item in no_adapter["providers"]))

    def test_invalid_section_is_isolated_from_llm_providers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = _settings(Path(folder), BASE_PROVIDERS + '''
[web_tools.bad]
kind = "ollama"
unknown_key = true
[web_tools.bad.capabilities]
search = true
''')
            with self.assertRaises(WebToolConfigError) as ctx:
                load_web_tools_config(path)
            self.assertIn("inconnue", str(ctx.exception))
            # LLM provider config remains valid.
            self.assertEqual(load_providers_config(path).default, "ollama")
            payload = build_web_tools_payload(path=path, env={}, adapter_factory=_factory_all())
            self.assertEqual(payload["state"], "invalid")
            self.assertIn("inconnue", payload["error"])
            self.assertEqual(payload["providers"], [])
            # Runtime chat path still unaffected by the isolated web_tools error.
            rt = AgentRuntime(SessionStore(Path(folder) / "sessions"), env={},
                              settings_path_fn=lambda: path)
            self.assertEqual(rt.providers_payload()["default_provider"], "ollama")
            self.assertEqual(rt.web_tools_payload()["state"], "invalid")

            invalid_cases = [
                ("[web_tools.x]\nkind=\"nope\"\n[web_tools.x.capabilities]\nsearch=true\n", "kind"),
                ("[web_tools.x]\nkind=\"ollama\"\nbase_url=\"ftp://x\"\n[web_tools.x.capabilities]\nsearch=true\n", "URL"),
                ("[web_tools.x]\nkind=\"ollama\"\napi_key_env=\"bad-name\"\n[web_tools.x.capabilities]\nsearch=true\n", "variable"),
                ("[web_tools.x]\nkind=\"ollama\"\n[web_tools.x.capabilities]\nsearch=false\nfetch=false\n", "au moins"),
                ("[web_tools.x]\nkind=\"ollama\"\n[web_tools.x.capabilities]\nsearch=true\nbogus=true\n", "inconnue"),
                ("[web_tools]\ndefault_search=\"missing\"\n[web_tools.x]\nkind=\"ollama\"\n[web_tools.x.capabilities]\nsearch=true\n", "inconnu"),
                ("[web_tools]\ndefault_search=\"x\"\n[web_tools.x]\nkind=\"ollama\"\n[web_tools.x.capabilities]\nfetch=true\n", "ne supporte"),
                ("[web_tools.x]\nkind=\"ollama\"\nmax_results=99\n[web_tools.x.capabilities]\nsearch=true\n", "bornes"),
                ("[web_tools]\n", "aucun provider"),
            ]
            for index, (section, expected) in enumerate(invalid_cases):
                with self.subTest(index=index):
                    p = Path(folder) / f"bad_{index}.toml"
                    p.write_text(BASE_PROVIDERS + section, encoding="utf-8")
                    with self.assertRaises(WebToolConfigError) as ctx:
                        load_web_tools_config(p)
                    self.assertIn(expected, str(ctx.exception))

    def test_adapter_factory_register_create_and_errors(self):
        factory = WebToolAdapterFactory()
        self.assertFalse(factory.available("dummy"))
        factory.register("dummy", lambda http_post=None: DummyAdapter(http_post=http_post))
        self.assertTrue(factory.available("dummy"))
        self.assertEqual(factory.kinds(), ["dummy"])
        adapter = factory.create("dummy")
        self.assertIsInstance(adapter, DummyAdapter)
        with self.assertRaises(WebToolError) as ctx:
            factory.create("missing")
        self.assertEqual(ctx.exception.code, "unavailable")
        with self.assertRaises(ValueError):
            factory.register("", lambda: None)
        with self.assertRaises(TypeError):
            factory.register("x", "not-callable")

    def test_route_and_reload_reflect_settings_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = _settings(root, BASE_PROVIDERS + WEB_TOOLS)
            rt = AgentRuntime(SessionStore(root / "sessions"), env={"OLLAMA_API_KEY": "secret"},
                              settings_path_fn=lambda: path)
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                found = routes_module.ROUTES.match("GET", "/api/nex_agent/web_tools")
                self.assertIsNotNone(found)
                callback, info = found
                request = Request("/api/nex_agent/web_tools", b"", info, headers={})
                import asyncio
                result = callback(request)
                if asyncio.iscoroutine(result):
                    result = asyncio.run(result)
                self.assertEqual(result.status, 200)
                payload = json.loads(result.body.decode("utf-8"))
                # Built-in HTTP adapters arrive in T03/T04; T01 only guarantees
                # status/config isolation (ready once an adapter is registered).
                self.assertIn(payload["state"], {"ready", "unavailable"})
                self.assertEqual(payload["search_provider"], "ollama")
                self.assertNotIn("secret", json.dumps(payload))
                # Settings change is visible on next status call (no stale cache).
                path.write_text(BASE_PROVIDERS + "\n[web_tools]\n", encoding="utf-8")
                result2 = asyncio.run(callback(Request("/api/nex_agent/web_tools", b"", info, headers={})))
                payload2 = json.loads(result2.body.decode("utf-8"))
                self.assertEqual(payload2["state"], "invalid")


if __name__ == "__main__":
    unittest.main()
