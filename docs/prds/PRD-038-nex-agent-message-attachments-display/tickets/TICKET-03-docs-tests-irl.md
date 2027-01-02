# TICKET-03 — Docs, runtime, gates et validation IRL

- PRD : `PRD-038-nex-agent-message-attachments-display`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-038 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter l'affichage des pièces jointes, recopier le runtime, passer les
gates complètes et remettre la validation IRL à l'utilisateur.

## Périmètre

- Docs : `custom_packs/nex/nex_agent/README.md` (icône/badge, popover,
  visionneuse, placeholder documents, limites v1),
  `custom_packs/nex/web/assets/icons/README.md`/catalogue, `CHANGELOG.md`,
  `STATUS.md`, `docs/prds/README.md`, PRD/tickets.
- Runtime : `custom_packs/nex/` → `data/custom_nodes/nex/`, purge
  `__pycache__`, diff vide hors `__pycache__`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `scripts/check_install.py --mode cuda --require-cuda`, lint brain ; recette
  headless consignée ; validation IRL utilisateur ; aucun push.

## Critères d'acceptation

- [x] PRD-038 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] Docs/PRD/STATUS/CHANGELOG/catalogue à jour ; runtime recopié ; gates au
      vert.
- [ ] Recette headless consignée ; validation IRL demandée ; commit atomique
      `[PRD-038/TICKET-03]`.
- [x] Clôture documentaire du PRD après validation IRL (« Validé ! »).

## Notes / décisions

- Docs README pack/`nex_agent`, CHANGELOG, STATUS, PRD, tickets ; runtime recopié ; gates 506/506 + 183/183 + `node --check` + `check_install --mode cuda --require-cuda` + lint brain 13/0 ; validation IRL demandée ; commit T03.
- Validation IRL reçue le 2027-01-02 : « Validé ! » après amendements apparence/docs/navigation ; PRD clôturé.
