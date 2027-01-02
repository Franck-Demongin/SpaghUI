"""SandboxMixin for nexAgent AgentRuntime (PRD-041)."""
from __future__ import annotations

import copy
import inspect
import json
import math
import re
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from .providers import (
    ChatError,
    ChatMessage,
    ProviderConfigError,
    ProviderFactory,
    ProviderUnavailableError,
    default_settings_path,
    load_providers_config,
    resolve_local,
    thinking_to_dict,
)
from .providers import resources as provider_resources
from . import context as context_usage
from . import context_projection
from . import compaction as compaction_engine
from .providers.context_window import build_context_capacity
from .images import normalize_asset
from .attachments import (
    attachment_context_text,
    attachment_factory,
    context_text_blocks,
)
from .sessions import SessionStore, agent_root
from .version import VERSION
from .ateliers import DEFAULT_ATELIER, get_atelier, list_ateliers_payload, normalize_atelier
from .tools import ToolError, ToolRegistry, build_filesystem_registry
from .runtime_support import (
    MAX_MESSAGE_CHARS,
    SANDBOX_PROJECT_MARKER,
    _PROJECT_NAME,
    MAX_INPUT_CHARS,
    TURN_TTL_S,
    RELEASE_CANCEL_TIMEOUT_S,
    serialize_stats,
    context_call_record,
    validate_attachments,
    bounded_input,
)


class SandboxMixin:
    def sandbox_root(self) -> Path:
        """Common sandbox pack root: data/custom_nodes/nex_agent_sandbox."""
        return (self.project_root / "data" / "custom_nodes" / "nex_agent_sandbox").resolve()

    def _is_sandbox_path(self, path: Path | None) -> bool:
        if path is None:
            return False
        resolved = Path(path).resolve(strict=False)
        return resolved.is_relative_to(self.sandbox_root())

    def list_sandbox_projects(self) -> list[dict[str, Any]]:
        root = self.sandbox_root()
        if not root.is_dir():
            return []
        reserved = {"web", "tests", "__pycache__"}
        projects: list[dict[str, Any]] = []
        for child in sorted(root.iterdir(), key=lambda item: item.name.lower()):
            if (child.name in reserved or child.name.startswith(".")
                    or not _PROJECT_NAME.fullmatch(child.name)
                    or child.is_symlink() or not child.is_dir()):
                continue
            projects.append({
                "name": child.name,
                "has_init": (child / "__init__.py").is_file(),
                "has_web": (root / "web" / child.name).is_dir(),
            })
        return projects

    def _project_dir(self, project: object) -> Path:
        name = str(project or "").strip()
        if not _PROJECT_NAME.fullmatch(name) or name in {"web", "tests", "__pycache__"} or name.startswith("."):
            raise ValueError("Invalid sandbox project name.")
        root = self.sandbox_root()
        folder = root / name
        if folder.is_symlink() or not folder.is_dir() or not folder.resolve().is_relative_to(root):
            raise ValueError(f"Unknown sandbox project: {name}.")
        return folder.resolve()

    def _project_web_dir(self, project: object, *, create: bool = False) -> Path:
        root = self.sandbox_root()
        name = str(project or "").strip()
        if not _PROJECT_NAME.fullmatch(name):
            raise ValueError("Invalid sandbox project name.")
        folder = root / "web" / name
        if folder.is_symlink() or not folder.resolve(strict=False).is_relative_to(root / "web"):
            raise ValueError("Invalid sandbox web directory.")
        if create:
            folder.mkdir(parents=True, exist_ok=True)
        return folder.resolve()

    @staticmethod

    def _tree_entries(current: Path, base: Path, *, prefix: str = "", skip: set[str] | None = None,
                     limit: int = 500) -> list[dict[str, Any]]:
        skip = skip or set()
        entries: list[dict[str, Any]] = []
        try:
            children = sorted(current.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
        except OSError:
            return entries
        for child in children:
            if child.name in skip or child.name.startswith(".") or child.is_symlink():
                continue
            try:
                resolved = child.resolve(strict=False)
            except (OSError, RuntimeError):
                continue
            if not resolved.is_relative_to(base):
                continue
            rel = resolved.relative_to(base).as_posix()
            item_path = f"{prefix}/{rel}" if prefix else rel
            if child.is_dir():
                entries.append({"name": child.name, "path": item_path, "type": "dir", "size": 0})
            else:
                try:
                    size = child.stat().st_size
                except OSError:
                    size = 0
                entries.append({"name": child.name, "path": item_path, "type": "file", "size": size})
            if len(entries) >= limit:
                break
        return entries

    def sandbox_project_tree(self, project: object, raw_path: object = "", *, limit: int = 500) -> dict[str, Any]:
        name = str(project or "").strip()
        root = self._project_dir(name)
        web_root = self._project_web_dir(name)
        text = str(raw_path or "").strip().replace("\\", "/").strip("/")
        if "\x00" in text or ".." in Path(text).parts:
            raise ValueError("Invalid project path.")
        if text == "web" or text.startswith("web/"):
            base = web_root
            sub = text[3:].strip("/") if text.startswith("web/") else ""
        else:
            base = root
            sub = text
        current = (base / sub).resolve(strict=False) if sub else base
        if not current.is_relative_to(base):
            raise ValueError("Path escapes the sandbox project.")
        if not current.is_dir():
            raise ValueError("Project path is not a directory.")
        depth = len(text.split("/")) if text else 0
        if text.startswith("web"):
            rel_display = text
            prefix = text
        else:
            rel_display = current.relative_to(root).as_posix() if sub else ""
            prefix = rel_display
        skip = {SANDBOX_PROJECT_MARKER, "__pycache__"}
        entries = self._tree_entries(current, base, prefix=prefix, skip=skip, limit=limit)
        if not text and web_root.is_dir():
            entries.insert(0, {"name": "web", "path": "web", "type": "dir", "size": 0})
        return {"project": name, "path": rel_display, "depth": depth, "entries": entries}

    def sandbox_project_read(self, project: object, raw_path: object, *, max_bytes: int = 200_000) -> dict[str, Any]:
        name = str(project or "").strip()
        root = self._project_dir(name)
        web_root = self._project_web_dir(name)
        text = str(raw_path or "").strip().replace("\\", "/").strip("/")
        if not text or "\x00" in text or ".." in Path(text).parts:
            raise ValueError("Invalid project file path.")
        if text.startswith("web/"):
            base = web_root
            sub = text[4:]
        else:
            base = root
            sub = text
        try:
            path = (base / sub).resolve(strict=False)
        except (OSError, RuntimeError, ValueError) as exc:
            raise ValueError(f"Invalid project file path: {exc}") from exc
        if not path.is_relative_to(base):
            raise ValueError("Path escapes the sandbox project.")
        if not path.is_file():
            raise ValueError("Project file not found.")
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot read project file: {exc}") from exc
        if len(raw) > max_bytes:
            raise ValueError(f"Project file is too large ({len(raw)} bytes).")
        if b"\x00" in raw[:4096]:
            raise ValueError("Binary file refused.")
        return {"project": name, "path": text, "content": raw.decode("utf-8", "replace")}

    @staticmethod

    def sandbox_listing(self, limit: int = 500) -> list[dict[str, Any]]:
        root = self.sandbox_root()
        root.mkdir(parents=True, exist_ok=True)
        entries: list[dict[str, Any]] = []
        stack = [root]
        while stack and len(entries) < limit:
            folder = stack.pop()
            try:
                children = sorted(folder.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
            except OSError:
                continue
            for child in children:
                if child.is_symlink():
                    continue
                try:
                    resolved = child.resolve(strict=False)
                except (OSError, RuntimeError):
                    continue
                if not resolved.is_relative_to(root):
                    continue
                rel = child.relative_to(root).as_posix()
                if child.is_dir():
                    entries.append({"path": rel, "type": "dir", "size": 0})
                    stack.append(child)
                else:
                    try:
                        size = child.stat().st_size
                    except OSError:
                        size = 0
                    entries.append({"path": rel, "type": "file", "size": size})
                if len(entries) >= limit:
                    break
        entries.sort(key=lambda item: (item["type"] == "file", item["path"].lower()))
        return entries

    def sandbox_read(self, raw_path: object, *, max_bytes: int = 200_000) -> dict[str, Any]:
        root = self.sandbox_root()
        text = str(raw_path or "").strip()
        if not text or "\x00" in text:
            raise ValueError("Invalid sandbox path.")
        try:
            path = (root / text).resolve(strict=False)
            if not path.is_relative_to(root):
                raise ValueError("Sandbox path escapes the workspace.")
            if not path.is_file():
                raise ValueError("Sandbox file not found.")
            raw = path.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot read sandbox file: {exc}") from exc
        if len(raw) > max_bytes:
            raise ValueError(f"Sandbox file is too large ({len(raw)} bytes).")
        if b"\x00" in raw[:4096]:
            raise ValueError("Binary file refused.")
        return {"path": path.relative_to(root).as_posix(),
                "content": raw.decode("utf-8", "replace")}

    def validate_sandbox(self, raw_path: object) -> str:
        from .tools.validation import validate_sandbox_node

        return validate_sandbox_node(self.project_root, self.sandbox_root(), raw_path)
