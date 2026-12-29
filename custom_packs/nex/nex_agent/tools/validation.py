"""Bounded subprocess validation for custom-node drafts in the Code sandbox."""
from __future__ import annotations

import json
import os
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
    definitions = {"node": getattr(module, "NODE", None)}
if not isinstance(definitions, dict) or not definitions:
    raise RuntimeError("Pack must export NODE or a non-empty NODES mapping.")
kinds = []
for kind, node in definitions.items():
    if not isinstance(kind, str) or not kind or len(kind) > 48:
        raise RuntimeError(f"Invalid node identifier: {kind!r}")
    if not isinstance(node, Node):
        raise RuntimeError(f"Invalid node definition: {kind!r}")
    node.describe()
    kinds.append(kind)
entries = getattr(module, "WEB_MODULES", {})
if not isinstance(entries, dict):
    raise RuntimeError("WEB_MODULES must be a dict.")
web = (folder / "web").resolve()
for kind, rel in entries.items():
    if not isinstance(rel, str) or not rel:
        raise RuntimeError(f"Invalid WEB_MODULES entry for {kind!r}.")
    target = (web / rel).resolve()
    if not target.is_relative_to(web):
        raise RuntimeError(f"WEB_MODULES entry escapes web/: {rel!r}")
    if not target.is_file():
        raise RuntimeError(f"Missing web module: {rel!r}")
routes = getattr(module, "ROUTES", None)
if routes is not None:
    from node_extensions import Routes
    if not isinstance(routes, Routes):
        raise RuntimeError("ROUTES must use node_extensions.Routes.")
print(json.dumps({"ok": True, "nodes": sorted(kinds)}))
"""


SANDBOX_PROJECT_MARKER = ".nex_agent_sandbox.json"


def _marked_project_for(projects_root: Path, candidate: Path) -> tuple[Path, Path] | None:
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(projects_root):
        return None
    rel = resolved.relative_to(projects_root)
    if not rel.parts:
        return None
    project = projects_root / rel.parts[0]
    marker = project / SANDBOX_PROJECT_MARKER
    if (project.is_symlink() or not project.is_dir() or marker.is_symlink()
            or not marker.is_file()):
        return None
    return project, resolved


def resolve_sandbox_folder(project_root: Path, sandbox_root: Path, raw_path: object) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ToolError("path is required.")
    root = Path(project_root).resolve()
    sandbox = Path(sandbox_root).resolve()
    projects_root = (root / "data" / "custom_nodes").resolve()
    text = raw_path.strip()
    candidate = Path(text).expanduser()
    if candidate.is_absolute():
        resolved = candidate.resolve(strict=False)
        if _marked_project_for(projects_root, resolved) is not None:
            return resolved
        if resolved.is_relative_to(sandbox):
            return resolved
        raise ToolError("Validation path must stay inside the agent sandbox.")
    # New layout: project slug or data/custom_nodes/<project>/... directly.
    for base in (root, projects_root):
        resolved = (base / candidate).resolve(strict=False)
        if _marked_project_for(projects_root, resolved) is not None:
            return resolved
        if resolved.is_relative_to(projects_root):
            rel = resolved.relative_to(projects_root)
            project = projects_root / rel.parts[0] if rel.parts else None
            if project is not None and project.exists():
                raise ToolError("Validation path must stay inside a marked sandbox project.")
    # Legacy nested sandbox: data/custom_nodes/nex_agent_sandbox/projects/<name>.
    legacy = (sandbox / candidate).resolve(strict=False)
    if legacy.is_relative_to(sandbox):
        return legacy
    raise ToolError("Validation path must stay inside the agent sandbox.")


def validate_sandbox_node(project_root: Path, sandbox_root: Path, raw_path: object) -> str:
    root = Path(project_root).resolve()
    folder = resolve_sandbox_folder(root, sandbox_root, raw_path)
    if not folder.is_dir():
        return f"FAILED: draft folder not found: {folder}"
    init = folder / "__init__.py"
    if not init.is_file():
        return "FAILED: draft folder must contain __init__.py."
    py_files = sorted(path for path in folder.rglob("*.py")
                      if "__pycache__" not in path.parts and not path.is_symlink())
    for path in py_files:
        try:
            source = path.read_text(encoding="utf-8")
            compile(source, str(path), "exec")
        except (OSError, UnicodeError, SyntaxError) as exc:
            return f"FAILED: Python syntax error in {path.relative_to(folder)}: {exc}"
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        completed = subprocess.run(
            [sys.executable, "-B", "-c", _IMPORT_SCRIPT, str(folder), str(root)],
            cwd=str(root), env=env, capture_output=True, text=True,
            timeout=IMPORT_TIMEOUT_S, check=False,
        )
    except subprocess.TimeoutExpired:
        return f"FAILED: import validation timed out after {IMPORT_TIMEOUT_S}s."
    except OSError as exc:
        return f"FAILED: cannot launch import validation: {exc}"
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        if len(detail) > 1600:
            detail = detail[-1600:]
        return f"FAILED: import/validation error:\n{detail}"
    try:
        payload = json.loads(completed.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        return f"FAILED: validation returned unreadable output: {exc}"
    nodes = payload.get("nodes") or []
    js_files = sorted(path for path in folder.rglob("*.js")
                      if "__pycache__" not in path.parts and not path.is_symlink())
    node_bin = shutil.which("node")
    js_checked = 0
    if js_files:
        if not node_bin:
            return f"FAILED: JS validation requires node, but it is not on PATH ({len(js_files)} file(s))."
        for path in js_files:
            try:
                try:
                    source = path.read_text(encoding="utf-8")
                except (OSError, UnicodeError) as exc:
                    return f"FAILED: cannot read JS module {path.relative_to(folder)}: {exc}"
                checked = subprocess.run(
                    [node_bin, "--input-type=module", "--check"], input=source,
                    capture_output=True, text=True,
                    timeout=NODE_CHECK_TIMEOUT_S, check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                return f"FAILED: JS check failed for {path.relative_to(folder)}: {exc}"
            if checked.returncode != 0:
                detail = (checked.stderr or checked.stdout or "").strip()[-1000:]
                return f"FAILED: JS syntax error in {path.relative_to(folder)}:\n{detail}"
            js_checked += 1
    suffix = f", {js_checked} JS file(s) checked" if js_checked else ""
    return f"OK: validated {len(nodes)} node(s) [{', '.join(nodes)}] in {folder.name}{suffix}."


def build_validation_tool(project_root: Path, sandbox_root: Path) -> ToolSpec:
    def handler(args: dict[str, Any]) -> str:
        return validate_sandbox_node(project_root, sandbox_root, args.get("path"))

    return ToolSpec(
        "validate_sandbox_node",
        "Validate a sandbox draft node in a bounded subprocess (compile/import/schema/JS).",
        {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Draft folder inside data/custom_nodes/nex_agent_sandbox (e.g. projects/demo).",
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        },
        handler,
    )
