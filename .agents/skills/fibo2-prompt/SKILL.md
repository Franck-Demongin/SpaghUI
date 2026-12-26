---
name: fibo2-prompt
description: >
  Compose et pré-valide un prompt pour les nœuds FIBO 2.0 de SpaghUI
  (`fibo2_dev` / `fibo2_edit_turbo`) : texte libre par défaut, JSON VGL
  structuré sur demande explicite (`--json` ou « en JSON/VGL »). Utiliser pour
  toute génération ou édition d'image FIBO 2.0 dans SpaghUI, pour transformer
  un brief en prompt VGL, ou pour vérifier un prompt avant de lancer le
  workflow.
---

# FIBO 2.0 — prompts texte et JSON VGL

Le champ **Prompt / VGL** des nœuds `fibo2_dev` et `fibo2_edit_turbo` accepte
deux formes : **texte libre** et **JSON VGL** (structured caption). Le parsing
et les règles runtime vivent dans
`spaghui_app/diffusion/fibo2/conditioning.py::caption` ; la note de synthèse
est `brain/notes/fibo2-prompt-vgl.md` ([source brute](../../../brain/raw/2026-12-26-fibo2-prompt-vgl.md)).
Ce skill ne remplace pas ces sources : il guide leur usage.

## Deux modes

- **Texte libre (défaut)** : quand la demande est simple, courte ou purement
  descriptive, écrire un prompt naturel directement. Aucun JSON nécessaire.
- **JSON VGL (`--json`)** : quand l'utilisateur demande explicitement un prompt
  JSON/VGL (ou écrit `--json`), ou pour une demande **longue et structurée**
  (plusieurs objets/relations, contraintes de lumière et de cadrage,
  `text_render`, édition guidée). Le JSON doit être un objet dont le texte
  commence par `{`. JSON minimal valide : `{"short_description": "…"}`.
- Un texte libre qui commence par `{` est **toujours** interprété comme JSON par
  FIBO : ne jamais mettre d'accolade en début de prompt texte.

## Procédure dans un workflow complet

1. **Vérifier le graphe actif** (`inspect_tab` / `describe_node`) : type du
   nœud (`fibo2_dev` ou `fibo2_edit_turbo`), `size_mode`, dimensions/Resolution
   Calc, références connectées (`image1…16`), masque éventuel.
2. **Composer le prompt** dans le mode choisi (texte ou VGL) avec les gabarits
   ci-dessous. En JSON, ne remplir que les champs utiles mais garder des
   valeurs concrètes et cohérentes.
3. **Pré-valider sans GPU** :
   ```bash
   python3 .agents/skills/fibo2-prompt/scripts/validate.py prompt.txt --images 0
   # ou : ... --json prompt.json --images 1
   # ou encore depuis l'agent via -s "..." / stdin '-'
   ```
   Le script imite les contrôles de `conditioning.caption` (JSON strict, clés
   spéciales, `text_render`, marqueurs `<image_N>`, longueur, nettoyage
   `clean()`) ; il ne vérifie pas le budget exact de 16 384 tokens (contrôlé au
   runtime par le tokenizer Qwen3-VL).
4. **Appliquer** : `edit_tab` sur le nœud `gen` (`params.prompt`), ajuster
   dimensions/ratio si besoin.
5. **Lancer un run complet** (`run_tab` sans `target_node`) pour exécuter
   `Preview Image` et voir le résultat dans l'UI ; `get_run_status` jusqu'à
   `completed`, puis `get_run_result` pour la preview.
6. **Itérer** : ajuster les champs VGL concernés (lumière, cadrage, objets) au
   lieu de tout réécrire ; garder la même seed pour comparer.

## Règles et pièges (runtime)

- **Dimensions** : multiples de 16, 64..8192 par côté, ≤ 16 MP ; en
  `size_mode=reference` avec références, la taille suit la première référence
  (~1 MP) ; sans référence, `width`/`height` (ou Resolution Calc) comptent.
- **Références** : 1 à 16 images (`image1…image16`), citées `<image_1>`… dans
  l'instruction ; un slot désactivé/mute cité lève une erreur. En mode édition
  JSON, `edit_instruction` (string non vide) est **obligatoire** ; sans image,
  `edit_instruction` est interdit.
- **Masque** : exactement 1 référence + masque de mêmes dimensions ; le blanc
  (≥ 128) devient gris avant génération ; le modèle peut modifier hors masque.
- **`text_render`** : liste ≤ 128 entrées `{"text": "…"}` (1 à 4096 caractères
  visibles) ; rendu en glyphes sur fond blanc et ajouté comme référence visuelle
  (police DejaVuSans embarquée). Accepte un objet réduit à
  `short_description` + `text_render`.
- **`structured_caption`** : enveloppe possible (objet ou string non vide) ;
  sinon l'objet entier sert de caption.
- **Nettoyage** : `clean()` retire récursivement `aesthetic_score`,
  `preference_score` et les valeurs vides (`None`, `""`, `[]`, `{}`).
- **Négatif** : en Dev (CFG ≠ 1), un négatif vide devient `compact(EMPTY)` ;
  Edit Turbo (4 steps, CFG 1 fixes) ignore le négatif.
- **Budget** : prompt + tokens des références ≤ 16 384 tokens ; champ prompt
  ≤ 65 536 caractères.
- Ne **pas** imposer de schéma strict clé par clé : FIBO transmet le JSON
  compact à Qwen3-VL ; les clés inconnues sont tolérées, mais rester lisible.

## Schéma canonique (JSON VGL)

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

## Gabarits

**Texte libre (t2i)** : une ou deux phrases descriptives suffisent.

**VGL t2i** :
```json
{
  "short_description": "…",
  "objects": [{"description": "…", "location": "…", "relationship": "…"}],
  "lighting": {"conditions": "…", "direction": "…"},
  "aesthetics": {"composition": "…", "color_scheme": "…"},
  "style_medium": "photograph"
}
```

**VGL édition** (avec référence(s) connectée(s)) :
```json
{
  "edit_instruction": "Change <image_1> background to a sunlit garden. Keep the subject unchanged.",
  "structured_caption": {"short_description": "…", "style_medium": "photograph"}
}
```

**Texte dans l'image** :
```json
{
  "short_description": "…",
  "text_render": [{"text": "BONJOUR"}]
}
```

## Validation avant run

```bash
python3 .agents/skills/fibo2-prompt/scripts/validate.py <fichier|-> \
  [--json | --text] [--images N | --t2i]
```

- `--json` : exige le format JSON VGL ; `--text` : exige le texte libre (refuse
  un texte commençant par `{`).
- `--images N` : nombre de références actives connues (0 = text-to-image) ;
  vérifie les marqueurs `<image_N>` et la règle `edit_instruction` en édition.
  Sans `--images`, ces règles conditionnelles sont seulement signalées.
- Sortie : contrôles OK + résumé (mode, longueur, clés, nettoyage) ou liste
  d'erreurs avec code de sortie 1.
