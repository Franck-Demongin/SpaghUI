"""Minimal .env loader (process env wins, project root .env fallback)."""
from __future__ import annotations

import os
from pathlib import Path

from app_paths import PROJECT_ROOT


def _parse_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def load_env() -> dict[str, str]:
    """Return a merged environment: process env overrides project-root .env."""
    merged = _parse_env(PROJECT_ROOT / ".env")
    merged.update(os.environ)
    return merged
