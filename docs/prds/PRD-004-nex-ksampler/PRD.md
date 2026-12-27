# PRD-004 — Nœud `nex_ksampler` : KSampler Krea 2 compatible FP8 scaled

- Référence : PRD-004
- Nature : `feat` (destination : `docs/prds/`) — fonctionnalité locale du fork
- État : terminé
- Date d'ouverture : 2026-12-26
- Validé par l'utilisateur le : 2026-12-26 (plan proposé validé — « PRD validé ») ; clôture validée le 2026-12-27 (tests fonctionnels et gains de performance probants)
- Branche : aucune PR — implémentation locale directe sur `main` (précédent PRD-003)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
>
> **Gate PRD (C-003)** : validé le 2026-12-26 par l'utilisateur. Tickets T01–T03
> `à faire` ; aucun code avant engagement de l'exécution (mode autonomie
> explicite requis pour enchaîner sans point d'étape).

## 1. Contexte et objectif

Depuis l'ajout de `nex_loader` (PRD-003), le workflow Krea 2 sauvegardé dans
`workflow/Local/Krea2/Krea2 Turbo (local).json` utilise le modèle possédé
`krea2_turbo_fp8_scaled.safetensors` (bibliothèque partagée ComfyUI). Le run
aboutit sans erreur mais produit une **image de bruit statique**.

**Objectif** : rendre ce workflow opérationnel avec le modèle déjà possédé,
via un node custom du pack `nex` (`nex_ksampler`), sans modifier le code cœur
et sans télécharger de nouveau modèle.

Faits vérifiés (code + en-têtes de checkpoints, 2026-12-26) :

- **Seul le chargement du transformer Krea 2 est en cause** :
  - `load_diffusion_model` (cœur) détecte `family=krea2` et crée un
    `QwenCheckpoint` ; il n'échoue pas.
  - `qwen3vl_4b_fp8_scaled.safetensors` (text encoder) possède 252 clés
    `.comfy_quant` (`float8_e4m3fn`, `weight_scale` scalaire F32) ; le chemin
    cœur `krea2.encode_prompt` → `krea2_weights.load_linear` → `ScaledLinear`
    les supporte.
  - `qwen_image_vae.safetensors` est en BF16 non quantifié, famille `krea2`.
  - `Qwen Text Encode`, `Qwen Empty Latent`, `resolution_calc`,
    `model_only_lora_stack`, `Load VAE`, `Qwen VAE Decode` fonctionnent.
  - **`KSampler`** appelle `qwen21.prepare_transformer()` →
    `krea2_weights.load_transformer()` → `qwen_weights.load_weights()`.
    `load_weights` (`spaghui_app/diffusion/qwen_weights.py:54`) ne charge une
    projection quantifiée que si `<couche>.comfy_quant` existe dans le fichier.
- **Checkpoint `krea2_turbo_fp8_scaled.safetensors`** :
  - 0 clé `.comfy_quant` ; 256 clés `.weight_scale` (scalaires F32) ;
  - `__metadata__._quantization_metadata` = `{"layers": {…}}` décrivant 256
    couches, toutes `format: float8_e4m3fn` (96 avec
    `full_precision_matrix_mult: true`), poids `F8_E4M3` ;
  - les 256 couches correspondent exactement aux 256 projections linéaires
    produites par `krea2_weights.transformer_key_map()` (0 manquante, 0 hors
    mapping) ; les 138 autres poids mappés sont des normes/biais non quantifiés.
  - Sans `.comfy_quant`, `load_weights` saute ces projections / les caste sans
    appliquer `weight_scale` → bruit, **sans erreur levée**.
- Le runtime Krea 2 passe par `qwen21.py` ; `diffusion.extensions.get_backend`
  est consulté (`encode`, `load_transformer`, `load_vae`, `sample`, `decode`)
  mais aucun backend `krea2` n'est enregistré aujourd'hui (Krea 2 est codé en
  dur dans `qwen21.py`).
- `DynamicVRAM` (`dynamic_vram.py::Unit`) gère paramètres **et buffers** ;
  `ScaledLinear` stocke poids/scales/bias en buffers ; les optimisations
  `krea2_int8` ne s'appliquent qu'aux modules ConvRot (`precision() → None`
  pour `ScaledLinear`, donc contournées). `ScaledLinear.forward` convertit le
  poids FP8 en BF16 à chaque projection (temporaire non budgété par
  `int8_workspace` → à mesurer).

## 2. Périmètre

### Inclus

1. **Nouveau node `nex_ksampler`** (affiché « nexKSampler ») dans le pack `nex`
   (`custom_packs/nex/nex_ksampler/__init__.py` + `README.md`) :
   - mêmes ports, types et champs que le `KSampler` cœur via `utility_fields`
     (`model`, `positive`, `negative` lazy optionnel, `latent`, `seed`,
     `steps`, `cfg`, `sampler_name`, `scheduler`, `denoise`) ;
   - catégorie « Diffusion », icône `◈`, `uses_checkpoint=True`, volatile,
     même description complétée « Krea 2 FP8 scaled support » ;
   - `process` : appelle `spaghui_app.diffusion.qwen_runtime().sample(...)`
     exactement comme le `KSampler` cœur, sous un context manager qui remplace
     temporairement `diffusion.krea2_weights.load_transformer` par le loader
     enrichi puis restaure l'original en `finally`.
2. **Loader enrichi** `custom_packs/nex/nex_ksampler/krea2_fp8.py` :
   - détecte un checkpoint Krea 2 « FP8 scaled » (métadonnées
     `__metadata__._quantization_metadata` contenant `layers`, absence de clés
     `.comfy_quant`) ;
   - fabrique un wrapper de checkpoint (`keys()` augmenté de
     `<couche>.comfy_quant`, `get_tensor()` synthétisant le descripteur JSON
     `{"format": "float8_e4m3fn", …}` en tenseur `uint8` 1D) et réutilise le
     code cœur (`transformer_key_map`, `load_linear`→`ScaledLinear`,
     `common.load_weights`, `fp32_norm`, `lora_aliases`) pour charger le
     transformer ;
   - pour tout autre checkpoint (INT8 ConvRot `.comfy_quant`, autres familles),
     délègue à `krea2_weights.load_transformer` d'origine ;
   - erreur claire si les métadonnées sont présentes mais invalides
     (layer sans weight/scale, format non `float8_e4m3fn`, etc.), plutôt que
     bruit silencieux.
3. **Validation GPU bornée** sur `workflow/Local/Krea2/Krea2 Turbo (local).json`
   (8 steps, CFG 1, euler/simple) : image non bruitée, cohérente avec le
   prompt ; relevé temps et VRAM ; ajustement mémoire si OOM.
4. **Workflow local mis à jour** : remplacer le nœud `ksampler` par
   `nex_ksampler` dans `workflow/Local/Krea2/Krea2 Turbo (local).json`
   (conserver id, paramètres, câblage).
5. **Tests sans GPU** : parsing métadonnées (formats, couverture), wrapper
   `.comfy_quant` synthétique sur safetensors factice, fallback délégué,
   restauration du loader après exception, schéma du node identique au KSampler
   cœur (ports/champs/lazy negative).
6. **Documentation** : README du node, index `custom_packs/README.md` +
   README du pack `nex`, note brain (format FP8 scaled ComfyUI et wrapper),
   `CHANGELOG.md`, `STATUS.md`.

### Exclus (hors périmètre)

- **Aucune modification du code cœur** (`spaghui_app/`, `nodes/`, `scripts/`) ;
  pas d'enregistrement de backend global `krea2` dans `diffusion.extensions`.
- Aucun nouveau téléchargement de modèle ; pas de conversion/duplication sur
  disque du checkpoint 13 Go.
- Pas de nouveau loader/encodeur/VAE custom : les nodes cœur restent utilisés
  (seul le `KSampler` est remplacé dans le workflow local).
- Pas d'optimisation de débit/déquantification préalable (hors v1) ; pas de
  LoRA FP8 dédié (le stack vide du workflow doit rester fonctionnel, LoRA à
  vérifier au mieux).
- Pas de PR amont dans ce PRD ; le correctif cœur correspondant pourra être
  proposé séparément (entrée backlog).

## 3. Contraintes techniques

- Python 3.13, torch 2.16.0+cu132, diffusers/transformers du `.venv` ; aucune
  dépendance nouvelle (`safetensors` déjà présent).
- Pack `nex` : node id `nex_ksampler` (préfixe `nex_`), sous-dossier
  `custom_packs/nex/nex_ksampler/`, panneau web inutile (pas de `WEB_MODULES`
  pour ce node), pas de route custom.
- Source suivie `custom_packs/nex/`, copie runtime
  `data/custom_nodes/nex/` (ignorée) ; activation existante du pack `nex`.
- Le patch de `krea2_weights.load_transformer` doit être **strictement borné à
  l'appel** `qwen_runtime().sample()` (restauration `finally`, compatible
  runs séquentiels du serveur) ; thread-safety non requise (un run à la fois
  sous verrou).
- VRAM : RTX 5080 Laptop 16 Go ; modèle FP8 ~13,1 Go + texte 8 Go (chargé
  séparément) ; `memory_mode=dynamic` du workflow ; borner les essais GPU et
  les annoncer ; ne pas lancer de benchmark long.
- Tests stdlib `unittest` sans GPU dans `custom_packs/tests/test_nex_ksampler.py` ;
  gates : `custom_packs/tests`, `unittest` cœur, `check_install.py --mode cuda
  --require-cuda`, lint brain.
- Aucun secret, poids, image utilisateur ni fichier `data/` commité ;
  `workflow/Local/` (C-011) commité sur `main` fork.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Correctif cœur amont : repli `_quantization_metadata` dans `krea2_weights` | reporté | PR amont séparée possible une fois le besoin confirmé ; rendrait `nex_ksampler` inutile |
| Backend `krea2` via `diffusion.extensions` | rejeté v1 | intercepte tout Krea2 et impose de recopier la boucle d'échantillonnage `qwen21.sample` |
| Node loader custom `nex_krea2_loader` | rejeté v1 | le loader cœur détecte déjà `krea2` et crée le `QwenCheckpoint` ; seul le chargement transformer pose problème |
| Pré-déquantification FP8→BF16 en cache disque | reporté | 13 Go fp8 → ~26 Go BF16, coûteux ; à évaluer seulement si la conversion à la volée est trop lente |
| Support LoRA sur Krea 2 FP8 scaled | reporté | vérifier `plan_loras`/`mount_loras` avec `ScaledLinear` après v1 |
| Optimisation mémoire du temporaire BF16 de `ScaledLinear` | reporté | à traiter si le run borné montre un OOM |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision | Date |
|---|---|---|---|---|
| 1 | Nom du node | tranché (PRD validé) | `nex_ksampler` (type), « nexKSampler » (affichage), générique KSampler | 2026-12-26 |
| 2 | Périmètre des nodes | tranché (PRD validé) | seul `KSampler` remplacé ; loaders/TE/VAE/latent restent cœur | 2026-12-26 |
| 3 | Approche technique | tranché (PRD validé) | patch borné de `krea2_weights.load_transformer` depuis le node custom ; pas de backend global | 2026-12-26 |
| 4 | Modèle | tranché (PRD validé) | utiliser `krea2_turbo_fp8_scaled.safetensors` déjà possédé ; aucun téléchargement | 2026-12-26 |
| 5 | Implémentation | tranché (PRD validé) | directe sur `main`, sans PR amont ; custom node fork-local | 2026-12-26 |
| 6 | Compatibilité | tranché (PRD validé) | fallback délégué pour tout checkpoint déjà supporté (`.comfy_quant`); autres familles inchangées | 2026-12-26 |
| 7 | Mémoire/VRAM | tranché | mesuré en T02 : run borné OK (45 s, Dynamic VRAM OK, pas d'OOM) ; optimisé ensuite par PRD-006 (matmul FP8 natif, 22,03 s vs 45,11 s) | 2026-12-26 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | `tickets/TICKET-01-nex-ksampler-loader-tests.md` — node `nex_ksampler`, module `krea2_fp8.py`, tests unitaires sans GPU | — | validé |
| T02 | `tickets/TICKET-02-validation-gpu-krea2.md` — run borné du workflow Krea2 local avec `nex_ksampler`, relevé temps/VRAM, ajustement mémoire | T01 | validé |
| T03 | `tickets/TICKET-03-workflow-docs-cloture.md` — mise à jour du workflow `Local/Krea2`, README/index/brain, `CHANGELOG.md`, `STATUS.md` | T01, T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur le 2026-12-26.
- [x] T01/T02 validés, T03 technique OK (gate au vert, commit référencé `[PRD-004/TICKET-NN]`).
- [x] Tests unitaires pack OK, `unittest` cœur OK, `check_install.py` OK, lint brain 0 erreur.
- [x] Run GPU borné : `nex_ksampler` charge `krea2_turbo_fp8_scaled.safetensors` sans erreur, latents cohérents (image non bruitée), workflow local mis à jour.
- [x] Aucune modification du cœur ; `data/` non commité ; docs à jour.
- [x] Validation IRL utilisateur (2026-12-27) : tests fonctionnels et gains de performance probants.

## 7. Validation et clôture

**PRD terminé et validé IRL par l'utilisateur le 2026-12-27** (tests
fonctionnels et gains de performance probants).

Livré : nœud `nex_ksampler` (pack `nex`) + loader `krea2_fp8.py` synthétisant
les `.comfy_quant` depuis `__metadata__._quantization_metadata` pour
`krea2_turbo_fp8_scaled.safetensors`, fallback délégué au cœur pour les autres
checkpoints ; workflow `workflow/Local/Krea2/Krea2 Turbo (local).json` migré
sur `nex_ksampler` ; README node/pack, brain, CHANGELOG/STATUS/PRD à jour ;
T01/T02/T03 validés. Image non bruitée et workflow fonctionnel validés IRL ;
l'optimisation PRD-006 (matmul FP8 natif dans `nex_ksampler`) a ensuite porté le
run 1216×1664 à 22,03 s vs 45,11 s (−51 % total, PSNR 32,58 dB, micro-bench
3,33×). Reste au backlog : correctif cœur amont, LoRA FP8, INT8
ConvRot/W4A4, quantification d'activation plus fine si besoin.
