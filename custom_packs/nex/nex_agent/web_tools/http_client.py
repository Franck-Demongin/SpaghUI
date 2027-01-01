"""Bounded JSON HTTP helper for web tool adapters (PRD-030 T03/T04).

Stdlib-only, redirects rejected, response size bounded, errors mapped to
structured WebToolError codes with no secret/header leakage.  ``open_fn`` is
injectable for strictly offline tests.
"""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any

from .adapters import WebToolError

DEFAULT_MAX_BYTES = 2 * 1024 * 1024
MAX_ERROR_BODY_BYTES = 4096


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # pragma: no cover - exercised via HTTPError
        raise urllib.error.HTTPError(req.full_url, code, "Redirects are not allowed", headers, fp)


def _safe_detail(raw: bytes) -> str:
    try:
        parsed = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, UnicodeError):
        text = raw.decode("utf-8", "replace").strip()
        return text[:300]
    if isinstance(parsed, dict):
        error = parsed.get("error")
        if isinstance(error, dict) and isinstance(error.get("message"), str):
            return error["message"][:300]
        if isinstance(error, str) and error:
            return error[:300]
        message = parsed.get("message") or parsed.get("detail")
        if isinstance(message, str) and message:
            return message[:300]
    return ""


def _default_open(request: urllib.request.Request, timeout: float):
    opener = urllib.request.build_opener(_RejectRedirects)
    return opener.open(request, timeout=timeout)


def post_json(url: str, payload: Mapping[str, Any] | None = None, *,
              token: str | None = None, timeout: float = 20.0,
              headers: Mapping[str, str] | None = None,
              max_bytes: int = DEFAULT_MAX_BYTES,
              open_fn: Callable[[urllib.request.Request, float], Any] | None = None,
              method: str | None = None) -> dict[str, Any]:
    """POST JSON and return the parsed object or raise WebToolError."""
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        raise WebToolError("invalid_url", "web tool endpoint must be http(s).")
    body_bytes = json.dumps(dict(payload or {}), ensure_ascii=False).encode("utf-8")
    request_headers = {
        "User-Agent": "SpaghUI-nexAgent-WebTools/1.0",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if token:
        request_headers["Authorization"] = f"Bearer {token}"
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(
        url, data=body_bytes if payload is not None else None,
        headers=request_headers, method=method or ("POST" if payload is not None else "GET"),
    )
    opener = open_fn or _default_open
    try:
        response = opener(request, float(timeout))
        if hasattr(response, "__enter__"):
            with response as handle:
                raw = handle.read(max_bytes + 1)
                status = getattr(handle, "status", None)
        else:
            raw = response.read(max_bytes + 1)
            status = getattr(response, "status", None)
    except urllib.error.HTTPError as exc:
        try:
            detail = _safe_detail(exc.read(MAX_ERROR_BODY_BYTES))
        except (OSError, ValueError):
            detail = ""
        code_status = int(getattr(exc, "code", 0) or 0)
        if code_status in {401, 403}:
            code = "unauthorized"
        elif code_status == 429:
            code = "rate_limited"
        elif 300 <= code_status < 400:
            code = "http_error"
            detail = detail or "redirects are not allowed"
        else:
            code = "http_error"
        message = f"HTTP {code_status}" + (f": {detail}" if detail else "")
        raise WebToolError(code, message, status=code_status) from None
    except (socket.timeout, TimeoutError):
        raise WebToolError("timeout", f"request timed out after {float(timeout):g}s") from None
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (socket.timeout, TimeoutError)):
            raise WebToolError("timeout", f"request timed out after {float(timeout):g}s") from None
        raise WebToolError("unavailable", f"network error: {str(exc.reason)[:200]}") from None
    except OSError as exc:
        raise WebToolError("unavailable", f"network error: {str(exc)[:200]}") from None
    except ValueError as exc:
        raise WebToolError("invalid_url", f"invalid request: {str(exc)[:200]}") from None
    if len(raw) > max_bytes:
        raise WebToolError("invalid_response", f"response exceeds {max_bytes} bytes limit.")
    try:
        parsed = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, UnicodeError):
        raise WebToolError("invalid_response", "response is not valid JSON.") from None
    if not isinstance(parsed, dict):
        raise WebToolError("invalid_response", "JSON object expected.")
    return parsed
