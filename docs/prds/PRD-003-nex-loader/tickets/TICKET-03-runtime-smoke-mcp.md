# TICKET-03 — Runtime, smoke serveur et preuve MCP de `nexLoader`

- PRD : PRD-003-nex-loader
- Statut : à faire
- Dépend de : `TICKET-01`, `TICKET-02`
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-003
> et clôture de T01/T02 (sauf mode autonomie explicitement accordé).

## Objectif (atomique)

Le pack `nex` est installé/activé dans le runtime local, le serveur de test le
charge, et la recette MCP navigateur démontre que `source` est inspectable,
modifiable et réversible via `inspect_tab`/`describe_node`/`edit_tab`/
`run_tab`/`undo_edit`.

## Périmètre

- Copie `custom_packs/nex/` → `data/custom_nodes/nex/` (ignoré) et activation
  dans `data/custom_nodes_manager.json` (pack `nex` ajouté à `enabled`).
- Smoke serveur borné sur port de test dédié : pack chargé (`[Custom Nodes] nex
  ... [OK]`), nœud `nex_loader` visible dans le catalogue (total +1), asset web
  servi.
- Recette MCP dans le navigateur (Live MCP) : `describe_node("nex_loader")`
  liste le champ `source` ; `inspect_tab` montre `source` dans `params` (jamais
  dans `omitted`) ; `edit_tab` `{"op":"set","params":{"source":"<autre asset>"}}`
  change la source ; `run_tab` charge la nouvelle image (dimensions/rendu
  distincts) ; `undo_edit` restaure la source précédente.
- Documentation : `STATUS.md` (PRD-003), `CHANGELOG.md`, `docs/prds/README.md`
  (état), note brain sur le contournement MCP (`Load Image` cœur) et le pack
  `nex`.

Hors périmètre : modification du cœur, PR amont, publication registry.

## Plan d'attaque

- Contexte / faits observés :
  - `data/custom_nodes_manager.json` :
    `{"safeMode": false, "enabled": [...], "pendingUninstall": []}` ;
    `hello_image_info` déjà activé.
  - Smoke modèle PRD-002 : serveur de test port 8190, config `data/server.json`
    restaurée après arrêt.
- Étapes :
  1. Copier le pack et activer ; redémarrer le serveur de test ; vérifier les
     logs de chargement et `/api/mcp/nodes` (via `inspect_tab`/`describe_node`).
  2. Exécuter la recette MCP navigateur avec un workflow temporaire
     `nexLoader` → `Preview Image` (ou workflow de test) et deux images
     distinctes dans le store.
  3. Rédiger la note brain (connaissance durable : `Load Image` cœur non
     modifiable par MCP, `nexLoader` comme contournement) ; mettre à jour
     `STATUS.md`, `CHANGELOG.md`, `docs/prds/README.md`.
  4. Arrêter le serveur de test, restaurer la config runtime.
- Vérification prévue : logs `[Custom Nodes] nex ... [OK]`, réponses MCP
  ci-dessus, `unittest` cœur, `custom_packs/tests`, lint brain.

## Critères d'acceptation

- [ ] Pack copié et activé ; serveur de test le charge (`[OK]`).
- [ ] `describe_node`/`inspect_tab` exposent `source` (pas dans `omitted`).
- [ ] `edit_tab` change `source` et `run_tab` charge la nouvelle image ;
      `undo_edit` restaure.
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`,
      `docs/prds/README.md`, note brain).
- [ ] Gate(s) au vert : `unittest`, `custom_packs/tests`, lint brain.
- [ ] Commit atomique référencé `[PRD-003/TICKET-03]`.

## Notes / décisions

À remplir à l'exécution.
