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
├── nex_ksampler/          # KSampler drop-in + Krea 2 FP8 scaled
├── nex_agent/             # socle providers, ateliers, outils, runtime, routes, prompts
│   ├── __init__.py        # Node nex_agent + process
│   ├── providers/         # socle providers (adapté AI Studio, MIT)
│   ├── ateliers/          # contrat + registre Chat/Prompt/Code (rôle, outils, UI)
│   ├── tools/             # registre d'outils, fichiers, blacklist, validation
│   ├── sessions.py        # sessions isolées par atelier (data/nex_agent/sessions)
│   ├── runtime.py         # tours, boucle tool-calling, HITL, audit, VRAM
│   ├── routes.py          # /api/nex_agent/* (scopes ateliers uniquement)
│   ├── images.py          # assets images : validation, normalisation, data URI
│   ├── prompt_store.py    # manifeste + prompts .md externalisés + overrides + schémas
│   ├── prompts.py         # composition hiérarchique + nettoyage/validation jsonschema
│   ├── prompts/           # prompts par défaut + manifest.toml + schemas/ + ateliers/
│   ├── examples/          # exemple de brouillon sandbox Code
│   ├── settings.example.toml
│   ├── tools.example.toml
│   └── README.md          # doc du nœud
├── web/                   # assets web servis par SpaghUI
│   ├── nex_loader/
│   │   └── index.js       # panneau du nœud
│   ├── nex_agent/
│   │   ├── index.js       # modale nexAgent + atelier Prompt legacy
│   │   ├── shell.js       # coquille modale commune (onglets, overlays)
│   │   ├── atelier-template.js # gabarit d'atelier (sidebar, composer, slots)
│   │   ├── selection-bar.js # barre provider/modèle/Thinking mutualisée
│   │   ├── ateliers/
│   │   │   ├── chat.js    # atelier Chat (sessions, brouillon, titre)
│   │   │   └── code.js    # atelier Code (sessions, sandbox, approbations)
│   └── shared/
│       └── session-state.js # session active persistée par atelier
└── examples/
    └── icons.html         # catalogue autonome des icônes SVG de l'UI (cœur + nex)
```

## Nœuds

| Type | Nom affiché | Doc |
|---|---|---|
| `nex_loader` | nexLoader | [`nex_loader/README.md`](nex_loader/README.md) |
| `nex_ksampler` | nexKSampler | [`nex_ksampler/README.md`](nex_ksampler/README.md) |
| `nex_agent` | nexAgent | [`nex_agent/README.md`](nex_agent/README.md) |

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

Pour `nexAgent`, créer ensuite `data/nex_agent/settings.toml` (exemple :
[`nex_agent/settings.example.toml`](nex_agent/settings.example.toml)) — voir
[`nex_agent/README.md`](nex_agent/README.md).

## Tests

```bash
.venv/bin/python -m unittest discover -s custom_packs/tests
```

## Références UI

- [`examples/icons.html`](examples/icons.html) — page autonome (offline) qui
  catalogue les icônes SVG utilisées par l'UI cœur (`spaghui_app/web/`) et le
  pack `nex` : aperçus, sources, snippets `<svg>` copiables et rappel des styles
  (stroke 1.7 / `currentColor` pour le cœur, `fill="currentColor"` pour
  `nexAgent`). À ouvrir directement dans un navigateur ou depuis la carte
  [`docs/README.md`](../../docs/README.md).
