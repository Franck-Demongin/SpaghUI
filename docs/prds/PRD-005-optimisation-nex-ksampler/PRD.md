# PRD-005 — Optimisation du KSampler Krea 2 FP8 scaled (`nex_ksampler`)

- Référence : PRD-005
- Nature : `feat` (destination : `docs/prds/`) — optimisation locale du fork
- État : suspendu (remplacé par PRD-006 — exploration négative)
- Date d'ouverture : 2026-12-26
- Validé par l'utilisateur le : 2026-12-26 (plan + décisions §5)
- Branche : aucune PR — implémentation locale directe sur `main` (précédent PRD-003/004)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
>
> **Gate PRD (C-003)** : validé le 2026-12-26 par l'utilisateur. Tickets T01–T04
> `à faire` ; exécution à engager (mode autonomie explicite pour enchaîner).

## 1. Contexte et objectif

Le node `nex_ksampler` (PRD-004) rend Krea 2 FP8 scaled opérationnel via le
checkpoint `krea2_turbo_fp8_scaled.safetensors`, mais son chemin de calcul est
générique : `krea2_weights.ScaledLinear` déquantifie chaque projection FP8 →
BF16 à chaque forward (`weight.to(bf16)` + `mul_(scale)` + `F.linear`), sans
kernel dédié ni recouvrement, alors que le runtime Krea 2 optimise le format
INT8 ConvRot (`krea2_int8`, `krea2_runtime`).

**Objectif** : réduire le temps de rendu du workflow Krea 2 FP8 scaled sur le
matériel actuel (RTX 5080 Laptop 16 Go), à réglages, seed et qualité visuelle
équivalents, via le seul pack custom `nex` (sans modifier le cœur), et mesurer
les gains réels par rapport à une baseline reproductible.

Faits observés :

- Baseline PRD-004 (workflow `Local/Krea2/Krea2 Turbo (local)`, 1216×1664,
  8 steps, CFG 1, euler/simple) : **45,11 s** total dont **DiT 37,54 s**
  (~4,7 s/step), VAE 1,01 s, chargement 2,32 s ; Dynamic VRAM transformer
  5 079 / 12 534 MiB résident, 32 layers, transferts fixes `reused=144,
  skips=0`, free 9 581 MiB après ; aucun OOM.
- Checkpoint : 256 projections `float8_e4m3fn`, **scale scalaire F32 pour
  toutes les couches** (256 `.weight_scale` shape `()`), 0 `.comfy_quant` natif
  → chemin custom `_MetadataCheckpoint` → `krea2_weights.load_linear` →
  `ScaledLinear`.
- `ScaledLinear.forward` (`spaghui_app/diffusion/krea2_weights.py:52-82`) :
  `weight.to(bf16)` (allocation ~72 Mio pour 6144×6144), `weight.mul_(scale)`,
  cast bias, `F.linear` — 256 dequantifications par step, 8 steps = 2 048.
- `comfy_kitchen` (déjà dans `.venv`) expose
  `dequantize_per_tensor_fp8(weight, scale, output_type=bf16)` (kernel CUDA dédié
  per-tensor) et `quantize_per_tensor_fp8` ; à micro-benchmarker face à
  `weight.to()+mul_()`.
- `krea2_int8` (fusion/overlap/`packed_loading`) ne s'active que pour les
  modules `ConvRotLinear`/`ConvRotW4A4Linear` ; `precision() → None` pour
  `ScaledLinear`, donc le chemin FP8 utilise le prefetch générique
  (`krea2_runtime._prefetch`) sans conversion recouverte.
- Les autres coûts (prompt cache, VAE, chargement) sont marginaux ; le gisement
  est dans le DiT Krea 2 FP8.
- Aucune optimisation n'est encore mesurée : la première étape est un
  **profilage borné** (part réelle conversion/GEMM/transferts/attention) et un
  micro-benchmark du dequant avant de choisir les leviers.

## 2. Périmètre

### Inclus

1. **Baseline et mesures reproductibles** (T01) : figer les conditions
   (workflow local, seed 42, 1024×1024 et 1216×1664, 8 steps, CFG 1,
   euler/simple), mesurer plusieurs runs, décomposer le temps (conversion FP8,
   GEMM, transferts/préchargement, attention, VAE, chargement) et micro-
   benchmarker les variantes de déquantification sans modèle complet
   (tenseur factice 6144×6144).
2. **Optimisations rapides du chemin FP8 dans `nex_ksampler`** (T02), sans
   toucher au cœur : loader custom produisant un module linéaire FP8 dédié
   (au lieu de `ScaledLinear` brut) avec la variante gagnante du micro-benchmark
   (ex. `comfy_kitchen.dequantize_per_tensor_fp8` fusionné, scale scalaire
   appliqué après la matmul, buffer de travail préalloué/réutilisé, biais
   pré-casté), fallback pour scales non scalaires, tests unitaires sans GPU,
   benchmark borné avant/après.
3. **Expérimentation de recouvrement / cache** (T03, conditionnelle au
   profilage) : déquantification pendant le transfert/prefetch (slots bf16,
   hooks compatibles DynamicVRAM) ou cache bf16 des blocs résidents avec
   budget VRAM ; conservé uniquement si le gain mesuré dépasse le seuil et que
   la stabilité/VRAM reste bonne ; sinon résultat négatif documenté et code
   retiré.
4. **Benchmark final, qualité et clôture** (T04) : mesure avant/après aux
   mêmes conditions (plusieurs runs, médiane), contrôle visuel et comparaison
   pixel/LPIPS simple (seed fixe) pour vérifier l'absence de dégradation,
   documentation (README node/pack, brain, `CHANGELOG.md`, `STATUS.md`, PRD),
   décision de garder/reverter chaque levier.

### Exclus (hors périmètre)

- **Aucune modification du cœur** (`spaghui_app/`, `nodes/`) ; pas de kernel
  custom dans le dépôt amont ; pas de backend global.
- Aucun téléchargement de modèle (pas de INT8 ConvRot ni BF16/W4A4) ; la
  comparaison inter-quantisations reste hors PRD (backlog).
- Pas de changement de la qualité/du schéma du node, pas de nouveau node, pas
  de réglage du prompt/sampler (mêmes steps/CFG/sampler).
- Pas de matmul FP8 natif (`torch._scaled_mm`) ni de quantification des
  activations en v1 (risque qualité/travail trop lourd) — backlog.
- Pas de LoRA FP8, pas de PR amont, pas de push automatique.

## 3. Contraintes techniques

- Python 3.13, torch 2.16.0+cu132, diffusers/transformers/comfy_kitchen du
  `.venv` ; aucune dépendance nouvelle.
- Pack `nex` : code d'optimisation dans
  `custom_packs/nex/nex_ksampler/` (ex. `krea2_fp8.py`, nouveau module dédié
  si utile), source suivie `custom_packs/nex/`, copie runtime
  `data/custom_nodes/nex/` (ignorée).
- DynamicVRAM : toute optimisation doit rester compatible avec `Unit`
  (paramètres **et** buffers), l'offload/chargement, le prefetch générique et
  le mode `resident` ; aucun OOM sur 16 Go ; pas de fuite GPU entre runs.
- Les checkpoints portant des `.comfy_quant` natifs et toutes les autres
  familles doivent garder le comportement cœur exact (fallback délégué).
- Mesures : annoncer et borner chaque run GPU (pas de benchmark long) ; seed
  fixe, mêmes résolutions/conditions ; consigner médiane et min/max ; vérifier
  la qualité visuelle (pas de bruit/dégradation).
- Tests stdlib `unittest` sans GPU pour toute logique (sélection de variante,
  fallback scale non scalaire, restauration du patch, non-régression schéma) ;
  gates : `custom_packs/tests`, `unittest` cœur, `check_install.py --mode cuda
  --require-cuda`, lint brain.
- Aucun secret/poids/image utilisateur commité ; `workflow/Local/` (C-011).

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Télécharger INT8 ConvRot (13,5 Go) / W4A4 (9,2 Go) pour bench matériel égal | reporté | accord lourd requis ; PRD séparé plutôt que mélange |
| Matmul FP8 natif (`torch._scaled_mm`) avec quantification d'activations | reporté | gain potentiel mais risque qualité + complexité élevés |
| Correctif cœur amont (lecture `_quantization_metadata` + optimisation FP8) | reporté | PR amont séparée possible après mesure |
| Cache bf16 complet sur disque (26 Go) | rejeté | > RAM/VRAM disponible, coût disque/transfert |
| `torch.compile` sur les blocs Krea 2 | reporté | adresses dynamiques/DynamicVRAM, compatibilité incertaine |
| Optimisation du loader/text encoder/VAE | reporté | ~3 s du run total, gain marginal vs DiT 37,5 s |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Cible de gain | tranché (PRD validé) | viser ≥ 15–20 % sur le temps DiT (et ≥ 10 % total) à qualité équivalente ; à défaut consigner le gain réel et les résultats négatifs | 2026-12-26 |
| 2 | Périmètre code | tranché (PRD validé) | uniquement `custom_packs/nex/nex_ksampler/` (pack `nex`), zéro modif cœur | 2026-12-26 |
| 3 | Première étape | tranché (PRD validé) | T01 profilage + micro-benchmark avant toute optimisation, pour choisir les leviers sur données | 2026-12-26 |
| 4 | Leviers | tranché (PRD validé) | ordre : déquantification rapide (`dequantize_per_tensor_fp8`/scale post-matmul/buffer) → overlap prefetch/cache → stop si gain insuffisant | 2026-12-26 |
| 5 | Seuil de conservation d'un levier | tranché (PRD validé) | garder si gain mesuré ≥ 5 % sur le total (ou ≥ 10 % DiT) sans régression qualité/VRAM ; sinon retirer et noter | 2026-12-26 |
| 6 | Benchmark | tranché (PRD validé) | conditions fixes seed 42, 1024² et 1216×1664, 8 steps/CFG 1/euler/simple, ≥ 3 runs, médiane ; micro-bench factice sans modèle complet | 2026-12-26 |
| 7 | Branche/implémentation | tranché (PRD validé) | directe sur `main`, sans PR amont (précédent PRD-003/004) | 2026-12-26 |
| 8 | Matmul FP8 natif / autres quantisations | tranché (PRD validé) | hors périmètre v1, backlog | 2026-12-26 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | `tickets/TICKET-01-baseline-profilage-microbench.md` — baseline reproductible, profilage borné du DiT, micro-benchmark dequant (factice) | — | à faire |
| T02 | `tickets/TICKET-02-scaledlinear-rapide.md` — implémenter la/les variante(s) gagnante(s) de déquantification dans le loader/custom linear FP8, fallback, tests, bench borné | T01 | à faire |
| T03 | `tickets/TICKET-03-overlap-cache-spike.md` — spike recouvrement prefetch ou cache bf16 résident, évaluation gain/VRAM, garder ou retirer | T02 | à faire |
| T04 | `tickets/TICKET-04-benchmark-final-docs-cloture.md` — benchmark final avant/après, contrôle qualité, docs/brain/STATUS, clôture | T01–T03 | à faire |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur le 2026-12-26.
- [ ] Tous les tickets validés (gate au vert, commit référencé `[PRD-005/TICKET-NN]`).
- [ ] Baseline et après mesurés aux mêmes conditions (médiane de ≥ 3 runs), gain chiffré et qualité contrôlée.
- [ ] Aucune régression : mêmes modèles/familles supportés, fallback cœur, pas d'OOM, pas de fuite.
- [ ] Documentation mise à jour (`README` node/pack, `brain/`, `CHANGELOG.md`, `STATUS.md`, PRD).
- [ ] Aucune modification du cœur ; `data/` non commité.

## 7. Validation et clôture

**Suspendu le 2026-12-26 — remplacé par PRD-006 (matmul FP8 natif).**

Bilan de l'exploration (T01/T02 interrompus, code expérimental retiré) :
- micro-benchmark : conversion FP8→BF16 ≈ 0,16–0,30 ms contre GEMM ≈ 5–10 ms
  (4096–8192 × 6144 × 6144) → la conversion pèse ~2–4 % du DiT, le GEMM ~80 % ;
- `Fp8ScalarLinear` (`comfy_kitchen.dequantize_per_tensor_fp8`) : 2–10 % de
  gain par projection en micro-bench, non mesurable de façon fiable en
  bout-en-bout (bruit thermique 83–85 °C, throttling ; benchmarks pollués par
  deux serveurs SpaghUI simultanés → swap sur 30 Go de RAM) ;
- activer les fusions cœur (attention Kitchen INT8, RoPE/pointwise/tiled RMS)
  sur le modèle FP8 n'apporte pas de gain (attention Kitchen plus lente) ;
- seul levier significatif identifié : matmul FP8 natif `torch._scaled_mm`
  (BF16 9,80 ms vs FP8 2,62–3,40 ms selon quantification d'activation, soit
  2,9–3,7×) → objet du **PRD-006**.
T03 (overlap/cache) non déclenché : gain maximal borné par la conversion
(~2–4 % du DiT), sous le seuil §5. Aucun ticket validé, aucun code conservé.
