# TICKET-03 — Docs, tests, runtime et IRL

- PRD : `PRD-021-nex-agent-segments`
- Statut : à faire
- Dépend de : T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-021 soit
> passé à `validé` et que ce ticket soit validé par l'utilisateur.

## Objectif

Documenter, tester, recopier le runtime et valider IRL la timeline par segments.

## Périmètre

- README `nex_agent` (format `segments`, fallback anciennes sessions, rendu
  Prompt/Code, outils non affichés en historique, stats/footer dernier
  segment), `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`.
- Runtime recopié `custom_packs/nex` → `data/custom_nodes/nex/` (purge
  `__pycache__`).
- Recette IRL : tour multi-étapes avec thinking→tool→thinking sans contenu
  intermédiaire, fragments de réponse avant/après outil dans une seule carte
  assistant, reload session, Thinking replié/déplié par segment, ligne
  `tool_call`/erreur, HITL, Copier/Utiliser et stats sur la dernière bulle ;
  ancienne session sans `segments` toujours lisible.
- Audit Playwright headless si disponible.

## Critères d'acceptation

- [ ] PRD-021 et ce ticket validés par l'utilisateur (date).
- [ ] Documentation à jour ; gates au vert ; runtime recopié.
- [ ] Recette IRL consignée (preuves, réserves) ; PRD/tickets/STATUS/CHANGELOG
      mis à jour ; commit `[PRD-021/TICKET-03]`.
