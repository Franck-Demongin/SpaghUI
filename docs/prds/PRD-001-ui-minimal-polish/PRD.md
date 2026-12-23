# PRD-001 — Finitions UI minimales (labels de champs, hygiène des contrôles)

- Référence : PRD-001
- Nature : `feat` (destination : `docs/prds/`)
- État : en cours
- Date d'ouverture : 2026-12-23
- Branche PR : `feat/ui-minimal-polish` (worktree `/home/franck/Dev/SpaghUI-upstream`, base `upstream/main`) — destination amont : `orion4d/SpaghUI:main`
- Point de reprise global : `STATUS.md`

## 1. Contexte et objectif

Premier chantier du fork, volontairement minime et upstream-compatible, pour
valider le workflow PR propre. Il corrige un défaut visuel constaté sur un nœud
(le label « Model » du sélecteur de checkpoint reste collé à gauche du nœud,
capture du 2026-12-23 21:14) et quelques incohérences HTML/accessibilité des
contrôles statiques de la barre d'outils.

Faits observés (code, `spaghui_app/web/`) :
- Pour `def.editor === "checkpoint"`, `renderCheckpointPicker(node)` est ajouté
  directement à `.node-body` (`app.js` ~2818) sans le conteneur `.node-field` qui
  porte le padding horizontal `0 9px 0 14px` (`style.css` 434) ; `.checkpoint-picker`
  n'a que `margin: 4px 0 9px` (`style.css` 397) → le label est aligné sur le bord
  du nœud alors que les champs ordinaires sont indentés (VRAM budget, Memory mode).
- Dans les champs exposés de cluster, le picker est déjà dans `.node-field`
  (`.exposed-field .checkpoint-picker { margin: 1px 0 4px; }`, `style.css` 410) :
  le correctif ne doit pas doubler l'indentation.
- Trois boutons statiques de `index.html` n'ont pas `type="button"` (`#open`,
  `#save`, `#fit`, plus les boutons de transport `#run`, `#pause`, `#stop`) et
  plusieurs contrôles n'ont pas d'infobulle cohérente
  (`#open`, `#save`, `#fit`, `#toggle-properties`, `#queue-toggle`, `#mcp-toggle`) ;
  les placeholders de recherche mélangent `...` et `…`.

## 2. Périmètre

### Inclus

- T01 — Aligner horizontalement le label et le sélecteur de checkpoint des nœuds
  (`Load Diffusion Model`, `Load Text Encoder`, `Load VAE`, tout éditeur
  `checkpoint`) sur le padding des champs ordinaires, sans changer l'indentation
  des champs exposés de cluster.
- T02 — Hygiène HTML/accessibilité des contrôles statiques : `type="button"` sur
  `#open`, `#save`, `#fit` et les boutons de transport `#run`, `#pause`, `#stop` ;
  infobulles `title` cohérentes sur les boutons d'action concernés ; uniformisation
  `…` des placeholders de recherche (`Search nodes…`, `Search workflows…`).

### Exclus (hors périmètre)

- Aucun changement de comportement JS, de structure de données, de serveur, de
  backend diffusion, ni de CSS en dehors des règles du sélecteur de checkpoint.
- Pas de refonte de la barre d'outils, pas de traduction, pas de nouveau composant.
- Ne pas embarquer les fichiers d'organisation/config locale du fork dans la PR
  (`CONVENTIONS.md` C-008).

## 3. Contraintes techniques

- Modifications minimisées dans `spaghui_app/web/style.css` et
  `spaghui_app/web/index.html` (diffs upstream-compatibles, style local compact).
- Tests : suite `unittest` (43) sans GPU ; vérification visuelle du rendu du nœud
  « Load Diffusion Model » et d'un champ exposé de cluster ; `pr_workflow.py check`
  avant tout push.
- Aucune dépendance nouvelle ; aucune modification du catalogue.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Factoriser le markup dupliqué des contrôles de recherche de nœuds | reporté | refactor JS hors périmètre d'un premier chantier minime |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Indentation du picker | tranché | ajouter un padding horizontal `0 9px 0 14px` à `.checkpoint-picker`, annulé dans `.exposed-field .checkpoint-picker` | 2026-12-23 |
| 2 | Cible | tranché | PR amont propre via worktree, suivi local dans ce PRD | 2026-12-23 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | `tickets/TICKET-01-alignement-selecteur-checkpoint.md` | — | en cours (implémenté `c21c70b`) |
| T02 | `tickets/TICKET-02-hygiene-controles-ui.md` | — | en cours (implémenté `7a9d7ea`) |

### Vérification finale du PRD

- [x] T01/T02 implémentés dans le worktree PR, commits upstream-compatibles (`c21c70b`, `7a9d7ea`).
- [x] Intégration locale dans `main` (C-010) : merge `--no-ff` `2cec99d` (aucun push).
- [x] `unittest` 43 tests OK ; `pr_workflow.py check` OK.
- [ ] Vérification visuelle utilisateur (nœud Load Diffusion Model + cluster).
- [ ] Push/PR amont sur feu vert explicite.

## 7. Validation et clôture

En cours — voir les tickets pour les notes d'exécution.
