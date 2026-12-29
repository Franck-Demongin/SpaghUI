# TICKET-05 — Documentation, runtime et validation IRL

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé (gates ; validation IRL utilisateur en attente)
- Dépend de : T04
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-017 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Documenter, recopier le runtime et valider IRL le socle d'ateliers et l'atelier
Code v1.

## Périmètre

- README `nex_agent` : ateliers, onglets, sessions par atelier, HITL 3 options,
  blacklist et `tools.toml`, sandbox Code, validation, limites v1.
- README/notes du pack `nex`, `CHANGELOG.md`, `STATUS.md`, PRD/tickets,
  `docs/prds/README.md` ; `brain/` si connaissance durable.
- Recopie runtime `custom_packs/nex` → `data/custom_nodes/nex/` (redémarrage à
  la charge de l'utilisateur).
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`, 
  `check_install.py`, lint brain le cas échéant.
- Validation IRL : ouverture de la modale, onglets Prompt/Code, session isolée
  par atelier, lecture fichier, écriture avec HITL et refus, auto-session sur
  fichier possédé, blacklist (`.env` refusé), création/validation d'un brouillon
  sandbox, onglet Prompt inchangé.

Hors périmètre : activation/restart d'un node sandbox, atelier Workflow.

## Plan d'attaque

- Étapes : mettre à jour la documentation du pack et du projet, recopier le
  runtime, lancer les gates, dérouler la recette IRL et consigner les preuves.
- Vérification prévue : gates complètes au vert + recette IRL décrite dans le
  PRD/ticket.

## Critères d'acceptation

- [x] PRD-017 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] Documentation à jour et cohérente avec le comportement livré.
- [x] Runtime recopié ; `check_install.py` OK (lint brain inchangé : aucune note modifiée).
- [ ] Recette IRL effectuée et consignée (dates, preuves, réserves) — à confirmer par l'utilisateur après redémarrage de SpaghUI.
- [x] PRD/tickets/STATUS/CHANGELOG mis à jour ; commit `[PRD-017/TICKET-05]`.

## Notes / décisions

- Validation IRL finale à confirmer par l'utilisateur avant clôture du PRD.

- Livré : README `nex_agent` (ateliers, outils/HITL, blacklist, sandbox, routes), `tools.example.toml`, exemple `examples/sandbox-node/` ; runtime recopié dans `data/custom_nodes/nex/` ; gates : cœur 179/179, `custom_packs/tests` 195/195, `node --check` OK, `check_install.py --mode cuda --require-cuda` OK.
- Reste : validation IRL utilisateur (redémarrage SpaghUI, onglets Prompt/Code, lecture/écriture HITL, blacklist `.env`, création+validation d'un brouillon sandbox, onglet Prompt inchangé).
