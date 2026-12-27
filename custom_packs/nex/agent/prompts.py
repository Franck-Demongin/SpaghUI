"""Prompt profiles and strict output validation for nexAgent (pack-local).

The Ideogram 4.6 JSON schema mirrors the published caption format used by the
core Ideogram nodes (see spaghui_app/diffusion/ideogram46/magic_prompt.py);
this module reimplements validation locally to stay independent from core code.
"""
from __future__ import annotations

import json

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
        "description": "Strict Ideogram 4.6 caption JSON (validated before apply).",
        "system_prompt": IDEOGRAM_SYSTEM,
    },
}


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
            # Skip a balanced malformed candidate, never an incomplete root.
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


def _clean_ideogram(obj: dict) -> dict:
    def string(value) -> bool:
        return isinstance(value, str) and bool(value.strip())

    d = obj.get("compositional_deconstruction")
    if not string(obj.get("high_level_description")) or not isinstance(d, dict) \
            or not string(d.get("background")) or not isinstance(d.get("elements"), list):
        raise ValueError("Ideogram 4.6 prompt must contain high_level_description, "
                         "compositional_deconstruction.background and elements.")
    elements = []
    for element in d["elements"]:
        if not isinstance(element, dict) or element.get("type") not in ("obj", "text") \
                or not string(element.get("desc")) \
                or (element["type"] == "text" and not string(element.get("text"))):
            raise ValueError("Invalid Ideogram 4.6 element (type obj|text, desc, text required for text).")
        cleaned = {key: element[key] for key in ("type", "text", "desc", "color_palette") if key in element}
        elements.append(cleaned)
    data = {"high_level_description": obj["high_level_description"]}
    if isinstance(obj.get("style_description"), dict):
        data["style_description"] = obj["style_description"]
    data["compositional_deconstruction"] = {"background": d["background"], "elements": elements}
    return data


def validate_ideogram46(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Empty Ideogram 4.6 prompt.")
    last_error: Exception | None = None
    for _, obj in json_objects(raw):
        try:
            cleaned = _clean_ideogram(obj)
        except ValueError as exc:
            last_error = exc
            continue
        return json.dumps(cleaned, ensure_ascii=False, separators=(",", ":"))
    if last_error is not None:
        raise ValueError(str(last_error))
    raise ValueError("Ideogram 4.6 prompt must contain a complete JSON object.")


def validate_prompt(profile_id: str, raw: str) -> str:
    profile = get_profile(profile_id)
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Prompt is empty.")
    if profile["id"] == "ideogram46_json":
        return validate_ideogram46(raw)
    return raw.strip()
