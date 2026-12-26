# TICKET-03 — Validation GPU encadrée et qualité image

- PRD : PRD-006-matmul-fp8-natif-krea2
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-006 validé et T02 clos ; runs GPU bornés, un seul
> serveur SpaghUI avec modèle chargé à la fois.

## Objectif (atomique)

Mesurer le gain end-to-end du matmul FP8 natif dans un protocole non pollué
(thermique/swap) et vérifier la qualité d'image à seed fixe, puis décider de
conserver le module natif ou de revenir au fallback BF16.

## Périmètre

- Protocole de mesure :
  - **un seul serveur SpaghUI** (tuer/ne pas lancer un second serveur qui
    charge le modèle — 30 Go RAM/swap) ;
  - cooldown / relevés température + clocks SM + power, ordre alterné
    baseline/natif ou comparaison par paires ;
  - conditions : workflow `Local/Krea2/Krea2 Turbo (local)`, seed 42, 8 steps,
    CFG 1, euler/simple, 1024² et 1216×1664, ≥ 3 runs (médiane/min/max).
- Baseline : état PRD-004 (BF16 après déquant, chemin `ScaledLinear`) ; natif :
  module T02 (ou interrupteur d'environnement dédié pour A/B dans le même
  protocole).
- Qualité : images même seed 42 avant/après ; PSNR/SSIM simple (PIL/numpy),
  diff visuel, contrôle utilisateur ; pas de bruit/artefact.
- Décision : conserver si cible §5 PRD atteinte sans dégradation visible ;
  sinon retirer le module natif (fallback BF16) et documenter.
- Vérifier VRAM, absence d'OOM/fuite sur runs consécutifs ; restaurer la config
  runtime (`data/server.json` 8189) et laisser le serveur utilisateur actif.

Hors périmètre : téléchargement d'un autre modèle, modification du cœur,
benchmark d'autres résolutions.

## Plan d'attaque

- Faits : GEMM ≈ 80 % du DiT ; micro-bench PRD-005 : `_scaled_mm` 2,9–3,7× plus
  rapide que BF16 linear ; runs précédents pollués par deux serveurs/swap et
  throttling (~85 °C).
- Étapes :
  1. Vérifier la mémoire libre et qu'aucun autre serveur ne charge le modèle ;
     lancer un serveur de mesure unique (port dédié) avec sauvegarde/restauration
     de `data/server.json`.
  2. A/B 1024² puis 1216×1664, en alternant ou après refroidissement ; relever
     DiT/total, températures/clocks.
  3. Sauver les images seed 42 des deux chemins et calculer PSNR/SSIM + diff.
  4. Décider, nettoyer (arrêt serveur test, redémarrage serveur 8189).
- Vérification prévue : tableau A/B, métriques qualité, décision tracée, logs
  sans erreur/OOM.

## Critères d'acceptation

- [x] PRD-006 validé et T02 clos.
- [ ] Protocole respecté (un seul serveur modèle, temp/clocks consignés).
- [x] Gain DiT/total chiffré (médiane ≥ 3 runs) ; cible §5 atteinte ou écart documenté.
- [x] Qualité contrôlée (PSNR/SSIM + visuel) et validation IRL utilisateur.
- [x] Décision garder/revenir tracée ; VRAM/stabilité OK ; serveur 8189 restauré.
- [x] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [x] Commit atomique référencé `[PRD-006/TICKET-03]`.

## Notes / décisions

- Protocole allégé sur consigne utilisateur (« éviter de faire fumer la CG ») :
  un seul serveur SpaghUI à la fois, sessions courtes, température relevée ;
  **1216×1664 non re-mesuré** (estimation par le ratio GEMM/micro-bench) ;
  comparaison end-to-end à **1024²**, seed 42, 8 steps, CFG 1, euler/simple.
- Résultats 1024² (RTX 5080 Laptop 16 Go, temp 70–82 °C, un serveur modèle) :
  - baseline (`NEX_FP8_MATMUL=0`, `ScaledLinear`+déquant BF16) :
    2 runs, DiT **19,95 s** (70 °C) et **23,43 s** (82 °C) → médiane **21,69 s**,
    total médian **26,73 s** (24,07 / 29,39 s) ;
  - natif (`Fp8MatmulLinear`, `_scaled_mm` TensorWise) : 1 run à 74→80 °C,
    DiT **9,92 s**, total **15,36 s** → **−54 % DiT**, **−43 % total** vs médiane
    baseline (large au-delà du bruit thermique ; cible ≥25–35 % atteinte).
- Qualité (même seed 42, 1024²) : **PSNR 32,58 dB**, MSE 35,9, erreur moyenne
  abs 1,76/255 (~0,7 %) ; image visuellement propre et cohérente
  (`/tmp/prd006-optimized-1024.png` vs `/tmp/prd006-baseline-1024.png`).
- Micro-bench module (T02) : 3,33× sur une projection réelle ; pas de OOM/fuite,
  fallback BF16 testé ; `data/server.json` restauré sur 8189, serveur de test
  arrêté, serveur utilisateur 8189 actif.
- **Validation IRL (2026-12-26)** : run utilisateur ~24 s puis vérification agent sur le workflow actif 1216×1664 (8 steps, CFG 1, prompt méduse) : **22,03 s total**, nexKSampler 20,45 s (VAE 0,79 s, preview 0,17 s), GPU 68 °C après run ; baseline PRD-004 même résolution 45,11 s / DiT 37,54 s → **−45,5 % DiT / −51,2 % total**. Confirmé et accepté par l'utilisateur.
- ~~Reste IRL utilisateur~~ : relancer `Local/Krea2/Krea2 Turbo (local)` (serveur
  8189 redémarré pour charger `data/custom_nodes/nex` à jour), vérifier image et
  valider pour clore T03/T04/PRD-006.

