# TICKET-01 — Références de ressources typées et suivi actif/compacté

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : à faire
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

- [ ] PRD-025 validé par l'utilisateur (date) avant exécution.
- [ ] Références typées disponibles et classées actives/compactées.
- [ ] Sessions PRD-024 existantes lisibles sans migration.
- [ ] Tests ajoutés ; gates `custom_packs/tests`, `spaghui_app/tests`.
- [ ] Commit atomique `[PRD-025/TICKET-01]`.

## Notes / décisions
