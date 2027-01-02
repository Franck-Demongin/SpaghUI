# TICKET-04 — Docs, runtime, gates et validation IRL

- PRD : `PRD-035-nex-agent-chat-message-actions`
- Statut : validé
- Dépend de : T01→T03
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-035 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter les actions de message et l'édition utilisateur, recopier le runtime,
passer les gates complètes et remettre la validation IRL à l'utilisateur.

## Périmètre

- Documentation : section Chat du README pack/`nex_agent` (barre d'actions,
  copie user/assistant, édition inline, sémantique de troncature/relance,
  contrat de route d'édition, garde-fous), `CHANGELOG.md`, `STATUS.md`,
  `docs/prds/README.md`, PRD/tickets.
- Runtime : `custom_packs/nex/` → `data/custom_nodes/nex/`, purge des
  `__pycache__`, diff vide hors `__pycache__`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check` tous JS,
  `scripts/check_install.py --mode cuda --require-cuda`, lint brain.
- Recette headless/hors navigateur consignée ; remise de la main pour
  validation IRL (copie user/assistant/live, édition d'un message ancien avec
  compactage/tour actif/erreur, régénération et suivi du stream, sidebar/rail)
  ; clôture du PRD sur retour utilisateur ; aucun push.

## Critères d'acceptation

- [x] PRD-035 validé par l'utilisateur (2027-01-02) avant exécution.
- [x] Docs/PRD/STATUS/CHANGELOG à jour ; runtime recopié ; gates au vert.
- [x] Recette headless consignée ; validation IRL demandée ; commit atomique
      `[PRD-035/TICKET-04]`.
- [x] Clôture documentaire du PRD après validation IRL (« Ok, c'est bon, ça fonctionne très bien. »).

## Notes / décisions

- Docs README pack/`nex_agent`, CHANGELOG, STATUS, PRD, tickets ; runtime recopié ; gates 504/504 + 183/183 + `node --check` + `check_install --mode cuda --require-cuda` + lint brain 13/0 ; validation IRL demandée ; commit T04 ([PRD-035/TICKET-04]).
- Validation IRL reçue le 2027-01-02 : « Ok, c'est bon, ça fonctionne très bien. » après amendements apparence ; PRD clôturé.
