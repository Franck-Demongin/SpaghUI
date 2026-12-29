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
    definitions = {"node": getattr(module, "NODE", None)}
if not isinstance(definitions, dict) or not definitions:
    raise RuntimeError("Pack must export NODE or a non-empty NODES mapping.")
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
        return "FAILED: validation path must target a sandbox project folder."
    if not folder.is_dir():
        return f"FAILED: project folder not found: {folder}"
    init = folder / "__init__.py"
    if not init.is_file():
        return "FAILED: project folder must contain __init__.py."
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
    pack_web = (sandbox / "web").resolve()
    try:
        completed = subprocess.run(
            [sys.executable, "-B", "-c", _IMPORT_SCRIPT, str(folder), str(root), str(pack_web)],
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
    web_entries = payload.get("web") or {}
    for kind, rel in web_entries.items():
        targets = []
        for base in (pack_web, folder / "web"):
            target = (base / rel).resolve()
            if target.is_relative_to(base.resolve()) and target.is_file():
                targets.append(target)
        if not targets:
            return f"FAILED: missing web module for {kind!r}: {rel!r}"
        source = targets[0].read_text(encoding="utf-8", errors="replace")
        if not re.search(r"\bexport\s+(?:async\s+)?function\s+render\b|\bexport\s+(?:const|let|var)\s+render\b", source):
            return f"FAILED: web module {rel!r} must export a render(panel, context) function."
        if re.search(r"lit-all|from\s+[\"']/js/|import\s*\(?\s*[\"']/js/", source):
            return f"FAILED: web module {rel!r} uses an unavailable /js or Lit dependency."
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
            return f"FAILED: JS validation requires node, but it is not on PATH ({len(js_files)} file(s))."
        for path in js_files:
            try:
                source = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                return f"FAILED: cannot read JS module {path.name}: {exc}"
            try:
                checked = subprocess.run(
                    [node_bin, "--input-type=module", "--check"], input=source,
                    capture_output=True, text=True,
                    timeout=NODE_CHECK_TIMEOUT_S, check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                return f"FAILED: JS check failed for {path.name}: {exc}"
            if checked.returncode != 0:
                detail = (checked.stderr or checked.stdout or "").strip()[-1000:]
                return f"FAILED: JS syntax error in {path.name}:\n{detail}"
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
