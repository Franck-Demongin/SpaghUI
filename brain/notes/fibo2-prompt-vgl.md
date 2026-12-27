---
type: concept
title: Format de prompt JSON VGL de FIBO 2.0
summary: "Prompts FIBO 2.0 : texte libre et JSON VGL structuré (édition, text_render, références, limites)."
tags: [fibo2, prompt, vgl, json, format, conditionnement, nex-agent]
created: 2026-12-26
updated: 2026-12-27
sources: [raw/2026-12-26-fibo2-prompt-vgl.md, raw/2026-12-26-fibo2-edit-reference-mcp.md, raw/2026-12-27-nex-agent-fibo2-schema.md]
---

# Format de prompt JSON VGL de FIBO 2.0

Le champ **Prompt / VGL** des nœuds `fibo2_dev` et `fibo2_edit_turbo` accepte
soit un **texte libre**, soit un **JSON « VGL »** (structured caption). Le
parsing et la sérialisation vivent dans
`spaghui_app/diffusion/fibo2/conditioning.py::caption` ([source brute](../raw/2026-12-26-fibo2-prompt-vgl.md)).

## Deux formats acceptés

- **Texte libre** : prompt naturel ou instruction d'édition, aucun parsing.
- **JSON VGL** : reconnu si le texte, espaces de tête ignorés, commence par `{`.
  Il est validé en JSON strict (pas de `NaN`/`Infinity`, erreurs ligne/colonne),
  nettoyé puis sérialisé en JSON compact (`separators=(",",":")`) et donné tel
  quel à l'encodeur Qwen3-VL.

Il n'y a **pas de schéma strict clé par clé** côté SpaghUI : les clés inconnues
passent. La structure canonique est celle de `EMPTY` dans `conditioning.py` :

```json
{
  "short_description": "…",
  "objects": [
    {
      "description": "…", "location": "…", "relative_size": "…",
      "pose": "…", "expression": "…", "action": "…", "clothing": "…",
      "orientation": "…", "relationship": "…",
      "shape_and_color": "…", "texture": "…"
    }
  ],
  "background_setting": "…",
  "lighting": {"conditions": "…", "direction": "…", "shadows": "…"},
  "aesthetics": {"composition": "…", "color_scheme": "…", "mood_atmosphere": "…"},
  "photographic_characteristics": {
    "depth_of_field": "…", "focus": "…", "camera_angle": "…", "lens_focal_length": "…"
  },
  "style_medium": "…",
  "context": "…",
  "artistic_style": "…"
}
```

Avant envoi, `clean()` retire récursivement les valeurs vides (`None`, `""`,
`[]`, `{}`) ainsi que `aesthetic_score` et `preference_score`.

## Clés spéciales

- **`edit_instruction`** : string non vide, obligatoire pour une édition JSON
  avec références ; retiré de l'objet avant sérialisation. En texte libre,
  l'instruction d'édition se donne directement.
- **`structured_caption`** : enveloppe acceptée (objet ou string non vide) ;
  à défaut, l'objet JSON entier sert de caption.
- **`text_render`** : liste jusqu'à 128 entrées `{"text": "…"}` (1 à 4096
  caractères visibles). Chaque texte est rendu en image de glyphes (police
  DejaVuSans embarquée, fond blanc) et ajouté comme référence visuelle
  (`<|vision_start|><|image_pad|><|vision_end|>`) ; utilisable avec un objet
  réduit à `short_description` + `text_render`.

## Références, masque et dimensions

- Jusqu'à **16 références** (`image1`…`image16`) ; dans l'instruction, citer
  `<image_1>`, `<image_2>`… (traduits en `<image>`/`<image_N>`). Un port
  désactivé/mute cité lève une erreur ; `edit_instruction` sans image lève une
  erreur, et un JSON d'édition sans `edit_instruction` aussi.
- **Masque** : exactement 1 référence + masque de mêmes dimensions ; le blanc
  (≥ 128) est remplacé par du gris avant génération, et le modèle peut modifier
  des pixels hors masque.
- **Dimensions** : multiples de 16, 64..8192 par côté, ≤ 16 MP ; en
  `size_mode=reference` avec référence(s), la taille suit la première référence
  (~1 MP) ; sans référence, `width`/`height` (ou Resolution Calc) s'appliquent.
- **Budget tokens** : prompt + tokens des références ≤ 16 384 tokens Qwen3-VL.
- **Négatif** : en Dev (CFG ≠ 1), un négatif vide est remplacé par
  `compact(EMPTY)` ; en Edit Turbo (4 steps, CFG 1 fixes), le négatif est
  ignoré.

## Édition avec références (JSON VGL)

Procédure testée le 2026-12-26 sur les workflows par défaut
`workflow/FIBO2/FIBO 2.0 - Dev - Edit.json` et `FIBO 2.0 - Edit Turbo.json`
(voir [source brute](../raw/2026-12-26-fibo2-edit-reference-mcp.md)) :

1. Brancher une image (`Load Image`, type `source`) sur `Reference 1`
   (`image1`) du nœud FIBO 2.0.
2. En JSON VGL, ajouter `edit_instruction` (obligatoire, non vide) en citant
   `<image_1>` (traduit en `<image>` pour une seule référence) ; placer le
   caption dans `structured_caption` ou à la racine.
3. Pré-valider : `validate.py <fichier> --json --images 1`.
4. Garder une **seed fixe** (ex. 42) pour comparer deux itérations.

Résultats testés : fond remplacé (jardin ensoleillé, village alpin enneigé),
neige ajoutée, grand sourire et pose dynamique, avec chat, cadeau, typographie
et cadrage de la référence conservés.

### Pièges outillage MCP / workflow

- `edit_tab` ne peut pas définir `params.asset` d'un nœud `source`
  (`Load Image`) : champ protégé, visible seulement en `omitted: ["asset"]`
  dans `inspect_tab`. Déposer l'image dans l'UI, ou créer une copie temporaire
  du JSON avec `asset` pré-rempli puis la supprimer. Contournement durable :
  le pack [nex-loader](nex-loader.md) (`nexLoader`, champ `source` éditable
  par MCP).
- Le VAE attendu par les workflows FIBO 2.0 (`fibo2_flux2_vae.safetensors`) ne
  correspond pas au nom partagé ComfyUI (`flux2_ae.safetensors`) : voir
  [modeles-partages-comfyui](modeles-partages-comfyui.md).
- Un run MCP ciblé sur `preview` n'exécute pas `Save Image` (`saved: []`).

## Exemple minimal (text to image)

```json
{"short_description": "A small red vintage radio on a wooden kitchen table beside a blue ceramic mug.", "lighting": {"conditions": "Soft morning light from a window on the left"}, "style_medium": "photograph"}
```

## Test de session (2026-12-26)

Deux générations FIBO 2.0 Dev 1024×1024 sur le workflow `FIBO2` via le MCP
SpaghUI : texte libre puis JSON VGL structuré (chaton roux, objets table/chaton,
cuisine, lumière, cadrage carré). Les deux runs sont `completed` et le rendu VGL
respecte la structure demandée ; voir [source brute](../raw/2026-12-26-fibo2-prompt-vgl.md)
pour le détail et les limites d'outillage MCP (vignette 1000 px, run ciblé
`gen` sans `Preview Image`).

La même session a validé le parcours complet T2I (16:9 puis A4 `210:297`,
variantes à seeds fixes, `text_render`) puis l'édition avec référence et
itérations JSON VGL (voir [source brute](../raw/2026-12-26-fibo2-edit-reference-mcp.md)).

## Validation JSON Schema dans nexAgent (2026-12-27)

Le pack `nex` expose désormais un output `fibo2_vgl` (`prompts/outputs/fibo2_vgl.md`
+ `prompts/schemas/fibo2_vgl.schema.json`, manifeste `[outputs.fibo2_vgl]`,
`strict = false`) : schéma JSON permissif (`additionalProperties` autorisés)
qui type les clés canoniques et les champs spéciaux (`text_render` ≤ 128,
`edit_instruction`, `structured_caption`) sans remplacer le parsing runtime
`conditioning.caption`. Les règles liées aux références (édition avec images)
restent hors schéma et sont couvertes par le skill `fibo2-prompt` ; voir
[source brute](../raw/2026-12-27-nex-agent-fibo2-schema.md).

## Relations

- [fibo2-nvfp4-limites](fibo2-nvfp4-limites.md) — même nœud/backend FIBO 2.0,
  côté quantification des poids (le prompt ne change pas ce support).
- [chargement-quantifie-diffusion](chargement-quantifie-diffusion.md) — formats
  de poids acceptés (BF16/INT8 ConvRot pour FIBO 2.0).
- [catalogue-modeles-model-manager](catalogue-modeles-model-manager.md) —
  bundles FIBO 2.0 (Dev/Edit Turbo) et fichiers d'encodeur Qwen3-VL partagés.
- [modeles-partages-comfyui](modeles-partages-comfyui.md) — résolution des
  chemins de modèles et nommage du VAE partagé.
