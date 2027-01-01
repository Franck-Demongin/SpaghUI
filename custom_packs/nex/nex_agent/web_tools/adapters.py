"""Web tool adapter contract, errors and registry (PRD-030 T01)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any

from .config import WebToolProviderSpec

HttpPost = Callable[..., dict[str, Any]]
AdapterBuilder = Callable[..., "WebToolAdapter"]


class WebToolError(RuntimeError):
    """Structured, user-presentable web tool failure (never contains secrets)."""

    def __init__(self, code: str, message: str, *, status: int | None = None) -> None:
        super().__init__(str(message))
        self.code = str(code or "unavailable")
        self.message = str(message)
        self.status = status


class WebToolAdapter(ABC):
    """Adapter for one web tool provider kind (e.g. ollama, tavily)."""

    kind: str = ""

    def __init__(self, *, http_post: HttpPost | None = None) -> None:
        self.http_post = http_post

    @abstractmethod
    def search(self, spec: WebToolProviderSpec, query: str, *,
               max_results: int, token: str | None = None) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def fetch(self, spec: WebToolProviderSpec, url: str, *,
              max_chars: int, token: str | None = None) -> dict[str, Any]:
        raise NotImplementedError


class WebToolAdapterFactory:
    """Registry of adapter builders keyed by provider kind."""

    def __init__(self, *, http_post: HttpPost | None = None) -> None:
        self._builders: dict[str, AdapterBuilder] = {}
        self.http_post = http_post

    def register(self, kind: str, builder: AdapterBuilder) -> None:
        name = str(kind or "").strip().lower()
        if not name:
            raise ValueError("adapter kind is required.")
        if not callable(builder):
            raise TypeError("adapter builder must be callable.")
        self._builders[name] = builder

    def available(self, kind: str) -> bool:
        return str(kind or "").strip().lower() in self._builders

    def kinds(self) -> list[str]:
        return sorted(self._builders)

    def create(self, kind: str) -> WebToolAdapter:
        name = str(kind or "").strip().lower()
        builder = self._builders.get(name)
        if builder is None:
            raise WebToolError("unavailable", f"aucun adaptateur d'outil web pour kind {name!r}.")
        try:
            adapter = builder(http_post=self.http_post) if self.http_post is not None else builder()
        except TypeError:
            adapter = builder()
        if not isinstance(adapter, WebToolAdapter):
            raise WebToolError("unavailable", f"adaptateur invalide pour kind {name!r}.")
        return adapter


def default_adapter_factory(*, http_post: HttpPost | None = None) -> WebToolAdapterFactory:
    """Return a factory with the built-in Ollama/Tavily adapters registered."""
    factory = WebToolAdapterFactory(http_post=http_post)
    try:
        from .ollama import OllamaWebToolAdapter

        factory.register("ollama", OllamaWebToolAdapter)
    except ImportError:
        pass
    try:
        from .tavily import TavilyWebToolAdapter

        factory.register("tavily", TavilyWebToolAdapter)
    except ImportError:
        pass
    return factory
