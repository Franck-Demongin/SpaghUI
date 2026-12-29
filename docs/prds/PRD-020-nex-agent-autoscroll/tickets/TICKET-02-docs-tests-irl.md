# TICKET-02 — Docs, tests, runtime et IRL

- PRD : `PRD-020-nex-agent-autoscroll`
- Statut : terminé
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-020 validé le 2026-12-29 ; ticket exécuté en mode autonome.

## Objectif

Documenter, tester, recopier le runtime et valider IRL l'auto-scroll intelligent.

## Périmètre

- README `nex_agent` (comportement sticky, seuil, badge, indépendance ateliers),
  `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py` ; audit Playwright headless si disponible.
- Runtime recopié dans `data/custom_nodes/nex/` ; recette IRL Prompt + Code :
  stream long, remontée manuelle, badge, clic retour, scroll manuel bas,
  changement de session/onglet.

## Critères d'acceptation

- [x] PRD-020 validé (2026-12-29) avant exécution.
- [x] Documentation à jour ; gates au vert ; runtime recopié.
- [x] Recette IRL visuelle confirmée par l'utilisateur le 2026-12-29
      (auto-scroll et badge validés).
- [x] PRD/tickets/STATUS/CHANGELOG mis à jour ; commit
      `[PRD-020/TICKET-02]`.

## Notes / décisions

- Gates : `custom_packs/tests` 221/221 OK (helper Node autoscroll + wrapper
  UI), `spaghui_app/tests` 179/179 OK, `node --check` OK,
  `check_install.py --mode cuda --require-cuda` OK.
- Runtime recopié dans `data/custom_nodes/nex/` (`__pycache__` purgé).
- Audit Playwright headless non exécuté ; recette visuelle IRL confirmée par
  l'utilisateur le 2026-12-29.
