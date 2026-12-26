# Source — Format de prompt VGL de FIBO 2.0 (code + test session, 2026-12-26)

> Extrait d'introspection du code SpaghUI (`README.md` § FIBO 2.0,
> `spaghui_app/diffusion/fibo2/conditioning.py`, `runtime.py`,
> `nodes/fibo2/__init__.py`, workflows `workflow/FIBO2/`) complété par deux
> générations de test via le MCP SpaghUI. Source brute, immuable.

## Documentation locale (`README.md` § FIBO 2.0)

- « Generate from a plain prompt or structured VGL JSON. With no reference
  connected, Width and Height set the output size in multiples of 16. »
- « Edit by connecting up to 16 reference images. Refer to them in the
  instruction with `<image_1>`, `<image_2>` and so on. For JSON edits, include an
  `edit_instruction` field. Auto follows the first reference's aspect ratio at
  about one megapixel. Select Manual to set the dimensions. »
- Masque : exactement une référence + masque de mêmes dimensions ; zones
  blanches remplacées par du gris avant génération ; le modèle peut modifier des
  pixels hors masque.
- Variantes : FIBO 2.0 Dev (50 steps, CFG 5 par défaut, ajustables) ;
  FIBO 2.0 Edit Turbo (expérimental, 4 steps et CFG 1 fixes).

## Parsing et sérialisation (`spaghui_app/diffusion/fibo2/conditioning.py`)

- `caption(text, images, render=True, ...)` :
  - texte vide → `Enter a FIBO prompt or an edit instruction.`
  - si `text.lstrip().startswith("{")` : `json.loads` (refuse `NaN`/`Infinity`
    via `parse_constant=_invalid_constant` ; erreurs de syntaxe rapportées avec
    ligne/colonne ; profondeur excessive refusée).
  - si `"edit_instruction"` présent : doit être une string non vide, est retiré
    de l'objet (`obj.pop`) ; si des images sont présentes et qu'aucun
    `edit_instruction` n'est fourni en JSON → erreur (`For JSON edits, add an
    edit_instruction or enter a plain instruction.`).
  - `content = obj.get("structured_caption", obj)` ; `structured_caption` peut
    être un objet ou une string non vide (sinon erreur) ; si `content` est un
    dict : `short_description` doit être une string ; `text_render` doit être
    une liste de 0 à 128 entrées, chaque entrée un dict avec `text` string non
    vide ≤ 4096 caractères.
  - `clean(content)` : retire récursivement `aesthetic_score`,
    `preference_score` et les valeurs vides (`None`, `""`, `[]`, `{}`).
  - Cas particulier : si `set(content) == {"short_description", "text_render"}`,
    ces deux clés sont conservées même vides (pour un prompt text_render seul).
  - Aucune validation de schéma clé par clé : les clés inconnues passent.
  - Avec images : content devient `{"image": MARK}` (1 référence) ou
    `{"image_2": MARK, ...}` (N références), auquel s'ajoutent
    `structured_caption` et `edit_instruction` ; les marqueurs `<image_N>` de
    l'instruction sont traduits en `<image>`/`<image_N>` (`reference_instruction`).
  - Sans image et avec instruction seule → erreur (`Connect an image to use
    edit_instruction.`).
  - Sortie : string telle quelle ou `compact(content)` (JSON compact
    `separators=(",",":")`, `allow_nan=False`).
- `EMPTY` (schéma canonique des clés de caption structurée) :
  `short_description`, `objects`, `background_setting`, `lighting`,
  `aesthetics`, `photographic_characteristics`, `style_medium`, `context`,
  `artistic_style`.
- `text_render` : chaque entrée `text` est dessinée en image de glyphes
  (fond blanc, police `fonts/DejaVuSans-subset.ttf` ; `_layout` limite à 4096
  caractères visibles) ; `item["image_tokens"] = MARK`
  (`<|vision_start|><|image_pad|><|vision_end|>`) ; les glyphes sont ajoutés
  comme références visuelles à côté des images ; requête `early` sans marqueur
  pour les glyphes sans image.
- `tokens(text, sizes)` : enveloppe chat Qwen
  `<|im_start|>user\n{text}<|im_end|>\n<|im_start|>assistant\n` ; budget total
  16 384 tokens incluant les tokens d'images référencées (`total > 16384` →
  erreur `FIBO prompt has ... tokens, exceeding 16384 including references.`).
- Négatif (`encode`) : si `cfg != 1.0`, utilise `negative` s'il n'est pas vide,
  sinon `compact(EMPTY)` ; en Turbo (CFG 1) pas de requête négative.

## Contraintes du nœud et du runtime

- `nodes/fibo2/__init__.py` : champ `prompt` texte multiligne (max 65 536
  caractères), `size_mode` (`reference` = Auto ~1 MP si référence connectée,
  `manual`), `width`/`height` 64..8192 (pas 16), `seed` jusqu'à 2^53-1,
  `negative`, `steps` 1..200, `cfg` 1..20 ; description : « Auto size applies
  only with references. »
- `runtime.py::inputs` : dimensions multiples de 16, entre 64 et 8192 par côté,
  ≤ 16 MP ; masque : exactement 1 référence + dimensions identiques, blanc
  (≥128) remplacé par gris (128) ; tailles des références multiples :
  `trained_size` ajuste à ~1 MP (ratio proche).

## Exemples de workflows (`workflow/FIBO2/`)

- Dev Text to Image :
  `{"short_description": "A small red vintage radio on a wooden kitchen table beside a blue ceramic mug.", "lighting": {"conditions": "Soft morning light from a window on the left"}, "style_medium": "photograph"}`
- Edit : instruction texte libre (`Change the background to a sunlit garden. Keep the main subject, its colors and the framing unchanged.`).

## Test de session SpaghUI (2026-12-26, serveur 8189)

- Workflow actif `FIBO 2.0 - Dev - Text to Image` (onglet non sauvegardé),
  Resolution Calc 1:1 / 1.0 MP / divisible par 64 → 1024×1024, steps 50, cfg 5.
- Run 1 (texte libre) : « A cute little ginger kitten with bright orange-red
  fur sitting on a wooden table… » → `completed`, cible `preview`, chaton roux
  sur table en bois.
- Run 2 (VGL JSON structuré : `short_description`, 2 `objects` (chaton + table),
  `background_setting`, `lighting`, `aesthetics`,
  `photographic_characteristics`, `style_medium`, `context`, `artistic_style`) :
  accepté sans erreur, `completed`, cible `preview`, chaton roux centré assis
  sur une table en bois dans une cuisine (murs clairs, meubles bois, fenêtre et
  voilage flous, lumière douce venant de la droite, cadrage carré) — cohérent
  avec la structure demandée.
- Observations outils : le résultat MCP (`get_run_result`) est un PNG
  redimensionné en vignette max 1000×1000 (`spaghui_app/mcp_server.py:474`),
  alors que la génération cible 1024×1024 ; `run_tab` ciblé sur `gen` n'exécute
  pas le nœud `Preview Image` du canvas (run complet sans cible nécessaire pour
  afficher le résultat dans l'UI) ; dans l'onglet de travail (copie non
  sauvegardée du workflow Dev), le nœud `Save Image` était déconnecté, alors
  que le fichier d'exemple sur disque le relie bien à `gen`.
