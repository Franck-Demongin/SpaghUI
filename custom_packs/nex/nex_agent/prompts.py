"""Prompt profiles, composition and strict deterministic validation.

All LLM prompt text lives in the external prompt store (``prompts/`` and
optional user overrides); this module only composes layers, reads schemas and
formats validation errors like Pydantic v2 without depending on Pydantic.
Structured outputs are validated with jsonschema against the external schema.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from jsonschema import Draft202012Validator, ValidationError

from .prompt_store import PromptStore, render_template

_STORE: PromptStore | None = None

_REQUIRED_RE = re.compile(r"'([^']+)' is a required property")


def default_store() -> PromptStore:
    global _STORE
    if _STORE is None:
        _STORE = PromptStore()
    return _STORE


def set_store(store: PromptStore | None) -> None:
    """Test/runtime hook to replace the module store."""
    global _STORE
    _STORE = store


@dataclass(frozen=True)
class ValidationIssue:
    loc: tuple[Any, ...]
    msg: str
    type: str
    input_value: Any = None
    has_input: bool = True


class PromptValidationError(ValueError):
    """Deterministic validation failure formatted like Pydantic v2."""

    def __init__(self, model_name: str, issues: list[ValidationIssue]) -> None:
        self.model_name = model_name
        self.issues = tuple(issues)
        self.formatted = format_issues(model_name, self.issues)
        super().__init__(self.formatted)


def _short(value: Any, limit: int = 300) -> Any:
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + "…"
    return value


def format_issues(model_name: str, issues: tuple[ValidationIssue, ...] | list[ValidationIssue]) -> str:
    issues = tuple(issues)
    count = len(issues)
    header = f"{count} validation error{'s' if count != 1 else ''} for {model_name}"
    lines = [header]
    for issue in issues:
        loc = ".".join(str(part) for part in issue.loc)
        if loc:
            lines.append(loc)
        if issue.has_input:
            suffix = (
                f" [type={issue.type}, input_value={_short(issue.input_value)!r}, "
                f"input_type={type(issue.input_value).__name__}]"
            )
        else:
            suffix = f" [type={issue.type}]"
        lines.append(f"  {issue.msg}{suffix}")
    return "\n".join(lines)


def profiles_payload() -> list[dict[str, Any]]:
    return default_store().outputs_payload()


def get_profile(profile_id: str) -> dict[str, Any]:
    output = default_store().get_output(profile_id)
    payload = output.payload()
    payload["system_prompt"] = output.text
    payload["model_name"] = output.model_name
    return payload


def system_prompt_for(profile_id: str) -> str:
    """Return the output-specific instructions (without the base/templates)."""
    return default_store().get_output(profile_id).text


def compose_system_prompt(profile_id: str, *, instructions: str = "",
                          source_prompt: str = "", store: PromptStore | None = None) -> str:
    """Compose: base agent -> user instructions -> output instructions -> source data."""
    store = store or default_store()
    bundle = store.bundle()
    output = store.get_output(profile_id)
    parts = [bundle.system_base]
    extra_instructions = str(instructions or "").strip()
    if extra_instructions:
        parts.append(render_template(
            bundle.templates["instructions"], {"instructions": extra_instructions}
        ))
    parts.append(output.text)
    source = str(source_prompt or "").strip()
    if source:
        parts.append(render_template(
            bundle.templates["source_prompt"], {"source_prompt": source}
        ))
    return "\n\n".join(parts)


def repair_prompt_text(profile_id: str, previous: str, errors: str, *,
                       store: PromptStore | None = None) -> str:
    """Build the single LLM repair request from the external repair task."""
    store = store or default_store()
    output = store.get_output(profile_id)
    task = store.get_task("repair")
    schema = json.dumps(output.schema, ensure_ascii=False, separators=(",", ":")) if output.schema else ""
    return render_template(task.text, {
        "profile": profile_id,
        "errors": str(errors),
        "schema": schema,
        "previous": str(previous),
    })


def json_objects(raw: str):
    """Yield complete top-level JSON objects (preamble/fences tolerated)."""
    decoder = json.JSONDecoder()
    index = 0
    while True:
        start = raw.find("{", index)
        if start < 0:
            return
        try:
            obj, end = decoder.raw_decode(raw, start)
        except json.JSONDecodeError:
            depth = 0
            quoted = False
            escaped = False
            end = None
            for pos in range(start, len(raw)):
                char = raw[pos]
                if quoted:
                    if escaped:
                        escaped = False
                    elif char == "\\":
                        escaped = True
                    elif char == '"':
                        quoted = False
                elif char == '"':
                    quoted = True
                elif char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        end = pos + 1
                        break
            if end is None:
                return
            index = end
            continue
        if isinstance(obj, dict):
            yield raw[start:end], obj
        index = end


def clean_prompt_text(raw: str) -> str:
    """Deterministic cleaning of a selected assistant answer (no LLM)."""
    if not isinstance(raw, str):
        return ""
    text = raw.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    text = text.strip()
    lines = text.split("\n")
    if len(lines) >= 2 and re.fullmatch(r"```[A-Za-z0-9_+-]*\s*", lines[0].strip()) and lines[-1].strip() == "```":
        lines = lines[1:-1]
        text = "\n".join(lines).strip()
    if len(text) >= 2:
        pairs = {'"': '"', "'": "'", "“": "”", "‘": "’"}
        if text[0] in pairs and text[-1] == pairs[text[0]]:
            text = text[1:-1].strip()
    text = "\n".join(line.rstrip() for line in text.split("\n")).strip()
    return text


def _schema_issue(error: ValidationError) -> ValidationIssue:
    path = tuple(error.absolute_path)
    instance = error.instance
    validator = error.validator
    if validator == "required":
        match = _REQUIRED_RE.search(error.message or "")
        prop = match.group(1) if match else None
        loc = path + ((prop,) if prop else ())
        return ValidationIssue(loc, "Field required", "missing", instance)
    if validator == "minLength":
        minimum = error.validator_value
        msg = ("String should have at least 1 character"
               if minimum == 1 else f"String should have at least {minimum} characters")
        return ValidationIssue(path, msg, "string_too_short", instance)
    if validator == "pattern":
        return ValidationIssue(path, f"String should match pattern {error.validator_value!r}",
                               "string_pattern_mismatch", instance)
    if validator == "type":
        expected = error.validator_value
        labels = {
            "string": ("string", "string_type"),
            "object": ("dictionary", "dict_type"),
            "array": ("list", "list_type"),
            "integer": ("integer", "int_type"),
            "number": ("number", "float_type"),
            "boolean": ("boolean", "bool_type"),
            "null": ("null", "none_type"),
        }
        if isinstance(expected, list):
            parts = [labels.get(item, (item, "type"))[0] for item in expected]
            msg = "Input should be a valid " + " or ".join(parts)
            kind = labels.get(expected[0], ("", "type"))[1] if len(expected) == 1 else "type"
            return ValidationIssue(path, msg, kind, instance)
        human, kind = labels.get(expected, (str(expected), "type"))
        return ValidationIssue(path, f"Input should be a valid {human}", kind, instance)
    if validator == "enum":
        values = list(error.validator_value)
        rendered = " or ".join(repr(value) for value in values)
        return ValidationIssue(path, f"Input should be {rendered}", "literal_error", instance)
    if validator == "const":
        return ValidationIssue(path, f"Input should be {error.validator_value!r}",
                               "literal_error", instance)
    if validator == "additionalProperties":
        return ValidationIssue(path, error.message or "Extra inputs are not permitted",
                               "extra_forbidden", instance)
    if validator == "minItems":
        return ValidationIssue(path, f"List should have at least {error.validator_value} item(s)",
                               "list_too_short", instance)
    if validator == "maxItems":
        return ValidationIssue(path, f"List should have at most {error.validator_value} item(s)",
                               "list_too_long", instance)
    return ValidationIssue(path, error.message, str(validator or "value_error"), instance)


def _validate_with_schema(output, obj: dict[str, Any]) -> None:
    validator = Draft202012Validator(output.schema)
    errors = list(validator.iter_errors(obj))
    if not errors:
        return
    errors.sort(key=lambda err: (tuple(str(part) for part in err.absolute_path), err.message))
    issues = [_schema_issue(error) for error in errors]
    raise PromptValidationError(output.model_name, issues)


def _extract_json_object(raw: str) -> dict[str, Any] | None:
    for _, candidate in json_objects(raw):
        return candidate
    return None


def validate_prompt(profile_id: str, raw: str) -> str:
    output = default_store().get_output(profile_id)
    cleaned = clean_prompt_text(raw)
    if not output.structured:
        if not cleaned:
            raise PromptValidationError(output.model_name, [ValidationIssue(
                (), "Input should be a non-empty string", "string_too_short",
                raw if isinstance(raw, str) else "")])
        return cleaned
    if not cleaned:
        raise PromptValidationError(output.model_name, [ValidationIssue(
            (), "Input should be a non-empty string", "string_too_short",
            raw if isinstance(raw, str) else "")])
    obj = _extract_json_object(cleaned)
    if obj is None:
        raise PromptValidationError(output.model_name, [ValidationIssue(
            (), "Invalid JSON: expected a complete JSON object", "json_invalid", _short(cleaned))])
    _validate_with_schema(output, obj)
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def finalize_prompt(profile_id: str, raw: str) -> dict[str, Any]:
    """Deterministically clean/validate a selected answer.

    Returns ``{ok, prompt?, warnings?, errors?}``. For non-strict structured
    outputs, schema errors are non-blocking diagnostics and the cleaned text
    remains usable.
    """
    output = default_store().get_output(profile_id)
    cleaned = clean_prompt_text(raw)
    return _finalize_output(output, cleaned, raw)


def _finalize_output(output, cleaned: str, raw: str) -> dict[str, Any]:
    if not output.structured:
        if not cleaned:
            error = PromptValidationError(output.model_name, [ValidationIssue(
                (), "Input should be a non-empty string", "string_too_short",
                raw if isinstance(raw, str) else "")])
            return {"ok": False, "errors": str(error), "warnings": []}
        return {"ok": True, "prompt": cleaned, "warnings": []}
    if not cleaned:
        error = PromptValidationError(output.model_name, [ValidationIssue(
            (), "Input should be a non-empty string", "string_too_short",
            raw if isinstance(raw, str) else "")])
        # Structured outputs are consumed by downstream nodes: empty or
        # unparseable JSON can never be used as a prompt, even when the schema
        # is non-strict (non-strict only relaxes schema diagnostics).
        return {"ok": False, "errors": str(error), "warnings": []}
    obj = _extract_json_object(cleaned)
    if obj is None:
        error = PromptValidationError(output.model_name, [ValidationIssue(
            (), "Invalid JSON: expected a complete JSON object", "json_invalid", _short(cleaned))])
        return {"ok": False, "errors": str(error), "warnings": []}
    normalized = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    try:
        _validate_with_schema(output, obj)
    except PromptValidationError as exc:
        if output.strict:
            return {"ok": False, "errors": str(exc), "warnings": []}
        return {"ok": True, "prompt": normalized, "warnings": [str(exc)]}
    return {"ok": True, "prompt": normalized, "warnings": []}
