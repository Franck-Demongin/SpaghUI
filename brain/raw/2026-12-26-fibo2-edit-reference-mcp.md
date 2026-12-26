# Source — FIBO 2.0 : édition avec référence et pièges workflow/VAE via MCP (2026-12-26)

> Compte rendu de session de test du skill `fibo2-prompt` et du serveur MCP
> SpaghUI, sur les workflows `FIBO2`. Source brute, immuable.

## Contexte

Suite du test du format JSON VGL (`2026-12-26-fibo2-prompt-vgl.md`). Après deux
générations texte→image (voiture en drift en JSON VGL, poster de Noël A4 avec
`text_render` et deux variantes à seeds fixes), la session a testé l'édition
avec image de référence (`Load Image` → `Reference 1`), puis l'itération par
prompt VGL d'édition.

## Déroulé vérifié

- Génération T2I JSON VGL : validation `validate.py --json --t2i`, format 16:9
  (1344×768) puis A4 portrait (`210:297`, 1.6 MP → 1088×1536) ; variantes avec
  seed fixe (`111111` puis `222222` + ajustements blue hour/neige/cadrage).
  Previews affichées dans l'UI SpaghUI, PNG copiés sur le Bureau.
- Workflows par défaut présents : `workflow/FIBO2/FIBO 2.0 - Dev - Edit.json`
  (`fibo2_dev`, 50 steps, CFG 5) et `FIBO 2.0 - Edit Turbo.json`
  (`fibo2_edit_turbo`, 4 steps, CFG 1), en plus des deux T2I. Les workflows
  Edit contiennent déjà `Load Image` (`reference`) branché sur `gen.image1`,
  `Preview Image` et `Save Image`.
- Édition avec `~/Bureau/img_1.png` (1055×1491) : prompt texte par défaut
  « Change the background to a sunlit garden… » → fond remplacé par un jardin
  ensoleillé, chat/cadeau/typographie conservés.
- Itération JSON VGL d'édition : `edit_instruction` citant `<image_1>` +
  `structured_caption`, validé par
  `validate.py <prompt> --json --images 1`. Édition du fond vers un village
  alpin enneigé (seed 42 fixe) : chat, cadeau et typographie conservés.
- Édition de `~/Bureau/noel-chat-variante-5.png` (848×1200) : neige visible,
  grand sourire bouche ouverte, pose plus dynamique penchée en avant ; le
  village alpin, la typographie et le cadeau restent intacts.
- Les runs MCP ciblés sur `preview` (`target_node="preview"`) exécutent la
  génération sans déclencher `Save Image` (`saved: []`).

## Pièges constatés

- **Asset de `Load Image` non modifiable par MCP** : `edit_tab` refuse
  `params.asset` sur un nœud `source` (champ non déclaré/protégé) ; `inspect_tab`
  le masque dans `omitted: ["asset"]`. Contournement utilisé en session : copie
  temporaire du JSON du workflow avec le hash d'asset pré-rempli, ouverture par
  `open_workflow`, puis suppression de la copie. En pratique, déposer l'image
  directement dans l'UI (glisser-déposer ou cliquer la preview) évite la copie.
  Aucune copie temporaire ne doit rester dans `workflow/FIBO2/`.
- **`root` de `data/model_paths.json` sans `/models`** : le fichier contenait
  `/home/franck/Applications/ComfyUI` au lieu de
  `/home/franck/Applications/ComfyUI/models`, donc `root/vae` pointait vers un
  dossier inexistant et les listes/pickers étaient vides. Corrigé via l'API
  `/api/model-paths`.
- **Nom du VAE FIBO 2.0 ≠ nom partagé ComfyUI** : les quatre workflows FIBO2
  attendent `fibo2_flux2_vae.safetensors` (nom de l'asset catalogue
  `fibo2_vae`), absent de `SpaghUI/models/vae` (vide). La bibliothèque ComfyUI
  fournit `flux2_ae.safetensors` (336 211 292 octets, taille identique à
  l'asset catalogue `fibo2_vae`). Sélectionner manuellement le chemin relatif
  `flux2_ae.safetensors` dans `Load VAE` fonctionne (résolu sous
  `<root>/vae/`) ; sinon installer l'asset catalogue sous
  `SpaghUI/models/vae/fibo2_flux2_vae.safetensors`.
- **Portée du skill `fibo2-prompt`** : il guide la composition du prompt et sa
  pré-validation (`validate.py`) ; il ne gère pas les workflows, la sélection
  d'image ou les chemins de modèles. Ces pièges relèvent de l'outillage
  SpaghUI/MCP et de `model_paths`.

## Limites

- `validate.py` ne vérifie pas le budget exact de 16 384 tokens (contrôlé au
  runtime par le tokenizer Qwen3-VL).
- Les runs MCP complets sans `target_node` peuvent exécuter `Save Image` ; un
  run ciblé `preview` évite l'enregistrement.
