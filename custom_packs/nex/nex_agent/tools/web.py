"""Web search/fetch tools for the Chat atelier (PRD-030 T02)."""
from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from ..providers.env import load_env
from ..web_tools import WebToolConfigError
from ..web_tools.adapters import WebToolAdapterFactory, WebToolError, default_adapter_factory
from ..web_tools.config import (
    MAX_RESULTS_CEILING,
    WebToolCatalog,
    WebToolProviderSpec,
    key_present,
    resolve_key,
)
from ..web_tools.security import validate_public_url
from .registry import ToolError, ToolSpec

MAX_QUERY_CHARS = 1000
MAX_SNIPPET_CHARS = 1200


def _error_text(prefix: str, exc: WebToolError) -> str:
    return f"{prefix} ({exc.code}): {exc.message}"


class WebToolContext:
    """Resolved web tool catalog, env and adapter factory for one call."""

    def __init__(self, catalog: WebToolCatalog, *, env: Mapping[str, str] | None = None,
                 adapter_factory: WebToolAdapterFactory | None = None,
                 resolver=None) -> None:
        self.catalog = catalog
        self.env = env if env is not None else load_env()
        self.factory = adapter_factory or default_adapter_factory()
        self.resolver = resolver

    def capability_status(self, capability: str) -> dict[str, Any]:
        capability = str(capability or "")
        base: dict[str, Any] = {
            "capability": capability, "available": False, "provider": None,
            "state": "unavailable", "error": None,
        }
        if not self.catalog.present:
            base["state"] = "unconfigured"
            base["error"] = "Web tools are not configured (no [web_tools] section)."
            return base
        try:
            spec = self.catalog.resolve(capability)
        except WebToolConfigError as exc:
            base["state"] = "invalid"
            base["error"] = str(exc)
            return base
        if spec is None:
            base["state"] = "unavailable"
            base["error"] = f"No web tools provider supports {capability}."
            return base
        base["provider"] = spec.id
        if not self.factory.available(spec.kind):
            base["state"] = "unavailable"
            base["error"] = f"No adapter available for kind {spec.kind!r}."
            return base
        if spec.api_key_env and not key_present(spec, self.env):
            base["state"] = "missing_key"
            base["error"] = f"Missing API key: environment variable {spec.api_key_env} is not set."
            return base
        base["state"] = "ready"
        base["available"] = True
        return base

    def require(self, capability: str) -> tuple[WebToolProviderSpec, str | None]:
        status = self.capability_status(capability)
        if not status["available"]:
            raise ToolError(f"web_{capability} unavailable ({status['state']}): {status['error']}")
        try:
            spec = self.catalog.resolve(capability)
            token = resolve_key(spec, self.env)
        except WebToolConfigError as exc:
            raise ToolError(f"web_{capability} unavailable: {exc}") from None
        return spec, token


def build_web_search_tool(context: WebToolContext) -> ToolSpec:
    def handler(args: dict[str, Any]) -> str:
        query = args.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ToolError("query is required and must be a non-empty string.")
        query = query.strip()
        if len(query) > MAX_QUERY_CHARS:
            raise ToolError(f"query is limited to {MAX_QUERY_CHARS} characters.")
        spec, token = context.require("search")
        requested = args.get("max_results")
        if requested is None:
            max_results = min(spec.max_results, MAX_RESULTS_CEILING)
        else:
            if isinstance(requested, bool) or not isinstance(requested, int):
                raise ToolError("max_results must be an integer.")
            if not 1 <= requested <= MAX_RESULTS_CEILING:
                raise ToolError(f"max_results must be between 1 and {MAX_RESULTS_CEILING}.")
            max_results = requested
        try:
            adapter = context.factory.create(spec.kind)
            results = adapter.search(spec, query, max_results=max_results, token=token)
        except WebToolError as exc:
            raise ToolError(_error_text("web_search", exc)) from None
        if not isinstance(results, list):
            raise ToolError("web_search error (invalid_response): results must be a list.")
        cleaned = []
        for item in results[:max_results]:
            if not isinstance(item, dict):
                continue
            cleaned.append({
                "title": str(item.get("title") or "")[:300],
                "url": str(item.get("url") or "")[:2048],
                "snippet": str(item.get("snippet") or item.get("content") or "")[:MAX_SNIPPET_CHARS],
            })
        return json.dumps({"query": query, "results": cleaned}, ensure_ascii=False)

    return ToolSpec(
        "web_search",
        "Search the web through the configured web tools provider and return normalized results (title, url, snippet).",
        {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query."},
                "max_results": {
                    "type": "integer", "minimum": 1, "maximum": MAX_RESULTS_CEILING,
                    "description": f"Number of results to return (1-{MAX_RESULTS_CEILING}).",
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        handler,
        mutating=False,
    )


def build_web_fetch_tool(context: WebToolContext) -> ToolSpec:
    def handler(args: dict[str, Any]) -> str:
        raw_url = args.get("url")
        try:
            url = validate_public_url(raw_url, resolver=context.resolver)
        except WebToolError as exc:
            raise ToolError(_error_text("web_fetch", exc)) from None
        spec, token = context.require("fetch")
        try:
            adapter = context.factory.create(spec.kind)
            result = adapter.fetch(spec, url, max_chars=spec.max_fetch_chars, token=token)
        except WebToolError as exc:
            raise ToolError(_error_text("web_fetch", exc)) from None
        if not isinstance(result, dict):
            raise ToolError("web_fetch error (invalid_response): result must be an object.")
        content = str(result.get("content") or "")
        if len(content) > spec.max_fetch_chars:
            content = content[:spec.max_fetch_chars] + "\n[... truncated ...]"
        payload = {
            "url": str(result.get("url") or url)[:2048],
            "title": str(result.get("title") or "")[:300],
            "content": content,
        }
        return json.dumps(payload, ensure_ascii=False)

    return ToolSpec(
        "web_fetch",
        "Fetch a public http(s) page through the configured web tools provider and return bounded text content.",
        {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Public http(s) URL to fetch."},
            },
            "required": ["url"],
            "additionalProperties": False,
        },
        handler,
        mutating=False,
    )


def build_web_tool_spec(capability: str, context: WebToolContext) -> ToolSpec:
    if capability == "search":
        return build_web_search_tool(context)
    if capability == "fetch":
        return build_web_fetch_tool(context)
    raise ValueError(f"Unsupported web tool capability: {capability!r}")
