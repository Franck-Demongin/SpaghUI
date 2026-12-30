"""Bounded text file tools for nexAgent ateliers."""
from __future__ import annotations

import fnmatch
import os
import tempfile
from pathlib import Path
from typing import Any

from .blacklist import (
    MAX_READ_BYTES,
    MAX_SEARCH_FILE_BYTES,
    canonical_path,
    ensure_readable,
    load_read_deny,
)
from .registry import ToolError, ToolRegistry, ToolSpec

MAX_LIST_ENTRIES = 500
MAX_WRITE_CHARS = 1_000_000
MAX_SEARCH_RESULTS = 200


def _preview(text: str, limit: int = 400) -> str:
    clean = str(text or "")
    return clean if len(clean) <= limit else clean[:limit] + f"… ({len(clean)} chars)"


class FilesystemTools:
    """Tool handlers rooted at the SpaghUI project."""

    def __init__(self, project_root: Path, *, write_deny_prefixes: tuple[str, ...] = ()) -> None:
        self.project_root = Path(project_root).resolve()
        self.write_deny_prefixes = tuple(write_deny_prefixes)
        self.extra_deny = load_read_deny(self.project_root)

    def _read_path(self, raw: object, *, allow_empty: bool = False) -> Path:
        path = canonical_path(raw, self.project_root, allow_empty=allow_empty)
        return ensure_readable(path, self.project_root, self.extra_deny)

    def _write_path(self, raw: object) -> Path:
        path = canonical_path(raw, self.project_root)
        try:
            rel = path.relative_to(self.project_root).as_posix()
        except ValueError:
            rel = None
        for prefix in self.write_deny_prefixes:
            clean = prefix.strip("/")
            if rel is not None and (rel == clean or rel.startswith(clean + "/")):
                raise ToolError(f"Writes under {clean}/ are not allowed in this atelier.")
        return path

    def _display(self, path: Path) -> str:
        try:
            return path.relative_to(self.project_root).as_posix()
        except ValueError:
            return str(path)

    def list_directory(self, args: dict[str, Any]) -> str:
        raw_depth = args.get("depth", 1)
        try:
            depth = int(raw_depth)
        except (TypeError, ValueError) as exc:
            raise ToolError("depth must be an integer between 1 and 3.") from exc
        if depth < 1 or depth > 3:
            raise ToolError("depth must be between 1 and 3.")
        base = self._read_path(args.get("path", ""), allow_empty=True)
        if not base.exists():
            raise ToolError(f"Path not found: {self._display(base)}")
        if not base.is_dir():
            raise ToolError(f"Not a directory: {self._display(base)}")
        lines: list[str] = []
        count = 0

        def walk(folder: Path, level: int) -> None:
            nonlocal count
            if count >= MAX_LIST_ENTRIES:
                return
            try:
                entries = sorted(folder.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
            except OSError as exc:
                lines.append(f"[error] {self._display(folder)}: {exc}")
                return
            for entry in entries:
                if count >= MAX_LIST_ENTRIES:
                    return
                try:
                    resolved = entry.resolve(strict=False)
                except (OSError, RuntimeError):
                    continue
                from .blacklist import is_blacklisted
                if is_blacklisted(resolved, self.project_root, self.extra_deny):
                    continue
                rel = self._display(entry)
                if entry.is_dir():
                    lines.append(f"[dir]  {rel}/")
                    count += 1
                    if level < depth:
                        walk(entry, level + 1)
                else:
                    try:
                        size = entry.stat().st_size
                    except OSError:
                        size = 0
                    lines.append(f"[file] {rel} ({size} bytes)")
                    count += 1

        walk(base, 1)
        if not lines:
            return "(empty directory)"
        if count >= MAX_LIST_ENTRIES:
            lines.append(f"… truncated at {MAX_LIST_ENTRIES} entries")
        return "\n".join(lines)

    def read_text_file(self, args: dict[str, Any]) -> str:
        path = self._read_path(args.get("path"))
        if not path.exists():
            raise ToolError(f"File not found: {self._display(path)}")
        if not path.is_file():
            raise ToolError(f"Not a file: {self._display(path)}")
        try:
            size = path.stat().st_size
        except OSError as exc:
            raise ToolError(f"Cannot stat file: {exc}") from exc
        if size > MAX_READ_BYTES:
            raise ToolError(f"File is too large ({size} bytes > {MAX_READ_BYTES} bytes).")
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise ToolError(f"Cannot read file: {exc}") from exc
        if b"\x00" in raw[:8192]:
            raise ToolError("Binary file refused by read_text_file.")
        text = raw.decode("utf-8", "replace")
        try:
            start = int(args.get("start_line", 1))
            max_lines = int(args.get("max_lines", 200))
        except (TypeError, ValueError) as exc:
            raise ToolError("start_line and max_lines must be integers.") from exc
        if start < 1:
            start = 1
        if max_lines < 1:
            max_lines = 1
        if max_lines > 500:
            max_lines = 500
        lines = text.splitlines()
        if not lines:
            return "(empty file)"
        selected = lines[start - 1:start - 1 + max_lines]
        if not selected:
            return f"(no lines: file has {len(lines)} lines, start_line={start})"
        out = [f"{index}: {line}" for index, line in enumerate(selected, start=start)]
        end = start - 1 + len(selected)
        if end < len(lines):
            out.append(f"… truncated ({len(lines) - end} more lines; use start_line={end + 1})")
        return "\n".join(out)

    def search_files(self, args: dict[str, Any]) -> str:
        query = args.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ToolError("query is required.")
        query_l = query.lower()
        mode = str(args.get("mode") or "text")
        if mode not in {"text", "name"}:
            raise ToolError("mode must be 'text' or 'name'.")
        glob = str(args.get("glob") or "").strip()
        try:
            max_results = int(args.get("max_results", 50))
        except (TypeError, ValueError) as exc:
            raise ToolError("max_results must be an integer.") from exc
        max_results = max(1, min(MAX_SEARCH_RESULTS, max_results))
        base = self._read_path(args.get("path", ""), allow_empty=True)
        if not base.exists() or not base.is_dir():
            raise ToolError(f"Search path is not a directory: {self._display(base)}")
        from .blacklist import is_blacklisted
        results: list[str] = []
        visited = 0
        for current, dirs, files in os.walk(base):
            current_path = Path(current)
            dirs[:] = sorted(
                name for name in dirs
                if not is_blacklisted((current_path / name).resolve(strict=False),
                                      self.project_root, self.extra_deny)
                and not (current_path / name).is_symlink()
            )
            for name in sorted(files):
                visited += 1
                if visited > 2000:
                    results.append("… search truncated after 2000 files")
                    return "\n".join(results) if results else "(no matches)"
                path = current_path / name
                resolved = path.resolve(strict=False)
                if is_blacklisted(resolved, self.project_root, self.extra_deny):
                    continue
                rel = self._display(resolved)
                if glob and not (fnmatch.fnmatchcase(name, glob) or fnmatch.fnmatchcase(rel, glob)):
                    continue
                if mode == "name":
                    if query_l in name.lower() or query_l in rel.lower():
                        results.append(rel)
                else:
                    try:
                        if resolved.stat().st_size > MAX_SEARCH_FILE_BYTES:
                            continue
                        raw = resolved.read_bytes()
                    except OSError:
                        continue
                    if b"\x00" in raw[:4096]:
                        continue
                    text = raw.decode("utf-8", "replace")
                    for number, line in enumerate(text.splitlines(), start=1):
                        if query_l in line.lower():
                            results.append(f"{rel}:{number}: {_preview(line, 200)}")
                            break
                if len(results) >= max_results:
                    results.append(f"… truncated at {max_results} results")
                    return "\n".join(results)
        return "\n".join(results) if results else "(no matches)"

    def _atomic_write(self, path: Path, data: bytes) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent,
                                             prefix=".nex-agent-", suffix=".tmp",
                                             delete=False) as handle:
                temporary = Path(handle.name)
                try:
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                except BaseException:
                    handle.close()
                    temporary.unlink(missing_ok=True)
                    raise
            temporary.replace(path)
        except OSError as exc:
            raise ToolError(f"Cannot write file: {exc}") from exc

    def write_text_file(self, args: dict[str, Any]) -> str:
        path = self._write_path(args.get("path"))
        content = args.get("content")
        if not isinstance(content, str):
            raise ToolError("content must be a string.")
        if len(content) > MAX_WRITE_CHARS:
            raise ToolError(f"content is too large ({len(content)} chars > {MAX_WRITE_CHARS}).")
        data = content.encode("utf-8")
        self._atomic_write(path, data)
        return f"Wrote {len(data)} bytes to {self._display(path)}."

    def edit_text_file(self, args: dict[str, Any]) -> str:
        path = self._write_path(args.get("path"))
        old_text = args.get("old_text")
        new_text = args.get("new_text")
        if not isinstance(old_text, str) or not old_text:
            raise ToolError("old_text must be a non-empty string.")
        if not isinstance(new_text, str):
            raise ToolError("new_text must be a string.")
        if not path.is_file():
            raise ToolError(f"File not found: {self._display(path)}")
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise ToolError(f"Cannot read file: {exc}") from exc
        if b"\x00" in raw[:8192]:
            raise ToolError("Binary file refused by edit_text_file.")
        text = raw.decode("utf-8", "replace")
        count = text.count(old_text)
        if count == 0:
            raise ToolError("old_text was not found in the file.")
        replace_all = bool(args.get("replace_all", False))
        if count > 1 and not replace_all:
            raise ToolError(f"old_text occurs {count} times; provide a unique snippet or replace_all=true.")
        updated = text.replace(old_text, new_text) if replace_all else text.replace(old_text, new_text, 1)
        data = updated.encode("utf-8")
        if len(data) > MAX_WRITE_CHARS:
            raise ToolError("Resulting file is too large.")
        self._atomic_write(path, data)
        return f"Edited {self._display(path)} ({count if replace_all else 1} replacement(s))."

    def mutation_preview(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Build a compact preview for the HITL confirmation card."""
        try:
            path = self._write_path(args.get("path"))
        except ToolError:
            path = None
        exists = bool(path and path.exists())
        if name == "write_text_file":
            length = len(args.get("content") or "") if isinstance(args.get("content"), str) else 0
            return {
                "path": self._display(path) if path else str(args.get("path") or ""),
                "operation": "overwrite" if exists else "create",
                "exists": exists,
                "chars": length,
                "preview": _preview(args.get("content") or ""),
            }
        return {
            "path": self._display(path) if path else str(args.get("path") or ""),
            "operation": "edit",
            "exists": exists,
            "old": _preview(args.get("old_text") or "", 200),
            "new": _preview(args.get("new_text") or "", 200),
            "replace_all": bool(args.get("replace_all", False)),
        }

    def resolve_for_approval(self, raw_path: object) -> Path:
        return self._write_path(raw_path)


def build_filesystem_registry(project_root: Path, *,
                              write_deny_prefixes: tuple[str, ...] = ()) -> tuple[ToolRegistry, FilesystemTools]:
    fs = FilesystemTools(project_root, write_deny_prefixes=write_deny_prefixes)
    specs = [
        ToolSpec(
            "list_directory",
            "List files and directories under a path (bounded).",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Directory path (default: SpaghUI root)."},
                    "depth": {"type": "integer", "minimum": 1, "maximum": 3},
                },
                "additionalProperties": False,
            },
            fs.list_directory,
        ),
        ToolSpec(
            "read_text_file",
            "Read a UTF-8 text file with line numbers (bounded, blacklist enforced).",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer", "minimum": 1},
                    "max_lines": {"type": "integer", "minimum": 1, "maximum": 500},
                },
                "required": ["path"],
                "additionalProperties": False,
            },
            fs.read_text_file,
        ),
        ToolSpec(
            "search_files",
            "Search file names or text content under a directory (blacklist enforced).",
            {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "path": {"type": "string"},
                    "mode": {"type": "string", "enum": ["text", "name"]},
                    "glob": {"type": "string"},
                    "max_results": {"type": "integer", "minimum": 1, "maximum": 200},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
            fs.search_files,
        ),
        ToolSpec(
            "write_text_file",
            "Create or overwrite a UTF-8 text file after user approval.",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
            fs.write_text_file,
            mutating=True,
        ),
        ToolSpec(
            "edit_text_file",
            "Replace a unique snippet in a UTF-8 text file after user approval.",
            {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_text": {"type": "string"},
                    "new_text": {"type": "string"},
                    "replace_all": {"type": "boolean"},
                },
                "required": ["path", "old_text", "new_text"],
                "additionalProperties": False,
            },
            fs.edit_text_file,
            mutating=True,
        ),
    ]
    return ToolRegistry(specs, project_root=project_root), fs
