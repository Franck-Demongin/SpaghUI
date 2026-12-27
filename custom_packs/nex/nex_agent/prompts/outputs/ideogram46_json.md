Output profile: Ideogram 4.6 caption JSON.

Emit a single bare minified JSON object that validates against the Ideogram 4.6 schema, with these top-level fields in this order:

{
  "high_level_description": "...",
  "compositional_deconstruction": {
    "background": "...",
    "elements": [{"type": "obj"|"text", "text": "..."?, "desc": "..."}]
  }
}

JSON only — no fences, no commentary, no extra keys, no bbox field. `background` is the scene shell plus atmospheric and ground-surface context; distinct subjects, products, signs, props, and figures live in `elements`. Single subject = single element. On-object text is its own `text` element with both `text` and `desc`. An optional `style_description` object may be included when relevant.
