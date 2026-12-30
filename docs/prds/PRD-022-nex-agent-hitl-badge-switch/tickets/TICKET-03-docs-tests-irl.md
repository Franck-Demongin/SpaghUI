# TICKET-03 — Docs, tests, runtime et IRL

- PRD : `PRD-022-nex-agent-hitl-badge-switch`
- Statut : terminé
- Dépend de : T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-022 validé le 2026-12-29 ; ticket exécuté en mode autonome.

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

- [x] PRD-022 et ce ticket validés par l'utilisateur (2026-12-29).
- [x] Documentation à jour ; gates au vert ; runtime recopié.
- [ ] Recette IRL visuelle confirmée par l'utilisateur après redémarrage
      SpaghUI (bilan IRL demandé).
- [x] PRD/tickets/STATUS/CHANGELOG mis à jour ; commit
      `[PRD-022/TICKET-03]`.

## Notes / décisions

- Gates : `custom_packs/tests` 227/227 OK (backend payload/route/switch tour
  actif, UI badge/switch/croix), `spaghui_app/tests` 179/179 OK, `node --check`
  OK, `check_install.py --mode cuda --require-cuda` OK.
- Runtime recopié dans `data/custom_nodes/nex/` (`__pycache__` purgé).
- Audit Playwright headless non exécuté ; recette visuelle IRL laissée à
  l'utilisateur au retour.
