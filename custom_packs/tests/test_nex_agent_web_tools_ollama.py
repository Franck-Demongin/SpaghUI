"""PRD-030 T03 tests: Ollama web adapter and bounded HTTP helper (offline)."""
from __future__ import annotations

import io
import json
import socket
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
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
from custom_packs.nex.nex_agent.web_tools.http_client import post_json  # noqa: E402
from custom_packs.nex.nex_agent.web_tools.ollama import OllamaWebToolAdapter  # noqa: E402

SETTINGS = '''
[providers]
default = "ollama"
[providers.ollama]
kind = "ollama-native"
default_model = "qwen3:8b"

[web_tools]
default_search = "ollama"
default_fetch = "ollama"
[web_tools.ollama]
kind = "ollama"
api_key_env = "OLLAMA_API_KEY"
timeout_s = 7
max_results = 2
max_fetch_chars = 1000
[web_tools.ollama.capabilities]
search = true
fetch = true
'''


def _spec(root: Path, text=SETTINGS):
    path = root / "settings.toml"
    path.write_text(text, encoding="utf-8")
    return load_web_tools_config(path).get("ollama")


class _FakeResponse:
    def __init__(self, payload, status=200):
        self.raw = json.dumps(payload).encode("utf-8") if not isinstance(payload, bytes) else payload
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit=-1):
        return self.raw if limit < 0 else self.raw[:limit]


class OllamaAdapterTests(unittest.TestCase):
    def test_search_and_fetch_requests_normalization_and_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = _spec(Path(folder))
            calls = []

            def fake_post(url, payload=None, *, token=None, timeout=20.0, max_bytes=2_000_000,
                          headers=None, open_fn=None, method=None):
                calls.append((url, payload, token, timeout, max_bytes))
                if url.endswith("/api/web_search"):
                    return {"results": [
                        {"title": "A", "url": "https://a.test", "content": "snippet-a"},
                        {"title": "B", "url": "https://b.test", "snippet": "snippet-b"},
                        {"title": "C", "url": "https://c.test", "content": "snippet-c"},
                    ]}
                return {"title": "Page", "content": "hello world " * 200, "url": "https://example.com/page"}

            adapter = OllamaWebToolAdapter(http_post=fake_post)
            results = adapter.search(spec, "python", max_results=2, token="tok")
            self.assertEqual([item["title"] for item in results], ["A", "B"])
            self.assertEqual(results[1]["snippet"], "snippet-b")
            self.assertEqual(calls[0][0], "https://ollama.com/api/web_search")
            self.assertEqual(calls[0][1], {"query": "python", "max_results": 2})
            self.assertEqual(calls[0][2], "tok")
            self.assertEqual(calls[0][3], 7)
            self.assertGreater(calls[0][4], 0)

            fetched = adapter.fetch(spec, "https://example.com/page", max_chars=1000, token="tok")
            self.assertEqual(fetched["title"], "Page")
            self.assertEqual(fetched["url"], "https://example.com/page")
            self.assertEqual(len(fetched["content"]), 1000)
            self.assertEqual(calls[1][0], "https://ollama.com/api/web_fetch")
            self.assertEqual(calls[1][1], {"url": "https://example.com/page"})

    def test_requires_token_when_api_key_env_and_unsupported_capability(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = _spec(Path(folder))
            adapter = OllamaWebToolAdapter(http_post=lambda *a, **k: {})
            with self.assertRaises(WebToolError) as ctx:
                adapter.search(spec, "q", max_results=1, token=None)
            self.assertEqual(ctx.exception.code, "missing_key")
            search_only = _spec(Path(folder), SETTINGS.replace('default_fetch = "ollama"\n', "").replace("fetch = true", "fetch = false"))
            with self.assertRaises(WebToolError) as ctx:
                adapter.fetch(search_only, "https://example.com", max_chars=1000, token="tok")
            self.assertEqual(ctx.exception.code, "unsupported_capability")

    def test_invalid_responses_raise_explicit_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            spec = _spec(Path(folder))
            for response in ({"results": "nope"}, {}, [], None):
                with self.subTest(response=response):
                    adapter = OllamaWebToolAdapter(http_post=lambda *a, _r=response, **k: _r)
                    with self.assertRaises(WebToolError) as ctx:
                        adapter.search(spec, "q", max_results=1, token="t")
                    self.assertIn(ctx.exception.code, {"invalid_response", "unavailable"})
            for response in ({}, {"content": "  "}, {"results": []}):
                with self.subTest(fetch=response):
                    adapter = OllamaWebToolAdapter(http_post=lambda *a, _r=response, **k: _r)
                    with self.assertRaises(WebToolError) as ctx:
                        adapter.fetch(spec, "https://example.com", max_chars=1000, token="t")
                    self.assertEqual(ctx.exception.code, "invalid_response")

    def test_default_factory_registers_ollama_and_status_is_ready(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "settings.toml"
            path.write_text(SETTINGS, encoding="utf-8")
            factory = default_adapter_factory()
            self.assertTrue(factory.available("ollama"))
            adapter = factory.create("ollama")
            self.assertIsInstance(adapter, OllamaWebToolAdapter)
            payload = build_web_tools_payload(path=path, env={"OLLAMA_API_KEY": "secret"},
                                              adapter_factory=factory)
            self.assertEqual(payload["state"], "ready")
            self.assertNotIn("secret", json.dumps(payload))


class HttpClientTests(unittest.TestCase):
    def test_success_headers_and_bounds_with_injected_open(self):
        seen = {}

        def fake_open(request, timeout):
            seen["url"] = request.full_url
            seen["auth"] = request.get_header("Authorization")
            seen["type"] = request.get_header("Content-type")
            seen["timeout"] = timeout
            return _FakeResponse({"ok": True})

        data = post_json("https://api.test/search", {"q": "x"}, token="tok", timeout=3,
                         open_fn=fake_open)
        self.assertEqual(data, {"ok": True})
        self.assertEqual(seen["auth"], "Bearer tok")
        self.assertEqual(seen["timeout"], 3.0)
        self.assertIn("application/json", seen["type"])

        def too_large(request, timeout):
            return _FakeResponse(b"x" * 20)

        with self.assertRaises(WebToolError) as ctx:
            post_json("https://api.test/search", {"q": "x"}, open_fn=too_large, max_bytes=10)
        self.assertEqual(ctx.exception.code, "invalid_response")

    def test_http_and_network_errors_are_mapped_and_never_leak_token(self):
        def http_error(code, body=b'{"error":{"message":"bad"}}'):
            def opener(request, timeout):
                raise urllib.error.HTTPError(request.full_url, code, "err", {}, io.BytesIO(body))
            return opener

        cases = [(401, "unauthorized"), (403, "unauthorized"), (429, "rate_limited"),
                 (500, "http_error"), (302, "http_error")]
        for status, expected in cases:
            with self.subTest(status=status):
                with self.assertRaises(WebToolError) as ctx:
                    post_json("https://api.test/x", {"q": 1}, token="secret-token",
                              open_fn=http_error(status))
                self.assertEqual(ctx.exception.code, expected)
                self.assertNotIn("secret-token", str(ctx.exception))

        def timeout_opener(request, timeout):
            raise socket.timeout("timed out")

        with self.assertRaises(WebToolError) as ctx:
            post_json("https://api.test/x", {}, open_fn=timeout_opener)
        self.assertEqual(ctx.exception.code, "timeout")

        def urlerror_opener(request, timeout):
            raise urllib.error.URLError("connection refused")

        with self.assertRaises(WebToolError) as ctx:
            post_json("https://api.test/x", {}, open_fn=urlerror_opener)
        self.assertEqual(ctx.exception.code, "unavailable")

        def invalid_json(request, timeout):
            return _FakeResponse(b"not json")

        with self.assertRaises(WebToolError) as ctx:
            post_json("https://api.test/x", {}, open_fn=invalid_json)
        self.assertEqual(ctx.exception.code, "invalid_response")

        def array_json(request, timeout):
            return _FakeResponse(b"[]")

        with self.assertRaises(WebToolError) as ctx:
            post_json("https://api.test/x", {}, open_fn=array_json)
        self.assertEqual(ctx.exception.code, "invalid_response")


if __name__ == "__main__":
    unittest.main()
