# TICKET-03 — UI ressources compactées : réinjecter, épingler, état

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : attendre la validation explicite du PRD-025.

## Objectif

Exposer dans l'UI Prompt/Code les actions de réinjection ponctuelle et
d'épinglage des ressources compactées, avec état visible et avertissements.

## Périmètre

- Prompt + Code : sur l'historique/le marqueur de compaction, références
  compactées avec actions « Réinjecter » (ajout au composer comme pièce jointe
  réutilisant l'asset, sans re-upload) et « Épingler / Dépingle » ; liste/état
  des ressources épinglées dans la session ; badge compacté/épinglé.
- Avertissements non-vision (placeholder), coût contexte/compaction si
  l'épingle déclenche/pousse une compaction ; pas de contenu modèle en
  `innerHTML` ; accessibilité clavier.
- Tests statiques/Node (actions, routes, états, garde-fous) + `node --check`.

## Plan d'attaque

- Contexte : `web/shared/compaction.js`, `index.js`, `ateliers/code.js`,
  payload session ressources/pinned de T01/T02 ; PRD-010 pièces jointes.
- Étapes : helpers/formatage → actions UI → état/erreurs → tests.

## Critères d'acceptation

- [x] PRD-025 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Réinjecter réutilise l'asset pour le prochain message sans re-upload
      (Prompt : ajout aux pièces jointes ; fichier/artefact : chemin inséré).
- [x] Épingler/dépingle persiste et est visible après reload/compaction.
- [x] Avertissements vision/contexte conservés/affichés ; tests UI ajoutés.
- [x] Tests `test_nex_agent_ui_resources.py` (2) ; gates
      `custom_packs/tests` 324/324, `spaghui_app/tests` 179/179,
      `node --check` OK.
- [x] Commit atomique `[PRD-025/TICKET-03]`.

## Notes / décisions

- Livré Prompt + Code : bandeau `Ressources épinglées (hors compaction)` en
  tête d'historique, actions par ressource (`nxa-resource-item` :
  `Réinjecter`, `Épingler`/`Dépingle`) dans les marqueurs de compaction (liées
  par `compaction_ids`) et le bandeau épinglé ; signatures d'historique
  incluant `resources` ; boutons désactivés pendant tour/compacting/starting.
- Prompt : `Réinjecter` sur un asset l'ajoute au composer sans re-upload
  (dédupliqué par asset), sinon insère le chemin/label dans la saisie ;
  route `/api/nex_agent/prompt/session/resources/{restore,pin}`. Code : mêmes
  actions via `/api/nex_agent/code/session/resources/...` (asset = message
  d'indisponibilité du composeur Code, chemin inséré sinon).
