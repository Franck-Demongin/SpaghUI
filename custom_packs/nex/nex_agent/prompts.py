"""Prompt profiles, strict deterministic validation and repair prompt builder.

Validation errors are formatted like Pydantic v2 without depending on Pydantic.
The Ideogram 4.6 schema mirrors the core caption format
(spaghui_app/diffusion/ideogram46/magic_prompt.py); validation is local so the
pack stays independent from core code.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

TEXT_SYSTEM = (
    "You are nexAgent, a helpful assistant inside SpaghUI. "
    "When asked to improve or produce a generative image prompt, answer with the final prompt only."
)

IDEOGRAM_SYSTEM = (
    "You are a v4 JSON composer for image generation. Emit a single bare minified JSON object "
    "with these top-level fields in this order:\n\n"
    "{\n"
    '  "high_level_description": "...",\n'
    '  "compositional_deconstruction": {\n'
    '    "background": "...",\n'
    '    "elements": [{"type": "obj"|"text", "text": "..."?, "desc": "..."}]\n'
    "  }\n"
    "}\n\n"
    "JSON only — no fences, no extra keys, no bbox field. `background` is the scene shell plus "
    "atmospheric and ground-surface context; distinct subjects, products, signs, props, and "
    "figures live in `elements`. Single subject = single element. On-object text is its own "
    "`text` element with both `text` and `desc`."
)

PROFILES = {
    "text": {
        "id": "text",
        "label": "Text",
        "description": "Free-form prompt or chat answer.",
        "system_prompt": TEXT_SYSTEM,
    },
    "ideogram46_json": {
        "id": "ideogram46_json",
        "label": "Ideogram 4.6 JSON",
        "description": "Strict Ideogram 4.6 caption JSON (validated before storing).",
        "system_prompt": IDEOGRAM_SYSTEM,
    },
}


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


def profiles_payload() -> list[dict[str, str]]:
    return [
        {"id": profile["id"], "label": profile["label"], "description": profile["description"]}
        for profile in PROFILES.values()
    ]


def get_profile(profile_id: str) -> dict[str, str]:
    if not isinstance(profile_id, str) or profile_id not in PROFILES:
        raise ValueError(f"Unknown prompt profile: {profile_id!r}")
    return PROFILES[profile_id]


def system_prompt_for(profile_id: str) -> str:
    return get_profile(profile_id)["system_prompt"]


def compose_system_prompt(profile_id: str, *, instructions: str = "",
                          source_prompt: str = "") -> str:
    """Compose the profile system prompt with optional user instructions/context.

    Empty inputs return the profile prompt unchanged (payload non-regression).
    """
    base = system_prompt_for(profile_id)
    parts = [base]
    extra_instructions = str(instructions or "").strip()
    if extra_instructions:
        parts.append("Additional instructions:\n" + extra_instructions)
    source = str(source_prompt or "").strip()
    if source:
        parts.append("Prompt to improve:\n" + source)
    return "\n\n".join(parts)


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


def _text_field(obj: dict, key: str, issues: list[ValidationIssue], loc_prefix: tuple = ()):
    loc = loc_prefix + (key,)
    if key not in obj:
        issues.append(ValidationIssue(loc, "Field required", "missing", obj))
        return None
    value = obj[key]
    if not isinstance(value, str):
        issues.append(ValidationIssue(loc, "Input should be a valid string", "string_type", value))
        return None
    if not value.strip():
        issues.append(ValidationIssue(loc, "String should have at least 1 character", "string_too_short", value))
        return None
    return value


def _validate_ideogram(obj: dict) -> tuple[dict | None, list[ValidationIssue]]:
    issues: list[ValidationIssue] = []
    desc = _text_field(obj, "high_level_description", issues)
    style = obj.get("style_description")
    if "style_description" in obj and not isinstance(style, dict):
        issues.append(ValidationIssue(
            ("style_description",), "Input should be a valid dictionary", "dict_type", style))
    d = obj.get("compositional_deconstruction")
    background = None
    elements_clean: list[dict[str, Any]] = []
    if "compositional_deconstruction" not in obj:
        issues.append(ValidationIssue(
            ("compositional_deconstruction",), "Field required", "missing", obj))
    elif not isinstance(d, dict):
        issues.append(ValidationIssue(
            ("compositional_deconstruction",), "Input should be a valid dictionary", "dict_type", d))
    else:
        background = _text_field(d, "background", issues, ("compositional_deconstruction",))
        elements = d.get("elements")
        if "elements" not in d:
            issues.append(ValidationIssue(
                ("compositional_deconstruction", "elements"), "Field required", "missing", d))
        elif not isinstance(elements, list):
            issues.append(ValidationIssue(
                ("compositional_deconstruction", "elements"),
                "Input should be a valid list", "list_type", elements))
        else:
            for index, element in enumerate(elements):
                base_loc = ("compositional_deconstruction", "elements", index)
                if not isinstance(element, dict):
                    issues.append(ValidationIssue(
                        base_loc, "Input should be a valid dictionary", "dict_type", element))
                    continue
                element_type = element.get("type")
                if "type" not in element:
                    issues.append(ValidationIssue(base_loc + ("type",), "Field required", "missing", element))
                elif element_type not in ("obj", "text"):
                    issues.append(ValidationIssue(
                        base_loc + ("type",), "Input should be 'obj' or 'text'",
                        "literal_error", element_type))
                element_desc = _text_field(element, "desc", issues, base_loc)
                element_text = None
                if element_type == "text":
                    element_text = _text_field(element, "text", issues, base_loc)
                palette = element.get("color_palette")
                if "color_palette" in element and not isinstance(palette, list):
                    issues.append(ValidationIssue(
                        base_loc + ("color_palette",), "Input should be a valid list",
                        "list_type", palette))
                if not issues:
                    cleaned = {"type": element_type, "desc": element_desc}
                    if element_type == "text":
                        cleaned["text"] = element_text
                    if "color_palette" in element:
                        cleaned["color_palette"] = palette
                    elements_clean.append(cleaned)
    if issues:
        return None, issues
    data: dict[str, Any] = {"high_level_description": desc}
    if isinstance(style, dict):
        data["style_description"] = style
    data["compositional_deconstruction"] = {"background": background, "elements": elements_clean}
    return data, []


def validate_ideogram46(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise PromptValidationError("Ideogram46Prompt", [ValidationIssue(
            (), "Input should be a non-empty string", "string_too_short", raw if isinstance(raw, str) else "")])
    obj = None
    for _, candidate in json_objects(raw):
        obj = candidate
        break
    if obj is None:
        raise PromptValidationError("Ideogram46Prompt", [ValidationIssue(
            (), "Invalid JSON: expected a complete JSON object", "json_invalid", _short(raw))])
    cleaned, issues = _validate_ideogram(obj)
    if issues:
        raise PromptValidationError("Ideogram46Prompt", issues)
    return json.dumps(cleaned, ensure_ascii=False, separators=(",", ":"))


def validate_prompt(profile_id: str, raw: str) -> str:
    profile = get_profile(profile_id)
    if profile["id"] == "ideogram46_json":
        return validate_ideogram46(raw)
    if not isinstance(raw, str) or not raw.strip():
        raise PromptValidationError("TextPrompt", [ValidationIssue(
            (), "Input should be a non-empty string", "string_too_short",
            raw if isinstance(raw, str) else "")])
    return raw.strip()


def repair_prompt_text(profile_id: str, previous: str, errors: str) -> str:
    """Build the single LLM repair request fed with Pydantic-style errors."""
    profile = get_profile(profile_id)
    return (
        f"The previous answer failed strict validation for profile {profile_id!r}. "
        "Fix every validation error below and return the corrected answer only, "
        "without fences, commentary or markdown.\n\n"
        f"Validation errors (Pydantic style):\n{errors}\n\n"
        f"Schema / instructions:\n{profile['system_prompt']}\n\n"
        f"Previous answer:\n{previous}\n\n"
        "Return only the corrected output."
    )
