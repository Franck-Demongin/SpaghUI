# TICKET-04 — Outil Code `read_resource(ref)` (texte/CSV/artefacts)

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : attendre la validation explicite du PRD-025.

## Objectif

Ajouter à l'atelier Code un outil lecture seule `read_resource(ref)` résolvant
une référence typée (fichier, CSV/texte, sortie d'outil sauvegardée) avec les
règles de sécurité et de troncature existantes.

## Périmètre

- Outil enregistré uniquement dans l'atelier Code (pas Prompt) : résolution des
  références `file`/`tool_output`/`asset` texte/métadonnées depuis les refs de
  session/compaction ; existence/blacklist ; bornes ; résultat tronqué avec
  marqueur + fichier complet (T04 PRD-024) ; métadonnées d'images + renvoi vers
  réinjection UI (pas de résultat d'outil multimodal v1).
- Schéma d'outil + description + prompt guides/standards si nécessaire ; audit
  outil standard.
- Tests sans GPU : résolution refs valides/invalides, CSV/texte, artefact
  tool_output, blacklist/traversée refusées, troncature/fichier complet.

## Plan d'attaque

- Contexte : `tools/filesystem.py`, `tools/truncation.py`, refs T01,
  `ateliers/code.py` CODE_TOOLS, blacklist.
- Étapes : résolveur de refs sécurisé → ToolSpec → enregistrement Code →
  tests.

## Critères d'acceptation

- [x] PRD-025 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] `read_resource` disponible en Code uniquement, lecture seule bornée.
- [x] Image → métadonnées/placeholder sans multimodal tool.
- [x] Tests ajoutés (`test_nex_agent_tool_read_resource.py`, 3 tests) ; gates
      `custom_packs/tests` 324/324, `spaghui_app/tests` 179/179.
- [x] Commit atomique `[PRD-025/TICKET-04]`.

## Notes / décisions

- Livré : `tools/resources.py:build_resource_tool(project_root, record)` +
  enregistrement `read_resource` dans `CODE_TOOLS`/`_tools_for` (Code
  uniquement, record transmis) ; résolution par id exact ou label/path/asset
  (ambiguïté -> ids), refs issus des entrées + détails de compaction ; lecture
  texte/CSV/fichier/`tool_output` via `FilesystemTools.read_text_file`
  (blacklist/bornes) et troncature/fichier complet du registre ; asset ->
  métadonnées + renvoi vers « Réinjecter »/épingle (pas de multimodal) ; ref
  inconnu/invalide -> ToolError ; constitution Code mise à jour.
