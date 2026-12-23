# TICKET-01 — Aligner le sélecteur de checkpoint et son label

- PRD : PRD-001-ui-minimal-polish
- Statut : en cours (implémenté, validation visuelle et PR en attente)
- Dépend de : —
- Dernière maj : 2026-12-23

## Objectif (atomique)

Le label et les contrôles du sélecteur de checkpoint d'un nœud sont indentés comme
les champs ordinaires (`padding: 0 9px 0 14px`), sans doubler l'indentation dans
un cluster.

## Périmètre

- `spaghui_app/web/style.css` : `.checkpoint-picker` et
  `.exposed-field .checkpoint-picker`.
- Worktree PR : `/home/franck/Dev/SpaghUI-upstream`, branche
  `feat/ui-minimal-polish`.

Hors périmètre : le DOM du picker (`renderCheckpointPicker`), les autres champs.

## Plan d'attaque

- Cause : pour `editor === "checkpoint"`, `renderCheckpointPicker(node)` est
  ajouté directement à `.node-body` (sans `.node-field` qui porte le padding
  `0 9px 0 14px`), alors que `.checkpoint-picker` n'a qu'une marge verticale.
- Correction : `padding: 0 9px 0 14px` sur `.checkpoint-picker` ; remise à zéro du
  padding dans `.exposed-field .checkpoint-picker` (déjà dans `.node-field`).
- Vérification prévue : revue CSS + rendu visuel du nœud « Load Diffusion Model »
  (label « Model » aligné comme « VRAM budget (GiB) » et « Memory mode ») + champ
  de checkpoint exposé dans un cluster ; tests `unittest`.

## Critères d'acceptation

- [x] Correctif CSS appliqué (`padding: 0 9px 0 14px` ; reset `.exposed-field`), commit `c21c70b`.
- [ ] Label « Model » aligné sur les autres labels du nœud (capture 2026-12-23) — validation visuelle utilisateur en attente.
- [x] Pas de double indentation dans un champ exposé de cluster (reset explicite).
- [x] `unittest` 43/43 OK ; diff limité au CSS du picker.
- [x] Commit atomique `c21c70b` sur `feat/ui-minimal-polish` (style amont, sans `[PRD/TICKET]`).

## Notes / décisions

- Implémenté dans le worktree PR (`feat/ui-minimal-polish`), commit `c21c70b`,
  intégré localement dans `main` (merge `2cec99d`, sans push, C-010) ; le serveur
  du workspace principal sert le correctif après rafraîchissement. Validation
  visuelle utilisateur en attente avant push/PR.
