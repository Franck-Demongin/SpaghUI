# TICKET-01 — Étude précision, modes de scale et micro-bench matmul FP8

- PRD : PRD-006-matmul-fp8-natif-krea2
- Statut : à faire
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

- [ ] PRD-006 validé avant exécution.
- [ ] Modes de scale supportés et layouts testés/documentés.
- [ ] Tableau vitesse + erreur pour per-tensor et per-row (si dispo).
- [ ] Stratégie retenue et seuil qualité proposés pour T02/T03.
- [ ] Aucun code produit durable ; traces dans le ticket.
- [ ] Commit atomique référencé `[PRD-006/TICKET-01]` (doc/ticket/notes).

## Notes / décisions

À remplir à l'exécution.
