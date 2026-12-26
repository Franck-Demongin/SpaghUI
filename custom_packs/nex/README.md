# nex — custom node pack (SpaghUI, fork local)

Pack natif SpaghUI du fork local. Tous les nœuds maison sont regroupés ici avec
le préfixe `nex_` pour rester faciles à identifier dans le Custom Nodes Manager.

> Pack **local au fork** : source versionnée dans `custom_packs/nex/` sur `main`,
> jamais inclus dans une PR amont. Aucune modification du code cœur.

## Nœuds

### `nex_loader` (« nexLoader »)

Chargeur d'image dont la source est modifiable via le serveur MCP, contrairement
au nœud cœur `Load Image`.

- **Champ** : `source` (texte, défaut `"demo"`).
  - `"demo"` → image d'exemple ;
  - hash d'asset de 64 caractères hexadécimaux → image du store local
    `data/assets/` (celles importées par `Load Image` ou via le panneau de `nexLoader`).
  - Le champ caché `label` ne conserve que le nom de fichier d'origine pour
    l'affichage (non exposé au MCP).
- **Sorties** : `out` (Image), `out_mask` (Mask : canal alpha, ou masque blanc
  opaque si l'image n'a pas d'alpha), `out_width` (Width), `out_height` (Height).
- **Panneau du nœud** : aperçu de l'image, nom de fichier seul, dimensions,
  clic sur l'aperçu (dialogue natif Tkinter sur la machine serveur, via
  `POST /api/assets/pick`) ou **glisser-déposer** une image sur le nœud (upload
  `POST /api/assets`) ; dans les deux cas l'image est copiée dans le store
  d'assets et `source` reçoit son hash.

## Installation locale (runtime ignoré par git)

```bash
cd /home/franck/Dev/SpaghUI
rm -rf data/custom_nodes/nex
cp -r custom_packs/nex data/custom_nodes/nex
```

Activer ensuite le pack dans **Custom Nodes Manager → Installed** (bouton
Enable ; redémarrage requis), ou ajouter `"nex"` dans `enabled` de
`data/custom_nodes_manager.json` :

```json
{"safeMode": false, "enabled": ["hello_image_info", "nex"], "pendingUninstall": []}
```

Vérifier au démarrage : `[Custom Nodes] nex ... [OK]`.

## Utilisation MCP

`source` est un champ texte déclaré, aux noms acceptés par le filtre MCP :

1. Inspecter : `inspect_tab` (le champ `source` apparaît dans `params`, jamais
   dans `omitted`) et `describe_node("nex_loader")`.
2. Changer d'image : `edit_tab` avec
   `{"op": "set", "id": "<node_id>", "params": {"source": "<asset hash>"}}`.
3. Relancer : `run_tab` charge la nouvelle image ; `undo_edit` restaure la
   source précédente.

Le hash d'un asset s'obtient depuis le champ `source` courant, depuis le nœud
`Load Image` équivalent, ou en important l'image via l'aperçu (clic) ou le
glisser-déposer sur `nexLoader`.

## Tests

```bash
.venv/bin/python -m unittest discover -s custom_packs/tests
```
