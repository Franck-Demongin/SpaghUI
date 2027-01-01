"""PRD-030 T04 tests: Tavily web adapter and status (offline)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.web_tools import (  # noqa: E402
    WebToolConfigError,
    WebToolError,
    build_web_tools_payload,
    default_adapter_factory,
    load_web_tools_config,
)
from custom_packs.nex.nex_agent.web_tools.tavily import TavilyWebToolAdapter  # noqa: E402

SETTINGS = '''
[providers]
default = "ollama"
[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[web_tools]
default_search = "tavily"
default_fetch = "tavily"
[web_tools.tavily]
kind = "tavily"
api_key_env = "TAVILY_API_KEY"
timeout_s = 9
max_results = 3
max_fetch_chars = 2000
[web_tools.tavily.capabilities]
search = true
fetch = true
'''


def _spec(root: Path):
    path = root / "settings.toml"
    path.write_text(SETTINGS, encoding="utf-8")
    return load_web_tools_config(path).get("tavily")


class TavilyAdapterTests(unittest.TestCase):
    def test_search_and_fetch_requests_and_normalization(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = _spec(Path(folder))
            calls = []

            def fake_post(url, payload=None, *, token=None, timeout=20.0, max_bytes=2_000_000,
                          headers=None, open_fn=None, method=None):
                calls.append((url, payload, token, timeout))
                if url.endswith("/search"):
                    return {"results": [
                        {"title": "T1", "url": "https://one.test", "content": "c1"},
                        {"title": "T2", "url": "https://two.test", "content": "c2"},
                        {"title": "T3", "url": "https://three.test", "content": "c3"},
                        {"title": "T4", "url": "https://four.test", "content": "c4"},
                    ]}
                return {"results": [{
                    "url": "https://example.com/page",
                    "title": "Example",
                    "raw_content": "long content " * 400,
                }], "failed_results": []}

            adapter = TavilyWebToolAdapter(http_post=fake_post)
            results = adapter.search(spec, "query", max_results=3, token="tvly-key")
            self.assertEqual([item["title"] for item in results], ["T1", "T2", "T3"])
            self.assertEqual(results[0]["snippet"], "c1")
            self.assertEqual(calls[0][0], "https://api.tavily.com/search")
            self.assertEqual(calls[0][1], {
                "query": "query", "max_results": 3, "search_depth": "basic",
            })
            self.assertEqual(calls[0][2], "tvly-key")
            self.assertEqual(calls[0][3], 9)

            fetched = adapter.fetch(spec, "https://example.com/page", max_chars=2000, token="tvly-key")
            self.assertEqual(fetched["title"], "Example")
            self.assertEqual(fetched["url"], "https://example.com/page")
            self.assertEqual(len(fetched["content"]), 2000)
            self.assertEqual(calls[1][0], "https://api.tavily.com/extract")
            self.assertEqual(calls[1][1], {"urls": ["https://example.com/page"], "extract_depth": "basic"})

    def test_missing_key_unsupported_capability_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = _spec(Path(folder))
            adapter = TavilyWebToolAdapter(http_post=lambda *a, **k: {})
            with self.assertRaises(WebToolError) as ctx:
                adapter.search(spec, "q", max_results=1, token=None)
            self.assertEqual(ctx.exception.code, "missing_key")
            self.assertNotIn("tvly", str(ctx.exception))

            search_only = _spec(Path(folder))
            from dataclasses import replace
            fetch_disabled = replace(search_only, capabilities=replace(
                search_only.capabilities, fetch=False))
            with self.assertRaises(WebToolError) as ctx:
                adapter.fetch(fetch_disabled, "https://example.com", max_chars=1000, token="k")
            self.assertEqual(ctx.exception.code, "unsupported_capability")

            failed = TavilyWebToolAdapter(http_post=lambda *a, **k: {
                "results": [], "failed_results": [{"url": "x", "error": "blocked"}],
            })
            with self.assertRaises(WebToolError) as ctx:
                failed.fetch(spec, "https://example.com", max_chars=1000, token="k")
            self.assertEqual(ctx.exception.code, "unavailable")
            self.assertIn("blocked", str(ctx.exception))

            for response in ({}, {"results": "nope"}, {"results": [{}]}, {"results": [{"raw_content": " "}]}):
                with self.subTest(response=response):
                    bad = TavilyWebToolAdapter(http_post=lambda *a, _r=response, **k: _r)
                    with self.assertRaises(WebToolError) as ctx:
                        bad.fetch(spec, "https://example.com", max_chars=1000, token="k")
                    self.assertEqual(ctx.exception.code, "invalid_response")
            bad_search = TavilyWebToolAdapter(http_post=lambda *a, **k: {"results": {}})
            with self.assertRaises(WebToolError) as ctx:
                bad_search.search(spec, "q", max_results=1, token="k")
            self.assertEqual(ctx.exception.code, "invalid_response")

    def test_tavily_requires_api_key_env_and_default_factory_status(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            bad = root / "bad.toml"
            bad.write_text(SETTINGS.replace('api_key_env = "TAVILY_API_KEY"\n', ""), encoding="utf-8")
            with self.assertRaises(WebToolConfigError) as ctx:
                load_web_tools_config(bad)
            self.assertIn("api_key_env", str(ctx.exception))

            path = root / "settings.toml"
            path.write_text(SETTINGS, encoding="utf-8")
            factory = default_adapter_factory()
            self.assertTrue(factory.available("tavily"))
            self.assertIsInstance(factory.create("tavily"), TavilyWebToolAdapter)
            payload = build_web_tools_payload(path=path, env={"TAVILY_API_KEY": "tvly-secret"},
                                              adapter_factory=factory)
            self.assertEqual(payload["state"], "ready")
            self.assertEqual(payload["providers"][0]["kind"], "tavily")
            self.assertTrue(payload["providers"][0]["key_present"])
            self.assertNotIn("tvly-secret", json.dumps(payload))
            missing = build_web_tools_payload(path=path, env={}, adapter_factory=factory)
            self.assertEqual(missing["state"], "missing_key")


if __name__ == "__main__":
    unittest.main()
