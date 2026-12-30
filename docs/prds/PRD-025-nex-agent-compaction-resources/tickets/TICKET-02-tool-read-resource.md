# TICKET-02 — Outil `read_resource` piloté par le modèle + injection image vision

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-30

## Objectif

Permettre au modèle de demander lui-même une ressource compactée via
`read_resource(ref)` (Prompt et Code) et réinjecter une image asset dans le
contexte suivant lorsqu'il est vision, sans aucune action utilisateur.

## Plan d'attaque / livré

- `tools/resources.py` : `resolve_resource(record, ref)`, `asset_is_active`,
  `build_resource_tool(project_root, record)` (lecture seule, mutating=False) ;
  assets → métadonnées/instruction d'attachement ; textes/CSV/artefacts via
  `FilesystemTools.read_text_file`.
- Runtime `_run_turn` : après un résultat `read_resource` sur asset et si le
  modèle est vision et l'asset pas déjà actif → entrée brute synthétique
  `role=user` avec `attachments` + `ChatMessage("user", note, images=[data_uri])`
  ajouté à `chat.history` pour l'appel suivant ; anti-doublon
  (`already present in the active context`), non-vision = métadonnées seules.
- Aucun routage `restore`/`pin` ni état `pinned_resources`.
- Tests : `test_nex_agent_read_resource_runtime.py` (3 tests : vision injecté,
  non-vision sans image, 2e demande sans doublon) + `test_nex_agent_tool_read_resource.py`.
