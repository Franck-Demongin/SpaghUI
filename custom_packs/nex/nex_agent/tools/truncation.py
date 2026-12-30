"""Tool output truncation with explicit marker and saved full output (T04)."""
from __future__ import annotations

import time
import uuid
from pathlib import Path

from .. import context as context_usage


def _outputs_dir(project_root: Path) -> Path:
    root = Path(project_root).resolve()
    folder = (root / context_usage.TOOL_OUTPUT_SAVE_DIR).resolve()
    try:
        folder.relative_to(root)
    except ValueError:
        raise ValueError("tool output directory escapes the project root")
    return folder


def cleanup_tool_outputs(project_root: Path) -> None:
    """Bound the saved tool-output directory by age and file count."""
    try:
        folder = _outputs_dir(project_root)
    except (OSError, ValueError):
        return
    if not folder.is_dir():
        return
    now = time.time()
    files: list[tuple[float, Path]] = []
    for path in folder.glob("tool_*.txt"):
        try:
            stat = path.stat()
        except OSError:
            continue
        if now - stat.st_mtime > context_usage.TOOL_OUTPUT_MAX_AGE_S:
            path.unlink(missing_ok=True)
            continue
        files.append((stat.st_mtime, path))
    files.sort(key=lambda item: item[0], reverse=True)
    for _mtime, path in files[context_usage.TOOL_OUTPUT_MAX_FILES:]:
        path.unlink(missing_ok=True)


def save_full_output(text: str, *, project_root: Path | None) -> Path:
    if project_root is None:
        raise OSError("project root unavailable")
    folder = _outputs_dir(project_root)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"tool_{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}.txt"
    path = folder / name
    path.write_text(str(text or ""), encoding="utf-8")
    cleanup_tool_outputs(project_root)
    return path


def truncate_tool_result(text: str, *, tool_name: str = "",
                         project_root: Path | None = None,
                         window: int | None = None,
                         max_chars: int | None = None) -> str:
    """Keep output inline up to the window-relative cap, save the rest."""
    raw = str(text or "")
    limit = max_chars if max_chars is not None else context_usage.tool_inline_max_chars(
        window or context_usage.DEFAULT_CONTEXT_WINDOW
    )
    if len(raw) <= limit:
        return raw
    head = raw[:limit]
    omitted = len(raw) - limit
    try:
        saved_path = save_full_output(raw, project_root=project_root)
        root = Path(project_root).resolve()
        rel = saved_path.resolve().relative_to(root).as_posix()
        marker = (f"\n\n[... {omitted} chars omitted — full output saved to {rel} "
                  f"(tool {tool_name or 'output'}) ...]")
    except (OSError, ValueError) as exc:
        marker = (f"\n\n[... {omitted} chars omitted — full output could not be saved: "
                  f"{exc} ...]")
    return head + marker
