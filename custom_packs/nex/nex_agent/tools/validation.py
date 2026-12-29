"""Bounded subprocess validation for custom-node drafts in the Code sandbox."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from .blacklist import canonical_path
from .registry import ToolError, ToolSpec

IMPORT_TIMEOUT_S = 30
NODE_CHECK_TIMEOUT_S = 15

_IMPORT_SCRIPT = r"""
import importlib.util, json, sys
from pathlib import Path
folder = Path(sys.argv[1]).resolve()
root = Path(sys.argv[2]).resolve()
pack_web = Path(sys.argv[3]).resolve()
sys.path.insert(0, str(root / "spaghui_app"))
sys.path.insert(0, str(root))
init = folder / "__init__.py"
spec = importlib.util.spec_from_file_location(
    "_nex_sandbox_check", init, submodule_search_locations=[str(folder)]
)
if spec is None or spec.loader is None:
    raise RuntimeError("Cannot create import spec for draft.")
module = importlib.util.module_from_spec(spec)
sys.modules["_nex_sandbox_check"] = module
spec.loader.exec_module(module)
from nodes import Node
definitions = getattr(module, "NODES", None)
if definitions is None:
    if hasattr(module, "NODE"):
        raise RuntimeError('Export NODES = {"sandbox_<slug>": NODE} (single NODE export is not enough in the sandbox pack).')
    definitions = {}
if not isinstance(definitions, dict) or not definitions:
    raise RuntimeError('NODES mapping is required, e.g. NODES = {"sandbox_example": NODE}.')
kinds = []
for kind, node in definitions.items():
    if not isinstance(kind, str) or not kind or len(kind) > 48:
        raise RuntimeError(f"Invalid node identifier: {kind!r}")
    if not isinstance(node, Node):
        raise RuntimeError(f"Invalid node definition: {kind!r}")
    if not kind.startswith("sandbox_"):
        raise RuntimeError(f"Sandbox node identifier must start with 'sandbox_': {kind!r}")
    description = node.describe()
    for field_name, field in description["fields"].items():
        if field.get("kind") not in {"text", "number", "select", "boolean", "color"}:
            raise RuntimeError(f"Invalid field kind for {kind}.{field_name}: {field.get('kind')!r}")
    kinds.append(kind)
entries = getattr(module, "WEB_MODULES", {})
if not isinstance(entries, dict):
    raise RuntimeError("WEB_MODULES must be a dict.")
local_web = (folder / "web").resolve()
for kind, rel in entries.items():
    if kind not in definitions:
        raise RuntimeError(f"WEB_MODULES references unknown node: {kind!r}")
    if not isinstance(rel, str) or not rel:
        raise RuntimeError(f"Invalid WEB_MODULES entry for {kind!r}.")
    candidates = []
    for base in (pack_web, local_web):
        target = (base / rel).resolve()
        if target.is_relative_to(base) and target.is_file():
            candidates.append(target)
    if not candidates:
        raise RuntimeError(f"Missing web module: {rel!r} (checked {pack_web} and {local_web})")
routes = getattr(module, "ROUTES", None)
if routes is not None:
    from node_extensions import Routes
    if not isinstance(routes, Routes):
        raise RuntimeError("ROUTES must use node_extensions.Routes.")
print(json.dumps({"ok": True, "nodes": sorted(kinds), "web": entries}))
"""


def _fail(reason: str, *, detail: str = "", hint: str = "", example: str = "",
          guide: str = "") -> str:
    """Format an actionable validation error for the model/user."""
    lines = [f"FAILED: {reason}"]
    if detail:
        lines.append(f"Detail: {detail}")
    if hint:
        lines.append(f"Hint: {hint}")
    if example:
        lines.append(f"Example:\n{example}")
    if guide:
        lines.append(f'Guide: read_guide("{guide}")')
    return "\n".join(lines)


def _runtime_failure(detail: str, folder: Path) -> str:
    """Turn a subprocess traceback into a concise, actionable validation error."""
    lines = [line.strip() for line in detail.splitlines() if line.strip()]
    last = lines[-1] if lines else detail
    if "ModuleNotFoundError" in detail or "No module named" in last:
        return _fail(
            "dependency not available in SpaghUI",
            detail=last,
            hint="Use Python stdlib or a dependency already installed in the SpaghUI core/venv. "
                 "Never install packages; if a new dependency is unavoidable, stop and ask the user.",
            guide="policies",
        )
    if "Sandbox node identifier must start" in detail:
        return _fail(
            last,
            hint='Node ids must use the sandbox_ prefix and be exported in NODES.',
            example='NODES = {"sandbox_example": NODE}',
            guide="node-api",
        )
    if "Invalid node definition" in detail:
        return _fail(
            last,
            hint="NODES must map sandbox_* string ids to nodes.Node instances "
                 "(NODE = Node(...) then NODES = {'sandbox_<slug>': NODE}).",
            example='from nodes import Node\nNODE = Node("Sandbox Example", "◇", "Sandbox", process)\nNODES = {"sandbox_example": NODE}',
            guide="node-api",
        )
    if "Invalid field kind" in detail:
        return _fail(
            last,
            hint='Allowed field kinds are: text, number, select, boolean, color. '
                 'Use "boolean" (not "bool").',
            example='fields={"strict": {"kind": "boolean", "label": "Strict", "default": True}}',
            guide="node-api",
        )
    if "Missing web module" in detail:
        return _fail(
            last,
            hint="Place the panel under nex_agent_sandbox/web/<project>/index.js and declare "
                 "WEB_MODULES with a path relative to nex_agent_sandbox/web/.",
            example='WEB_MODULES = {"sandbox_switcher": "switcher/index.js"}',
            guide="web-panel",
        )
    if "WEB_MODULES references unknown node" in detail or "Invalid WEB_MODULES entry" in detail:
        return _fail(
            last,
            hint="WEB_MODULES keys must match a node id declared in NODES; values are paths "
                 "relative to nex_agent_sandbox/web/.",
            example='WEB_MODULES = {"sandbox_switcher": "switcher/index.js"}',
            guide="web-panel",
        )
    if "must use node_extensions.Routes" in detail:
        return _fail(
            last,
            hint="Create routes with the native Routes helper.",
            example='from node_extensions import Routes, web\nROUTES = Routes()\n\n@ROUTES.get("/api/sandbox_example/status")\nasync def status(request):\n    return web.json_response({"ok": True})',
            guide="routes",
        )
    if "NODES mapping is required" in detail or "single NODE export is not enough" in detail:
        return _fail(
            last,
            hint="Export NODES mapping from the project __init__.py.",
            example='from nodes import Node\nNODE = Node("Sandbox Example", "◇", "Sandbox", process)\nNODES = {"sandbox_example": NODE}',
            guide="node-api",
        )
    return _fail(
        "import/validation error",
        detail=last,
        hint="Fix the reported Python error in the project __init__.py and rerun validate_sandbox_node.",
        guide="node-api",
    )


def resolve_sandbox_folder(project_root: Path, sandbox_root: Path, raw_path: object) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ToolError("path is required.")
    root = Path(project_root).resolve()
    sandbox = Path(sandbox_root).resolve()
    text = raw_path.strip()
    candidate = Path(text).expanduser()
    if candidate.is_absolute():
        resolved = candidate.resolve(strict=False)
        if resolved.is_relative_to(sandbox):
            return resolved
        raise ToolError("Validation path must stay inside the agent sandbox.")
    rooted = (root / candidate).resolve(strict=False)
    if rooted.is_relative_to(sandbox):
        return rooted
    if rooted.exists():
        raise ToolError("Validation path must stay inside the agent sandbox.")
    local = (sandbox / candidate).resolve(strict=False)
    if local.is_relative_to(sandbox):
        return local
    raise ToolError("Validation path must stay inside the agent sandbox.")


def validate_sandbox_node(project_root: Path, sandbox_root: Path, raw_path: object) -> str:
    root = Path(project_root).resolve()
    sandbox = Path(sandbox_root).resolve()
    folder = resolve_sandbox_folder(root, sandbox, raw_path)
    if folder == sandbox or not folder.is_relative_to(sandbox):
        return _fail(
            "validation path must target a sandbox project folder",
            hint='Pass the project name, e.g. validate_sandbox_node("switcher").',
            guide="architecture",
        )
    if not folder.is_dir():
        return _fail(
            f"project folder not found: {folder}",
            hint="Use list_directory on data/custom_nodes/nex_agent_sandbox or read_guide('environment') to see projects.",
            guide="architecture",
        )
    init = folder / "__init__.py"
    if not init.is_file():
        return _fail(
            "project folder must contain __init__.py",
            hint="Create nex_agent_sandbox/<project>/__init__.py exporting NODES and optional WEB_MODULES.",
            example='from nodes import Node\nNODE = Node("Sandbox Example", "◇", "Sandbox", process)\nNODES = {"sandbox_example": NODE}',
            guide="node-api",
        )
    py_files = sorted(path for path in folder.rglob("*.py")
                      if "__pycache__" not in path.parts and not path.is_symlink())
    for path in py_files:
        try:
            source = path.read_text(encoding="utf-8")
            compile(source, str(path), "exec")
        except (OSError, UnicodeError, SyntaxError) as exc:
            return _fail(
                f"Python syntax error in {path.relative_to(folder)}: {exc}",
                hint="Fix the Python syntax at the reported line, then call validate_sandbox_node again.",
                guide="node-api",
            )
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    pack_web = (sandbox / "web").resolve()
    try:
        completed = subprocess.run(
            [sys.executable, "-B", "-c", _IMPORT_SCRIPT, str(folder), str(root), str(pack_web)],
            cwd=str(root), env=env, capture_output=True, text=True,
            timeout=IMPORT_TIMEOUT_S, check=False,
        )
    except subprocess.TimeoutExpired:
        return _fail(
            f"import validation timed out after {IMPORT_TIMEOUT_S}s",
            hint="Avoid heavy/blocking work at import time; keep only lightweight imports and definitions.",
            guide="architecture",
        )
    except OSError as exc:
        return _fail(f"cannot launch import validation: {exc}", guide="architecture")
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        if len(detail) > 1600:
            detail = detail[-1600:]
        return _runtime_failure(detail, folder)
    try:
        payload = json.loads(completed.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        return _fail(f"validation returned unreadable output: {exc}", guide="architecture")
    nodes = payload.get("nodes") or []
    web_entries = payload.get("web") or {}
    for kind, rel in web_entries.items():
        targets = []
        for base in (pack_web, folder / "web"):
            target = (base / rel).resolve()
            if target.is_relative_to(base.resolve()) and target.is_file():
                targets.append(target)
        if not targets:
            return _fail(
                f"missing web module for {kind!r}: {rel!r}",
                hint="Write the panel at nex_agent_sandbox/web/<project>/index.js and use that path in WEB_MODULES.",
                example='WEB_MODULES = {"sandbox_example": "example/index.js"}',
                guide="web-panel",
            )
        source = targets[0].read_text(encoding="utf-8", errors="replace")
        if not re.search(r"\bexport\s+(?:async\s+)?function\s+render\b|\bexport\s+(?:const|let|var)\s+render\b", source):
            return _fail(
                f"web module {rel!r} must export a render(panel, context) function.",
                hint="SpaghUI panels are vanilla ES modules; export a named render(panel, context) function.",
                example='export function render(panel, context) {\n  const box = document.createElement("div");\n  box.textContent = "OK";\n  panel.append(box);\n}',
                guide="web-panel",
            )
        if re.search(r"lit-all|from\s+[\"']/js/|import\s*\(?\s*[\"']/js/", source):
            return _fail(
                f"web module {rel!r} uses an unavailable /js or Lit dependency.",
                hint="Do not use Lit or /js/vendor paths; SpaghUI web UI is vanilla ES modules "
                     "(document.createElement, panel.append, context.*).",
                example='export function render(panel, context) {\n  const box = document.createElement("div");\n  box.textContent = "OK";\n  panel.append(box);\n}',
                guide="web-panel",
            )
    js_files = set(folder.rglob("*.js"))
    project_web = pack_web / folder.name
    if project_web.is_dir():
        js_files.update(project_web.rglob("*.js"))
    js_files = sorted(path for path in js_files
                      if "__pycache__" not in path.parts and not path.is_symlink())
    node_bin = shutil.which("node")
    js_checked = 0
    if js_files:
        if not node_bin:
            return _fail(
                f"JS validation requires node, but it is not on PATH ({len(js_files)} file(s))",
                hint="Install Node or avoid custom JS panels for this draft; validation cannot check JS syntax.",
                guide="policies",
            )
        for path in js_files:
            try:
                source = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                return _fail(f"cannot read JS module {path.name}: {exc}", guide="web-panel")
            try:
                checked = subprocess.run(
                    [node_bin, "--input-type=module", "--check"], input=source,
                    capture_output=True, text=True,
                    timeout=NODE_CHECK_TIMEOUT_S, check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                return _fail(f"JS check failed for {path.name}: {exc}", guide="web-panel")
            if checked.returncode != 0:
                detail = (checked.stderr or checked.stdout or "").strip()[-1000:]
                return _fail(
                    f"JS syntax error in {path.name}:\n{detail}",
                    hint="Fix the reported JS syntax line; the panel runs directly as an ES module in the browser.",
                    guide="web-panel",
                )
            js_checked += 1
    suffix = f", {js_checked} JS file(s) checked" if js_checked else ""
    return f"OK: validated {len(nodes)} node(s) [{', '.join(nodes)}] in {folder.name}{suffix}."


def build_validation_tool(project_root: Path, sandbox_root: Path) -> ToolSpec:
    def handler(args: dict[str, Any]) -> str:
        try:
            return validate_sandbox_node(project_root, sandbox_root, args.get("path"))
        except ToolError as exc:
            return _fail(
                str(exc),
                hint='Pass a sandbox project name (e.g. "switcher") or data/custom_nodes/nex_agent_sandbox/<project>.',
                guide="architecture",
            )

    return ToolSpec(
        "validate_sandbox_node",
        "Validate a sandbox draft node in a bounded subprocess (compile/import/schema/JS).",
        {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Sandbox project name or folder inside data/custom_nodes/nex_agent_sandbox (e.g. switcher).",
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        },
        handler,
    )
