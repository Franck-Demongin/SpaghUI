"""nexAgent working version (pack-local, independent from SpaghUI VERSION)."""
from __future__ import annotations

import re
from pathlib import Path

VERSION_FILE = Path(__file__).resolve().with_name("VERSION")
_SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")


def read_version(path: Path = VERSION_FILE) -> str:
    """Read and validate the node's SemVer value from its VERSION file."""
    try:
        value = Path(path).read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(f"nexAgent VERSION file unavailable: {exc}") from None
    if not _SEMVER.fullmatch(value):
        raise ValueError(f"Invalid nexAgent version: {value!r} (expected SemVer X.Y.Z).")
    return value


VERSION = read_version()
