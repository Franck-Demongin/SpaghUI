# TICKET-04 — Docs, runtime, gates et validation IRL

- PRD : `PRD-034-nex-agent-chat-message-navigation`
- Statut : validé
- Dépend de : T01→T03
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-034 validé avant exécution.

## Objectif (atomique)

Documenter la navigation verticale, recopier le runtime, passer les gates et
remettre la validation IRL à l'utilisateur.

## Périmètre

- Docs : README pack/`nex_agent` (rail vertical, 4 actions, ancres, articulation
  auto-scroll/badge, helper partagé), `CHANGELOG.md`, `STATUS.md`,
  `docs/prds/README.md`, PRD/tickets.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).
- Gates complètes : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain.
- Recette headless/hors navigateur consignée ; remise de la main pour validation
  IRL (longue conversation, navigation, streaming/sticky, badge horizontal,
  responsive) ; clôture sur retour ; aucun push.

## Critères d'acceptation

- [x] PRD-034 validé par l'utilisateur avant exécution.
- [x] Docs/PRD/STATUS/CHANGELOG à jour ; runtime recopié ; gates au vert.
- [x] Recette headless consignée ; validation IRL demandée ; commit atomique
      `[PRD-034/TICKET-04]`.

## Notes / décisions (exécution)

- Docs README/CHANGELOG/STATUS/PRD, runtime recopié, gates complètes, validation IRL remise.
- Validation IRL reçue le 2027-01-02 (« Fonctionne très bien, validé. ») après amendements user-to-user, apparence du rail et badge limité au stream actif.
