# TICKET-03 — Docs, tests, runtime et IRL

- PRD : `PRD-021-nex-agent-segments`
- Statut : terminé
- Dépend de : T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-021 validé le 2026-12-29 ; ticket exécuté en mode autonome.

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

- [x] PRD-021 et ce ticket validés par l'utilisateur (2026-12-29).
- [x] Documentation à jour ; gates au vert ; runtime recopié.
- [x] Recette IRL visuelle confirmée par l'utilisateur le 2026-12-29
      (fonctionnement segmenté et confort UI validés).
- [x] PRD/tickets/STATUS/CHANGELOG mis à jour ; commit
      `[PRD-021/TICKET-03]`.

## Notes / décisions

- Gates : `custom_packs/tests` 218/218 OK (helper Node segments, runtime/session
  segments, UI statiques), `spaghui_app/tests` 179/179 OK, `node --check` OK,
  `check_install.py --mode cuda --require-cuda` OK.
- Runtime recopié dans `data/custom_nodes/nex/` (`__pycache__` purgé).
- Audit Playwright headless non exécuté ; recette visuelle IRL confirmée par
  l'utilisateur le 2026-12-29.
