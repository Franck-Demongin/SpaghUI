"""One-shot, idempotent migration of historical nexAgent sessions to legacy.

Historical conversations are parked outside the core session store root
(``data/nex_agent/legacy/sessions``) so the core no longer lists or serves
them. Their JSON files are moved verbatim (no transformation, no deletion) and
can be restored manually by moving selected files back into the active store.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

from .sessions import agent_root, default_sessions_dir


def legacy_sessions_dir() -> Path:
    """Return the legacy sessions root (outside the core sessions root)."""
    return agent_root() / "legacy" / "sessions"


def _prune_empty_dirs(root: Path) -> None:
    if not root.is_dir():
        return
    for folder in sorted((path for path in root.rglob("*") if path.is_dir()),
                         key=lambda item: len(item.parts), reverse=True):
        try:
            folder.rmdir()
        except OSError:
            pass


def migrate_legacy_sessions(source: Path | None = None,
                            destination: Path | None = None) -> dict[str, Any]:
    """Move all files from the active sessions store to the legacy store.

    Existing destination files are never overwritten: collisions are reported
    and the source file is left in place. Re-running on an empty source is a
    no-op. Returns a JSON-serializable report.
    """
    source = Path(source) if source is not None else default_sessions_dir()
    destination = Path(destination) if destination is not None else legacy_sessions_dir()
    report: dict[str, Any] = {
        "source": str(source),
        "destination": str(destination),
        "moved": [],
        "collisions": [],
        "errors": [],
    }
    if not source.is_dir():
        return report
    destination.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(source)
        target = destination / relative
        if target.exists():
            report["collisions"].append(relative.as_posix())
            continue
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(path), str(target))
        except OSError as exc:
            report["errors"].append({"path": relative.as_posix(), "error": str(exc)})
            continue
        report["moved"].append(relative.as_posix())
    _prune_empty_dirs(source)
    return report


def main() -> int:
    report = migrate_legacy_sessions()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
