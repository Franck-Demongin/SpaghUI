# TICKET-03 — Validation GPU encadrée et qualité image

- PRD : PRD-006-matmul-fp8-natif-krea2
- Statut : à faire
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

- [ ] PRD-006 validé et T02 clos.
- [ ] Protocole respecté (un seul serveur modèle, temp/clocks consignés).
- [ ] Gain DiT/total chiffré (médiane ≥ 3 runs) ; cible §5 atteinte ou écart documenté.
- [ ] Qualité contrôlée (PSNR/SSIM + visuel) et validation IRL utilisateur.
- [ ] Décision garder/revenir tracée ; VRAM/stabilité OK ; serveur 8189 restauré.
- [ ] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [ ] Commit atomique référencé `[PRD-006/TICKET-03]`.

## Notes / décisions

À remplir à l'exécution.
