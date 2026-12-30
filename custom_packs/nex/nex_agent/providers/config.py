"""Provider configuration: settings.toml validation, specs and resolution.

Adapted from AI Studio core/providers_config.py (MIT, same author).
"""
from __future__ import annotations

import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from app_paths import PROJECT_ROOT

VALID_LIFECYCLES = ("managed", "external", "remote")

ADAPTER_KINDS = ("openai-chat", "ollama-native", "polystrata", "opencode", "basalt")
DEFAULT_ADAPTER_KIND = "openai-chat"

ESSENTIAL_CAPABILITIES = ("streaming", "tools", "usage")
OPTIONAL_CAPABILITIES = ("seed", "temperature", "vision")

CLOUD_MODEL_SUFFIX = "cloud"
OPENCODE_CONSOLE_MODELS_URL = "https://opencode.ai/console/api/v1/models"

PROVIDER_KEYS = frozenset({
    "kind", "base_url", "api_key_env", "max_concurrent", "parallel",
    "capacity_url", "probe_url", "lifecycle", "command", "directory",
    "config", "local", "default_model", "default_thinking", "check_models",
    "session_header", "capabilities", "models",
})
SURFACE_PROVIDER_KEYS = frozenset({
    "kind", "base_url", "api_key_env", "default_model", "default_thinking",
    "max_concurrent", "parallel", "directory", "config", "command",
})
ADVANCED_PROVIDER_KEYS = PROVIDER_KEYS - SURFACE_PROVIDER_KEYS
CAPABILITY_KEYS = (frozenset(ESSENTIAL_CAPABILITIES) | frozenset(OPTIONAL_CAPABILITIES)
                   | frozenset({"thinking", "context_window"}))
THINKING_KEYS = frozenset({"supported", "values", "default", "request_param", "response_field"})
MODEL_KEYS = frozenset({"local", "capabilities"})
VALID_THINKING_PARAMS = ("think", "reasoning_effort", "thinking")
THINKING_VALUES = ("off", "on", "minimal", "low", "medium", "high", "xhigh", "max")

SETTINGS_ENV_VAR = "NEX_AGENT_SETTINGS"
DEFAULT_SETTINGS_RELATIVE = Path("data") / "nex_agent" / "settings.toml"


class ProviderConfigError(Exception):
    """Invalid provider configuration."""


class ProviderUnavailableError(Exception):
    """Provider unavailable (missing key, failed probe, launch failure)."""


@dataclass(frozen=True)
class ThinkingSpec:
    supported: bool = False
    values: tuple[str, ...] = ()
    default: str | None = None
    request_param: str | None = None
    response_field: str | None = None
    source: str = "default"


@dataclass(frozen=True)
class CapabilitiesSpec:
    streaming: bool = True
    tools: bool = True
    usage: bool = True
    seed: bool = False
    temperature: bool = True
    vision: bool = False
    thinking: ThinkingSpec | None = None
    context_window: int | None = None


@dataclass(frozen=True)
class ModelSpec:
    local: bool | None = None
    capabilities: CapabilitiesSpec = field(default_factory=CapabilitiesSpec)


@dataclass(frozen=True)
class ProviderSpec:
    provider_id: str
    base_url: str
    lifecycle: str
    kind: str = DEFAULT_ADAPTER_KIND
    api_key_env: str | None = None
    max_concurrent: int | None = None
    parallel: int | None = None
    capacity_url: str | None = None
    probe_url: str | None = None
    command: tuple[str, ...] | None = None
    directory: str | None = None
    config: str | None = None
    local: bool | None = None
    default_model: str | None = None
    default_thinking: str | None = None
    check_models: bool = True
    session_header: str | None = None
    capabilities: CapabilitiesSpec = field(default_factory=CapabilitiesSpec)
    models: Mapping[str, ModelSpec] = field(default_factory=dict)

    @property
    def chat_url(self) -> str:
        from .http import chat_url
        return chat_url(self.base_url)

    @property
    def models_url(self) -> str:
        from .http import models_url
        return models_url(self.base_url)


@dataclass(frozen=True)
class ProviderCatalog:
    default: str
    providers: Mapping[str, ProviderSpec]

    def get(self, provider_id: str) -> ProviderSpec:
        try:
            return self.providers[provider_id]
        except KeyError:
            raise ProviderConfigError(
                f"provider inconnu : {provider_id!r} (déclarés : {sorted(self.providers)})"
            ) from None

    @property
    def default_provider(self) -> ProviderSpec:
        return self.get(self.default)


def normalize_thinking_value(value: Any) -> str | None:
    if isinstance(value, bool):
        return "on" if value else "off"
    if not isinstance(value, str):
        return None
    key = value.strip().lower()
    if not key:
        return None
    if key in ("off", "none", "false", "disabled", "0"):
        return "off"
    if key in ("on", "true", "enabled", "1"):
        return "on"
    return key if key in THINKING_VALUES else None


def sort_thinking_values(values: Any) -> tuple[str, ...]:
    known = {str(value) for value in values}
    return tuple(value for value in THINKING_VALUES if value in known)


def fallback_thinking_value(spec: ThinkingSpec) -> str | None:
    for value in spec.values:
        if value != "off":
            return value
    return None


def thinking_to_dict(spec: ThinkingSpec) -> dict[str, Any]:
    return {
        "supported": spec.supported,
        "values": list(spec.values),
        "default": spec.default,
        "request_param": spec.request_param,
        "response_field": spec.response_field,
        "source": spec.source,
    }


def resolve_capabilities(provider: ProviderSpec, model: str) -> CapabilitiesSpec:
    model_spec = provider.models.get(model)
    if model_spec is not None:
        return model_spec.capabilities
    return provider.capabilities


def resolve_local(provider: ProviderSpec, model: str) -> bool:
    model_spec = provider.models.get(model)
    if model_spec is not None and model_spec.local is not None:
        return model_spec.local
    if model.endswith(CLOUD_MODEL_SUFFIX):
        return False
    if provider.local is not None:
        return provider.local
    return True


def _ai_studio_settings_path() -> Path:
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(raw).expanduser() if raw else Path.home() / ".config"
    return base / "ai-studio" / "settings.toml"


def default_settings_path() -> Path:
    """Runtime settings path: env override, data/nex_agent, else AI Studio."""
    override = os.environ.get(SETTINGS_ENV_VAR, "").strip()
    if override:
        return Path(override).expanduser()
    local = PROJECT_ROOT / DEFAULT_SETTINGS_RELATIVE
    if local.is_file():
        return local
    ai_studio = _ai_studio_settings_path()
    if ai_studio.is_file():
        return ai_studio
    return local


def settings_example() -> str:
    return (
        "[providers]\n"
        'default = "ollama"\n\n'
        "[providers.ollama]\n"
        'kind = "ollama-native"\n'
        'default_model = "gemma4:e4b"\n\n'
        "[providers.polystrata]\n"
        'kind = "polystrata"\n'
        'directory = "~/Dev/PolyStrata"\n'
        'default_model = "qwen4-35b-a3b-ud-iq4_xs"\n\n'
        '[providers."opencode-go"]\n'
        'kind = "opencode"\n'
        'base_url = "https://opencode.ai/inference/go/openai/v1"\n'
        'api_key_env = "OPENCODE_API_KEY"\n'
        'default_model = "deepseek-v4.1-flash-fast"\n'
    )


def _expect_str(value: Any, context: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ProviderConfigError(f"{context} : chaîne non vide attendue")
    return value.strip()


def _expect_bool(value: Any, context: str) -> bool:
    if not isinstance(value, bool):
        raise ProviderConfigError(f"{context} : booléen attendu")
    return value


def _expect_positive_int(value: Any, context: str) -> int:
    if type(value) is not int or value < 1:
        raise ProviderConfigError(f"{context} : entier >= 1 attendu")
    return value


def _expect_parallel(value: Any, context: str) -> int:
    if type(value) is not int or not 1 <= value <= 1024:
        raise ProviderConfigError(f"{context} : entier entre 1 et 1024 attendu")
    return value


def _reject_unknown(table: Mapping[str, Any], allowed: frozenset[str] | tuple[str, ...], context: str) -> None:
    unknown = sorted(key for key in table if key not in allowed)
    if unknown:
        raise ProviderConfigError(f"{context} : clé(s) inconnue(s) {unknown}")


def _parse_thinking(table: Any, context: str, *, base: ThinkingSpec | None = None) -> ThinkingSpec:
    if table is None:
        return base or ThinkingSpec()
    if not isinstance(table, dict):
        raise ProviderConfigError(f"{context} : table attendue")
    _reject_unknown(table, THINKING_KEYS, context)
    supported = _expect_bool(table["supported"], f"{context}.supported") if "supported" in table else (base.supported if base else False)
    if "values" in table:
        raw_values = table["values"]
        if not isinstance(raw_values, list) or not all(isinstance(item, str) for item in raw_values):
            raise ProviderConfigError(f"{context}.values : liste de chaînes attendue")
        values: list[str] = []
        for item in raw_values:
            normalized = normalize_thinking_value(item)
            if normalized is None:
                raise ProviderConfigError(f"{context}.values : valeur inconnue {item!r}")
            if normalized not in values:
                values.append(normalized)
        ordered = sort_thinking_values(values)
    else:
        ordered = base.values if base else ()
    default = None
    if "default" in table:
        default = normalize_thinking_value(table["default"])
        if default is None or (ordered and default not in ordered):
            raise ProviderConfigError(f"{context}.default : valeur invalide")
    elif base is not None and base.default in ordered:
        default = base.default
    request_param = None
    if "request_param" in table:
        request_param = _expect_str(table["request_param"], f"{context}.request_param")
        if request_param not in VALID_THINKING_PARAMS:
            raise ProviderConfigError(
                f"{context}.request_param : {request_param!r} inconnu — attendus : {list(VALID_THINKING_PARAMS)}"
            )
    elif base is not None:
        request_param = base.request_param
    response_field = (
        _expect_str(table["response_field"], f"{context}.response_field")
        if "response_field" in table
        else (base.response_field if base else None)
    )
    if not supported:
        ordered = ()
        default = None
    return ThinkingSpec(
        supported=supported,
        values=tuple(ordered),
        default=default,
        request_param=request_param,
        response_field=response_field,
        source="config",
    )


def _parse_capabilities(table: Any, context: str, *, base: CapabilitiesSpec | None = None) -> CapabilitiesSpec:
    base_spec = CapabilitiesSpec() if base is None else base
    if table is None:
        return base_spec
    if not isinstance(table, dict):
        raise ProviderConfigError(f"{context} : table attendue")
    legacy = sorted(key for key in table if key in ("reasoning", "reasoning_effort"))
    if legacy:
        raise ProviderConfigError(
            f"{context} : clé(s) legacy supprimée(s) {legacy} — utiliser un descripteur [thinking]"
        )
    _reject_unknown(table, CAPABILITY_KEYS, context)
    values = {
        "streaming": base_spec.streaming,
        "tools": base_spec.tools,
        "usage": base_spec.usage,
        "seed": base_spec.seed,
        "temperature": base_spec.temperature,
        "vision": base_spec.vision,
        "context_window": base_spec.context_window,
    }
    thinking = base_spec.thinking
    for key, raw in table.items():
        if key == "thinking":
            thinking = _parse_thinking(raw, f"{context}.thinking", base=thinking)
            continue
        if key == "context_window":
            values[key] = _expect_positive_int(raw, f"{context}.{key}")
            continue
        values[key] = _expect_bool(raw, f"{context}.{key}")
    spec = CapabilitiesSpec(
        streaming=values["streaming"], tools=values["tools"], usage=values["usage"],
        seed=values["seed"], temperature=values["temperature"], vision=values["vision"],
        thinking=thinking, context_window=values["context_window"],
    )
    missing = [name for name in ESSENTIAL_CAPABILITIES if not getattr(spec, name)]
    if missing:
        raise ProviderConfigError(
            f"{context} : capacité(s) essentielle(s) absente(s) {missing} — un provider doit supporter {list(ESSENTIAL_CAPABILITIES)}"
        )
    return spec


def _parse_models(table: Any, context: str, provider_capabilities: CapabilitiesSpec) -> dict[str, ModelSpec]:
    if table is None:
        return {}
    if not isinstance(table, dict):
        raise ProviderConfigError(f"{context}.models : table attendue")
    models: dict[str, ModelSpec] = {}
    for model_name, model_table in table.items():
        model_context = f"{context}.models.{model_name}"
        if not isinstance(model_table, dict):
            raise ProviderConfigError(f"{model_context} : table attendue")
        _reject_unknown(model_table, MODEL_KEYS, model_context)
        local = _expect_bool(model_table["local"], f"{model_context}.local") if "local" in model_table else None
        capabilities = _parse_capabilities(
            model_table.get("capabilities"), f"{model_context}.capabilities", base=provider_capabilities
        )
        models[str(model_name)] = ModelSpec(local=local, capabilities=capabilities)
    return models


def _parse_provider_table(provider_id: str, table: Any, *, context: str) -> ProviderSpec:
    from .adapters import adapter_defaults

    if not isinstance(table, dict):
        raise ProviderConfigError(f"{context} : table attendue")
    _reject_unknown(table, PROVIDER_KEYS, context)
    if "kind" not in table:
        raise ProviderConfigError(
            f"{context} : clé requise manquante « kind » — attendus : {list(ADAPTER_KINDS)}"
        )
    kind = _expect_str(table["kind"], f"{context}.kind")
    if kind not in ADAPTER_KINDS:
        raise ProviderConfigError(f"{context}.kind : {kind!r} inconnu — attendus : {list(ADAPTER_KINDS)}")
    defaults = adapter_defaults(kind)
    if "base_url" in table:
        base_url = _expect_str(table["base_url"], f"{context}.base_url")
    elif defaults.base_url:
        base_url = defaults.base_url
    else:
        raise ProviderConfigError(f"{context} : clé requise manquante « base_url » pour le kind {kind!r}")
    lifecycle = (
        _expect_str(table["lifecycle"], f"{context}.lifecycle")
        if "lifecycle" in table else defaults.lifecycle
    )
    if lifecycle not in VALID_LIFECYCLES:
        raise ProviderConfigError(f"{context}.lifecycle : {lifecycle!r} invalide — attendus : {list(VALID_LIFECYCLES)}")
    api_key_env = _expect_str(table["api_key_env"], f"{context}.api_key_env") if "api_key_env" in table else None
    max_concurrent = (
        _expect_positive_int(table["max_concurrent"], f"{context}.max_concurrent")
        if "max_concurrent" in table else None
    )
    parallel = _expect_parallel(table["parallel"], f"{context}.parallel") if "parallel" in table else None
    from .http import derive_url

    if "probe_url" in table:
        probe_url: str | None = _expect_str(table["probe_url"], f"{context}.probe_url")
    elif defaults.probe_path:
        probe_url = derive_url(base_url, defaults.probe_path) or None
    else:
        probe_url = None
    if "capacity_url" in table:
        capacity_url: str | None = _expect_str(table["capacity_url"], f"{context}.capacity_url")
    elif defaults.capacity_path:
        capacity_url = derive_url(base_url, defaults.capacity_path) or None
    else:
        capacity_url = None
    directory = _expect_str(table["directory"], f"{context}.directory") if "directory" in table else None
    config = _expect_str(table["config"], f"{context}.config") if "config" in table else None
    local = _expect_bool(table["local"], f"{context}.local") if "local" in table else defaults.local
    default_model = _expect_str(table["default_model"], f"{context}.default_model") if "default_model" in table else None
    if "default_thinking" in table:
        default_thinking = normalize_thinking_value(table["default_thinking"])
        if default_thinking is None:
            raise ProviderConfigError(f"{context}.default_thinking : valeur de thinking invalide")
    else:
        default_thinking = None
    check_models = (
        _expect_bool(table["check_models"], f"{context}.check_models")
        if "check_models" in table else defaults.check_models
    )
    session_header = (
        _expect_str(table["session_header"], f"{context}.session_header")
        if "session_header" in table else defaults.session_header
    )
    if "command" in table:
        raw_command = table["command"]
        if (not isinstance(raw_command, list) or not raw_command
                or not all(isinstance(item, str) and item.strip() for item in raw_command)):
            raise ProviderConfigError(f"{context}.command : liste non vide de chaînes attendue")
        command: tuple[str, ...] | None = tuple(raw_command)
    else:
        command = None
    if lifecycle != "managed" and (command is not None or directory is not None):
        raise ProviderConfigError(
            f'{context} : `command`/`directory` réservés à lifecycle = "managed" '
            f"(reçu lifecycle = {lifecycle!r})"
        )
    if config is not None and not (lifecycle == "managed" and kind == "basalt"):
        raise ProviderConfigError(
            f'{context}.config : réservé à un provider kind = "basalt" et lifecycle = "managed" '
            f"(reçu kind = {kind!r}, lifecycle = {lifecycle!r})"
        )
    if parallel is not None and not (lifecycle == "managed" and kind == "polystrata"):
        raise ProviderConfigError(
            f'{context}.parallel : réservé à un provider kind = "polystrata" et lifecycle = "managed"'
        )
    capabilities = _parse_capabilities(table.get("capabilities"), f"{context}.capabilities", base=defaults.capabilities)
    models = _parse_models(table.get("models"), context, capabilities)
    return ProviderSpec(
        provider_id=provider_id, base_url=base_url, lifecycle=lifecycle, kind=kind,
        api_key_env=api_key_env, max_concurrent=max_concurrent, parallel=parallel,
        capacity_url=capacity_url, probe_url=probe_url, command=command, directory=directory,
        config=config, local=local, default_model=default_model, default_thinking=default_thinking,
        check_models=check_models, session_header=session_header,
        capabilities=capabilities, models=models,
    )


def load_providers_config(path: Path | str | None = None, *, env: Mapping[str, str] | None = None) -> ProviderCatalog:
    """Load and validate the [providers] section of a TOML settings file."""
    _ = env
    target = Path(path) if path is not None else default_settings_path()
    if not target.is_file():
        raise ProviderConfigError(
            f"settings absent ({target}) — créer le fichier de configuration, par exemple :\n{settings_example()}"
        )
    try:
        with target.open("rb") as handle:
            data = tomllib.load(handle)
    except (tomllib.TOMLDecodeError, OSError) as exc:
        raise ProviderConfigError(f"settings illisible ({target}) : {exc}") from exc
    table = data.get("providers")
    if table is None:
        raise ProviderConfigError(
            f"section [providers] absente de {target} — déclarer les providers, par exemple :\n{settings_example()}"
        )
    if not isinstance(table, dict):
        raise ProviderConfigError(f"[providers] : table attendue (reçu {type(table).__name__})")
    declared_default: str | None = None
    if "default" in table:
        declared_default = _expect_str(table["default"], "providers.default")
    providers: dict[str, ProviderSpec] = {}
    for provider_id, provider_table in table.items():
        if provider_id == "default":
            continue
        pid = str(provider_id)
        providers[pid] = _parse_provider_table(pid, provider_table, context=f"providers.{provider_id}")
    if not providers:
        raise ProviderConfigError(
            f"[providers] : aucun provider déclaré dans {target} — ajouter au moins une déclaration, par exemple :\n{settings_example()}"
        )
    if declared_default is not None:
        default = declared_default
    elif len(providers) == 1:
        default = next(iter(providers))
    else:
        raise ProviderConfigError(
            "[providers].default : clé requise quand plusieurs providers sont déclarés "
            f"(déclarés : {sorted(providers)})"
        )
    if default not in providers:
        raise ProviderConfigError(
            f"providers.default : provider inconnu {default!r} (déclarés : {sorted(providers)})"
        )
    return ProviderCatalog(default=default, providers=providers)


def with_base_url(spec: ProviderSpec, base_url: str) -> ProviderSpec:
    """Copy a provider declaration with a new base URL (recomputed probes)."""
    from .http import derive_url

    return replace(
        spec,
        base_url=base_url,
        probe_url=derive_url(base_url, "/health") or spec.probe_url,
        capacity_url=derive_url(base_url, "/props") or spec.capacity_url,
    )
