# TICKET-05 — Docs, tests, runtime et validation IRL

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : validé
- Dépend de : T01→T04
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-032 révisé validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Documenter le badge/menu providers-modèles et les zones finales, recopier le
runtime, passer les gates et remettre la validation IRL à l'utilisateur.

## Périmètre

- Docs : README pack/`nex_agent` (barre `selection-bar.js` mutualisée, badge
  provider/modèle + pastille, badge/menu Thinking, menu `⋮` mock, suppression
  mock sidebar/barre config, footer), `CHANGELOG.md`, `STATUS.md`,
  `docs/prds/README.md`, PRD-032/tickets.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).
- Gates complètes : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain.
- Recette hors navigateur/headless consignée ; remise de la main pour validation
  IRL (redémarrage + reload, badge/menu/états, sélection couple, Thinking,
  Prompt/Code) ; clôture sur retour utilisateur ; aucun push.

## Critères d'acceptation

- [x] PRD-032 révisé validé par l'utilisateur avant exécution.
- [x] Docs/PRD/STATUS/CHANGELOG à jour ; runtime recopié ; gates au vert.
- [x] Recette hors navigateur consignée ; validation IRL demandée ; commit
      atomique `[PRD-032/TICKET-05]`.

## Notes / décisions (exécution)

- Docs : README pack/`nex_agent` (barre mutualisée, badge/pastille, Thinking,
  menu `⋮`, mock sidebar/barre config retirés, footer), CHANGELOG, STATUS,
  `docs/prds/README.md`, PRD-032/tickets.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide hors
  `__pycache__`).
- Gates : `custom_packs/tests` **475/475**, `spaghui_app/tests` **183/183**,
  `node --check` OK, `check_install.py --mode cuda --require-cuda` OK, lint
  brain 13 notes/0 erreur.
- Recette hors navigateur : sélection bar headless (structure, 10 statuts,
  thinking dynamique, menus liés/callbacks/clavier/Échap/clic dehors/mock/disabled)
  + non-régression layout/sessions/Prompt/Code ; **validation IRL utilisateur
  remise** (redémarrage + reload), aucun push.
