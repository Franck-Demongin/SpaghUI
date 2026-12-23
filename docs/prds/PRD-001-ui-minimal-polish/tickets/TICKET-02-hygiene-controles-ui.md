# TICKET-02 — Hygiène HTML/accessibilité et cohérence des contrôles statiques

- PRD : PRD-001-ui-minimal-polish
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-23

## Objectif (atomique)

Les contrôles statiques de `index.html` ont un `type="button"` explicite quand
nécessaire, des infobulles cohérentes, et des placeholders de recherche uniformes
avec le caractère `…`.

## Périmètre

- `spaghui_app/web/index.html` uniquement :
  - `type="button"` sur `#open`, `#save`, `#fit` ainsi que sur les boutons de
transport `#run`, `#pause`, `#stop` ;
  - `title` cohérents sur `#open` (« Open workflow file »), `#save` (« Save
    workflow »), `#fit` (« Fit workflow to view »), `#toggle-properties`
    (« Collapse properties »), `#queue-toggle` (« Job queue »), `#mcp-toggle`
    (« MCP settings ») ;
  - placeholders `Search nodes…` et `Search workflows…` (remplacer `...` par `…`).

Hors périmètre : comportement JS, libellés visibles, traductions, CSS.

## Plan d'attaque

- Ajout des attributs sans modifier les libellés visibles ni les handlers
  (`byId` inchangés).
- Vérification prévue : revue du diff HTML, suite `unittest`, `pr_workflow.py
  check`, contrôle visuel rapide de la barre d'outils.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2026-12-23 (clôture PRD-001).
- [x] Aucun `<button>` statique sans `type` explicite (41 boutons contrôlés ; submit explicite conservé) — commit `7a9d7ea`.
- [x] Infobulles cohérentes avec les `aria-label` existants ; aucun `aria-label`
      en conflit avec le texte visible.
- [x] Placeholders de recherche uniformisés (`Search nodes…`, `Search workflows…`).
- [x] `unittest` 43/43 OK ; diff limité aux attributs HTML ; commit atomique
      `7a9d7ea` sur `feat/ui-minimal-polish` (style amont, sans `[PRD/TICKET]`).

## Notes / décisions

- Implémenté dans le worktree PR, commit `7a9d7ea`, intégré localement dans
  `main` (merge `2cec99d`, C-010) puis poussé sur `origin/main` (2026-12-23).
  Pas de PR amont (décision utilisateur). Branche et worktree nettoyés.
