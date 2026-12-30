# TICKET-01 — Références de ressources typées et suivi actif/compacté

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : attendre la validation explicite du PRD-025.

## Objectif

Généraliser les références de ressources (asset/file/tool_output/csv/text) dans
les détails/résumé de compaction et exposer quelles références sont actives ou
compactées dans l'API session.

## Périmètre

- `compaction.py`/`context_projection.py` : structure de références typées
  (`resource_ref` stable : type, id/asset/path, label, étape/source) dérivée des
  détails existants (`image_assets`, `read_files`, `modified_files`, `steps`)
  et des sorties d'outils sauvegardées (`tool_output`) ; ajout additif dans
  `details`/bloc résumé (`<resources>` ou blocs existants étendus).
- Session API : exposer `resources` (actifs dans la projection vs compactés,
  avec référence vers l'entrée/compaction d'origine) ; champ additif
  `pinned_resources` (liste vide par défaut) sur les sessions v2, compatible
  sessions PRD-024.
- Tests sans GPU : extraction/dédoublonnage, cumul sur compactions répétées,
  classification actif/compacté, sessions PRD-024 lisibles.

## Plan d'attaque

- Contexte : PRD-024 `details` et `SessionStore` v2 ; étendre sans casser.
- Étapes : schéma de refs → extraction/classification → API → tests.

## Critères d'acceptation

- [x] PRD-025 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Références typées disponibles et classées actives/compactées.
- [x] Sessions PRD-024 existantes lisibles sans migration.
- [x] Tests ajoutés (`test_nex_agent_resource_refs.py`, 2 tests) ; gates
      `custom_packs/tests` 321/321, `spaghui_app/tests` 179/179.
- [x] Commit atomique `[PRD-025/TICKET-01]`.

## Notes / décisions

- Livré : `context_projection.derive_resources` (refs typées `asset`, `file`,
  `tool_output`, extensible ; `entry_ids`, `compaction_ids`, `active`,
  `compacted`, `pinned`) ; projection accepte `pinned_resources` (bloc
  `resource_ref` après résumé, assets/images ou lignes de référence) ; session
  v2 additive `pinned_resources` (défaut `[]`) et vue `resources` dérivée non
  persistée ; compatibilité sessions PRD-024 par défaut.
