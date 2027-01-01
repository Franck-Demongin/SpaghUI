"""PRD-030 T06 offline smoke: real urllib client against a local HTTP mock."""
from __future__ import annotations

import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.web_tools import WebToolError  # noqa: E402
from custom_packs.nex.nex_agent.web_tools.http_client import post_json  # noqa: E402


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length)
        if self.path == "/ok":
            payload = json.dumps({
                "auth": self.headers.get("Authorization", ""),
                "echo": json.loads(body.decode("utf-8")),
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/ok")
            self.end_headers()
        elif self.path == "/limited":
            payload = b'{"error":{"message":"rate limit"}}'
            self.send_response(429)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


class LocalHttpClientTests(unittest.TestCase):
    def test_default_opener_json_auth_redirect_and_rate_limit(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            data = post_json(base + "/ok", {"q": "x"}, token="tok", timeout=3)
            self.assertEqual(data, {"auth": "Bearer tok", "echo": {"q": "x"}})
            with self.assertRaises(WebToolError) as ctx:
                post_json(base + "/redirect", {"q": "x"}, timeout=3)
            self.assertEqual(ctx.exception.code, "http_error")
            self.assertIn("redirect", str(ctx.exception).lower())
            with self.assertRaises(WebToolError) as ctx:
                post_json(base + "/limited", {}, timeout=3)
            self.assertEqual(ctx.exception.code, "rate_limited")
            self.assertEqual(ctx.exception.status, 429)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
