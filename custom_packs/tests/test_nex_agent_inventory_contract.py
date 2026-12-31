"""PRD-027 T01 tests: inventory contract, structured HTTP errors, provenance."""
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from custom_packs.nex.nex_agent.providers import (  # noqa: E402
    CapabilitiesSpec,
    InventoryResult,
    ModelDescriptor,
    ThinkingSpec,
)
from custom_packs.nex.nex_agent.providers import http as H  # noqa: E402


class InventoryContractTests(unittest.TestCase):
    def test_descriptor_as_dict_is_additive_and_complete(self):
        descriptor = ModelDescriptor(
            id="muse-stq30",
            name="muse-stq30",
            capabilities=CapabilitiesSpec(vision=True),
            thinking=ThinkingSpec(supported=True, values=("off", "high"), default="high"),
            local=True,
            source="config",
            loaded=True,
            current=True,
            error=None,
            label="Muse-Glimmer-1.5",
            alias="muse-stq30",
            provenance="/tmp/configs/muse-stq30.json",
            state="ready",
            warnings=("fallback config",),
        )
        payload = descriptor.as_dict()
        # Existing contract keys stay present.
        for key in ("id", "name", "local", "eligible_agent", "source", "thinking", "capabilities"):
            self.assertIn(key, payload)
        self.assertEqual(payload["label"], "Muse-Glimmer-1.5")
        self.assertEqual(payload["alias"], "muse-stq30")
        self.assertEqual(payload["provenance"], "/tmp/configs/muse-stq30.json")
        self.assertEqual(payload["state"], "ready")
        self.assertTrue(payload["loaded"])
        self.assertTrue(payload["current"])
        self.assertEqual(payload["warnings"], ["fallback config"])
        self.assertIsNone(payload["error"])

    def test_inventory_result_carries_degraded_warning(self):
        result = InventoryResult([], warning="serveur injoignable", degraded=True, state="degraded")
        self.assertIsNone(result.error)
        self.assertTrue(result.degraded)
        self.assertEqual(result.warning, "serveur injoignable")
        self.assertEqual(result.state, "degraded")


class StructuredHttpTests(unittest.TestCase):
    def _response(self, status=200, body=b'{"ok": true}'):
        response = io.BytesIO(body)
        response.status = status
        response.__enter__ = lambda: response
        response.__exit__ = lambda *args: False
        return response

    def test_fetch_json_result_success(self):
        response = self._response()
        with mock.patch.object(H.urllib.request, "urlopen", return_value=response):
            result = H.fetch_json_result("http://example.test/v1/models")
        self.assertTrue(result.ok)
        self.assertEqual(result.status, 200)
        self.assertEqual(result.payload, {"ok": True})
        self.assertIsNone(result.error)

    def test_fetch_json_result_http_error_keeps_status_and_detail(self):
        request = H.urllib.request.Request("http://example.test/v1/models")
        error = urllib.error.HTTPError(
            request.full_url, 401, "Unauthorized", {},
            io.BytesIO(json.dumps({"error": {"message": "bad key"}}).encode()),
        )
        with mock.patch.object(H.urllib.request, "urlopen", side_effect=error):
            result = H.fetch_json_result("http://example.test/v1/models")
        self.assertFalse(result.ok)
        self.assertEqual(result.status, 401)
        self.assertEqual(result.error, "http")
        self.assertIn("bad key", result.detail or "")
        with mock.patch.object(H.urllib.request, "urlopen", side_effect=error):
            self.assertIsNone(H.request_json("http://example.test/v1/models"))

    def test_fetch_json_result_format_error(self):
        response = self._response(body=b"not-json")
        with mock.patch.object(H.urllib.request, "urlopen", return_value=response):
            result = H.fetch_json_result("http://example.test/v1/models")
        self.assertFalse(result.ok)
        self.assertEqual(result.error, "format")

    def test_probe_ok_does_not_accept_error_status(self):
        request = H.urllib.request.Request("http://example.test/health")
        for code in (401, 404, 500, 503):
            error = urllib.error.HTTPError(request.full_url, code, "err", {}, None)
            with mock.patch.object(H.urllib.request, "urlopen", side_effect=error):
                self.assertFalse(H.probe_ok("http://example.test/health"), code)
        with mock.patch.object(H.urllib.request, "urlopen", return_value=self._response()):
            self.assertTrue(H.probe_ok("http://example.test/health"))


if __name__ == "__main__":
    unittest.main()
