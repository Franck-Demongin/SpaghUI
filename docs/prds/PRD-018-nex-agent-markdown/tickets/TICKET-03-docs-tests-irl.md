# TICKET-03 — Docs, tests, runtime et validation IRL

- PRD : `PRD-018-nex-agent-markdown`
- Statut : validé (gates ; validation IRL en attente)
- Dépend de : T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-018 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter, tester et valider IRL le rendu Markdown incrémental de `nexAgent`.

## Périmètre

- README `nex_agent` : syntaxe Markdown supportée/limitée, streaming/buffer,
  sécurité/liens, Copier/Utiliser bruts, note sur le parseur du cœur (`Note`)
  non modifié.
- `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Tests : suite `custom_packs/tests` (dont tests Node markdown), suite cœur,
  `node --check` de tous les JS pack modifiés.
- Recopie runtime `custom_packs/nex` → `data/custom_nodes/nex/`.
- Validation IRL : réponse assistant Prompt avec titres/listes/gras/code
  inline/fence/tableau/lien pendant et après streaming ; idem Code (réponse
  d'outil longue) ; Copier/Utiliser bruts ; test injection `<script>` et lien
  `javascript:` restent inoffensifs ; non-régression Prompt/Code.

Hors périmètre : code des tickets T01/T02, cœur.

## Plan d'attaque

- Mettre à jour docs, recopier runtime, lancer gates, dérouler la recette IRL
  et consigner les preuves.

## Critères d'acceptation

- [x] PRD-018 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] Documentation à jour et cohérente.
- [x] Gates au vert ; runtime recopié.
- [ ] Recette IRL consignée (dates, preuves, réserves) — à confirmer par l'utilisateur après redémarrage de SpaghUI.
- [x] PRD/tickets/STATUS/CHANGELOG mis à jour ; commit
      `[PRD-018/TICKET-03]`.

## Notes / décisions

- Validation IRL finale à confirmer par l'utilisateur avant clôture du PRD.

- Gates : `custom_packs/tests` 200/200 OK ; `spaghui_app/tests` 179/179 OK ; `node --check` OK ; `check_install.py --mode cuda --require-cuda` OK. Runtime recopié ; validation IRL utilisateur en attente.
