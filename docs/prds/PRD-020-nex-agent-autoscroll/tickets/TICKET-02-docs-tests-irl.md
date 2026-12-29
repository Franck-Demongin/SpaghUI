# TICKET-02 — Docs, tests, runtime et IRL

- PRD : `PRD-020-nex-agent-autoscroll`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-020 soit
> passé à `validé` par accord explicite de l'utilisateur.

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

- [ ] PRD-020 validé (date) avant exécution.
- [ ] Documentation à jour ; gates au vert ; runtime recopié.
- [ ] Recette IRL consignée ; PRD/tickets/STATUS/CHANGELOG clos ;
      commit `[PRD-020/TICKET-02]`.
