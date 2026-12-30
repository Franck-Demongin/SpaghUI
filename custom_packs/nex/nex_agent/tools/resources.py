"""Read-only resource tool for nexAgent Code atelier (PRD-025 T04)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .. import context_projection
from .filesystem import FilesystemTools
from .registry import ToolError, ToolSpec

_TEXT_KINDS = {"file", "tool_output", "csv", "text"}


def build_resource_tool(project_root: Path, record: dict[str, Any]) -> ToolSpec:
    """Resolve a typed resource reference from the session/compaction details."""

    def handler(args: dict[str, Any]) -> str:
        raw_ref = args.get("ref")
        if not isinstance(raw_ref, str) or not raw_ref.strip():
            raise ToolError("ref is required (resource id or label).")
        ref_value = raw_ref.strip()
        resources = context_projection.derive_resources(
            record.get("entries", []), record.get("pinned_resources")
        )
        exact = [item for item in resources if item.get("id") == ref_value]
        if exact:
            target = exact[0]
        else:
            matches = [
                item for item in resources
                if ref_value in {
                    str(item.get("label") or ""), str(item.get("path") or ""),
                    str(item.get("asset") or ""), str(item.get("value") or ""),
                }
            ]
            if len(matches) > 1:
                ids = ", ".join(str(item.get("id")) for item in matches[:10])
                raise ToolError(f"Ambiguous resource {ref_value!r}; use an exact id: {ids}")
            if not matches:
                available = ", ".join(str(item.get("id")) for item in resources[:20]) or "(none)"
                raise ToolError(f"Unknown resource {ref_value!r}. Available: {available}")
            target = matches[0]
        kind = str(target.get("kind") or "")
        if kind == "asset":
            asset = str(target.get("asset") or target.get("value") or "")
            label = str(target.get("label") or asset[:12])
            return (
                f"Image asset {label} (id={asset}). Image content is not returned through tool "
                "results in v1; use the UI 'Réinjecter' action (vision model) or pin the resource "
                "so it stays in the model context."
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
        "Read a text/CSV file or saved tool output referenced in the session or "
        "compaction summary (read-only, bounded, blacklist enforced). Image assets "
        "return metadata only.",
        {
            "type": "object",
            "properties": {
                "ref": {
                    "type": "string",
                    "description": "Resource id from the session/compaction references (e.g. file:path, tool_output:path, asset:id) or its label.",
                },
            },
            "required": ["ref"],
            "additionalProperties": False,
        },
        handler,
        mutating=False,
    )
