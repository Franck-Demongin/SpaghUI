"""PRD-017 T04 tests: Code allowlist, sandbox routes and subprocess validation."""
import asyncio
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
from custom_packs.nex.nex_agent.ateliers import get_atelier  # noqa: E402
from custom_packs.nex.nex_agent.runtime import AgentRuntime  # noqa: E402
from custom_packs.nex.nex_agent.sessions import SessionStore  # noqa: E402
from custom_packs.nex.nex_agent.tools import ToolError  # noqa: E402
from custom_packs.nex.nex_agent.tools.validation import validate_sandbox_node  # noqa: E402

VALID_DRAFT = '''from nodes import Node

def process(params, *linked, node_context=None):
    return {"out": "ok"}

NODE = Node("nexDemo", "◉", "nex", process,
            outputs=(("out", "Out"),), output_types={"out": "text"})
NODES = {"nex_demo": NODE}
WEB_MODULES = {"nex_demo": "panel.js"}
'''


def _write_draft(root: Path, name: str, init: str, js: str = "export const ready = true;\n") -> Path:
    if not (root / "nodes").exists():
        (root / "nodes").symlink_to(ROOT / "nodes", target_is_directory=True)
    folder = root / "data" / "custom_nodes" / "nex_agent_sandbox" / "projects" / name
    (folder / "web").mkdir(parents=True, exist_ok=True)
    (folder / "__init__.py").write_text(init, encoding="utf-8")
    (folder / "web" / "panel.js").write_text(js, encoding="utf-8")
    return folder


def _call_route(method, path, body=None):
    path_only = path.split("?", 1)[0]
    found = routes_module.ROUTES.match(method, path_only)
    if found is None:
        raise AssertionError(f"route not found: {method} {path}")
    callback, info = found
    raw = json.dumps(body).encode("utf-8") if body is not None else b""
    request = Request(path, raw, info, headers={})
    result = callback(request)
    if asyncio.iscoroutine(result):
        result = asyncio.run(result)
    return result.status, json.loads(result.body.decode("utf-8"))


class CodeAtelierBackendTests(unittest.TestCase):
    def test_allowlist_and_sandbox_helpers(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = AgentRuntime(SessionStore(root / "sessions"), project_root=root, env={})
            prompt_registry, prompt_fs = rt._tools_for(get_atelier("prompt"))
            self.assertEqual(prompt_registry.names(), [])
            self.assertIsNone(prompt_fs)
            code_registry, _ = rt._tools_for(get_atelier("code"))
            self.assertEqual(code_registry.names(), [
                "list_directory", "read_text_file", "search_files",
                "write_text_file", "edit_text_file", "validate_sandbox_node",
            ])
            draft = _write_draft(root, "demo", VALID_DRAFT)
            listing = rt.sandbox_listing()
            paths = {item["path"]: item["type"] for item in listing}
            self.assertEqual(paths.get("projects"), "dir")
            self.assertEqual(paths.get("projects/demo/web/panel.js"), "file")
            read = rt.sandbox_read("projects/demo/__init__.py")
            self.assertIn("NODE = Node", read["content"])
            with self.assertRaises(ValueError):
                rt.sandbox_read("../outside.txt")
            self.assertTrue(draft.is_dir())

    def test_validation_success_and_failures_in_subprocess(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sandbox = root / "data" / "custom_nodes" / "nex_agent_sandbox"
            _write_draft(root, "demo", VALID_DRAFT)
            result = validate_sandbox_node(root, sandbox, "projects/demo")
            self.assertTrue(result.startswith("OK:"), result)
            self.assertIn("nex_demo", result)
            self.assertIn("1 JS file(s) checked", result)

            _write_draft(root, "syntax", "def broken(:\n")
            bad = validate_sandbox_node(root, sandbox, "projects/syntax")
            self.assertTrue(bad.startswith("FAILED:"), bad)
            self.assertIn("Python syntax error", bad)

            _write_draft(root, "nonode", "VALUE = 1\n")
            nonode = validate_sandbox_node(root, sandbox, "projects/nonode")
            self.assertTrue(nonode.startswith("FAILED:"), nonode)
            self.assertIn("Invalid node definition", nonode)

            _write_draft(root, "badjs", VALID_DRAFT.replace("panel.js", "panel.js"), js="export const = ;\n")
            badjs = validate_sandbox_node(root, sandbox, "projects/badjs")
            self.assertTrue(badjs.startswith("FAILED:"), badjs)
            self.assertIn("JS syntax error", badjs)

            with self.assertRaises(ToolError):
                validate_sandbox_node(root, sandbox, "../outside")

    def test_sandbox_and_validate_routes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = AgentRuntime(SessionStore(root / "sessions"), project_root=root,
                              env={}, settings_path_fn=lambda: root / "settings.toml")
            _write_draft(root, "demo", VALID_DRAFT)
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, files = _call_route("GET", "/api/nex_agent/code/sandbox/files")
                self.assertEqual(status, 200)
                self.assertTrue(any(item["path"] == "projects/demo" for item in files["files"]))
                status, content = _call_route(
                    "GET", "/api/nex_agent/code/sandbox/file?path=projects/demo/__init__.py")
                self.assertEqual(status, 200)
                self.assertIn("NODE = Node", content["content"])
                status, error = _call_route(
                    "GET", "/api/nex_agent/code/sandbox/file?path=../secret.txt")
                self.assertEqual(status, 404)
                status, validated = _call_route(
                    "POST", "/api/nex_agent/code/validate", {"path": "projects/demo"})
                self.assertEqual(status, 200)
                self.assertTrue(validated["ok"])
                self.assertIn("OK:", validated["result"])



    def test_direct_marked_project_listing_tree_file_and_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = AgentRuntime(SessionStore(root / "sessions"), project_root=root, env={})
            draft = _write_draft(root, "demo", VALID_DRAFT)
            # New layout: direct child of data/custom_nodes with sandbox marker.
            direct = root / "data" / "custom_nodes" / "switcher"
            direct.mkdir(parents=True)
            (direct / ".nex_agent_sandbox.json").write_text('{"version": 1}\n', encoding="utf-8")
            (direct / "web").mkdir()
            (direct / "__init__.py").write_text(VALID_DRAFT, encoding="utf-8")
            (direct / "web" / "panel.js").write_text("export const ok = true;\n", encoding="utf-8")
            # Existing real pack without marker is not listed or treated as sandbox.
            real = root / "data" / "custom_nodes" / "real"
            real.mkdir()
            (real / "__init__.py").write_text("VALUE = 1\n", encoding="utf-8")
            projects = rt.list_sandbox_projects()
            self.assertEqual([p["name"] for p in projects], ["switcher"])
            tree = rt.sandbox_project_tree("switcher")
            self.assertEqual(tree["depth"], 0)
            names = {entry["name"]: entry["type"] for entry in tree["entries"]}
            self.assertEqual(names.get("web"), "dir")
            self.assertEqual(names.get("__init__.py"), "file")
            self.assertNotIn(".nex_agent_sandbox.json", names)
            sub = rt.sandbox_project_tree("switcher", "web")
            self.assertEqual(sub["depth"], 1)
            self.assertEqual(sub["entries"][0]["path"], "web/panel.js")
            content = rt.sandbox_project_read("switcher", "__init__.py")
            self.assertIn("NODES", content["content"])
            with self.assertRaises(ValueError):
                rt.sandbox_project_tree("../real")
            with self.assertRaises(ValueError):
                rt.sandbox_project_tree("switcher", "..")
            with self.assertRaises(ValueError):
                rt.sandbox_project_read("switcher", "../real/__init__.py")
            with self.assertRaises(ValueError):
                rt.sandbox_project_tree("real")
            self.assertTrue(rt.validate_sandbox("switcher").startswith("OK:"))
            self.assertTrue(rt.validate_sandbox("data/custom_nodes/switcher").startswith("OK:"))
            with self.assertRaises(ToolError):
                rt.validate_sandbox("real")
            # New direct marked projects are recognized as sandbox for auto-HITL scope.
            self.assertTrue(rt._is_sandbox_path(direct / "web" / "panel.js"))
            self.assertFalse(rt._is_sandbox_path(real / "__init__.py"))
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, payload = _call_route("GET", "/api/nex_agent/code/projects")
                self.assertEqual([p["name"] for p in payload["projects"]], ["switcher"])
                status, tree_payload = _call_route(
                    "GET", "/api/nex_agent/code/projects/tree?project=switcher&path=web")
                self.assertEqual(tree_payload["depth"], 1)
                status, file_payload = _call_route(
                    "GET", "/api/nex_agent/code/projects/file?project=switcher&path=__init__.py")
                self.assertIn("NODES", file_payload["content"])
                status, error = _call_route(
                    "GET", "/api/nex_agent/code/projects/file?project=switcher&path=../real/__init__.py")
                self.assertEqual(status, 404)

if __name__ == "__main__":
    unittest.main()
