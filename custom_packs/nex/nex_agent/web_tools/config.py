"""Configuration for nexAgent web tool providers (PRD-030 T01).

Reads the optional ``[web_tools]`` section of ``data/nex_agent/settings.toml``
(same file/path override as LLM providers).  Validation is fail-fast and
isolated: the LLM provider parser ignores this section, and an invalid
``[web_tools]`` section never prevents chat providers from loading.
"""
from __future__ import annotations

import os
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from ..providers.config import default_settings_path
from ..providers.env import load_env

SUPPORTED_KINDS = ("ollama", "tavily")
CAPABILITY_NAMES = ("search", "fetch")
DEFAULT_BASE_URLS = {
    "ollama": "https://ollama.com",
    "tavily": "https://api.tavily.com",
}
DEFAULT_SEARCH_PATHS = {
    "ollama": "/api/web_search",
    "tavily": "/search",
}
DEFAULT_FETCH_PATHS = {
    "ollama": "/api/web_fetch",
    "tavily": "/extract",
}
DEFAULT_TIMEOUT_S = 20.0
DEFAULT_MAX_RESULTS = 5
MAX_RESULTS_CEILING = 10
DEFAULT_MAX_FETCH_CHARS = 12000
MIN_FETCH_CHARS = 1000
MAX_FETCH_CHARS_CEILING = 100000
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_PROVIDER_KEYS = frozenset({
    "kind", "base_url", "api_key_env", "timeout_s", "max_results",
    "search_path", "fetch_path", "max_fetch_chars", "capabilities",
})
_CAPABILITY_KEYS = frozenset(CAPABILITY_NAMES)


class WebToolConfigError(ValueError):
    """Invalid [web_tools] configuration section."""


@dataclass(frozen=True)
class WebToolCapabilities:
    search: bool = False
    fetch: bool = False

    def supports(self, capability: str) -> bool:
        return bool(getattr(self, capability, False))

    def as_dict(self) -> dict[str, bool]:
        return {name: self.supports(name) for name in CAPABILITY_NAMES}


@dataclass(frozen=True)
class WebToolProviderSpec:
    id: str
    kind: str
    base_url: str
    api_key_env: str | None
    timeout_s: float
    max_results: int
    max_fetch_chars: int
    search_path: str
    fetch_path: str
    capabilities: WebToolCapabilities

    def endpoint(self, capability: str) -> str:
        path = self.search_path if capability == "search" else self.fetch_path
        return self.base_url.rstrip("/") + "/" + path.lstrip("/")


@dataclass(frozen=True)
class WebToolCatalog:
    settings_path: Path
    present: bool = False
    default_search: str | None = None
    default_fetch: str | None = None
    providers: Mapping[str, WebToolProviderSpec] = field(default_factory=dict)

    def get(self, provider_id: str) -> WebToolProviderSpec:
        try:
            return self.providers[provider_id]
        except KeyError:
            raise WebToolConfigError(
                f"web tool provider inconnu : {provider_id!r} "
                f"(déclarés : {sorted(self.providers)})"
            ) from None

    def default_for(self, capability: str) -> str | None:
        declared = self.default_search if capability == "search" else self.default_fetch
        if declared:
            return declared
        return next(
            (pid for pid, spec in self.providers.items() if spec.capabilities.supports(capability)),
            None,
        )

    def resolve(self, capability: str, provider_id: str | None = None) -> WebToolProviderSpec | None:
        if provider_id:
            spec = self.get(provider_id)
            if not spec.capabilities.supports(capability):
                raise WebToolConfigError(
                    f"provider {provider_id!r} ne supporte pas la capacité web {capability!r}"
                )
            return spec
        selected = self.default_for(capability)
        return self.providers.get(selected) if selected else None


def _expect_str(value: Any, context: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise WebToolConfigError(f"{context} : chaîne attendue")
    text = value.strip()
    if not allow_empty and not text:
        raise WebToolConfigError(f"{context} : chaîne non vide attendue")
    return text


def _expect_bool(value: Any, context: str) -> bool:
    if not isinstance(value, bool):
        raise WebToolConfigError(f"{context} : booléen attendu")
    return value


def _expect_number(value: Any, context: str, *, minimum: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise WebToolConfigError(f"{context} : nombre attendu")
    number = float(value)
    if not minimum <= number <= maximum:
        raise WebToolConfigError(f"{context} : valeur hors bornes [{minimum}, {maximum}]")
    return number


def _expect_int(value: Any, context: str, *, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise WebToolConfigError(f"{context} : entier attendu")
    if not minimum <= value <= maximum:
        raise WebToolConfigError(f"{context} : valeur hors bornes [{minimum}, {maximum}]")
    return value


def _validate_base_url(raw: Any, context: str, default: str) -> str:
    value = default if raw is None else _expect_str(raw, context)
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise WebToolConfigError(f"{context} : URL http(s) valide attendue")
    if parts.username or parts.password:
        raise WebToolConfigError(f"{context} : identifiants interdits dans l'URL")
    if parts.query or parts.fragment:
        raise WebToolConfigError(f"{context} : query/fragment interdits dans base_url")
    return value.rstrip("/")


def _validate_path(raw: Any, context: str, default: str) -> str:
    value = default if raw is None else _expect_str(raw, context)
    if not value.startswith("/") or "?" in value or "#" in value or " " in value:
        raise WebToolConfigError(f"{context} : chemin absolu sans query/fragment attendu")
    return value


def _validate_api_key_env(raw: Any, context: str) -> str | None:
    if raw is None:
        return None
    value = _expect_str(raw, context)
    if not _ENV_NAME.fullmatch(value):
        raise WebToolConfigError(f"{context} : nom de variable d'environnement invalide")
    return value


def _parse_capabilities(table: Any, context: str) -> WebToolCapabilities:
    if table is None:
        raise WebToolConfigError(f"{context} : table [capabilities] requise (search/fetch)")
    if not isinstance(table, dict):
        raise WebToolConfigError(f"{context} : table attendue")
    unknown = sorted(set(table) - _CAPABILITY_KEYS)
    if unknown:
        raise WebToolConfigError(f"{context} : clé(s) inconnue(s) {unknown}")
    values = {name: _expect_bool(table.get(name, False), f"{context}.{name}") for name in CAPABILITY_NAMES}
    if not any(values.values()):
        raise WebToolConfigError(f"{context} : activer au moins search ou fetch")
    return WebToolCapabilities(search=values["search"], fetch=values["fetch"])


def _parse_provider(provider_id: str, table: Any) -> WebToolProviderSpec:
    context = f"web_tools.{provider_id}"
    if not provider_id or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", provider_id):
        raise WebToolConfigError(f"{context} : identifiant de provider invalide")
    if not isinstance(table, dict):
        raise WebToolConfigError(f"{context} : table attendue")
    unknown = sorted(set(table) - _PROVIDER_KEYS)
    if unknown:
        raise WebToolConfigError(f"{context} : clé(s) inconnue(s) {unknown}")
    kind = _expect_str(table.get("kind"), f"{context}.kind").lower()
    if kind not in SUPPORTED_KINDS:
        raise WebToolConfigError(
            f"{context}.kind : kind inconnu {kind!r} (attendus : {list(SUPPORTED_KINDS)})"
        )
    base_url = _validate_base_url(table.get("base_url"), f"{context}.base_url", DEFAULT_BASE_URLS[kind])
    api_key_env = _validate_api_key_env(table.get("api_key_env"), f"{context}.api_key_env")
    if kind == "tavily" and not api_key_env:
        raise WebToolConfigError(
            f"{context}.api_key_env : variable d'environnement de clé requise pour kind 'tavily'"
        )
    timeout_s = _expect_number(
        table.get("timeout_s", DEFAULT_TIMEOUT_S), f"{context}.timeout_s", minimum=1.0, maximum=120.0,
    )
    max_results = _expect_int(
        table.get("max_results", DEFAULT_MAX_RESULTS), f"{context}.max_results",
        minimum=1, maximum=MAX_RESULTS_CEILING,
    )
    max_fetch_chars = _expect_int(
        table.get("max_fetch_chars", DEFAULT_MAX_FETCH_CHARS), f"{context}.max_fetch_chars",
        minimum=MIN_FETCH_CHARS, maximum=MAX_FETCH_CHARS_CEILING,
    )
    search_path = _validate_path(table.get("search_path"), f"{context}.search_path", DEFAULT_SEARCH_PATHS[kind])
    fetch_path = _validate_path(table.get("fetch_path"), f"{context}.fetch_path", DEFAULT_FETCH_PATHS[kind])
    capabilities = _parse_capabilities(table.get("capabilities"), f"{context}.capabilities")
    return WebToolProviderSpec(
        id=provider_id, kind=kind, base_url=base_url, api_key_env=api_key_env,
        timeout_s=timeout_s, max_results=max_results, max_fetch_chars=max_fetch_chars,
        search_path=search_path, fetch_path=fetch_path, capabilities=capabilities,
    )


def _parse_section(table: Any, settings_path: Path) -> WebToolCatalog:
    if not isinstance(table, dict):
        raise WebToolConfigError("[web_tools] : table attendue")
    defaults: dict[str, str | None] = {"default_search": None, "default_fetch": None}
    providers: dict[str, WebToolProviderSpec] = {}
    for key, value in table.items():
        if key in defaults:
            defaults[key] = _expect_str(value, f"web_tools.{key}")
            continue
        if not isinstance(value, dict):
            raise WebToolConfigError(f"web_tools.{key} : clé inconnue ou table de provider attendue")
        providers[key] = _parse_provider(key, value)
    if not providers:
        raise WebToolConfigError("[web_tools] : aucun provider d'outils web déclaré")
    for capability, field_name in (("search", "default_search"), ("fetch", "default_fetch")):
        selected = defaults[field_name]
        if selected is None:
            continue
        if selected not in providers:
            raise WebToolConfigError(f"web_tools.{field_name} : provider inconnu {selected!r}")
        if not providers[selected].capabilities.supports(capability):
            raise WebToolConfigError(
                f"web_tools.{field_name} : le provider {selected!r} ne supporte pas {capability!r}"
            )
    return WebToolCatalog(
        settings_path=settings_path,
        present=True,
        default_search=defaults["default_search"],
        default_fetch=defaults["default_fetch"],
        providers=providers,
    )


def load_web_tools_config(path: Path | str | None = None) -> WebToolCatalog:
    """Load and validate the optional [web_tools] section (never network)."""
    target = Path(path) if path is not None else default_settings_path()
    if not target.is_file():
        return WebToolCatalog(settings_path=target, present=False)
    try:
        with target.open("rb") as handle:
            data = tomllib.load(handle)
    except (tomllib.TOMLDecodeError, OSError) as exc:
        raise WebToolConfigError(f"settings illisible ({target}) : {exc}") from exc
    if "web_tools" not in data:
        return WebToolCatalog(settings_path=target, present=False)
    return _parse_section(data["web_tools"], target)


def resolve_key(spec: WebToolProviderSpec, env: Mapping[str, str] | None = None) -> str | None:
    """Return the secret value only for immediate use (never logged/returned)."""
    if not spec.api_key_env:
        return None
    values = env if env is not None else load_env()
    token = str(values.get(spec.api_key_env, "") or "").strip()
    if not token:
        raise WebToolConfigError(f"clé API absente : variable d'environnement {spec.api_key_env} non définie")
    return token


def key_present(spec: WebToolProviderSpec, env: Mapping[str, str] | None = None) -> bool:
    if not spec.api_key_env:
        return True
    values = env if env is not None else load_env()
    return bool(str(values.get(spec.api_key_env, "") or "").strip())
