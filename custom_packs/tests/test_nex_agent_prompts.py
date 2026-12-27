"""T04 tests: prompt profiles, validation and editor bridge injection (no network)."""
import asyncio
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "spaghui_app"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from node_extensions import Request  # noqa: E402
from custom_packs.nex.nex_agent import bridge as B  # noqa: E402
from custom_packs.nex.nex_agent import prompts as PR  # noqa: E402
from custom_packs.nex.nex_agent import routes as routes_module  # noqa: E402

VALID_IDEOGRAM = {
    "high_level_description": "A cozy reading room",
    "style_description": {"lighting": "warm"},
    "compositional_deconstruction": {
        "background": "warm wooden room with a large window",
        "elements": [
            {"type": "obj", "desc": "a red armchair", "color_palette": ["#aa0000"]},
            {"type": "text", "text": "READ", "desc": "neon sign"},
        ],
    },
}


class PromptProfileTests(unittest.TestCase):
    def test_profiles_payload_and_system_prompts(self):
        profiles = PR.profiles_payload()
        self.assertEqual([p["id"] for p in profiles], ["text", "ideogram46_json"])
        self.assertIn("JSON", PR.system_prompt_for("ideogram46_json"))
        self.assertTrue(PR.system_prompt_for("text"))
        with self.assertRaises(ValueError):
            PR.get_profile("missing")
        with self.assertRaises(ValueError):
            PR.system_prompt_for("missing")

    def test_text_profile_validation(self):
        self.assertEqual(PR.validate_prompt("text", "  a cat  "), "a cat")
        with self.assertRaises(ValueError):
            PR.validate_prompt("text", "   ")
        with self.assertRaises(ValueError):
            PR.validate_prompt("text", None)

    def test_ideogram_validation_accepts_fenced_and_normalizes(self):
        raw = "Here is the prompt:\n```json\n" + json.dumps(VALID_IDEOGRAM) + "\n```\nDone."
        normalized = PR.validate_prompt("ideogram46_json", raw)
        data = json.loads(normalized)
        self.assertEqual(data["high_level_description"], "A cozy reading room")
        self.assertEqual(data["style_description"], {"lighting": "warm"})
        elements = data["compositional_deconstruction"]["elements"]
        self.assertEqual(elements[0], {"type": "obj", "desc": "a red armchair", "color_palette": ["#aa0000"]})
        self.assertEqual(elements[1]["text"], "READ")
        # normalisation is compact and idempotent
        self.assertEqual(PR.validate_prompt("ideogram46_json", normalized), normalized)

    def test_ideogram_validation_rejects_invalid_shapes(self):
        cases = [
            "not json at all",
            json.dumps({"high_level_description": "x"}),
            json.dumps({"high_level_description": "x", "compositional_deconstruction": {
                "background": "", "elements": []}}),
            json.dumps({"high_level_description": "x", "compositional_deconstruction": {
                "background": "b", "elements": [{"type": "text", "desc": "sign"}]}}),
            json.dumps({"high_level_description": "x", "compositional_deconstruction": {
                "background": "b", "elements": [{"type": "bad", "desc": "d"}]}}),
            '{"high_level_description": "x", "compositional_deconstruction": {"background": "b", "elements": [',
        ]
        for raw in cases:
            with self.subTest(raw=raw[:40]):
                with self.assertRaises(ValueError):
                    PR.validate_prompt("ideogram46_json", raw)

    def test_ideogram_skips_malformed_first_object(self):
        raw = "{broken} " + json.dumps(VALID_IDEOGRAM)
        data = json.loads(PR.validate_prompt("ideogram46_json", raw))
        self.assertEqual(data["high_level_description"], "A cozy reading room")


class BridgeTests(unittest.TestCase):
    def test_command_posts_local_without_origin(self):
        captured = {}

        def fake_urlopen(request, timeout=15.0):
            captured["url"] = request.full_url
            captured["headers"] = {k.lower(): v for k, v in request.header_items()}
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return io.BytesIO(json.dumps({"ok": True}).encode())

        with mock.patch.object(B.urllib.request, "urlopen", fake_urlopen):
            result = B.command({"action": "list_tabs"}, port=1234)
        self.assertEqual(result, {"ok": True})
        self.assertEqual(captured["url"], "http://127.0.0.1:1234/api/mcp/editor/command")
        self.assertEqual(captured["headers"]["x-spaghui-editor"], "1")
        self.assertNotIn("origin", captured["headers"])
        self.assertEqual(captured["body"]["action"], "list_tabs")

    def test_command_rejects_unknown_action_before_http(self):
        with self.assertRaises(B.BridgeError):
            B.command({"action": "shell"})

    def test_command_maps_http_errors(self):
        def http_error(code, message):
            def raise_it(request, timeout=15.0):
                raise urllib.error.HTTPError(
                    request.full_url, code, "err", {},
                    io.BytesIO(json.dumps({"error": message}).encode()),
                )
            return raise_it

        with mock.patch.object(B.urllib.request, "urlopen", http_error(403, "forbidden")):
            with self.assertRaises(B.BridgeError) as ctx:
                B.command({"action": "list_tabs"}, port=1)
        self.assertIn("MCP access is disabled", str(ctx.exception))
        with mock.patch.object(B.urllib.request, "urlopen", http_error(409, "No shared SpaghUI editor is connected.")):
            with self.assertRaises(B.BridgeError) as ctx:
                B.command({"action": "list_tabs"}, port=1)
        self.assertIn("editor", str(ctx.exception).lower())

    def test_saved_port_reads_hint_file(self):
        with tempfile.TemporaryDirectory() as folder:
            hint = Path(folder) / "server.json"
            hint.write_text(json.dumps({"port": 45678}), encoding="utf-8")
            with mock.patch.object(B, "SERVER_HINT", hint):
                self.assertEqual(B.saved_port(), 45678)
            hint.write_text("not json", encoding="utf-8")
            with mock.patch.object(B, "SERVER_HINT", hint):
                self.assertEqual(B.saved_port(), B.DEFAULT_PORT)

    def test_editable_targets_filters_fields_and_own_node(self):
        inspect_result = {
            "tab_id": "tab-1", "revision": "rev-1",
            "nodes": [
                {"id": "n1", "type": "text", "name": "Text", "cluster_path": "",
                 "params": {"text": "hello", "count": 3}},
                {"id": "n2", "type": "nex_agent", "name": "nexAgent", "params": {"session_id": "s", "text": "x"}},
                {"id": "n3", "type": "fibo", "name": "FIBO", "cluster_path": "c1",
                 "params": {"prompt": "a cat", "json": "{}"}},
            ],
        }
        def fake_command(payload, **kwargs):
            if payload["action"] == "list_editors":
                return {"editors": [{"editor_id": "ed-1", "title": "SpaghUI", "visible": True, "focused": True}]}
            return inspect_result

        with mock.patch.object(B, "command", fake_command):
            result = B.editable_targets(port=1)
        self.assertEqual(result["editor_id"], "ed-1")
        self.assertEqual(result["tab_id"], "tab-1")
        self.assertEqual(result["revision"], "rev-1")
        keys = [(t["node_id"], t["param"]) for t in result["targets"]]
        self.assertEqual(keys, [("n1", "text"), ("n3", "prompt"), ("n3", "json")])
        self.assertEqual(result["targets"][1]["cluster_path"], "c1")

    def test_apply_prompt_uses_edit_tab_set_operation(self):
        inspect_result = {
            "tab_id": "tab-1", "revision": "rev-1",
            "nodes": [{"id": "n1", "type": "text", "name": "Text", "cluster_path": "",
                       "params": {"text": "old"}}],
        }
        calls = []

        def fake_command(payload, **kwargs):
            calls.append(payload)
            if payload["action"] == "list_editors":
                return {"editors": [{"editor_id": "ed-1", "title": "SpaghUI", "visible": True, "focused": True}]}
            if payload["action"] == "inspect_tab":
                return inspect_result
            return {"revision": "rev-2", "changed": True}

        with mock.patch.object(B, "command", fake_command):
            result = B.apply_prompt("n1", "text", "new prompt", port=1)
        self.assertEqual(result["revision"], "rev-2")
        self.assertTrue(result["ok"])
        edit = [call for call in calls if call["action"] == "edit_tab"][0]
        self.assertEqual(edit["editor_id"], "ed-1")
        self.assertEqual(edit["action"], "edit_tab")
        self.assertEqual(edit["tab_id"], "tab-1")
        self.assertEqual(edit["revision"], "rev-1")
        self.assertEqual(edit["operations"], [{"op": "set", "id": "n1", "params": {"text": "new prompt"}}])

    def test_apply_prompt_rejects_unknown_target_without_edit(self):
        inspect_result = {
            "tab_id": "tab-1", "revision": "rev-1",
            "nodes": [{"id": "n1", "type": "text", "name": "Text", "cluster_path": "",
                       "params": {"count": 3}}],
        }
        def fake_command(payload, **kwargs):
            if payload["action"] == "list_editors":
                return {"editors": [{"editor_id": "ed-1", "title": "SpaghUI"}]}
            return inspect_result

        with mock.patch.object(B, "command", side_effect=fake_command) as cmd:
            with self.assertRaises(ValueError):
                B.apply_prompt("n1", "text", "x", port=1)
        self.assertEqual([call.args[0]["action"] for call in cmd.call_args_list],
                         ["list_editors", "inspect_tab"])

    def test_multiple_editors_picks_focused_and_rejects_ambiguity(self):
        editors = [
            {"editor_id": "ed-1", "title": "A", "visible": True, "focused": False},
            {"editor_id": "ed-2", "title": "B", "visible": True, "focused": True},
        ]
        with mock.patch.object(B, "command", return_value={"editors": editors}):
            self.assertEqual(B.select_editor(port=1), "ed-2")
        ambiguous = [
            {"editor_id": "ed-1", "title": "A", "visible": True, "focused": True},
            {"editor_id": "ed-2", "title": "B", "visible": True, "focused": True},
        ]
        with mock.patch.object(B, "command", return_value={"editors": ambiguous}):
            with self.assertRaises(B.BridgeError) as ctx:
                B.select_editor(port=1)
        self.assertIn("Plusieurs fenêtres", str(ctx.exception))
        with mock.patch.object(B, "command", return_value={"editors": []}):
            with self.assertRaises(B.BridgeError) as ctx:
                B.select_editor(port=1)
        self.assertIn("No shared SpaghUI editor", str(ctx.exception))


class InjectionRouteTests(unittest.TestCase):
    def _call(self, method, path, body=None):
        path_only = path.split("?", 1)[0]
        found = routes_module.ROUTES.match(method, path_only)
        self.assertIsNotNone(found)
        callback, info = found
        raw = json.dumps(body).encode("utf-8") if body is not None else b""
        result = callback(Request(path, raw, info, headers={}))
        if asyncio.iscoroutine(result):
            result = asyncio.run(result)
        return result.status, json.loads(result.body.decode("utf-8"))

    def test_targets_route(self):
        with mock.patch.object(routes_module.bridge, "editable_targets",
                               return_value={"tab_id": "t", "revision": "r", "targets": []}):
            status, payload = self._call("GET", "/api/nex_agent/targets")
        self.assertEqual(status, 200)
        self.assertEqual(payload["tab_id"], "t")

    def test_apply_route_validates_before_bridge(self):
        with mock.patch.object(routes_module.bridge, "apply_prompt") as apply:
            status, payload = self._call("POST", "/api/nex_agent/apply", {
                "node_id": "n1", "param": "prompt", "text": "not json",
                "prompt_profile": "ideogram46_json",
            })
        self.assertEqual(status, 400)
        self.assertIn("Ideogram", payload["error"])
        apply.assert_not_called()

    def test_apply_route_normalizes_and_forwards(self):
        with mock.patch.object(routes_module.bridge, "apply_prompt",
                               return_value={"ok": True, "revision": "rev-2"}) as apply:
            status, payload = self._call("POST", "/api/nex_agent/apply", {
                "node_id": "n1", "param": "prompt",
                "text": json.dumps(VALID_IDEOGRAM), "prompt_profile": "ideogram46_json",
            })
        self.assertEqual(status, 200)
        self.assertEqual(payload["prompt_profile"], "ideogram46_json")
        forwarded = apply.call_args.args[2]
        self.assertEqual(json.loads(forwarded)["high_level_description"], "A cozy reading room")

    def test_apply_route_reports_bridge_failure(self):
        with mock.patch.object(routes_module.bridge, "apply_prompt",
                               side_effect=routes_module.bridge.BridgeError("MCP access is disabled")):
            status, payload = self._call("POST", "/api/nex_agent/apply", {
                "node_id": "n1", "param": "prompt", "text": "hello", "prompt_profile": "text",
            })
        self.assertEqual(status, 400)
        self.assertIn("MCP access is disabled", payload["error"])


if __name__ == "__main__":
    unittest.main()
