"""Model-driven resource retrieval tool for nexAgent (PRD-025).

Read-only: resolves typed resource references from the session/compaction
details. Text/CSV/files and saved tool outputs are read bounded; image assets
return metadata (the runtime attaches the image to the next context message
when the active model supports vision).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import context_projection
from .filesystem import FilesystemTools
from .registry import ToolError, ToolSpec

_TEXT_KINDS = {"file", "tool_output", "csv", "text"}


def resolve_resource(record: dict[str, Any], ref_value: str) -> dict[str, Any]:
    """Resolve a resource id/label/path against the current session refs."""
    value = str(ref_value or "").strip()
    if not value:
        raise ToolError("ref is required (resource id or label).")
    resources = context_projection.derive_resources(record.get("entries", []))
    exact = [item for item in resources if item.get("id") == value]
    if exact:
        return exact[0]
    matches = [
        item for item in resources
        if value in {
            str(item.get("label") or ""), str(item.get("path") or ""),
            str(item.get("asset") or ""), str(item.get("value") or ""),
        }
    ]
    if len(matches) > 1:
        ids = ", ".join(str(item.get("id")) for item in matches[:10])
        raise ToolError(f"Ambiguous resource {value!r}; use an exact id: {ids}")
    if not matches:
        available = ", ".join(str(item.get("id")) for item in resources[:20]) or "(none)"
        raise ToolError(f"Unknown resource {value!r}. Available: {available}")
    return matches[0]


def asset_is_active(record: dict[str, Any], asset: str) -> bool:
    for entry in context_projection.active_entries(record.get("entries", [])):
        if entry.get("role") != "user":
            continue
        for attachment in entry.get("attachments") or []:
            if isinstance(attachment, dict) and attachment.get("asset") == asset:
                return True
    return False


def build_resource_tool(project_root: Path, record: dict[str, Any]) -> ToolSpec:
    """Resolve a typed resource reference from the session/compaction details."""

    def handler(args: dict[str, Any]) -> str:
        raw_ref = args.get("ref")
        if not isinstance(raw_ref, str) or not raw_ref.strip():
            raise ToolError("ref is required (resource id or label).")
        target = resolve_resource(record, raw_ref)
        kind = str(target.get("kind") or "")
        if kind == "asset":
            asset = str(target.get("asset") or target.get("value") or "")
            label = str(target.get("label") or asset[:12])
            if asset_is_active(record, asset):
                return (
                    f"Image asset {label} (id={asset}) is already present in the active context."
                )
            return (
                f"Image asset {label} (id={asset}). When the active model supports vision, the "
                "image is attached as a separate user context message for the next call; "
                "otherwise only this metadata reference is available."
            )
        if kind not in _TEXT_KINDS:
            raise ToolError(f"Unsupported resource kind for read_resource: {kind!r}")
        path = str(target.get("path") or target.get("value") or "")
        if not path:
            raise ToolError(f"Resource {target.get('id')!r} has no file path.")
        filesystem = FilesystemTools(project_root)
        return filesystem.read_text_file({"path": path, "max_lines": 500})

    return ToolSpec(
        "read_resource",
        "Read a compacted resource referenced in the session/compaction summary: "
        "text/CSV file or saved tool output returns its content; an image asset "
        "is attached to the next model context when the model supports vision "
        "(read-only, blacklist and bounds enforced).",
        {
            "type": "object",
            "properties": {
                "ref": {
                    "type": "string",
                    "description": "Resource id from the session/compaction references (e.g. asset:<id>, file:<path>, tool_output:<path>) or its label.",
                },
            },
            "required": ["ref"],
            "additionalProperties": False,
        },
        handler,
        mutating=False,
    )
