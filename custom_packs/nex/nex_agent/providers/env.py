"""Minimal .env loader shared with AI Studio secrets.

Precedence (strongest wins): process environment > explicit file
(`NEX_AGENT_ENV_FILE`, then `AI_STUDIO_ENV_FILE`) > project-root `.env` >
`data/nex_agent/.env` > sibling `.env` of `NEX_AGENT_SETTINGS` > AI Studio
user `.env` (`$XDG_CONFIG_HOME/ai-studio/.env`, default
`~/.config/ai-studio/.env`). Secrets never live in settings.toml or session
files; only env variable names (`api_key_env`) are stored.
"""
from __future__ import annotations

import os
from pathlib import Path

from app_paths import PROJECT_ROOT

SETTINGS_ENV_VAR = "NEX_AGENT_SETTINGS"
ENV_FILE_VAR = "NEX_AGENT_ENV_FILE"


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


def ai_studio_config_dir() -> Path:
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(raw).expanduser() if raw else Path.home() / ".config"
    return base / "ai-studio"


def env_files() -> list[Path]:
    """Candidate .env files ordered weakest -> strongest (deduplicated)."""
    candidates: list[Path] = [ai_studio_config_dir() / ".env"]
    override = os.environ.get(SETTINGS_ENV_VAR, "").strip()
    if override:
        candidates.append(Path(override).expanduser().parent / ".env")
    candidates.append(PROJECT_ROOT / "data" / "nex_agent" / ".env")
    candidates.append(PROJECT_ROOT / ".env")
    explicit = os.environ.get(ENV_FILE_VAR, "").strip() or os.environ.get("AI_STUDIO_ENV_FILE", "").strip()
    if explicit:
        candidates.append(Path(explicit).expanduser())
    ordered: list[Path] = []
    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            resolved = candidate
        if resolved in seen:
            continue
        seen.add(resolved)
        ordered.append(candidate)
    return ordered


def load_env() -> dict[str, str]:
    """Return merged env files with process environment taking precedence."""
    merged: dict[str, str] = {}
    for path in env_files():
        if path.is_file():
            merged.update(_parse_env(path))
    merged.update(os.environ)
    return merged
