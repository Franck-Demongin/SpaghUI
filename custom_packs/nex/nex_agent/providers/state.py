"""ProviderStateMixin for nexAgent AgentRuntime (PRD-041)."""
from __future__ import annotations

import copy
import inspect
import json
import math
import re
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from ..providers import (
    ChatError,
    ChatMessage,
    ProviderConfigError,
    ProviderFactory,
    ProviderUnavailableError,
    default_settings_path,
    load_providers_config,
    resolve_local,
    thinking_to_dict,
)
from ..providers import resources as provider_resources
from .. import context as context_usage
from .. import context_projection
from .. import compaction as compaction_engine
from ..providers.context_window import build_context_capacity
from ..images import normalize_asset
from ..attachments import (
    attachment_context_text,
    attachment_factory,
    context_text_blocks,
)
from ..sessions import SessionStore, agent_root
from ..version import VERSION
from ..ateliers import DEFAULT_ATELIER, get_atelier, list_ateliers_payload, normalize_atelier
from ..tools import ToolError, ToolRegistry, build_filesystem_registry
from ..runtime_support import (
    MAX_MESSAGE_CHARS,
    SANDBOX_PROJECT_MARKER,
    _PROJECT_NAME,
    MAX_INPUT_CHARS,
    TURN_TTL_S,
    RELEASE_CANCEL_TIMEOUT_S,
    serialize_stats,
    context_call_record,
    validate_attachments,
    bounded_input,
)


class ProviderStateMixin:
    def settings_path(self) -> Path:
        return Path(self._settings_path_fn())

    @property
    def settings_reload_pending(self) -> bool:
        return self._reload_pending

    @staticmethod
    def _signature_for(path: Path, catalog: ProviderCatalog | None = None) -> tuple[Any, ...]:
        try:
            stat = path.stat()
            base: tuple[Any, ...] = (str(path), stat.st_mtime_ns, stat.st_size)
        except OSError:
            base = (str(path), None, None)
        if catalog is None:
            return base
        parts: list[Any] = [base]
        try:
            from .resources import basalt_config_paths
        except Exception:
            return base
        for provider_id, spec in sorted(catalog.providers.items()):
            if spec.kind != "basalt":
                continue
            entries: list[tuple[str, int | None, int | None]] = []
            for config_path in basalt_config_paths(spec):
                try:
                    config_stat = config_path.stat()
                    entries.append((str(config_path), config_stat.st_mtime_ns, config_stat.st_size))
                except OSError:
                    entries.append((str(config_path), None, None))
            parts.append((provider_id, tuple(entries)))
        return tuple(parts)

    def _has_active_turns(self) -> bool:
        return any(
            isinstance(turn, dict)
            and turn.get("status") in {"running", "stopping", "awaiting_confirmation"}
            for turn in self._turns.values()
        )

    def factory(self) -> ProviderFactory:
        path = self.settings_path()
        with self._lock:
            current_catalog = self._factory.catalog if self._factory is not None else None
            signature = self._signature_for(path, current_catalog)
            if self._factory is not None and self._signature == signature:
                return self._factory
            # Validate/load before touching the live factory or its server processes.
            catalog = load_providers_config(path)
            new_signature = self._signature_for(path, catalog)
            if self._factory is not None and self._has_active_turns():
                # Never kill a managed server while a turn still uses the old factory.
                self._reload_pending = True
                return self._factory
            old = self._factory
            kwargs: dict[str, Any] = {
                "default_model": "",
                "require_api_keys": True,
                "env": self._env,
                "probe_thinking_enabled": False,
            }
            kwargs.update(self._factory_kwargs)
            factory = ProviderFactory(catalog, **kwargs)
            if old is not None:
                old.stop()
            self._factory = factory
            self._signature = new_signature
            self._reload_pending = False
            return factory

    def web_tools_payload(self, *, adapter_factory: Any = None) -> dict[str, Any]:
        """Read-only web tool provider status (isolated from LLM providers)."""
        from ..web_tools import build_web_tools_payload

        path = self._settings_path_fn()
        env = self._env if self._env is not None else None
        factory = adapter_factory or self._web_tool_adapter_factory
        if factory is None:
            from ..web_tools import default_adapter_factory
            factory = default_adapter_factory(http_post=self._web_tool_http_post)
        return build_web_tools_payload(path=path, env=env, adapter_factory=factory)

    def providers_payload(self, *, provider: str | None = None,
                          refresh: bool = False) -> dict[str, Any]:
        path = self.settings_path()
        factory = self.factory()
        catalog = factory.catalog
        if refresh:
            invalidator = getattr(factory, "invalidate_inventory", None)
            if callable(invalidator):
                invalidator(provider)
        items: list[dict[str, Any]] = []
        for provider_id in sorted(catalog.providers):
            spec = catalog.get(provider_id)
            entry: dict[str, Any] = {
                "id": provider_id,
                "is_default": provider_id == catalog.default,
                "kind": spec.kind,
                "lifecycle": spec.lifecycle,
                "local": spec.local,
                "default_model": spec.default_model,
                "session_header": spec.session_header,
                "key_required": bool(spec.lifecycle == "remote" and spec.api_key_env),
                "api_key_env": spec.api_key_env,
                "key_present": factory.token_present(provider_id),
                "models": [],
                "error": None,
                "error_kind": None,
                "inventory_state": "ok",
                "warning": None,
                "degraded": False,
            }
            try:
                result = factory.inventory_models(provider_id)
            except ProviderConfigError as exc:
                entry["error"] = str(exc)
                entry["error_kind"] = "key_missing" if "clé API absente" in str(exc) else "config"
                entry["inventory_state"] = "error"
            except Exception as exc:  # inventory must not break the whole catalogue
                entry["error"] = str(exc)
                entry["error_kind"] = "unavailable"
                entry["inventory_state"] = "error"
            else:
                if result.error is not None:
                    entry["error"] = result.error.message
                    entry["error_kind"] = result.error.kind
                    entry["inventory_state"] = "error"
                else:
                    entry["warning"] = result.warning
                    entry["degraded"] = bool(result.degraded or result.warning)
                    entry["models"] = [
                        descriptor.as_dict()
                        for descriptor in result.models
                        if descriptor.eligible_agent
                    ]
                    if result.degraded or result.warning:
                        entry["inventory_state"] = "degraded"
                    elif entry["models"]:
                        entry["inventory_state"] = "ok"
                    else:
                        entry["inventory_state"] = "empty"
            items.append(entry)
        payload = {
            "version": VERSION,
            "settings_path": str(path),
            "settings_reload_pending": bool(self._reload_pending),
            "default_provider": catalog.default,
            "providers": items,
            "prompt_profiles": [],
            "ateliers": list_ateliers_payload(),
        }
        try:
            from ..prompts import profiles_payload
            payload["prompt_profiles"] = profiles_payload()
        except ImportError:
            pass
        return payload

    # --- sessions ---

    @staticmethod
    def _supports_tools(factory: Any, provider_id: str, model_id: str) -> bool:
        resolver = getattr(factory, "supports_tools", None)
        if callable(resolver):
            try:
                return bool(resolver(provider_id, model_id))
            except Exception:
                return True
        catalog = getattr(factory, "catalog", None)
        spec = catalog.get(provider_id) if catalog is not None else None
        if spec is None:
            return True
        try:
            from .config import resolve_capabilities

            return bool(resolve_capabilities(spec, model_id).tools)
        except Exception:
            return True

    def _web_tool_context(self):
        """Build a web tool context from current settings (never network)."""
        from ..web_tools import (
            WebToolConfigError,
            default_adapter_factory,
            load_web_tools_config,
        )
        from ..tools.web import WebToolContext

        try:
            catalog = load_web_tools_config(self._settings_path_fn())
        except WebToolConfigError as exc:
            return None, str(exc)
        env = self._env if self._env is not None else None
        factory = self._web_tool_adapter_factory
        if factory is None:
            factory = default_adapter_factory(http_post=self._web_tool_http_post)
        return WebToolContext(
            catalog, env=env, adapter_factory=factory, resolver=self._web_tool_resolver,
        ), None

    def _requested_web_capabilities(self, atelier_spec) -> list[str]:
        caps = atelier_spec.resolved_capabilities() if hasattr(atelier_spec, "resolved_capabilities") else {}
        names = set(getattr(atelier_spec, "tool_names", ()) or ())
        requested = []
        if caps.get("web.search") and "web_search" in names:
            requested.append("search")
        if caps.get("web.fetch") and "web_fetch" in names:
            requested.append("fetch")
        return requested

    def _web_tool_statuses(self, atelier_spec) -> dict[str, dict[str, Any]]:
        requested = self._requested_web_capabilities(atelier_spec)
        if not requested:
            return {}
        context, error = self._web_tool_context()
        if context is None:
            return {
                capability: {
                    "capability": capability, "available": False, "provider": None,
                    "state": "invalid", "error": error,
                }
                for capability in requested
            }
        return {capability: context.capability_status(capability) for capability in requested}
