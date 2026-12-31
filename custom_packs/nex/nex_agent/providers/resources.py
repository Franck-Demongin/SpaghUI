"""Local resource guardrails: Ollama release and PolyStrata upstream lifecycle.

Adapted from AI Studio core/providers_upstream.py (MIT, same author).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .config import ProviderConfigError, ProviderSpec, ProviderUnavailableError
from .http import api_root, derive_url, request_json


def _resolve_terminal_dir(directory: str) -> Path:
    """Locate the PolyStrata terminal directory (strata.py)."""
    base = Path(directory).expanduser()
    if (base / "terminal" / "strata.py").is_file() or (base / "terminal" / "setup.py").is_file():
        return base / "terminal"
    if (base / "strata.py").is_file():
        return base
    candidate = base / "terminal"
    if candidate.is_dir():
        return candidate
    raise ProviderUnavailableError(
        f"installation PolyStrata introuvable dans {base} (ni terminal/strata.py ni strata.py)"
    )


def _resolve_terminal_python(terminal_dir: Path) -> Path:
    """PolyStrata interpreter (embedded python or terminal venv)."""
    candidates = (
        terminal_dir / "python" / "bin" / "python3",
        terminal_dir / ".venv" / "bin" / "python",
        terminal_dir.parent / "python" / "bin" / "python3",
        terminal_dir.parent / ".venv" / "bin" / "python",
    )
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    raise ProviderUnavailableError(
        f"interpréteur du Terminal PolyStrata introuvable sous {terminal_dir} (python embarqué ou .venv)"
    )


def list_upstream_models(directory: str) -> list[dict[str, Any]]:
    """Inventory installed models (read-only strata.py models list)."""
    terminal_dir = _resolve_terminal_dir(directory)
    python = _resolve_terminal_python(terminal_dir)
    strata_py = terminal_dir / "strata.py"
    if not strata_py.is_file():
        raise ProviderUnavailableError(f"strata.py introuvable dans {terminal_dir}")
    command = [
        str(python), str(strata_py), "models", "list",
        "--installed", "--install-dir", str(terminal_dir),
        "--output", "json", "--quiet",
    ]
    try:
        result = subprocess.run(
            command, cwd=str(terminal_dir), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20.0, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ProviderUnavailableError(
            f"inventaire des modèles polystrata illisible (strata models list) : {exc}"
        ) from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()[:300]
        raise ProviderUnavailableError(
            f"strata models list en échec (code {result.returncode})"
            + (f" : {detail}" if detail else "")
        )
    try:
        payload = json.loads(result.stdout)
    except ValueError as exc:
        raise ProviderUnavailableError("strata models list : sortie JSON illisible") from exc
    models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models, list):
        raise ProviderUnavailableError("strata models list : réponse inattendue (champ models absent)")
    return [item for item in models if isinstance(item, dict)]


def select_upstream_model(directory: str, model: str) -> Path:
    """Pick the run config of an installed model (presence verified)."""
    entries = list_upstream_models(directory)
    present: dict[str, Path] = {}
    known: dict[str, dict[str, Any]] = {}
    for entry in entries:
        name = entry.get("name")
        config = entry.get("source_config")
        if not isinstance(name, str) or not name:
            continue
        known[name] = entry
        if entry.get("component_status") != "present":
            continue
        if not isinstance(config, str) or not config:
            continue
        path = Path(config)
        if path.is_file():
            present[name] = path
    config_path = present.get(model)
    if config_path is not None:
        return config_path
    installed = sorted(present)
    shown = ", ".join(installed) or "aucun"
    extra = ""
    status = known.get(model)
    if status is not None:
        missing = [
            str(item.get("file"))
            for item in (status.get("missing") or [])
            if isinstance(item, dict) and item.get("file")
        ]
        detail = f" : {', '.join(missing)}" if missing else ""
        extra = f" — run config présent ({status.get('id')}) mais composants manquants{detail}"
    raise ProviderConfigError(
        f"modèle {model!r} absent des modèles installés de polystrata (présents : {shown}){extra} — "
        "définir `default_model` sur un modèle présent, ou l'installer"
    )


def upstream_command(directory: str, model: str, base_url: str, *, parallel: int | None = None) -> tuple[Path, list[str]]:
    """Build the PolyStrata managed server command for a model."""
    import urllib.parse

    terminal_dir = _resolve_terminal_dir(directory)
    source_config = select_upstream_model(directory, model)
    python = _resolve_terminal_python(terminal_dir)
    command = [str(python), str(terminal_dir / "strata.py"), "serve", "--profile", str(source_config)]
    port = urllib.parse.urlsplit(base_url).port
    if port is not None:
        command += ["--port", str(port)]
    if parallel is not None:
        command += ["--parallel", str(parallel)]
    command.append("--quiet")
    return terminal_dir, command


def launch_upstream(spec: ProviderSpec, runtime: Any, target: str) -> None:
    """Launch a managed PolyStrata server via the provider runtime."""
    terminal_dir, command = upstream_command(
        spec.directory or "", target, spec.base_url, parallel=spec.parallel
    )
    runtime.start_managed(replace(spec, command=tuple(command), directory=str(terminal_dir)))


def switch_polystrata_model(chat_url: str, model: str, token: str | None = None, timeout: float = 180.0) -> None:
    """Hot-switch the model served by a running PolyStrata server."""
    if not api_root(chat_url):
        raise ProviderConfigError(f"URL de serveur invalide : {chat_url!r}")
    url = derive_url(chat_url, "/api/models/load")
    body = json.dumps({"model": model}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    import urllib.request

    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read()
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            raw = exc.read().decode("utf-8", "replace")
            parsed = json.loads(raw)
            err = parsed.get("error") if isinstance(parsed, dict) else None
            if isinstance(err, dict) and isinstance(err.get("message"), str):
                detail = err["message"]
            elif isinstance(parsed, dict) and isinstance(parsed.get("message"), str):
                detail = parsed["message"]
            else:
                detail = raw.strip()[:300]
        except (OSError, ValueError):
            detail = exc.reason if isinstance(exc.reason, str) else ""
        if exc.code >= 500:
            raise ProviderUnavailableError(
                f"bascule du modèle {model!r} impossible (HTTP {exc.code})"
                + (f" : {detail}" if detail else "")
            ) from exc
        raise ProviderConfigError(
            f"bascule du modèle {model!r} refusée (HTTP {exc.code})"
            + (f" : {detail}" if detail else "")
        ) from exc
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise ProviderUnavailableError(
            f"serveur polystrata injoignable pour basculer vers {model!r} : {exc}"
        ) from exc


def unload_polystrata_model(chat_url: str, token: str | None = None, timeout: float = 60.0) -> str:
    """Ask a running PolyStrata server to unload its model (frees VRAM/RAM, keeps server alive).

    Returns the server status string: "unloaded", "not loaded", "busy",
    "unsupported". Raises ProviderUnavailableError on transport/5xx errors and
    ProviderConfigError on rejected requests.
    """
    import urllib.error
    import urllib.request

    if not api_root(chat_url):
        raise ProviderConfigError(f"URL de serveur invalide : {chat_url!r}")
    url = derive_url(chat_url, "/api/models/unload")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=b"{}", headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(65536).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            parsed = json.loads(exc.read(65536).decode("utf-8", "replace"))
            err = parsed.get("error") if isinstance(parsed, dict) else None
            if isinstance(err, dict) and isinstance(err.get("message"), str):
                detail = err["message"]
        except (OSError, ValueError):
            pass
        if exc.code == 409:
            return "busy"
        if exc.code >= 500:
            raise ProviderUnavailableError(
                f"déchargement du modèle polystrata impossible (HTTP {exc.code})"
                + (f" : {detail}" if detail else "")
            ) from exc
        raise ProviderConfigError(
            f"déchargement du modèle polystrata refusé (HTTP {exc.code})"
            + (f" : {detail}" if detail else "")
        ) from exc
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise ProviderUnavailableError(
            f"serveur polystrata injoignable pour décharger le modèle : {exc}"
        ) from exc
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        payload = {}
    status = payload.get("status") if isinstance(payload, dict) else None
    return str(status or "unloaded")


@dataclass(frozen=True)
class BasaltConfigModel:
    """One model declared in a Basalt JSON config file."""

    config_path: Path
    alias: str
    model_file: str | None = None
    label: str | None = None
    max_context: int | None = None
    vision: bool | None = None

    def matches(self, model: str) -> bool:
        name = str(model or "").strip()
        if not name:
            return False
        if name == self.alias:
            return True
        if self.model_file and name == self.model_file:
            return True
        return bool(self.model_file and name == Path(self.model_file).stem)


def _basalt_vision_flag(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        key = value.strip().lower()
        if not key:
            return None
        if key in {"off", "none", "false", "disabled", "text", "no"}:
            return False
        return True
    return None


def _basalt_config_models(path: Path) -> list[BasaltConfigModel]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(payload, dict):
        return []
    raw_models = payload.get("models")
    if not isinstance(raw_models, list):
        return []
    models: list[BasaltConfigModel] = []
    for entry in raw_models:
        if not isinstance(entry, dict):
            continue
        raw_file = entry.get("model")
        model_file = None
        if isinstance(raw_file, str) and raw_file.strip():
            model_file = Path(raw_file.replace("\\", "/")).name
        raw_alias = entry.get("alias")
        alias = raw_alias.strip() if isinstance(raw_alias, str) and raw_alias.strip() else None
        if alias is None:
            alias = Path(model_file).stem if model_file else None
        if not alias:
            continue
        raw_ctx = entry.get("max-context", entry.get("max_context"))
        max_context = (
            raw_ctx if type(raw_ctx) is int and raw_ctx > 0 else None
        )
        label = Path(model_file).stem if model_file else alias
        models.append(BasaltConfigModel(
            config_path=path,
            alias=alias,
            model_file=model_file,
            label=label,
            max_context=max_context,
            vision=_basalt_vision_flag(entry.get("vision")),
        ))
    return models


def basalt_config_paths(spec: ProviderSpec) -> list[Path]:
    """Config files known for a Basalt provider (explicit config + configs dir)."""
    base = Path(spec.directory).expanduser() if spec.directory else None
    paths: list[Path] = []
    seen: set[str] = set()

    def add(candidate: Path) -> None:
        try:
            key = str(candidate.resolve())
        except OSError:
            key = str(candidate)
        if key in seen or not candidate.is_file():
            return
        seen.add(key)
        paths.append(candidate)

    if spec.config:
        explicit = Path(spec.config).expanduser()
        if not explicit.is_absolute() and base is not None:
            explicit = base / explicit
        add(explicit)
    if base is not None:
        configs_dir = base / "configs"
        if configs_dir.is_dir():
            for candidate in sorted(configs_dir.glob("*.json")):
                if candidate.name.endswith(".totals.json"):
                    continue
                add(candidate)
    return paths


def basalt_config_models(spec: ProviderSpec) -> list[BasaltConfigModel]:
    """All models declared by discovered Basalt config files."""
    models: list[BasaltConfigModel] = []
    for path in basalt_config_paths(spec):
        models.extend(_basalt_config_models(path))
    return models


def basalt_config_for_model(spec: ProviderSpec, model: str) -> Path | None:
    """Return the config file declaring ``model`` (alias or model file)."""
    for entry in basalt_config_models(spec):
        if entry.matches(model):
            return entry.config_path
    return None


def basalt_config_for_launch(spec: ProviderSpec, model: str | None) -> Path | None:
    """Resolve the config to launch for ``model``; preserve legacy fallback."""
    if spec.command:
        return None
    name = str(model or "").strip()
    if not name:
        return None
    matched = basalt_config_for_model(spec, name)
    if matched is not None:
        return matched
    discovered = basalt_config_models(spec)
    if not discovered:
        # No parsable config with declared models: keep historical spec.config fallback.
        return None
    available = sorted({entry.alias for entry in discovered})
    raise ProviderConfigError(
        f"modèle Basalt {name!r} absent des configs découvertes "
        f"(disponibles : {', '.join(available) or 'aucun'})"
    )


def basalt_launch_command(spec: ProviderSpec, model: str | None = None) -> tuple[Path | None, list[str]]:
    """Build the managed Basalt server command from directory/config or command."""
    base = Path(spec.directory).expanduser() if spec.directory else None
    if spec.command:
        return base, list(spec.command)
    if base is None:
        raise ProviderConfigError(
            "basalt : définir `directory` (ex. ~/Dev/Basalt) ou `command` dans la configuration")
    engine = base / "engine"
    binary = engine / "bin" / "basalt"
    if not binary.is_file():
        alt = base / "bin" / "basalt"
        if alt.is_file():
            engine, binary = base, alt
        else:
            raise ProviderUnavailableError(
                f"installation Basalt introuvable sous {base} (bin/basalt absent)")
    selected = basalt_config_for_launch(spec, model)
    if selected is None:
        if not spec.config:
            raise ProviderConfigError(
                "basalt : définir `config` (ex. configs/qwen4-stq40.json) pour le lancement managé")
        config_path = Path(spec.config).expanduser()
        if not config_path.is_absolute():
            config_path = base / config_path
    else:
        config_path = selected
    if not config_path.is_file():
        raise ProviderConfigError(f"config Basalt introuvable : {config_path}")
    command = [str(binary), "serve", "--config", str(config_path)]
    port = urllib.parse.urlsplit(spec.base_url).port
    if port is not None:
        command += ["--port", str(port)]
    return engine, command


def supervisor_command(command: list[str], parent_pid: int | None = None) -> list[str]:
    """Wrap a command with the parent-watch supervisor (stops child if SpaghUI dies)."""
    parent = os.getpid() if parent_pid is None else parent_pid
    supervisor = Path(__file__).with_name("basalt_supervisor.py")
    return [sys.executable, str(supervisor), str(parent), *command]


def launch_basalt(spec: ProviderSpec, runtime: Any, model: str | None = None) -> None:
    """Launch a managed Basalt server behind the anti-orphan supervisor."""
    cwd, command = basalt_launch_command(spec, model)
    wrapped = supervisor_command(command)
    runtime.start_managed(
        replace(spec, command=tuple(wrapped), directory=str(cwd) if cwd else spec.directory)
    )


def basalt_loaded_models(chat_url: str, token: str | None = None,
                         timeout: float = 5.0) -> list[str] | None:
    """List model ids a running Basalt server reports as loaded.

    Returns None when the inventory endpoint is unreachable/illisible; an empty
    list means the server answered and no model is loaded.
    """
    if not api_root(chat_url):
        return None
    url = derive_url(chat_url, "/v1/models")
    if not url:
        return None
    payload = request_json(url, token=token, timeout=timeout)
    if not isinstance(payload, dict):
        return None
    entries = payload.get("data")
    if not isinstance(entries, list):
        entries = payload.get("models")
    if not isinstance(entries, list):
        return None
    ids: list[str] = []
    loaded: list[str] = []
    has_status = False
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        ident = entry.get("id") or entry.get("name")
        if not isinstance(ident, str) or not ident.strip():
            continue
        ident = ident.strip()
        if ident not in ids:
            ids.append(ident)
        status = entry.get("status")
        status_value = status.get("value") if isinstance(status, dict) else status
        if status_value is not None:
            has_status = True
        if status_value == "loaded":
            loaded.append(ident)
    if loaded:
        return loaded
    if has_status:
        return []
    return ids  # v0.11 / models without per-model status: unload the listed model(s)


def unload_basalt_model(chat_url: str, model: str, token: str | None = None,
                        timeout: float = 60.0) -> str:
    """Ask a running Basalt server to unload one model (keeps the server alive).

    Returns the server status string: "unloaded", "not loaded" or "busy".
    Raises ProviderUnavailableError on transport/5xx errors and
    ProviderConfigError on rejected requests.
    """
    import urllib.error
    import urllib.request

    if not api_root(chat_url):
        raise ProviderConfigError(f"URL de serveur invalide : {chat_url!r}")
    url = derive_url(chat_url, "/v1/unload")
    name = str(model or "").strip()
    body = json.dumps({"model": name} if name else {}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(65536).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            parsed = json.loads(exc.read(65536).decode("utf-8", "replace"))
            err = parsed.get("error") if isinstance(parsed, dict) else None
            if isinstance(err, dict) and isinstance(err.get("message"), str):
                detail = err["message"]
        except (OSError, ValueError):
            pass
        if exc.code == 409:
            return "busy"
        if exc.code >= 500:
            raise ProviderUnavailableError(
                f"déchargement du modèle basalt impossible (HTTP {exc.code})"
                + (f" : {detail}" if detail else "")
            ) from exc
        raise ProviderConfigError(
            f"déchargement du modèle basalt refusé (HTTP {exc.code})"
            + (f" : {detail}" if detail else "")
        ) from exc
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise ProviderUnavailableError(
            f"serveur basalt injoignable pour décharger le modèle : {exc}"
        ) from exc
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        payload = {}
    status = payload.get("status") if isinstance(payload, dict) else None
    return str(status or "unloaded")


def release_ollama_model(base_url: str, model: str, *, timeout: float = 2.0) -> bool:
    """Unload one specific Ollama model (keep_alive: 0), best-effort."""
    name = str(model or "").strip()
    if not name:
        return False
    generate_url = derive_url(base_url, "/api/generate")
    if not generate_url:
        return False
    payload = request_json(
        generate_url,
        data={"model": name, "prompt": "", "stream": False, "keep_alive": 0},
        timeout=timeout,
    )
    return payload is not None


def release_ollama_models(base_url: str, *, timeout: float = 2.0,
                          keep: str | None = None) -> list[str]:
    """Unload loaded Ollama models to free VRAM (keep_alive: 0), best-effort.

    ``keep`` names one model to leave loaded (used when switching to it).
    """
    ps_url = derive_url(base_url, "/api/ps")
    ps_payload = request_json(ps_url, timeout=timeout) if ps_url else None
    if not isinstance(ps_payload, dict):
        return []
    entries = ps_payload.get("models")
    if not isinstance(entries, list):
        return []
    kept = str(keep or "").strip()
    names: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name") or entry.get("model")
        if isinstance(name, str) and name.strip() and name.strip() not in names:
            names.append(name.strip())
    return [name for name in names
            if name != kept and release_ollama_model(base_url, name, timeout=timeout)]
