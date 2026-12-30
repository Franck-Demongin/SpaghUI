# TICKET-04 — Lecture texte/CSV/artefacts bornée et sécurisée

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-30

## Notes / décisions

- `read_resource` résout aussi les refs `file`, `csv`, `text`, `tool_output`
  (détails de compaction compris) ; lecture via `FilesystemTools.read_text_file`
  (blacklist, bornes lignes) et troncature/fichier complet du registre
  (`tools/truncation.py`, `tool_outputs`) ; refs inconnues/ambigües/missing/
  blacklist → `ToolError` actionnable.
- Tests : `test_nex_agent_tool_read_resource.py` (3 tests) couvrant fichier/CSV,
  `tool_output`, asset déjà actif, ref inconnue/fichier manquant/blacklist,
  ref issue d'une compaction + troncature avec fichier complet.
