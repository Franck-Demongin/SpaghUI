# TICKET-01 — Références de ressources typées et suivi actif/compacté

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-30

## Notes / décisions

- Livré : `context_projection.derive_resources(entries)` — refs typées `asset`
  (`asset:<id>`), `file` (`file:<path>`), `tool_output`
  (`tool_output:<path>`), attachments génériques CSV/texte ; labels,
  `active`/`compacted`, `entry_ids`, `compaction_ids` (entrées + détails de
  compaction). `SessionStore` expose `resources` dérivée (non persistée),
  sessions PRD-024 lisibles.
- Révision : suppression complète de `pinned_resources` / état `pinned`
  (décision utilisateur : pas de contrôle utilisateur).
- Tests : `test_nex_agent_resource_refs.py` (2 tests).
