# Source — Pack `nex` et nœud `nexLoader` : source d'image modifiable par MCP (2026-12-26)

> Session d'implémentation du PRD-003 (T01–T03) : analyse du blocage MCP du
> nœud `Load Image` cœur, création du pack `nex`, recette serveur. Source brute,
> immuable.

## Contexte

Suite à l'analyse du blocage de `Load Image` (`source`) via le serveur MCP
(constat déjà présent dans `2026-12-26-fibo2-edit-reference-mcp.md`), l'utilisateur
demande un custom node `nexLoader` (préfixe de pack `nex` pour tous les futurs
nœuds maison) permettant de changer la source d'image via MCP, sans modifier le
cœur.

## Analyse du blocage (faits vérifiés dans le code)

- `nodes/source/__init__.py:141` : nœud `source` = `editor="asset"`, **aucun
  champ déclaré** ; état dans `params.asset` (hash SHA-256 64 hex ou `"demo"`),
  `params.label`, `params.directory`, écrits uniquement par l'UI
  (`image-import.js` → `POST /api/assets` ou `/api/assets/pick`).
- `spaghui_app/web/mcp-graph.js:5-14` (`mcpCanSet`) : seuls les champs déclarés
  `text|select|number|boolean|color` passent, et leur nom ne doit pas contenir
  `path|folder|directory|filename|filepath|file|url|code|…` (liste noire).
- `inspect_tab` classe les clés refusées dans `omitted` ; `edit_tab` lève
  `Unknown or protected parameter: asset`.
- Aucun outil MCP n'importe de média : un hash d'asset n'est utilisable que s'il
  existe déjà dans `data/assets/` (contrôlé par `load_asset`).
- Un nœud custom qui **déclare** un champ texte nommé `source` passe
  naturellement la liste blanche et devient inspectable/éditable via MCP.

## Implémentation livrée (PRD-003)

- Pack `custom_packs/nex/` (suivi sur `main`, copie runtime
  `data/custom_nodes/nex/`, activation `data/custom_nodes_manager.json`) ;
  préfixe `nex_` pour tous les nœuds.
- `nex_loader` (« nexLoader ») : champ `source` (text, défaut `"demo"`, max 64)
  acceptant `"demo"` ou un hash d'asset `[a-f0-9]{64}` du store (via
  `nodes.source.load_asset`), sorties `out`, `out_width`, `out_height` ;
  `uses_node_context=True` sauve `{source,width,height}`.
- Champ caché `label` (`hidden: True`) pour le nom de fichier affiché :
  `context.setParams` exige un champ déclaré, `hidden` le refuse au MCP.
- Panneau `custom_packs/nex/web/index.js` (`replaceFields = true`) : aperçu
  (`/demo.png` ou `/api/assets/{source}/preview`), nom de fichier seul,
  dimensions, bouton **Browse…** → `POST /api/assets/pick` (dialogue Tkinter
  natif du cœur `media_picker`/`pick_directory.py`, mode `image`) → `source` =
  hash + `label` = basename. Aucune route custom.
- README du pack (`custom_packs/nex/README.md`).

## Recette technique (2026-12-26)

- Tests : `custom_packs/tests/test_nex_loader.py` (7 tests) ; total pack 12/12
  OK ; `unittest` cœur 168/168 OK ; lint brain 0 erreur.
- `mcpCanSet` évalué dans Node (vm) : `source` → `true`, `label` (hidden) →
  `false`.
- Serveur de test port 8190 (config `data/server.json` restaurée sur 8189) :
  `[Custom Nodes] nex ... [OK] (1 node(s))` ; `/api/nodes` 372 types ;
  `/api/mcp/nodes` contient `nex_loader`.
- Runs HTTP `/api/runs` : `nex_loader(source="demo")` → `output` terminé avec
  preview ; `source=<asset 64×48>` importé via `POST /api/assets` → terminé ;
  `source="nope"` → échec avec message
  `Source must be "demo" or an imported image ID (64 hexadecimal characters).`
- Recette MCP navigateur (inspect_tab/describe_node/edit_tab/run_tab/undo_edit)
  laissée à la vérification IRL utilisateur après redémarrage du serveur 8189.

## Limites / suite

- L'agent ne peut cibler que des hashes d'assets qu'il connaît (source courante,
  autre nœud, ou fournis) ; lister les assets via MCP serait un ajout cœur.
- Sorties `out_name`, `out_folder`, `out_metadata`, `out_mask` reportées v2.
