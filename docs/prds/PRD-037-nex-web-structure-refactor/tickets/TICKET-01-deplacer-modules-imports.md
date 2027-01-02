# TICKET-01 — Déplacer les modules et mettre à jour les imports/tests

- PRD : `PRD-037-nex-web-structure-refactor`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-037 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Déplacer les modules web selon la règle pack-level / nœud / interne `nexAgent`
et mettre à jour tous les imports et références de tests, sans changement de
comportement.

## Périmètre

- `git mv` de `web/shared/{active-atelier,autoscroll,compaction,context-stats,markdown,message-nav,segments,session-state,thinking}.js` vers `web/nex_agent/shared/`.
- `git mv` de `web/shared/workflow-images.js` vers `web/nex_loader/workflow-images.js`.
- Conservés : `web/shared/icons.js`, `web/shared/render-source.js`, `web/assets/icons/`.
- Mise à jour des imports relatifs :
  - `web/nex_agent/index.js`, `atelier-template.js`, `selection-bar.js` ;
  - `web/nex_agent/ateliers/chat.js`, `ateliers/code.js` ;
  - `web/nex_loader/index.js` ;
  - helpers d'en-tête/commentaires mentionnant les anciens chemins.
- Mise à jour des chemins de fichiers/imports dans les tests statiques, Node et
  headless (`test_nex_agent_ui_*`, `test_nex_loader.py`,
  `test_nex_workflow_images.py`, `test_nex_render_source.py`,
  `nex_agent_*.test.mjs`, etc.) sans changer les assertions fonctionnelles.

Hors périmètre : garde-fou structurel global (T02), docs/PD/CHANGELOG/runtime
(T02), tout changement de code métier.

## Plan d'attaque

- Contexte / faits observés : le serveur statique sert la racine `web/` du pack
  quel que soit le nœud ; les modules sont importés en relatif ; plusieurs
  tests vérifient les chemins exacts des helpers et les chaînes
  `from "../shared/..."` / `from "../../shared/..."`.
- Étapes :
  1. Créer les dossiers cibles et déplacer les fichiers via `git mv`.
  2. Corriger les imports dans les consommateurs et vérifier `node --check`.
  3. Mettre à jour les chemins/imports attendus dans les tests (sans toucher
     aux assertions de comportement).
  4. Vérifier import graph : aucun fichier déplacé ne reste référencé à
     l'ancien emplacement dans `web/`.
- Vérification prévue : `node --check` tous JS, tests Node/headless et
  `custom_packs/tests` ciblés puis complets.

## Critères d'acceptation

- [x] PRD-037 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] Tous les modules sont aux emplacements cibles ; `web/shared/` ne contient
      plus que `icons.js` et `render-source.js`.
- [ ] Tous les imports/tests pointent vers les nouveaux chemins ; aucun ancien
      chemin résiduel dans `web/` ou les tests.
- [ ] Aucun changement de comportement/rendu/API ; tests existants au vert.
- [ ] Traces et commit atomique `[PRD-037/TICKET-01]`.

## Notes / décisions

- Déplacements effectués via `git mv`, imports consommateurs/tests mis à jour sans changement de comportement ; `node --check` OK, `custom_packs/tests` 488/488 après T01 ; commit `c766be9`.
