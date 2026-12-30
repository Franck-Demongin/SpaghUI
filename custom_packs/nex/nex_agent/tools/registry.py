"""Minimal tool registry with OpenAI function-calling schemas."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .truncation import truncate_tool_result


class ToolError(Exception):
    """Expected, user-presentable tool failure."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: Callable[[dict[str, Any]], str]
    mutating: bool = False


class ToolRegistry:
    """Per-atelier allowlist of executable tools."""

    def __init__(self, tools: tuple[ToolSpec, ...] | list[ToolSpec] = (),
                 *, project_root: Path | None = None) -> None:
        self._tools: dict[str, ToolSpec] = {}
        self.project_root = Path(project_root) if project_root is not None else None
        for tool in tools:
            self.register(tool)

    def register(self, tool: ToolSpec) -> None:
        if not tool.name or tool.name in self._tools:
            raise ValueError(f"Invalid or duplicate tool: {tool.name!r}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in self._tools.values()
        ]

    def mutating(self, name: str) -> bool:
        tool = self._tools.get(name)
        return bool(tool and tool.mutating)

    def execute(self, name: str, arguments: dict[str, Any], *,
                window: int | None = None,
                project_root: Path | None = None) -> str:
        tool = self._tools.get(name)
        if tool is None:
            raise ToolError(f"Tool not allowed in this atelier: {name}")
        result = tool.handler(arguments)
        text = result if isinstance(result, str) else str(result)
        return truncate_tool_result(
            text, tool_name=name,
            project_root=project_root or self.project_root,
            window=window,
        )
