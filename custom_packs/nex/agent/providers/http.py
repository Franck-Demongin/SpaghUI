"""HTTP helpers for provider probes and inventories (stdlib, best-effort)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from typing import Any

from .contracts import USER_AGENT


def request_json(
    url: str,
    *,
    data: Mapping[str, Any] | None = None,
    token: str | None = None,
    timeout: float = 2.0,
    headers: Mapping[str, str] | None = None,
) -> dict[str, Any] | None:
    """GET/POST JSON best-effort: dict or None, never raises network errors."""
    request_headers = {"User-Agent": USER_AGENT}
    if data is not None:
        request_headers["Content-Type"] = "application/json"
    if token:
        request_headers["Authorization"] = f"Bearer {token}"
    if headers:
        request_headers.update(headers)
    body = json.dumps(dict(data)).encode("utf-8") if data is not None else None
    request = urllib.request.Request(
        url,
        data=body,
        headers=request_headers,
        method="POST" if body is not None else "GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except (OSError, ValueError, urllib.error.URLError):
        return None
    return payload if isinstance(payload, dict) else None


def probe_ok(url: str, timeout: float = 2.0) -> bool:
    """True when the server answers HTTP (even an error status)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout):
            return True
    except urllib.error.HTTPError:
        return True
    except (OSError, ValueError, urllib.error.URLError):
        return False


def api_root(base_url: str) -> str:
    """API root preserving an optional sub-path (without /v1 or chat suffix)."""
    parts = urllib.parse.urlsplit(base_url.strip())
    if not parts.scheme or not parts.netloc:
        return ""
    path = parts.path.rstrip("/")
    for suffix in ("/chat/completions", "/v1"):
        if path.endswith(suffix):
            path = path[: -len(suffix)].rstrip("/")
    return f"{parts.scheme}://{parts.netloc}{path}"


def derive_url(base_url: str, path: str) -> str:
    """Derive an endpoint path from base_url without losing its prefix."""
    root = api_root(base_url)
    if not root:
        return ""
    return f"{root}/{path.lstrip('/')}"


def chat_url(base_url: str) -> str:
    """Full chat/completions endpoint (a complete URL is kept as-is)."""
    base = base_url.strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    derived = derive_url(base, "/chat/completions")
    return derived or base


def models_url(base_url: str) -> str:
    """OpenAI /models inventory endpoint derived from base_url."""
    base = base_url.strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base[: -len("/chat/completions")] + "/models"
    if base.endswith("/v1"):
        return base + "/models"
    derived = derive_url(base, "/v1/models")
    return derived or base
