# TICKET-04 — Documentation, suspension PRD-005 et clôture

- PRD : PRD-006-matmul-fp8-natif-krea2
- Statut : validé
- Dépend de : T01, T02, T03
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-006 validé et T01–T03 clos.

## Objectif (atomique)

Documenter le matmul FP8 natif (fonctionnement, chiffres, limites, pièges de
mesure), acter la suspension du PRD-005 et clôturer le PRD-006.

## Périmètre

- `custom_packs/nex/nex_ksampler/README.md` + `custom_packs/nex/README.md` :
  module FP8 natif, stratégie de scale, fallback, limites (précision,
  compatibilité GPU/API `_scaled_mm`), chiffres de référence.
- `brain/raw/2026-12-26-matmul-fp8-natif-krea2.md` + note
  `brain/notes/krea2-fp8-scaled.md` (mise à jour : matmul natif, précision,
  méthode de bench, pièges thermiques/swap) ; liens/index/log.
- `docs/prds/PRD-005-optimisation-nex-ksampler/PRD.md` : état `suspendu`
  (remplacé par PRD-006), §7 avec résultats négatifs (conversion négligeable,
  fusions sans gain, benchmark pollué) et renvoi vers PRD-006.
- `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-006 (§7, critères,
  tickets).
- Backlog : INT8 ConvRot / correctif cœur amont / quantification fine.
- Validation IRL utilisateur consignée.

Hors périmètre : nouveau levier, modification cœur, PR amont, téléchargement.

## Plan d'attaque

- Étapes :
  1. Rédiger/mettre à jour les docs et le brain avec les résultats T01–T03.
  2. Mettre PRD-005 en `suspendu` avec le bilan négatif et le renvoi PRD-006.
  3. Mettre à jour CHANGELOG/STATUS/README prds/PRD-006/tickets ; vérifier
     l'arbre propre et les gates.
- Vérification prévue : `unittest` cœur, `custom_packs/tests`,
  `check_install.py --mode cuda --require-cuda`, lint brain, JSON valides.

## Critères d'acceptation

- [x] PRD-006 validé et T01–T03 clos.
- [x] Docs node/pack + brain + CHANGELOG/STATUS/PRD/prds README à jour.
- [x] PRD-005 marqué `suspendu` avec bilan et renvoi PRD-006.
- [x] Gates au vert : `custom_packs/tests`, `unittest`, `check_install.py`,
      lint brain.
- [x] Validation IRL utilisateur consignée.
- [x] Commit atomique référencé `[PRD-006/TICKET-04]`.

## Notes / décisions

- Docs : README `nex_ksampler` (matmul FP8 natif, fallback, chiffres, limites),
  brain (raw `2026-12-26-matmul-fp8-natif-krea2.md`, note
  `krea2-fp8-scaled.md`), `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`,
  PRD-006 ; PRD-005 marqué `suspendu` (bilan négatif + renvoi PRD-006).
- Gates : `custom_packs/tests` 29/29, `unittest` cœur 168/168, `check_install.py
  --mode cuda --require-cuda` OK, lint brain 0 erreur.
- **Validation IRL (2026-12-26)** : run utilisateur et contre-vérification agent (1216×1664 : 22,03 s total, −51 % vs baseline 45,11 s) ; image acceptée. T03/T04 et PRD-006 clos.

