# nex — pack de custom nodes (SpaghUI, fork local)

Pack natif SpaghUI du fork local : **un package = un dossier**, qui regroupe
tous les nœuds maison préfixés `nex_`. Chaque nœud vit dans son propre
sous-dossier (code + README) ; les documents d'usage sont donc à côté du code.

> Pack **local au fork** : source versionnée dans `custom_packs/nex/` sur `main`,
> jamais inclus dans une PR amont. Aucune modification du code cœur.

## Structure du pack

```
custom_packs/nex/
├── README.md              # ce fichier (vue du pack)
├── __init__.py            # agrégateur : NODES + WEB_MODULES
├── nex_loader/            # un sous-dossier par nœud
│   ├── __init__.py        # Node + process
│   └── README.md          # doc du nœud
└── web/                   # assets web servis par SpaghUI
    └── nex_loader/
        └── index.js       # panneau du nœud
```

## Nœuds

| Type | Nom affiché | Doc |
|---|---|---|
| `nex_loader` | nexLoader | [`nex_loader/README.md`](nex_loader/README.md) |
| `nex_ksampler` | nexKSampler | [`nex_ksampler/README.md`](nex_ksampler/README.md) |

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
{"safeMode": false, "enabled": ["nex"], "pendingUninstall": []}
```

Vérifier au démarrage : `[Custom Nodes] nex ... [OK]`.

## Tests

```bash
.venv/bin/python -m unittest discover -s custom_packs/tests
```
