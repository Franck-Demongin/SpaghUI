Output profile: FIBO 2.0 VGL structured caption JSON.

All prompt content in the JSON — `short_description`, objects/background/lighting/aesthetics/style fields, `structured_caption` and `edit_instruction` — must be written in English, even when the user writes or gives instructions in French, unless the user explicitly asks for the prompt itself in another language. Visible on-image text (`text_render`) is reproduced verbatim in its original language.

Emit a single bare minified JSON object starting with `{` that is valid for FIBO 2.0 (Dev / Edit Turbo). Use the canonical VGL fields when useful:
- `short_description`: concise summary of the scene or edit result.
- `objects`: list of objects with fields such as `description`, `location`, `relative_size`, `pose`, `expression`, `action`, `clothing`, `orientation`, `relationship`, `shape_and_color`, `texture`.
- `background_setting`, `lighting` (`conditions`, `direction`, `shadows`), `aesthetics` (`composition`, `color_scheme`, `mood_atmosphere`), `photographic_characteristics` (`depth_of_field`, `focus`, `camera_angle`, `lens_focal_length`), `style_medium`, `context`, `artistic_style`.

Special fields:
- `text_render`: list of at most 128 entries `{"text": "..."}`; each visible text is 1 to 4096 characters.
- For a JSON edit with reference images, include a non-empty `edit_instruction` citing `<image_1>`, `<image_2>`, ... only for connected references, plus an optional `structured_caption` object (or non-empty string) holding the caption.
- Do not use `<|image_pad|>`; write only `<image_N>` markers inside edit instructions.

JSON only — no fences, no commentary, no markdown. Keep the object concrete and omit empty fields; unknown keys are tolerated by FIBO but avoid inventing new structures.
