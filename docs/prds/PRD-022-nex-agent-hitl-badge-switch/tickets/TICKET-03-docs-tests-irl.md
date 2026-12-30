# TICKET-03 — Docs, tests, runtime et IRL

- PRD : `PRD-022-nex-agent-hitl-badge-switch`
- Statut : à faire
- Dépend de : T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-022 soit
> passé à `validé` et que ce ticket soit validé par l'utilisateur.

## Objectif

Documenter, tester, recopier le runtime et valider IRL le badge/switch HITL.

## Périmètre

- README `nex_agent` : capacité `hitl` par atelier, badge permanent Code,
  absence Prompt, deux états strict/auto-session, croix/switch, route
  `POST /api/nex_agent/<atelier>/session/hitl`, audit `approval_mode`,
  persistance/tour actif.
- `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`.
- Runtime recopié `custom_packs/nex` → `data/custom_nodes/nex/` (purge
  `__pycache__`).
- Recette IRL : badge Code strict au démarrage/nouvelle session, switch
  strict→auto et croix auto→strict, persistance après reload, effet immédiat
  pendant un tour, hors sandbox toujours confirmé, activation par option
  d'approbation `session` cohérente, aucun badge Prompt.

## Critères d'acceptation

- [ ] PRD-022 et ce ticket validés par l'utilisateur (date).
- [ ] Documentation à jour ; gates au vert ; runtime recopié.
- [ ] Recette IRL consignée ; PRD/tickets/STATUS/CHANGELOG mis à jour ;
      commit `[PRD-022/TICKET-03]`.
