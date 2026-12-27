"""Local editor-bridge client (public /api/mcp/editor/command endpoint).

No core import: reads the saved server port like the MCP stdio client and uses
a plain local POST without Origin (same protocol as spaghui_app/mcp_server.py).
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from app_paths import PROJECT_ROOT

DEFAULT_PORT = 8189
SERVER_HINT = PROJECT_ROOT / "data" / "server.json"
EDITOR_COMMANDS = ("list_editors", "list_tabs", "inspect_tab", "edit_tab", "undo_edit", "focus_node")
EXCLUDED_FIELDS = {"session_id", "provider", "model", "thinking", "prompt_profile"}
EXCLUDED_TYPES = {"nex_agent"}


class BridgeError(Exception):
    """Editor bridge unavailable or command rejected."""


def saved_port() -> int:
    try:
        if SERVER_HINT.stat().st_size <= 1024:
            value = json.loads(SERVER_HINT.read_text(encoding="utf-8")).get("port")
            if type(value) is int and 0 < value <= 65535:
                return value
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return DEFAULT_PORT


def command(payload: dict[str, Any], *, port: int | None = None, timeout: float = 15.0) -> dict[str, Any]:
    """Send one editor-bridge command (local HTTP POST, no Origin header)."""
    if not isinstance(payload, dict):
        raise BridgeError("Invalid editor command.")
    action = payload.get("action")
    if action not in EDITOR_COMMANDS:
        raise BridgeError("Unsupported editor command.")
    target_port = saved_port() if port is None else int(port)
    url = f"http://127.0.0.1:{target_port}/api/mcp/editor/command"
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/json", "X-SpaghUI-Editor": "1"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
    except urllib.error.HTTPError as exc:
        message = ""
        try:
            parsed = json.loads(exc.read(65536).decode("utf-8", "replace"))
            if isinstance(parsed, dict) and isinstance(parsed.get("error"), str):
                message = parsed["error"]
        except (OSError, ValueError):
            message = ""
        if exc.code == 403:
            raise BridgeError("MCP access is disabled or rejected. Enable MCP Live in SpaghUI.") from exc
        if exc.code == 409:
            raise BridgeError(message or "No shared SpaghUI editor is connected.") from exc
        raise BridgeError(message or f"Editor bridge returned HTTP {exc.code}.") from exc
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise BridgeError(f"Editor bridge unavailable: {exc}") from exc
    if len(raw) > 4 * 1024 * 1024:
        raise BridgeError("Editor bridge response is too large.")
    try:
        parsed = json.loads(raw.decode("utf-8", "replace")) if raw.strip() else {}
    except ValueError as exc:
        raise BridgeError("Editor bridge returned invalid JSON.") from exc
    if not isinstance(parsed, dict):
        raise BridgeError("Editor bridge returned an invalid response.")
    if isinstance(parsed.get("error"), str) and parsed["error"]:
        raise BridgeError(parsed["error"])
    return parsed


def select_editor(port: int | None = None) -> str:
    """Pick the editor to drive (focused/visible one if several are sharing)."""
    data = command({"action": "list_editors"}, port=port)
    editors = [
        item for item in (data.get("editors") or [])
        if isinstance(item, dict) and isinstance(item.get("editor_id"), str)
    ]
    if not editors:
        raise BridgeError(
            "No shared SpaghUI editor is connected. Open SpaghUI in your browser and enable MCP Live."
        )
    if len(editors) == 1:
        return editors[0]["editor_id"]
    focused = [item for item in editors if item.get("focused") is True]
    if len(focused) == 1:
        return focused[0]["editor_id"]
    visible = [item for item in editors if item.get("visible") is True]
    if len(visible) == 1:
        return visible[0]["editor_id"]
    titles = ", ".join(
        f"{item.get('title') or item['editor_id']}{' (focused)' if item.get('focused') else ''}"
        for item in editors
    )
    raise BridgeError(
        f"Plusieurs fenêtres SpaghUI partagent MCP Live ({titles}). "
        "Ferme les fenêtres/onglets en trop pour que la cible soit sans ambiguïté."
    )


def editable_targets(port: int | None = None) -> dict[str, Any]:
    """Inspect the active tab and list editable string fields (prompt targets)."""
    editor_id = select_editor(port=port)
    result = command(
        {"action": "inspect_tab", "limit": 100, "editor_id": editor_id}, port=port
    )
    targets: list[dict[str, Any]] = []
    for node in result.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        if node.get("type") in EXCLUDED_TYPES:
            continue
        params = node.get("params")
        if not isinstance(params, dict):
            continue
        for key, value in params.items():
            if key in EXCLUDED_FIELDS or not isinstance(value, str):
                continue
            if len(value) > 65536:
                continue
            targets.append({
                "node_id": str(node.get("id", "")),
                "type": str(node.get("type", "")),
                "name": str(node.get("name", node.get("type", ""))),
                "param": key,
                "preview": value[:120],
                "cluster_path": str(node.get("cluster_path", "")),
            })
    return {
        "editor_id": editor_id,
        "tab_id": result.get("tab_id") or result.get("active_tab_id") or "",
        "revision": result.get("revision") or "",
        "targets": targets,
    }


def apply_prompt(node_id: str, param: str, text: str, *, port: int | None = None) -> dict[str, Any]:
    """Write one validated prompt into a node field via edit_tab (undoable)."""
    if not isinstance(node_id, str) or not node_id.strip():
        raise ValueError("node_id is required.")
    if not isinstance(param, str) or not param.strip():
        raise ValueError("param is required.")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Prompt is empty.")
    if len(text) > 65536:
        raise ValueError("Prompt exceeds 65536 characters.")
    inspected = editable_targets(port=port)
    tab_id = inspected["tab_id"]
    revision = inspected["revision"]
    match = None
    for target in inspected["targets"]:
        if target["node_id"] == node_id and target["param"] == param:
            match = target
            break
    if match is None:
        raise ValueError("Target node or field is not editable string data in the active tab.")
    result = command({
        "action": "edit_tab",
        "editor_id": inspected.get("editor_id"),
        "tab_id": tab_id,
        "revision": revision,
        "cluster_path": match["cluster_path"],
        "operations": [{"op": "set", "id": node_id, "params": {param: text}}],
    }, port=port)
    return {
        "ok": True,
        "node_id": node_id,
        "param": param,
        "revision": result.get("revision", ""),
        "changed": bool(result.get("changed", True)),
    }
