# TICKET-02 — Module linéaire FP8 natif dans `nex_ksampler`

- PRD : PRD-006-matmul-fp8-natif-krea2
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-006 validé et T01 clos.

## Objectif (atomique)

Le loader FP8 de `nex_ksampler` dispose d'un module linéaire custom qui exécute
le GEMM en FP8 natif (`torch._scaled_mm`) selon la stratégie T01, avec fallback
BF16 exact et tests.

## Périmètre

- `custom_packs/nex/nex_ksampler/` : module `Fp8MatmulLinear` (ou nom équivalent)
  branché via `linear_loader` du loader metadata-only FP8 :
  - buffers `weight` (fp8), `scale` (scalaire F32), `bias` (optionnel) pour
    compatibilité `DynamicVRAM` ;
  - forward : quantification d'activation selon T01 (per-row ou per-tensor),
    `torch._scaled_mm(..., out_dtype=torch.bfloat16)`, biais, fallback BF16 si
    `_scaled_mm` absent/échoue/CPU/scale non scalaire/dtype inattendu ;
  - pas de cache non budgété ; aucune modification du cœur.
- Tests without GPU : sélection/fallback, gestion erreurs `_scaled_mm`,
  vérification des kwargs/échelles ; tests micro GPU bornés pour la justesse
  numérique (si marqués) et le fallback.
- Consignation des résultats test + micro-bench avant/après du module.

Hors périmètre : validation workflow complète et qualité image (T03), docs
(T04), quantification des poids, autres modèles/familles.

## Plan d'attaque

- Entrées : stratégie T01 (scale/layout/accumulation), chiffres de référence.
- Étapes :
  1. Implémenter le module et le fallback dans le loader FP8 ; préserver les
     noms/attributs de buffers attendus par DynamicVRAM.
  2. Brancher uniquement pour les checkpoints metadata-only `float8_e4m3fn` ;
     les `.comfy_quant` natifs et autres familles gardent le chemin cœur.
  3. Tests unitaires (mock `_scaled_mm` dans le module pour tester les
     appels/fallback sans GPU ; tests CPU du fallback).
  4. Micro-bench module vs BF16 sur formes réalistes, vérifier vitesse/erreur.
- Vérification prévue : `custom_packs/tests`, `unittest` cœur, lint brain ;
  micro-bench chiffré ; fallback vérifié en forçant une erreur `_scaled_mm`.

## Critères d'acceptation

- [x] PRD-006 validé et T01 clos.
- [x] Module natif branché sans modif cœur ; fallback BF16 automatique testé.
- [x] Tests sans GPU au vert + micro-bench justesse/vitesse consigné.
- [x] Buffers compatibles DynamicVRAM (pas de tenseur hors budget, pas de fuite).
- [x] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [x] Commit atomique référencé `[PRD-006/TICKET-02]`.

## Notes / décisions

- `custom_packs/nex/nex_ksampler/krea2_fp8.py` :
  - `Fp8MatmulLinear` : buffers `weight` (fp8), `scale` (scalaire), `bias`
    (optionnel) compatibles DynamicVRAM ; forward natif = quantification
    d'activation per-tensor (`comfy_kitchen.quantize_per_tensor_fp8`, fallback
    torch clamp/cast) → `torch._scaled_mm(q, weight.t(), scale_a, scale_b,
    out_dtype=bf16, use_fast_accum=False)` → biais ajouté ; fallback BF16 exact
    si CPU / dtype non bf16 / `_scaled_mm` absent ou en erreur (OOM re-levé).
  - `load_linear` : sélectionne `Fp8MatmulLinear` pour les checkpoints
    metadata-only `float8_e4m3fn` à scale scalaire ; délègue au cœur sinon ;
    interrupteur d'environnement `NEX_FP8_MATMUL=0` pour l'A/B.
- Tests : `custom_packs/tests` 29/29 OK (sélection, kill-switch, fallback
  CPU/erreur native, chemin natif mocké, biais) ; `unittest` cœur 168/168 ;
  lint brain 0 erreur.
- Micro-bench module (vraie couche `blocks.0.attn.wq`, 6144×6144, M=4096,
  RTX 5080 16 Go, ~62 °C) : `ScaledLinear` 5,00 ms → `Fp8MatmulLinear`
  **1,50 ms** (**3,33×**), `rel_l2` vs BF16 = 0,02669.

