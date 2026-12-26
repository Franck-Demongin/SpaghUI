# TICKET-01 — Étude précision, modes de scale et micro-bench matmul FP8

- PRD : PRD-006-matmul-fp8-natif-krea2
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-006 validé avant exécution. Micro-benchs GPU courts
> et annoncés ; pas de run modèle complet nécessaire à ce ticket.

## Objectif (atomique)

Choisir sur données la stratégie de quantification d'activation pour
`torch._scaled_mm` (per-row vs per-tensor, accumulation) avec un niveau de
précision acceptable et un gain de vitesse confirmé en micro-bench.

## Périmètre

- Expériences `torch._scaled_mm` sur tenseurs FP8/BF16 (formes réalistes :
  4096–8192 lignes, 2560/6144 colonnes) :
  - scale d'activation per-tensor vs per-row (si supportée par l'API : tester
    les formes de `scale_a`, `scale_b`, `use_fast_accum`, `out_dtype`) ;
  - orientation/layout des poids (`weight.t()` vs contigu) ;
  - coût de la quantification d'activation (`comfy_kitchen.quantize_per_tensor_fp8`,
    quantification rowwise torch, amax/scale) ;
  - erreur numérique vs BF16 de référence (max/mean/relatif) et vitesse
    (événements CUDA, itérations alternées pour limiter le biais thermique).
- Test de précision sur les poids réels du checkpoint Krea 2 FP8 scaled
  (lecture de quelques tenseurs seulement, pas de modèle complet).
- Optionnel : premier test image isolé (comparer sorties BF16 vs FP8 matmul
  sur un run 1024² seed 42 si utile pour trancher la stratégie) — sinon
  renvoyé à T03.
- Consignation du tableau de résultats et de la stratégie retenue.

Hors périmètre : intégration dans `nex_ksampler` (T02), téléchargement de
modèles, modification cœur.

## Plan d'attaque

- Faits PRD-005 : micro-bench 8192×6144×6144 → BF16 9,80 ms, `_scaled_mm`
  pré-quantifié 2,62 ms, avec quant per-tensor à la volée 3,40 ms ; erreur
  per-tensor max ~0,89 / moyenne ~0,12 ; conversion FP8→BF16 ~0,2–0,3 ms.
- Étapes :
  1. Vérifier le support `_scaled_mm` (signatures/scale shapes) dans torch
     2.16.0+cu132 ; tester per-tensor et per-row.
  2. Micro-benchs alternés vitesse + erreur sur plusieurs formes ; mesurer le
     coût de quantification d'activation pour chaque stratégie.
  3. Choisir la stratégie (favoriser qualité suffisante + gain ≥ 2× GEMM) et
     consigner les chiffres.
- Vérification prévue : chiffres reproductibles sur ≥ 3 séries alternées,
  erreur bornée, pas de modification durable du code.

## Critères d'acceptation

- [x] PRD-006 validé avant exécution.
- [x] Modes de scale supportés et layouts testés/documentés.
- [x] Tableau vitesse + erreur pour per-tensor et per-row (si dispo).
- [x] Stratégie retenue et seuil qualité proposés pour T02/T03.
- [x] Aucun code produit durable ; traces dans le ticket.
- [x] Commit atomique référencé `[PRD-006/TICKET-01]` (doc/ticket/notes).

## Notes / décisions

- API `torch._scaled_mm` (torch 2.16.0+cu132, RTX 5080 Laptop) :
  - **TensorWise** : `scale_a`, `scale_b` scalaires (`shape []`), `out_dtype=bf16`,
    `use_fast_accum` True/False acceptés.
  - **RowWise** : exige `scale_a` `(M,1)` **et** `scale_b` `(1,N)` flottants
    **contigus** (un scale scalaire ou un expand non contigu est refusé) ; notre
    `weight_scale` est scalaire → il faudrait le diffuser en `(1,N)` contigu.
  - BlockWise existe (1x128, 128x128, 1x32, 1x16/nvfp4) mais ne correspond pas à
    notre format poids per-tensor.
- Mesures sur la **vraie couche** `blocks.0.attn.wq` (6144×6144, weight_scale
  scalaire 0.00415, `M=4096`, activations BF16 aléatoires, GPU ~62–66 °C) :
  - BF16 `F.linear` (poids déquantifié) : **4,72 ms** médiane ;
  - **FP8 TensorWise** (quant activation per-tensor `comfy_kitchen.quantize_per_tensor_fp8`
    + `_scaled_mm`) : **1,53 ms** médiane (**3,08×** vs BF16), `rel_l2=0.0267`,
    max 1.94, mean 0.036 ;
  - **FP8 RowWise** (quant rowwise torch + `_scaled_mm` avec scale_b diffusé) :
    **3,02 ms** (quant rowwise ≈ 1,07 ms), `rel_l2=0.0265` — pas de gain de
    précision face au per-tensor, et 2× plus lent → **écarté** ;
  - `use_fast_accum=True/False` : même erreur (`rel_l2 0.02653`) → conserver
    `False` par défaut ;
  - coût quantification activation per-tensor ≈ 0,30 ms (déjà inclus dans les
    1,53 ms).
- Note : les chiffres PRD-005 (9,80 ms BF16 / 2,62 ms FP8) avaient été mesurés
  à ~83–85 °C (throttling) ; les ratios restent cohérents (≈3×). Toujours
  comparer dans la même série et surveiller la température.
- **Stratégie retenue pour T02/T03** : FP8 TensorWise (activation per-tensor,
  poids scale scalaire, `use_fast_accum=False`), fallback BF16 exact ;
  qualité à valider en image (T03, seed 42) — l'erreur numérique ~2,7 % relative
  sur une couche est à confirmer visuellement.

