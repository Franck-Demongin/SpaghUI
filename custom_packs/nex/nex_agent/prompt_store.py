"""Externalized nexAgent prompt store (default pack prompts + user overrides).

Prompts are plain Markdown/text files (never parsed as Markdown) referenced by
a mandatory TOML manifest. User overrides live in ``data/nex_agent/prompts``
(or ``NEX_AGENT_PROMPTS``) with the same relative layout; an optional user
manifest merges entries by id. Structured outputs point to external JSON Schema
files validated with jsonschema (no Pydantic dependency).
"""
from __future__ import annotations

import json
import os
import re
import threading
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from .sessions import agent_root

PROMPT_SUFFIXES = {".md"}
SCHEMA_SUFFIXES = {".json"}
MAX_PROMPT_BYTES = 256 * 1024
MAX_SCHEMA_BYTES = 1024 * 1024
_ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
_VAR_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_PLACEHOLDER_RE = re.compile(r"\{\{([A-Za-z_][A-Za-z0-9_]*)\}\}")
DEFAULT_PROMPTS_ROOT = Path(__file__).resolve().with_name("prompts")


class PromptStoreError(ValueError):
    """Invalid manifest, prompt file, override, or schema."""


def default_user_prompts_root() -> Path:
    override = os.environ.get("NEX_AGENT_PROMPTS", "").strip()
    if override:
        return Path(override).expanduser()
    return agent_root() / "prompts"


@dataclass(frozen=True)
class OutputSpec:
    id: str
    label: str
    description: str
    file: str
    text: str
    structured: bool = False
    strict: bool = False
    format: str = ""
    schema_path: str = ""
    schema: dict[str, Any] | None = None
    model_name: str = ""
    variables: tuple[str, ...] = ()

    def payload(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "structured": self.structured,
            "strict": self.strict,
            "format": self.format,
        }


@dataclass(frozen=True)
class TaskSpec:
    id: str
    label: str
    file: str
    text: str
    variables: tuple[str, ...] = ()


@dataclass(frozen=True)
class PromptBundle:
    system_base: str
    system_file: str
    templates: dict[str, str]
    outputs: dict[str, OutputSpec]
    tasks: dict[str, TaskSpec]
    warnings: tuple[str, ...] = ()
    files: dict[str, str] = field(default_factory=dict)


def _check_placeholders(text: str, allowed: tuple[str, ...], label: str) -> None:
    allowed_set = set(allowed)
    index = 0
    while True:
        start = text.find("{{", index)
        if start < 0:
            break
        end = text.find("}}", start + 2)
        if end < 0:
            raise PromptStoreError(f"{label}: unclosed {{{{ placeholder.")
        name = text[start + 2:end]
        if not _VAR_RE.fullmatch(name):
            raise PromptStoreError(f"{label}: invalid placeholder {{{{...}}}}.")
        if name not in allowed_set:
            raise PromptStoreError(
                f"{label}: unknown placeholder {{{{{name}}}}} (declared: {', '.join(allowed) or 'none'})."
            )
        index = end + 2


def _validate_id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise PromptStoreError(f"{label}: invalid id {value!r}.")
    return value


def _validate_variables(value: Any, label: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list) or any(not isinstance(item, str) or not _VAR_RE.fullmatch(item) for item in value):
        raise PromptStoreError(f"{label}: variables must be a list of placeholder names.")
    return tuple(dict.fromkeys(value))


def _relative_path(value: Any, *, suffixes: set[str], label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PromptStoreError(f"{label}: file path must be a non-empty string.")
    raw = value.strip().replace("\\", "/")
    if raw.startswith("/") or ".." in raw.split("/"):
        raise PromptStoreError(f"{label}: path escapes its prompts root ({value!r}).")
    rel = Path(raw)
    if rel.suffix.lower() not in suffixes:
        raise PromptStoreError(
            f"{label}: expected {', '.join(sorted(suffixes))} file, got {value!r}."
        )
    return rel.as_posix()


def _resolve_under(root: Path, rel: str, label: str) -> Path:
    root_resolved = root.resolve()
    candidate = (root_resolved / rel).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError:
        raise PromptStoreError(f"{label}: path escapes its prompts root ({rel!r}).") from None
    if not candidate.is_file():
        raise PromptStoreError(f"{label}: file not found ({rel}).")
    return candidate


def _read_text(root: Path, rel: str, label: str, *, max_bytes: int = MAX_PROMPT_BYTES) -> str:
    path = _resolve_under(root, rel, label)
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise PromptStoreError(f"{label}: cannot stat {rel}: {exc}") from None
    if size > max_bytes:
        raise PromptStoreError(f"{label}: {rel} exceeds {max_bytes} bytes.")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise PromptStoreError(f"{label}: cannot read UTF-8 {rel}: {exc}") from None
    if not text.strip():
        raise PromptStoreError(f"{label}: {rel} is empty.")
    return text


def _read_schema(root: Path, rel: str, label: str) -> dict[str, Any]:
    path = _resolve_under(root, rel, label)
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise PromptStoreError(f"{label}: cannot stat {rel}: {exc}") from None
    if size > MAX_SCHEMA_BYTES:
        raise PromptStoreError(f"{label}: {rel} exceeds {MAX_SCHEMA_BYTES} bytes.")
    try:
        raw = path.read_text(encoding="utf-8")
        schema = json.loads(raw)
    except (OSError, UnicodeError, ValueError) as exc:
        raise PromptStoreError(f"{label}: invalid JSON schema {rel}: {exc}") from None
    if not isinstance(schema, dict):
        raise PromptStoreError(f"{label}: JSON schema {rel} must be an object.")
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise PromptStoreError(f"{label}: invalid JSON Schema {rel}: {exc.message}") from None
    return schema


class PromptStore:
    """Load, validate, merge and cache default + user prompts."""

    def __init__(self, default_root: Path | None = None, user_root: Path | None = None) -> None:
        self.default_root = Path(default_root) if default_root is not None else DEFAULT_PROMPTS_ROOT
        self.user_root = Path(user_root) if user_root is not None else default_user_prompts_root()
        self._lock = threading.RLock()
        self._signature: tuple[Any, ...] | None = None
        self._bundle: PromptBundle | None = None

    # --- cache ---

    def _root_files(self, root: Path) -> list[tuple[str, int, int]]:
        if not root.is_dir():
            return []
        items: list[tuple[str, int, int]] = []
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            try:
                stat = path.stat()
            except OSError:
                continue
            items.append((path.relative_to(root).as_posix(), stat.st_mtime_ns, stat.st_size))
        return items

    def _snapshot_signature(self) -> tuple[Any, ...]:
        return (
            str(self.default_root), tuple(self._root_files(self.default_root)),
            str(self.user_root), tuple(self._root_files(self.user_root)),
        )

    def bundle(self) -> PromptBundle:
        signature = self._snapshot_signature()
        with self._lock:
            if self._bundle is not None and self._signature == signature:
                return self._bundle
            bundle = self._load()
            self._bundle = bundle
            self._signature = signature
            return bundle

    # --- manifest parsing ---

    def _parse_manifest(self, root: Path, path: Path, *, user: bool) -> dict[str, Any]:
        if not path.is_file():
            if user:
                return {}
            raise PromptStoreError(f"missing manifest: {path}")
        try:
            raw = path.read_text(encoding="utf-8")
            data = tomllib.loads(raw)
        except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
            raise PromptStoreError(f"{path}: invalid manifest: {exc}") from None
        if not isinstance(data, dict):
            raise PromptStoreError(f"{path}: manifest must be a TOML table.")
        allowed_top = {"version", "system", "templates", "tasks", "outputs"}
        unknown = set(data) - allowed_top
        if unknown:
            raise PromptStoreError(f"{path}: unknown manifest key(s): {', '.join(sorted(unknown))}")
        if data.get("version") != 1:
            raise PromptStoreError(f"{path}: manifest version must be 1.")
        return data

    def _parse_system(self, root: Path, data: dict[str, Any], path: Path) -> dict[str, Any]:
        section = data.get("system")
        if section is None:
            return {}
        if not isinstance(section, dict) or set(section) - {"base"}:
            raise PromptStoreError(f"{path}: [system] accepts only 'base'.")
        rel = _relative_path(section.get("base"), suffixes=PROMPT_SUFFIXES, label=f"{path} [system].base")
        text = _read_text(root, rel, f"{path} [system].base")
        _check_placeholders(text, (), f"{path}:{rel}")
        return {"file": rel, "text": text}

    def _parse_templates(self, root: Path, data: dict[str, Any], path: Path) -> dict[str, dict[str, Any]]:
        section = data.get("templates")
        if section is None:
            return {}
        if not isinstance(section, dict):
            raise PromptStoreError(f"{path}: [templates] must be a table.")
        allowed = {"instructions", "source_prompt"}
        unknown = set(section) - allowed
        if unknown:
            raise PromptStoreError(f"{path}: unknown template(s): {', '.join(sorted(unknown))}")
        variables = {"instructions": ("instructions",), "source_prompt": ("source_prompt",)}
        entries: dict[str, dict[str, Any]] = {}
        for key, value in section.items():
            rel = _relative_path(value, suffixes=PROMPT_SUFFIXES, label=f"{path} [templates].{key}")
            text = _read_text(root, rel, f"{path} [templates].{key}")
            _check_placeholders(text, variables[key], f"{path}:{rel}")
            entries[key] = {"file": rel, "text": text}
        return entries

    def _parse_tasks(self, root: Path, data: dict[str, Any], path: Path) -> dict[str, dict[str, Any]]:
        section = data.get("tasks")
        if section is None:
            return {}
        if not isinstance(section, dict):
            raise PromptStoreError(f"{path}: [tasks] must be a table.")
        entries: dict[str, dict[str, Any]] = {}
        for task_id, spec in section.items():
            _validate_id(task_id, f"{path} [tasks]")
            label = f"{path} [tasks.{task_id}]"
            if not isinstance(spec, dict):
                raise PromptStoreError(f"{label}: task entry must be a table.")
            allowed = {"file", "label", "variables"}
            unknown = set(spec) - allowed
            if unknown:
                raise PromptStoreError(f"{label}: unknown key(s): {', '.join(sorted(unknown))}")
            rel = _relative_path(spec.get("file"), suffixes=PROMPT_SUFFIXES, label=f"{label}.file")
            text = _read_text(root, rel, label)
            variables = _validate_variables(spec.get("variables"), label)
            _check_placeholders(text, variables, f"{path}:{rel}")
            task_label = spec.get("label", task_id)
            if not isinstance(task_label, str) or not task_label.strip():
                raise PromptStoreError(f"{label}.label must be a non-empty string.")
            entries[task_id] = {
                "label": task_label, "file": rel, "text": text, "variables": variables,
            }
        return entries

    def _parse_outputs(self, root: Path, data: dict[str, Any], path: Path) -> dict[str, dict[str, Any]]:
        section = data.get("outputs")
        if section is None:
            return {}
        if not isinstance(section, dict):
            raise PromptStoreError(f"{path}: [outputs] must be a table.")
        entries: dict[str, dict[str, Any]] = {}
        for output_id, spec in section.items():
            _validate_id(output_id, f"{path} [outputs]")
            label = f"{path} [outputs.{output_id}]"
            if not isinstance(spec, dict):
                raise PromptStoreError(f"{label}: output entry must be a table.")
            allowed = {
                "label", "description", "file", "structured", "strict", "format",
                "schema", "model_name", "variables",
            }
            unknown = set(spec) - allowed
            if unknown:
                raise PromptStoreError(f"{label}: unknown key(s): {', '.join(sorted(unknown))}")
            output_label = spec.get("label")
            if not isinstance(output_label, str) or not output_label.strip():
                raise PromptStoreError(f"{label}.label must be a non-empty string.")
            description = spec.get("description", "")
            if not isinstance(description, str):
                raise PromptStoreError(f"{label}.description must be a string.")
            rel = _relative_path(spec.get("file"), suffixes=PROMPT_SUFFIXES, label=f"{label}.file")
            text = _read_text(root, rel, label)
            variables = _validate_variables(spec.get("variables"), label)
            _check_placeholders(text, variables, f"{path}:{rel}")
            structured = spec.get("structured", False)
            strict = spec.get("strict", False)
            if not isinstance(structured, bool) or not isinstance(strict, bool):
                raise PromptStoreError(f"{label}: structured/strict must be booleans.")
            fmt = spec.get("format", "")
            schema_rel = ""
            schema: dict[str, Any] | None = None
            if structured:
                if fmt != "json":
                    raise PromptStoreError(f"{label}.format must be 'json' for structured outputs.")
                schema_rel = _relative_path(spec.get("schema"), suffixes=SCHEMA_SUFFIXES, label=f"{label}.schema")
                schema = _read_schema(root, schema_rel, f"{label}.schema")
            else:
                if fmt or "schema" in spec:
                    raise PromptStoreError(f"{label}: format/schema are only allowed when structured=true.")
                if strict:
                    raise PromptStoreError(f"{label}: strict=true requires structured=true.")
            model_name = spec.get("model_name", f"{output_id}Prompt")
            if not isinstance(model_name, str) or not model_name.strip():
                raise PromptStoreError(f"{label}.model_name must be a non-empty string.")
            entries[output_id] = {
                "label": output_label, "description": description, "file": rel, "text": text,
                "structured": structured, "strict": strict, "format": fmt,
                "schema": schema_rel, "schema_data": schema, "model_name": model_name,
                "variables": variables,
            }
        return entries

    # --- merge / load ---

    def _load(self) -> PromptBundle:
        if not self.default_root.is_dir():
            raise PromptStoreError(f"default prompts root not found: {self.default_root}")
        default_manifest_path = self.default_root / "manifest.toml"
        default_data = self._parse_manifest(self.default_root, default_manifest_path, user=False)
        default_system = self._parse_system(self.default_root, default_data, default_manifest_path)
        if not default_system:
            raise PromptStoreError(f"{default_manifest_path}: [system].base is required.")
        system = dict(default_system)
        templates = self._parse_templates(self.default_root, default_data, default_manifest_path)
        default_tasks = self._parse_tasks(self.default_root, default_data, default_manifest_path)
        default_outputs = self._parse_outputs(self.default_root, default_data, default_manifest_path)
        if "repair" not in default_tasks:
            raise PromptStoreError(f"{default_manifest_path}: [tasks.repair] is required.")
        if not default_outputs:
            raise PromptStoreError(f"{default_manifest_path}: at least one output is required.")
        if "instructions" not in templates or "source_prompt" not in templates:
            raise PromptStoreError(
                f"{default_manifest_path}: [templates] instructions and source_prompt are required."
            )

        tasks = {key: dict(value, origin="default") for key, value in default_tasks.items()}
        outputs = {key: dict(value, origin="default") for key, value in default_outputs.items()}
        declared_user_files: set[str] = set()

        user_manifest_path = self.user_root / "manifest.toml"
        if user_manifest_path.is_file():
            user_data = self._parse_manifest(self.user_root, user_manifest_path, user=True)
            user_system = self._parse_system(self.user_root, user_data, user_manifest_path)
            if user_system:
                system = user_system
                declared_user_files.add(user_system["file"])
            user_templates = self._parse_templates(self.user_root, user_data, user_manifest_path)
            for key, value in user_templates.items():
                templates[key] = value
                declared_user_files.add(value["file"])
            for task_id, value in self._parse_tasks(self.user_root, user_data, user_manifest_path).items():
                tasks[task_id] = dict(value, origin="user")
                declared_user_files.add(value["file"])
            for output_id, value in self._parse_outputs(self.user_root, user_data, user_manifest_path).items():
                outputs[output_id] = dict(value, origin="user")
                declared_user_files.add(value["file"])
                if value["schema"]:
                    declared_user_files.add(value["schema"])

        # Simple content overrides: same relative .md path, no user manifest needed.
        if self.user_root.is_dir():
            for entry in outputs.values():
                if entry["origin"] != "default":
                    continue
                if (self.user_root / entry["file"]).is_file():
                    text = _read_text(self.user_root, entry["file"], f"override {entry['file']}")
                    _check_placeholders(text, entry["variables"], f"override {entry['file']}")
                    entry["text"] = text
                    declared_user_files.add(entry["file"])
            for task in tasks.values():
                if task["origin"] != "default":
                    continue
                if (self.user_root / task["file"]).is_file():
                    text = _read_text(self.user_root, task["file"], f"override {task['file']}")
                    _check_placeholders(text, task["variables"], f"override {task['file']}")
                    task["text"] = text
                    declared_user_files.add(task["file"])
            if system.get("origin") != "user" and (self.user_root / system["file"]).is_file():
                text = _read_text(self.user_root, system["file"], f"override {system['file']}")
                _check_placeholders(text, (), f"override {system['file']}")
                system = {"file": system["file"], "text": text, "origin": "override"}
                declared_user_files.add(system["file"])

        warnings: list[str] = []
        for rel in sorted(self._root_files(self.user_root)):
            name, _mtime, _size = rel
            if not name.startswith(".") and any(name.lower().endswith(suffix) for suffix in PROMPT_SUFFIXES):
                if name not in declared_user_files and name != "manifest.toml":
                    warnings.append(f"Ignored undeclared prompt file: {name}")

        output_specs = {
            key: OutputSpec(
                id=key, label=value["label"], description=value["description"],
                file=value["file"], text=value["text"], structured=value["structured"],
                strict=value["strict"], format=value["format"], schema_path=value["schema"],
                schema=value["schema_data"], model_name=value["model_name"],
                variables=value["variables"],
            )
            for key, value in outputs.items()
        }
        task_specs = {
            key: TaskSpec(
                id=key, label=value["label"], file=value["file"], text=value["text"],
                variables=value["variables"],
            )
            for key, value in tasks.items()
        }
        files: dict[str, str] = {system["file"]: "default"}
        for entry in outputs.values():
            files[entry["file"]] = entry["origin"]
        for entry in tasks.values():
            files[entry["file"]] = entry["origin"]
        for key, value in templates.items():
            files[value["file"]] = files.get(value["file"], "default")
        return PromptBundle(
            system_base=system["text"], system_file=system["file"],
            templates={key: value["text"] for key, value in templates.items()},
            outputs=output_specs, tasks=task_specs, warnings=tuple(warnings), files=files,
        )

    # --- public helpers ---

    def outputs_payload(self) -> list[dict[str, Any]]:
        return [spec.payload() for spec in self.bundle().outputs.values()]

    def get_output(self, output_id: str) -> OutputSpec:
        bundle = self.bundle()
        if not isinstance(output_id, str) or output_id not in bundle.outputs:
            raise ValueError(f"Unknown prompt profile: {output_id!r}")
        return bundle.outputs[output_id]

    def get_task(self, task_id: str) -> TaskSpec:
        bundle = self.bundle()
        if not isinstance(task_id, str) or task_id not in bundle.tasks:
            raise ValueError(f"Unknown prompt task: {task_id!r}")
        return bundle.tasks[task_id]


def render_template(template: str, values: dict[str, Any]) -> str:
    """Single-pass placeholder substitution (values are never re-expanded)."""
    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in values:
            raise PromptStoreError(f"Missing placeholder value: {name}")
        return str(values[name] if values[name] is not None else "")
    return _PLACEHOLDER_RE.sub(replace, template)
