# TICKET-03 — Docs, catalogue, runtime, gates et validation IRL

- PRD : `PRD-036-nex-icons-assets-pack`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-036 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter le pack d'icônes et ses conventions, recopier le runtime, passer
les gates complètes et remettre la validation IRL à l'utilisateur.

## Périmètre

- Docs : `custom_packs/nex/README.md` (arborescence `web/assets/icons/`,
  ajout d'une icône, usage JS inline/CSS, conventions/provenance),
  `custom_packs/nex/nex_agent/README.md` (si références icônes),
  `examples/icons.html`, `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`,
  PRD/tickets.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/`, purger
  `__pycache__`, diff vide hors `__pycache__` ; vérifier le service HTTP des
  assets SVG/CSS via `/nodes/nex_agent/web/assets/icons/...`.
- Gates complètes : `custom_packs/tests`, `spaghui_app/tests`,
  `node --check`, `scripts/check_install.py --mode cuda --require-cuda`, lint
  brain ; recette headless consignée ; validation IRL (icônes Chat/sidebar/
  sélection/nav, couleurs/hover, responsive) ; clôture sur retour ; aucun push.

## Critères d'acceptation

- [x] PRD-036 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] Docs/catalogue/PRD/STATUS/CHANGELOG à jour ; runtime recopié ; assets
      servis vérifiés ; gates au vert.
- [ ] Recette headless consignée ; validation IRL demandée ; commit atomique
      `[PRD-036/TICKET-03]`.
- [x] Clôture documentaire du PRD après validation IRL (« Validé pour les icones »).

## Notes / décisions

- Docs README pack/nex_agent, catalogue, CHANGELOG, STATUS, PRD ; runtime recopié ; gates complètes (487/487, 183/183, `node --check`, `check_install --mode cuda --require-cuda`, lint brain 13/0) ; validation IRL demandée ; commit T03 ([PRD-036/TICKET-03]).
