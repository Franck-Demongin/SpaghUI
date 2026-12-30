Output profile: Ideogram 4.6 caption JSON.

All prompt content in the JSON — `high_level_description`, `style_description`, `background`, `desc` and every descriptive string — must be written in English, even when the user writes or gives instructions in French, unless the user explicitly asks for the prompt itself in another language. Visible on-image text (`type: "text"` with `text`) is reproduced verbatim in its original language.

Emit a single bare minified JSON object that validates against the Ideogram 4.6 schema, with these top-level fields in this order:

{
  "high_level_description": "...",
  "compositional_deconstruction": {
    "background": "...",
    "elements": [{"type": "obj"|"text", "text": "..."?, "desc": "..."}]
  }
}

JSON only — no fences, no commentary, no extra keys, no bbox field. `background` is the scene shell plus atmospheric and ground-surface context; distinct subjects, products, signs, props, and figures live in `elements`. Single subject = single element. On-object text is its own `text` element with both `text` and `desc`. An optional `style_description` object may be included when relevant.
