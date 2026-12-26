# PRD-006 — Matmul FP8 natif pour Krea 2 FP8 scaled (`nex_ksampler`)

- Référence : PRD-006
- Nature : `feat` (destination : `docs/prds/`) — optimisation locale du fork
- État : terminé
- Date d'ouverture : 2026-12-26
- Validé par l'utilisateur le : 2026-12-26 (plan + décisions §5, mode autonome accordé)
- Branche : aucune PR — implémentation locale directe sur `main` (précédent PRD-003/004)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
>
> **Gate PRD (C-003)** : validé le 2026-12-26 par l'utilisateur (mode autonome
> accordé pour T01–T04).

## 1. Contexte et objectif

Le PRD-005 (optimisations du chemin Krea 2 FP8 scaled dans `nex_ksampler`) a été
suspendu après une exploration négative :

- la **conversion FP8 → BF16** dans `ScaledLinear` est négligeable devant le
  GEMM (micro-benchmark : conversion ≈ 0,16–0,30 ms vs GEMM ≈ 5–10 ms sur
  4096–8192 × 6144 × 6144 ; le GEMM ≈ 80 % du temps du DiT) ;
- le remplacement par `comfy_kitchen.dequantize_per_tensor_fp8` ne donne que
  2–10 % par projection (sous le seuil PRD) et n'est pas mesurable de façon
  fiable en bout-en-bout sur le laptop (throttling thermique 83–85 °C, bruit ;
  benchmarks faussés aussi par un swap massif quand deux serveurs SpaghUI
  tournaient en parallèle) ;
- activer les fusions cœur (attention Kitchen INT8, RoPE/pointwise/tiled RMS)
  sur le modèle FP8 n'apporte pas de gain ;
- **seul gros levier mesuré** : le **matmul FP8 natif** via `torch._scaled_mm`
  sur la RTX 5080 Laptop (Blackwell) :
  - BF16 `F.linear` : **9,80 ms**
  - `torch._scaled_mm` avec activations FP8 pré-quantifiées : **2,62 ms** (~3,7×)
  - avec quantification d'activation per-tensor à la volée : **3,40 ms** (~2,9×)
  - précision per-tensor : erreur max ~0,89 / moyenne ~0,12 sur la sortie vs BF16
    (à raffiner et à valider en qualité image).

**Objectif** : remplacer le GEMM BF16 après déquantification par un **matmul FP8
natif** dans le module linéaire custom du pack `nex` pour les checkpoints Krea 2
FP8 scaled, avec une qualité d'image acceptable, un fallback BF16 exact et une
mesure encadrée (thermique/swap), sans modifier le cœur ni télécharger de
modèle.

## 2. Périmètre

### Inclus

1. **Étude précision & modes de scale** (T01) :
   - tester les stratégies supportées par `torch._scaled_mm` : scale
     d'activation per-tensor vs **per-row** (ou autre mode disponible), scale de
     poids per-tensor (nos 256 scales sont scalaires F32), accumulation
     (`use_fast_accum` on/off), orientation/layout des matrices ;
   - mesurer vitesse et erreur numérique sur tenseurs réalistes et sur les
     poids réels du checkpoint (micro-bench) ;
   - premier test qualité image : même workflow/seed 42/1024²/8 steps, comparer
     BF16 vs FP8 matmul (PSNR/SSIM simple sans dépendance nouvelle, diff visuel,
     validation utilisateur) ;
   - choisir la stratégie de quantification des activations (per-row si
     supportée et plus fidèle, sinon per-tensor) et un seuil de qualité.
2. **Module linéaire FP8 natif dans `nex_ksampler`** (T02) :
   - `Fp8MatmulLinear` (ou équivalent) pour les checkpoints metadata-only FP8
     scaled : quantifie l'activation selon la stratégie T01, appelle
     `torch._scaled_mm` avec les poids `.weight` FP8 et `weight_scale` scalaires,
     ajoute biais si présent, sortie BF16 ;
   - fallback BF16 exact (comportement actuel de `nex_ksampler`) si
     `_scaled_mm` indisponible/échoue, si CPU, si scale non scalaire, ou pour
     les checkpoints `.comfy_quant` natifs et autres familles ;
   - buffers compatibles `DynamicVRAM` (`weight`, `scale`, `bias`) ; aucune
     modification du cœur ;
   - tests unitaires sans GPU (sélection/fallback/erreurs) + tests micro GPU
     bornés.
3. **Validation GPU encadrée et qualité** (T03) :
   - protocole propre : **un seul serveur SpaghUI**, pas de second serveur
     (RAM/swap), cooldown/thermal et relevé température/clocks, ordre alterné
     ou micro-bench pour décider, puis runs complets seed 42, 1024² et
     1216×1664, 8 steps CFG 1 euler/simple, ≥ 3 runs ;
   - comparaison avant/après (médiane/min/max DiT et total), qualité visuelle
     même seed, absence d'OOM/fuite ;
   - décision : conserver si la cible de gain est atteinte sans dégradation
     visible et avec validation utilisateur ; sinon revenir au fallback BF16 et
     documenter.
4. **Documentation et clôture** (T04) : README node/pack, brain (méthode,
   chiffres, limites, pièges thermiques/benchmark), `CHANGELOG.md`, `STATUS.md`,
   PRD/tickets, note sur la suspension de PRD-005 et le backlog (INT8 ConvRot,
   correctif cœur amont).

### Exclus (hors périmètre)

- **Aucune modification du cœur** (`spaghui_app/`, `nodes/`) ; pas de PR amont
  dans ce PRD (correctif cœur = backlog).
- Aucun téléchargement de modèle (INT8 ConvRot / W4A4 / BF16) ; comparaison
  inter-quantisations hors PRD.
- Pas de changement du schéma du node, des steps/CFG/sampler, ni des autres
  familles/modèles ; fallback BF16 obligatoire.
- Pas de quantification des poids (ils sont déjà FP8 per-tensor) ; pas de
  changement du format de checkpoint.
- Pas d'optimisation du VAE, du text encoder ou du chargement (marginal vs DiT).
- Pas de LoRA FP8 (hors v1).

## 3. Contraintes techniques

- Python 3.13, torch `2.16.0+cu132`, CUDA 13.2, RTX 5080 Laptop 16 Go ;
  aucune dépendance nouvelle.
- Pack `nex` : code dans `custom_packs/nex/nex_ksampler/` (module dédié
  éventuel, ex. `krea2_fp8_linear.py`), source suivie ; copie runtime
  `data/custom_nodes/nex/` (ignorée) ; pas de `WEB_MODULES` pour ce node.
- `torch._scaled_mm` : API privée mais disponible dans torch 2.16 ; vérifier
  les combinaisons de scales/layout et `out_dtype=torch.bfloat16` ; toute
  erreur doit basculer proprement sur le chemin BF16 existant, sans crash ni
  bruit silencieux.
- Compatibilité `DynamicVRAM` : buffers `weight` (fp8), `scale` (scalar),
  `bias` (éventuel) ; pas de cache bf16 résident non budgété ; mémoire libérée
  entre runs ; pas d'OOM 16 Go.
- Qualité : même seed 42 et même prompt pour comparer ; contrôle visuel +
  PSNR/SSIM simple ; pas de dégradation manifeste acceptée ; validation IRL
  utilisateur finale.
- Benchmark : ne jamais lancer deux serveurs SpaghUI détenteurs du modèle en
  même temps (30 Go RAM, swap) ; consigner température/clocks ; privilégier
  micro-bench pour les comparaisons fines et runs alternés/refroidis pour
  l'end-to-end ; borner chaque session GPU.
- Tests stdlib `unittest` sans GPU dans `custom_packs/tests/` ; gates :
  `custom_packs/tests`, `unittest` cœur, `check_install.py --mode cuda
  --require-cuda`, lint brain.
- Aucun secret/poids/image utilisateur commité ; `workflow/Local/` (C-011).

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Télécharger INT8 ConvRot (13,5 Go) ou W4A4 (9,2 Go) pour comparer en conditions réelles | reporté | accord lourd requis ; PRD/étude séparé |
| Correctif cœur amont (support `_quantization_metadata` + matmul FP8 natif) | reporté | PR amont séparée après validation locale |
| Fusion de la quantification d'activation dans un kernel Triton dédié | reporté | seulement si la quantification rowwise per-tensor coûte cher |
| Cache bf16 / overlap prefetch (PRD-005 T03) | abandonné | gain maximal estimé < seuil (conversion ~2–4 % du DiT) |
| Quantification des activations per-block (groupes plus fins) | reporté | si per-row insuffisant en qualité |
| `torch.compile` / CUDA graphs | reporté | compatible DynamicVRAM incertain |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre technique | tranché (PRD validé) | pack `nex` uniquement, zéro modif cœur, fallback BF16 exact | 2026-12-26 |
| 2 | Cible de gain | tranché (PRD validé) | viser ≥ 25–35 % sur le temps DiT (≥ 20 % total) à qualité équivalente ; sinon documenter | 2026-12-26 |
| 3 | Stratégie de scale | tranché (PRD validé) | T01 tranche entre activation per-row et per-tensor (qualité d'abord, vitesse ensuite) ; poids en scale scalaire existant | 2026-12-26 |
| 4 | Seuil qualité | tranché (PRD validé) | aucune dégradation visuelle manifeste à seed 42 ; PSNR/SSIM consignés + validation IRL utilisateur ; pas de seuil chiffré rigide avant T01 | 2026-12-26 |
| 5 | Fallback | tranché (PRD validé) | tout échec/indisponibilité de `_scaled_mm` → chemin BF16 actuel (`ScaledLinear`/`Fp8ScalarLinear`), sans crash | 2026-12-26 |
| 6 | Benchmark | tranché (PRD validé) | jamais deux serveurs SpaghUI avec modèle chargé ; micro-bench pour décision fine, end-to-end seed 42 1024²/1216×1664 8 steps CFG 1 ≥ 3 runs alternés/refroidis, relevés temp/clocks | 2026-12-26 |
| 7 | PRD-005 | tranché (PRD validé) | suspendu (exploration négative documentée), remplacé par PRD-006 | 2026-12-26 |
| 8 | Implémentation | tranché (PRD validé) | directe sur `main`, sans PR amont | 2026-12-26 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | `tickets/TICKET-01-etude-precision-scales.md` — modes de scale `_scaled_mm`, précision, micro-bench, choix stratégie + seuil | — | validé |
| T02 | `tickets/TICKET-02-fp8-matmul-linear.md` — module linéaire FP8 natif + fallback BF16 + tests | T01 | validé |
| T03 | `tickets/TICKET-03-validation-gpu-qualite.md` — validation GPU encadrée, qualité image, décision garder/revenir | T02 | validé |
| T04 | `tickets/TICKET-04-docs-cloture.md` — docs node/pack, brain, CHANGELOG/STATUS, suspension PRD-005, clôture | T01–T03 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur le 2026-12-26 (mode autonome accordé).
- [x] Tous les tickets validés (gate au vert, commit référencé `[PRD-006/TICKET-NN]`).
- [x] Stratégie de scale choisie sur données de précision (TensorWise) ; module natif avec fallback testé.
- [x] Gain DiT/total mesuré (un seul serveur, temp/clocks relevés) : 1024² −54 % DiT / −43 % total ; 1216×1664 −45,5 % DiT / −51,2 % total ; PSNR 32,58 dB.
- [x] Aucune régression : autres modèles/familles, checkpoints `.comfy_quant` natifs, pas d'OOM/fuite.
- [x] Documentation mise à jour (`README` node/pack, `brain/`, `CHANGELOG.md`, `STATUS.md`, PRD-005 suspendu, PRD).
- [x] Validation IRL utilisateur consignée (run 1216×1664 ~22 s, image acceptée).

## 7. Validation et clôture

**PRD terminé et validé IRL le 2026-12-26.** Livré : `Fp8MatmulLinear` dans
`custom_packs/nex/nex_ksampler/krea2_fp8.py` (TensorWise per-tensor, reshape ND,
fallback BF16 exact, kill-switch `NEX_FP8_MATMUL=0`), 29 tests pack, README,
brain, CHANGELOG/STATUS. Gains : micro-bench 3,33× ; 1024² DiT −54 % / total
−43 % ; 1216×1664 DiT −45,5 % / total −51,2 % (22,03 s vs 45,11 s), PSNR
32,58 dB. Commits : `1ed7fc9` (cadrage), `3367800` (T01), `ad880b4` + `2c5bbe8`
(T02), `a1a99ab` (T03), `3e59fa5` + clôture (T04). Reste au backlog : INT8
ConvRot/W4A4, correctif cœur amont, LoRA FP8, quantification d'activation plus
fine si besoin.
