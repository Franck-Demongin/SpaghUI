# TICKET-04 — Benchmark final, qualité, documentation et clôture

- PRD : PRD-005-optimisation-nex-ksampler
- Statut : à faire
- Dépend de : T01, T02, T03
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-005 validé et T01–T03 clos.

## Objectif (atomique)

Produire le bilan final avant/après aux conditions de référence, vérifier la
qualité et documenter les optimisations retenues, puis clôturer le PRD.

## Périmètre

- Benchmark final : baseline PRD-004/T01 vs état optimisé, ≥ 3 runs aux
  résolutions de référence (1024², 1216×1664), seed 42, 8 steps/CFG 1/
  euler/simple ; médiane/min/max, temps DiT et total, VRAM résident/pic.
- Contrôle qualité : même seed avant/après, comparaison visuelle + métrique
  simple (différence pixel/LPIPS si trivial) pour confirmer l'équivalence.
- Documentation :
  - `custom_packs/nex/nex_ksampler/README.md` + `custom_packs/nex/README.md` :
    variantes d'optimisation, limites, chiffres de référence ;
  - `brain/raw/2026-12-26-optimisation-nex-ksampler.md` + note brain
    (`krea2-fp8-scaled.md` mise à jour ou note dédiée) ;
  - `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD-005 (§7, critères,
    tickets) ;
  - décision : correctif cœur amont / bench INT8 ConvRot / matmul FP8 natif
    restent au backlog avec les chiffres obtenus.
- Validation IRL utilisateur du rendu final.

Hors périmètre : nouveau levier non prévu dans T01–T03, modification cœur,
téléchargement de modèle.

## Plan d'attaque

- Étapes :
  1. Relancer le protocole de benchmark complet sur l'état final et comparer à
     la baseline T01.
  2. Vérifier qualité/VRAM/stabilité, consigner les chiffres.
  3. Mettre à jour docs/brain/STATUS/PRD/tickets ; vérifier l'arbre propre.
- Vérification prévue : tableau comparatif complet, gates au vert, lint brain,
  `check_install.py --mode cuda --require-cuda`, JSON workflows valides.

## Critères d'acceptation

- [ ] PRD-005 validé et T01–T03 clos.
- [ ] Tableau baseline vs final (temps, VRAM, qualité) avec médianes.
- [ ] Docs node/pack, brain, CHANGELOG, STATUS, PRD/tickets à jour.
- [ ] Gates au vert : `custom_packs/tests`, `unittest`, `check_install.py`,
      lint brain.
- [ ] Validation IRL utilisateur consignée.
- [ ] Commit atomique référencé `[PRD-005/TICKET-04]`.

## Notes / décisions

À remplir à l'exécution.
