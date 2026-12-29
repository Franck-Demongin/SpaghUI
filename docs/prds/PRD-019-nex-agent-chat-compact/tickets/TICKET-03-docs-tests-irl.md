# TICKET-03 — Docs, tests, runtime et IRL

- PRD : `PRD-019-nex-agent-chat-compact`
- Statut : à faire
- Dépend de : T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-019 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Documenter, tester, recopier le runtime et valider IRL l'affichage compact
Thinking/tool calls.

## Périmètre

- README `nex_agent` (CoT accordéon, ligne tool_call éphémère, réponses d'outils
  masquées, limites), `CHANGELOG.md`, `STATUS.md`, PRD/tickets,
  `docs/prds/README.md`.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py` ; audit Playwright headless si disponible.
- Runtime recopié dans `data/custom_nodes/nex/` ; recette IRL Prompt + Code
  (CoT replié/déplié, enchaînement d'appels sans accumulation, approbation HITL,
  réponses d'outils absentes, conversation lisible).

## Critères d'acceptation

- [ ] PRD-019 validé (date) avant exécution.
- [ ] Documentation à jour ; gates au vert ; runtime recopié.
- [ ] Recette IRL consignée ; PRD/tickets/STATUS/CHANGELOG clos ;
      commit `[PRD-019/TICKET-03]`.
