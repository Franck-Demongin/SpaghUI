# TICKET-07 — Guide architectural `read_guide` et constitution Code

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T04
- Dernière maj : 2026-12-29

## Objectif

Éviter que l'agent Code ait à parcourir le core pour comprendre l'architecture
et lui donner un accès simple aux règles/permissions et à la politique de
dépendances.

## Livré

- Outil lecture seule `read_guide(topic)` dans l'allowlist Code (sans HITL) :
  `architecture`, `node-api`, `web-panel`, `routes`, `policies`, `examples`,
  `environment` (dynamique : racines, projets sandbox, outils, politiques).
- Guides Markdown versionnés dans `custom_packs/nex/nex_agent/guides/`.
- Constitution Code mise à jour (`prompts/ateliers/code.md`) : lire le guide
  d'abord, règles dures (sandbox commun `nex_agent_sandbox`, préfixe `sandbox_`,
  HITL, pas de `custom_packs/`, pas de modification core, **aucune installation
  de dépendance** — stdlib + deps core uniquement, pas de shell/suppression,
  pas de restart, panneaux vanilla sans Lit).
- Validateur renforcé : `WEB_MODULES` pointant vers un node existant, export
  `render(panel, context)` requis, rejet des imports Lit/`/js/`.
- Tests : `custom_packs/tests` 198/198 OK ; validation des projets `switcher`
  et `hello` OK.

## Critères d'acceptation

- [x] `read_guide` accessible dans le Code atelier et sujets documentés testés.
- [x] Prompt Code court mais explicite sur les permissions et dépendances.
- [x] Validateur aligné sur les contrats guide (panneaux/render/Lit).
- [x] Docs/README/CHANGELOG/STATUS mis à jour ; commit `[PRD-017/TICKET-07]`.
