# TICKET-01 — Baseline, profilage borné et micro-benchmark de déquantification

- PRD : PRD-005-optimisation-nex-ksampler
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-005 validé avant exécution. Runs GPU bornés et
> annoncés.

## Objectif (atomique)

Établir une baseline reproductible du workflow Krea 2 FP8 scaled et identifier
par la mesure où part le temps du DiT (conversion FP8 / GEMM / transferts /
attention), avec le micro-benchmark des variantes de déquantification.

## Périmètre

- Conditions de référence figées : workflow `Local/Krea2/Krea2 Turbo (local)`
  (`nex_ksampler`), **seed 42**, 8 steps, CFG 1, euler/simple ; deux
  résolutions 1024×1024 et 1216×1664 ; ≥ 3 runs ; médiane + min/max.
- Profilage borné (1 run par résolution) : temps par phase (chargement
  transformer, text encode, preparation, pas de denoising, VAE decode,
  transferts) via logs existants et/ou profiler Python ciblé (sans modifier le
  cœur durablement) ; part de `ScaledLinear` (conversion) vs `F.linear`
  (GEMM) évaluée sur un échantillon ou par instrumentation temporaire dans
  `nex_ksampler`.
- Micro-benchmark GPU court sur tenseur factice 6144×6144 fp8 + scale scalaire :
  `weight.to(bf16) + mul_` vs `comfy_kitchen.dequantize_per_tensor_fp8` vs
  variantes (scale après matmul, buffer préalloué) ; plusieurs itérations,
  médiane ; pas de chargement du modèle 13 Go.
- Consignation des chiffres et de la méthode dans le ticket (section Notes).

Hors périmètre : modifier durablement le code d'optimisation (T02), télécharger
un autre modèle, modifier le cœur.

## Plan d'attaque

- Contexte : baseline PRD-004 45,11 s total / DiT 37,54 s à 1216×1664 ; 256
  projections FP8, scales scalaires ; `ScaledLinear.forward` fait
  `weight.to(bf16)` + `mul_(scale)` + `F.linear`.
- Étapes :
  1. Lancer le workflow de référence via le serveur local (ou serveur de test
     borné avec restauration `data/server.json`) avec seed fixe, récupérer les
     logs `Krea 2 DiT · Total inference time`, `sampling` et détail par step.
  2. Micro-benchmark isolé : construire un tenseur `torch.float8_e4m3fn`
     (6144×6144) et un scale scalaire F32 sur GPU, comparer les stratégies de
     conversion/déquant (et vérifier l'égalité numérique à tolérance BF16) ;
     mesurer aussi le coût de `F.linear` seul pour situer la part relative.
  3. Optionnel : instrumentation temporaire dans le loader custom pour
     chronométrer conversion vs matmul sur un run 1024² (retirée avant commit
     ou conservée derrière un flag de bench non invasif).
- Vérification prévue : chiffres reproductibles sur ≥ 3 runs, tableau
  baseline/micro-bench dans le ticket, pas de modification du comportement.

## Critères d'acceptation

- [ ] PRD-005 validé avant exécution.
- [ ] Baseline chiffrée (médiane, min/max) à 1024² et 1216×1664, mêmes réglages.
- [ ] Décomposition du temps du DiT documentée (conversion vs GEMM vs transferts).
- [ ] Micro-benchmark dequant documenté avec vainqueur et écart numérique.
- [ ] Aucun code d'optimisation durable introduit (ou flag de bench neutre).
- [ ] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [ ] Commit atomique référencé `[PRD-005/TICKET-01]`.

## Notes / décisions

À remplir à l'exécution.
