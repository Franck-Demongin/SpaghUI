---
type: concept
title: Format de prompt JSON VGL de FIBO 2.0
summary: "Prompts FIBO 2.0 : texte libre et JSON VGL structuré (édition, text_render, références, limites)."
tags: [fibo2, prompt, vgl, json, format, conditionnement]
created: 2026-12-26
updated: 2026-12-26
sources: [raw/2026-12-26-fibo2-prompt-vgl.md]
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

## Relations

- [fibo2-nvfp4-limites](fibo2-nvfp4-limites.md) — même nœud/backend FIBO 2.0,
  côté quantification des poids (le prompt ne change pas ce support).
- [chargement-quantifie-diffusion](chargement-quantifie-diffusion.md) — formats
  de poids acceptés (BF16/INT8 ConvRot pour FIBO 2.0).
- [catalogue-modeles-model-manager](catalogue-modeles-model-manager.md) —
  bundles FIBO 2.0 (Dev/Edit Turbo) et fichiers d'encodeur Qwen3-VL partagés.
