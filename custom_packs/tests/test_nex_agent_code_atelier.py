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
NODES = {"sandbox_demo": NODE}
WEB_MODULES = {"sandbox_demo": "panel.js"}
'''


def _write_draft(root: Path, name: str, init: str, js: str = "export function render(panel, context) {}\n") -> Path:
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
            record = {"id": "s_test", "atelier": "prompt", "entries": []}
            prompt_registry, prompt_fs = rt._tools_for(get_atelier("prompt"), record=record)
            self.assertEqual(prompt_registry.names(), ["read_resource"])
            self.assertIsNone(prompt_fs)
            code_registry, _ = rt._tools_for(get_atelier("code"), record=record)
            self.assertEqual(code_registry.names(), [
                "read_guide", "list_directory", "read_text_file", "search_files",
                "write_text_file", "edit_text_file", "validate_sandbox_node",
                "read_resource",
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
            self.assertIn("sandbox_demo", result)
            self.assertIn("1 JS file(s) checked", result)

            _write_draft(root, "syntax", "def broken(:\n")
            bad = validate_sandbox_node(root, sandbox, "projects/syntax")
            self.assertTrue(bad.startswith("FAILED:"), bad)
            self.assertIn("Python syntax error", bad)

            _write_draft(root, "nonode", "VALUE = 1\n")
            nonode = validate_sandbox_node(root, sandbox, "projects/nonode")
            self.assertTrue(nonode.startswith("FAILED:"), nonode)
            self.assertIn("NODES mapping is required", nonode)
            self.assertIn("Hint:", nonode)
            self.assertIn("Example:", nonode)
            self.assertIn('read_guide("node-api")', nonode)

            _write_draft(root, "badjs", VALID_DRAFT, js="export function render(panel, context) {}\nexport const = ;\n")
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



    def test_common_sandbox_pack_projects_tree_web_and_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = AgentRuntime(SessionStore(root / "sessions"), project_root=root, env={})
            _write_draft(root, "demo", VALID_DRAFT)
            sandbox = root / "data" / "custom_nodes" / "nex_agent_sandbox"
            direct = sandbox / "switcher"
            direct.mkdir(parents=True)
            (sandbox / "web" / "switcher").mkdir(parents=True)
            switcher_draft = VALID_DRAFT.replace('"panel.js"', '"switcher/panel.js"')
            (direct / "__init__.py").write_text(switcher_draft, encoding="utf-8")
            (sandbox / "web" / "switcher" / "panel.js").write_text("export function render(panel, context) {}\n", encoding="utf-8")
            # Existing real pack outside the sandbox root is never listed as a project.
            real = root / "data" / "custom_nodes" / "nex"
            real.mkdir(parents=True)
            (real / "__init__.py").write_text("VALUE = 1\n", encoding="utf-8")
            projects = rt.list_sandbox_projects()
            names = [p["name"] for p in projects]
            self.assertIn("switcher", names)
            self.assertNotIn("nex", names)
            tree = rt.sandbox_project_tree("switcher")
            self.assertEqual(tree["depth"], 0)
            entries = {entry["name"]: entry for entry in tree["entries"]}
            self.assertEqual(entries.get("web", {}).get("type"), "dir")
            self.assertIn("__init__.py", entries)
            self.assertNotIn(".nex_agent_sandbox.json", entries)
            web_tree = rt.sandbox_project_tree("switcher", "web")
            self.assertEqual(web_tree["depth"], 1)
            self.assertEqual(web_tree["entries"][0]["path"], "web/panel.js")
            content = rt.sandbox_project_read("switcher", "__init__.py")
            self.assertIn("NODES", content["content"])
            web_content = rt.sandbox_project_read("switcher", "web/panel.js")
            self.assertIn("export function render", web_content["content"])
            with self.assertRaises(ValueError):
                rt.sandbox_project_tree("../nex")
            with self.assertRaises(ValueError):
                rt.sandbox_project_tree("switcher", "..")
            with self.assertRaises(ValueError):
                rt.sandbox_project_read("switcher", "../nex/__init__.py")
            with self.assertRaises(ValueError):
                rt.sandbox_project_tree("nex")
            self.assertTrue(rt.validate_sandbox("switcher").startswith("OK:"))
            self.assertTrue(rt.validate_sandbox("data/custom_nodes/nex_agent_sandbox/switcher").startswith("OK:"))
            with self.assertRaises(ToolError):
                rt.validate_sandbox("data/custom_nodes/nex")
            self.assertTrue(rt._is_sandbox_path(direct / "__init__.py"))
            self.assertTrue(rt._is_sandbox_path(sandbox / "web" / "switcher" / "panel.js"))
            self.assertFalse(rt._is_sandbox_path(real / "__init__.py"))
            with mock.patch.object(routes_module, "get_runtime", return_value=rt):
                status, payload = _call_route("GET", "/api/nex_agent/code/projects")
                self.assertIn("switcher", [p["name"] for p in payload["projects"]])
                status, tree_payload = _call_route(
                    "GET", "/api/nex_agent/code/projects/tree?project=switcher&path=web")
                self.assertEqual(tree_payload["depth"], 1)
                status, file_payload = _call_route(
                    "GET", "/api/nex_agent/code/projects/file?project=switcher&path=web/panel.js")
                self.assertIn("export function render", file_payload["content"])
                status, error = _call_route(
                    "GET", "/api/nex_agent/code/projects/file?project=switcher&path=../nex/__init__.py")
                self.assertEqual(status, 404)



    def test_validation_rejects_missing_render_export_and_lit_import(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            if not (root / "nodes").exists():
                (root / "nodes").symlink_to(ROOT / "nodes", target_is_directory=True)
            sandbox = root / "data" / "custom_nodes" / "nex_agent_sandbox"
            for name, js in (
                ("norender", "export const ready = true;\n"),
                ("lit", 'import { html } from "/js/vendor/lit-all.min.js";\nexport function render(panel, context) {}\n'),
            ):
                folder_project = sandbox / name
                web_project = sandbox / "web" / name
                folder_project.mkdir(parents=True)
                web_project.mkdir(parents=True)
                (folder_project / "__init__.py").write_text(
                    VALID_DRAFT.replace('"sandbox_demo"', f'"sandbox_{name}"')
                    .replace('"panel.js"', f'"{name}/panel.js"'), encoding="utf-8")
                (web_project / "panel.js").write_text(js, encoding="utf-8")
            result = validate_sandbox_node(root, sandbox, "norender")
            self.assertTrue(result.startswith("FAILED:"), result)
            self.assertIn("render(panel, context)", result)
            result = validate_sandbox_node(root, sandbox, "lit")
            self.assertTrue(result.startswith("FAILED:"), result)
            self.assertIn("Lit", result)

    def test_read_guide_topics_environment_and_unknown_topic(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rt = AgentRuntime(SessionStore(root / "sessions"), project_root=root, env={})
            registry, _ = rt._tools_for(get_atelier("code"))
            for topic in ("architecture", "standards", "node-api", "web-panel", "routes", "policies", "examples"):
                with self.subTest(topic=topic):
                    text = registry.execute("read_guide", {"topic": topic})
                    self.assertTrue(len(text) > 100)
            env = registry.execute("read_guide", {"topic": "environment"})
            self.assertIn("SpaghUI root", env)
            self.assertIn("Sandbox pack", env)
            self.assertIn("read_guide", env)
            self.assertIn("policies", env)
            self.assertIn("standards", env)
            with self.assertRaises(ToolError):
                registry.execute("read_guide", {"topic": "unknown"})
            # The Code system prompt must point to the guide and hard rules.
            prompt = get_atelier("code").system_prompt()
            self.assertIn("read_guide", prompt)
            self.assertIn("Never install dependencies", prompt)
            self.assertIn('read_guide("standards")', prompt)
            self.assertIn("nex_agent_sandbox", prompt)

if __name__ == "__main__":
    unittest.main()
