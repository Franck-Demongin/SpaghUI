"""URL validation for web_fetch (PRD-030 T02): public http(s) targets only."""
from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable
from typing import Any

from .adapters import WebToolError

Resolver = Callable[[str, int], list[Any]]
MAX_URL_CHARS = 2048


def _default_resolver(host: str, port: int) -> list[Any]:
    return socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)


def _is_forbidden_ip(raw: str) -> bool:
    value = str(raw or "").split("%", 1)[0]
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return not ip.is_global or bool(
        ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
        or ip.is_reserved or ip.is_unspecified
    )


def validate_public_url(url: object, *, resolver: Resolver | None = None) -> str:
    """Validate and return a normalized public http(s) URL (no network request)."""
    from urllib.parse import urlsplit, urlunsplit

    if not isinstance(url, str):
        raise WebToolError("invalid_url", "url must be a string.")
    text = url.strip()
    if not text or len(text) > MAX_URL_CHARS:
        raise WebToolError("invalid_url", f"url is empty or longer than {MAX_URL_CHARS} characters.")
    if any(ch in text for ch in ("\n", "\r", "\t", " ", "\x00")):
        raise WebToolError("invalid_url", "url contains whitespace or control characters.")
    try:
        parts = urlsplit(text)
    except ValueError as exc:
        raise WebToolError("invalid_url", f"invalid url: {exc}") from None
    if parts.scheme.lower() not in {"http", "https"}:
        raise WebToolError("invalid_url", "only http and https URLs are allowed.")
    if parts.username is not None or parts.password is not None:
        raise WebToolError("invalid_url", "credentials in URLs are not allowed.")
    host = (parts.hostname or "").strip().lower()
    if not host:
        raise WebToolError("invalid_url", "url hostname is required.")
    try:
        port = parts.port or (443 if parts.scheme.lower() == "https" else 80)
    except ValueError:
        raise WebToolError("invalid_url", "invalid url port.") from None
    if not 1 <= port <= 65535:
        raise WebToolError("invalid_url", "invalid url port.")
    literal_host = host.strip("[]")
    try:
        ipaddress.ip_address(literal_host)
    except ValueError:
        is_literal_ip = False
    else:
        is_literal_ip = True
    if is_literal_ip:
        if _is_forbidden_ip(literal_host):
            raise WebToolError("blocked_target", f"target address is not publicly routable: {literal_host}")
    else:
        if host == "localhost" or host.endswith(".localhost"):
            raise WebToolError("blocked_target", "localhost targets are not allowed.")
        resolve = resolver or _default_resolver
        try:
            infos = resolve(host, port)
        except OSError as exc:
            raise WebToolError("invalid_url", f"cannot resolve host {host!r}: {exc}") from None
        addresses = []
        for info in infos or []:
            try:
                addresses.append(str(info[4][0]))
            except (IndexError, TypeError):
                continue
        if not addresses:
            raise WebToolError("invalid_url", f"cannot resolve host {host!r}.")
        for address in addresses:
            if _is_forbidden_ip(address):
                raise WebToolError(
                    "blocked_target",
                    f"target {host!r} resolves to a non-public address ({address}).",
                )
    path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc, path, parts.query, ""))
