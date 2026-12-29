"""Read blacklist and canonical path helpers for file tools."""
from __future__ import annotations

import fnmatch
import tomllib
from pathlib import Path

from .registry import ToolError

BLACKLIST_RELATIVE = Path("data") / "nex_agent" / "tools.toml"
MAX_READ_BYTES = 512 * 1024
MAX_SEARCH_FILE_BYTES = 256 * 1024

_DENY_DIRS = {
    ".git", ".venv", "node_modules", "__pycache__", ".ssh", ".aws",
    ".gnupg", ".kube", "models",
}
_DEFAULT_FILE_PATTERNS = (
    ".env", ".env.*", "*.key", "*.pem", "*.p12", "*.pfx", "id_rsa*",
    "id_ed25519*", "*.pyc", "*.safetensors", "*.ckpt", "*.pth", "*.pt",
    "*.gguf", "*.bin",
)
_DEFAULT_REL_PREFIXES = (
    "data/nex_agent/sessions",
    "models",
)


def load_read_deny(project_root: Path) -> tuple[str, ...]:
    """Load optional user read_deny globs from data/nex_agent/tools.toml."""
    path = Path(project_root) / BLACKLIST_RELATIVE
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ()
    except OSError as exc:
        raise ToolError(f"Cannot read tools blacklist {path}: {exc}") from exc
    try:
        data = tomllib.loads(raw)
    except (ValueError, tomllib.TOMLDecodeError) as exc:
        raise ToolError(f"Invalid tools blacklist {path}: {exc}") from exc
    patterns = data.get("read_deny", [])
    if not isinstance(patterns, list) or any(not isinstance(item, str) or not item.strip() for item in patterns):
        raise ToolError("tools.toml read_deny must be a list of non-empty strings.")
    return tuple(item.strip() for item in patterns)


def canonical_path(raw: object, project_root: Path, *, allow_empty: bool = False) -> Path:
    """Resolve a user/tool path relative to the project root and follow symlinks."""
    text = str(raw or "").strip()
    if not text:
        if allow_empty:
            return Path(project_root).resolve()
        raise ToolError("path is required.")
    if "\x00" in text:
        raise ToolError("path contains a null byte.")
    try:
        path = Path(text).expanduser()
        if not path.is_absolute():
            path = Path(project_root) / path
        return path.resolve(strict=False)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ToolError(f"Invalid path: {exc}") from exc


def is_blacklisted(path: Path, project_root: Path, extra_patterns: tuple[str, ...] = ()) -> bool:
    """Apply default + user read blacklists to a canonical path."""
    resolved = Path(path).resolve(strict=False)
    root = Path(project_root).resolve()
    try:
        rel = resolved.relative_to(root).as_posix()
    except ValueError:
        rel = None
    if any(part in _DENY_DIRS for part in resolved.parts):
        return True
    name = resolved.name
    if name != ".env.example" and any(fnmatch.fnmatchcase(name, pat) for pat in _DEFAULT_FILE_PATTERNS):
        return True
    if rel is not None:
        if any(rel == prefix or rel.startswith(prefix + "/") for prefix in _DEFAULT_REL_PREFIXES):
            return True
        if rel == ".docker/config.json" or rel.endswith("/.docker/config.json"):
            return True
    for pattern in extra_patterns:
        if "/" in pattern:
            if rel is not None and fnmatch.fnmatchcase(rel, pattern):
                return True
            if fnmatch.fnmatchcase(resolved.as_posix(), pattern):
                return True
        elif fnmatch.fnmatchcase(name, pattern):
            return True
    return False


def ensure_readable(path: Path, project_root: Path, extra_patterns: tuple[str, ...] = ()) -> Path:
    if is_blacklisted(path, project_root, extra_patterns):
        raise ToolError(f"Path is blocked by the read blacklist: {path}")
    return path
