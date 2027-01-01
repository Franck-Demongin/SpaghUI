"""Ollama web search/fetch adapter (PRD-030 T03)."""
from __future__ import annotations

from typing import Any

from .adapters import WebToolAdapter, WebToolError
from .config import WebToolProviderSpec
from .http_client import DEFAULT_MAX_BYTES, post_json

MAX_FETCH_RESPONSE_BYTES = 4 * 1024 * 1024


def _clip(value: Any, limit: int) -> str:
    return str(value or "")[:limit]


class OllamaWebToolAdapter(WebToolAdapter):
    kind = "ollama"

    def _post(self, spec: WebToolProviderSpec, capability: str, payload: dict[str, Any],
              *, token: str | None, max_bytes: int) -> dict[str, Any]:
        if not spec.capabilities.supports(capability):
            raise WebToolError(
                "unsupported_capability",
                f"provider {spec.id!r} does not support web {capability}.",
            )
        if spec.api_key_env and not token:
            raise WebToolError("missing_key", f"missing API key for provider {spec.id!r}.")
        url = spec.endpoint(capability)
        call = self.http_post or post_json
        try:
            data = call(
                url, payload, token=token, timeout=spec.timeout_s, max_bytes=max_bytes,
            )
        except WebToolError:
            raise
        except Exception as exc:
            raise WebToolError("unavailable", f"web provider request failed: {str(exc)[:200]}") from None
        if not isinstance(data, dict):
            raise WebToolError("invalid_response", "Ollama web response must be a JSON object.")
        if isinstance(data.get("data"), dict) and not any(
                key in data for key in ("results", "content", "text", "markdown", "raw_content")):
            data = data["data"]
        return data

    def search(self, spec: WebToolProviderSpec, query: str, *,
               max_results: int, token: str | None = None) -> list[dict[str, Any]]:
        data = self._post(
            spec, "search", {"query": query, "max_results": int(max_results)},
            token=token, max_bytes=DEFAULT_MAX_BYTES,
        )
        raw = data.get("results")
        if not isinstance(raw, list):
            raise WebToolError("invalid_response", "Ollama web search response has no results list.")
        out: list[dict[str, Any]] = []
        for item in raw[:int(max_results)]:
            if not isinstance(item, dict):
                continue
            out.append({
                "title": _clip(item.get("title") or item.get("name"), 300),
                "url": _clip(item.get("url") or item.get("link"), 2048),
                "snippet": _clip(
                    item.get("content") or item.get("snippet")
                    or item.get("description") or item.get("text"), 1200,
                ),
            })
        return out

    def fetch(self, spec: WebToolProviderSpec, url: str, *,
              max_chars: int, token: str | None = None) -> dict[str, Any]:
        data = self._post(
            spec, "fetch", {"url": url}, token=token, max_bytes=MAX_FETCH_RESPONSE_BYTES,
        )
        item: Any = data
        if isinstance(data.get("results"), list) and data["results"]:
            item = data["results"][0]
        if not isinstance(item, dict):
            raise WebToolError("invalid_response", "Ollama web fetch response shape is invalid.")
        content = (
            item.get("content") or item.get("text")
            or item.get("markdown") or item.get("raw_content") or ""
        )
        if not isinstance(content, str) or not content.strip():
            raise WebToolError("invalid_response", "Ollama web fetch returned empty content.")
        return {
            "url": _clip(item.get("url") or url, 2048),
            "title": _clip(item.get("title") or item.get("name"), 300),
            "content": _clip(content, int(max_chars)),
        }
