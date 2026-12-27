# Source — Schéma JSON FIBO 2.0 / VGL de nexAgent (2026-12-27)

> Source interne produite lors de l'ajout du profil `fibo2_vgl` au pack `nex`
> (`custom_packs/nex/nex_agent/prompts/`). Le format FIBO runtime est décrit
> dans `raw/2026-12-26-fibo2-prompt-vgl.md` et `conditioning.py::caption`.

## Fichiers

- Prompt d'output : `custom_packs/nex/nex_agent/prompts/outputs/fibo2_vgl.md`
  (consignes anglaises : JSON VGL nu, champs canoniques, `text_render`,
  `edit_instruction`/`structured_caption`, marqueurs `<image_N>`, pas de
  `<|image_pad|>`).
- Schéma : `custom_packs/nex/nex_agent/prompts/schemas/fibo2_vgl.schema.json`
  (JSON Schema Draft 2020-12, `title` `FIBOVGLPrompt`).
- Manifeste : `[outputs.fibo2_vgl]` avec `structured = true`, `strict = false`,
  `format = "json"`, `schema = "schemas/fibo2_vgl.schema.json"`.
- Tests : `custom_packs/tests/test_nex_agent_fibo2_prompt.py` (6 tests, pack
  complet à 127 tests).

## Choix de schéma

- **Permissif** : `additionalProperties: true` à tous les niveaux ; les clés
  canoniques connues sont typées (`short_description` string, `objects` liste
  d'objets, `lighting`/`aesthetics`/`photographic_characteristics` objets,
  champs texte strings) mais aucune parité clé par clé avec le cœur.
- **Champs spéciaux runtime** : `text_render` tableau ≤ 128 entrées
  `{text: 1..4096 caractères non blancs}` ; `edit_instruction` string non vide
  ; `structured_caption` string non vide ou objet caption.
- **Contrainte minimale** : `anyOf` exige au moins un champ canonique/spécial
  (pour éviter un objet vide que `clean()` rejetterait) ; les règles dépendant
  du contexte (références présentes → `edit_instruction` requis, sans
  référence → interdit) restent vérifiées par `conditioning.caption` et le
  skill `fibo2-prompt/scripts/validate.py`.
- **Non bloquant** : `strict = false` ; les erreurs de schéma sont des
  avertissements dans `finalize_prompt` et le texte reste utilisable, FIBO
  acceptant aussi le texte libre en entrée.

## Vérifications

- `validate_prompt` / `finalize_prompt` : JSON T2I valide (minimal et complet),
  `text_render`, wrapper d'édition avec `structured_caption`, erreurs de type
  formatées style Pydantic, non-JSON en avertissement non bloquant.
- Fixtures valides acceptées par `.agents/skills/fibo2-prompt/scripts/validate.py`
  (`--json --t2i` et `--json --images 1`) ; le skill refuse encore l'édition
  sans `edit_instruction` avec références.
