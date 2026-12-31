"""HTTP helpers for provider probes and inventories (stdlib, best-effort)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .contracts import USER_AGENT


@dataclass(frozen=True)
class JsonFetchResult:
    """Structured result of a best-effort JSON probe (never raises)."""

    ok: bool
    payload: dict[str, Any] | None = None
    status: int | None = None
    error: str | None = None
    detail: str | None = None


def _error_detail(raw: bytes) -> str | None:
    try:
        parsed = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, UnicodeError):
        text = raw.decode("utf-8", "replace").strip()
        return text[:300] or None
    if isinstance(parsed, dict):
        error = parsed.get("error")
        if isinstance(error, dict) and isinstance(error.get("message"), str):
            return error["message"]
        if isinstance(error, str) and error:
            return error
        message = parsed.get("message")
        if isinstance(message, str) and message:
            return message
    return None


def fetch_json_result(
    url: str,
    *,
    data: Mapping[str, Any] | None = None,
    token: str | None = None,
    timeout: float = 2.0,
    headers: Mapping[str, str] | None = None,
) -> JsonFetchResult:
    """GET/POST JSON with structured status/error details (never raises)."""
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
            raw = response.read()
            status = getattr(response, "status", None)
            if not isinstance(status, int):
                status = 200
    except urllib.error.HTTPError as exc:
        raw = b""
        try:
            raw = exc.read(8192)
        except (OSError, ValueError):
            pass
        return JsonFetchResult(
            ok=False, status=exc.code, error="http",
            detail=_error_detail(raw) or (exc.reason if isinstance(exc.reason, str) else None),
        )
    except (OSError, ValueError, urllib.error.URLError) as exc:
        return JsonFetchResult(ok=False, error="network", detail=str(exc)[:300])
    try:
        parsed = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, UnicodeError):
        return JsonFetchResult(ok=False, status=status, error="format", detail="JSON illisible")
    if not isinstance(parsed, dict):
        return JsonFetchResult(ok=False, status=status, error="format", detail="JSON objet attendu")
    return JsonFetchResult(ok=True, payload=parsed, status=status)


def request_json(
    url: str,
    *,
    data: Mapping[str, Any] | None = None,
    token: str | None = None,
    timeout: float = 2.0,
    headers: Mapping[str, str] | None = None,
) -> dict[str, Any] | None:
    """GET/POST JSON best-effort: dict or None, never raises network errors."""
    result = fetch_json_result(
        url, data=data, token=token, timeout=timeout, headers=headers,
    )
    return result.payload if result.ok else None


def probe_ok(url: str, timeout: float = 2.0) -> bool:
    """True only when the server answers a successful HTTP response.

    HTTP error statuses are not readiness (503 starting is handled by the
    bounded readiness loops in the adapters, not as a definitive success).
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout):
            return True
    except urllib.error.HTTPError:
        return False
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
    """Full chat/completions endpoint (base_url already carries /v1 if needed)."""
    base = base_url.strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def models_url(base_url: str) -> str:
    """OpenAI /models inventory endpoint derived from base_url."""
    base = base_url.strip().rstrip("/")
    if base.endswith("/chat/completions"):
        return base[: -len("/chat/completions")] + "/models"
    if base.endswith("/v1"):
        return base + "/models"
    derived = derive_url(base, "/v1/models")
    return derived or base
