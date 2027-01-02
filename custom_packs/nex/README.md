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
│   ├── runtime.py         # façade AgentRuntime (composition des mixins, ~140 l.)
│   ├── runtime_support.py # constantes + helpers stats/contexte/pièces jointes
│   ├── sandbox.py         # SandboxMixin (workspace + navigateur de projets)
│   ├── session_ops.py     # SessionOpsMixin (CRUD/config/édition sessions)
│   ├── turn_runner.py     # TurnRunnerMixin (démarrage/stream/outils/compaction/stop)
│   ├── prompt_repair.py   # PromptRepairMixin (repair_prompt/last_assistant)
│   ├── providers/state.py # ProviderStateMixin (settings/catalogue/payloads)
│   ├── providers/lifecycle.py # ProviderLifecycleMixin (release/unload/cancel)
│   ├── tools/runner.py    # ToolsHitlMixin (tools + approbations HITL)
│   ├── routes.py          # /api/nex_agent/* (scopes ateliers uniquement)
│   ├── images.py          # assets images : validation, normalisation, data URI
│   ├── prompt_store.py    # manifeste + prompts .md externalisés + overrides + schémas
│   ├── prompts.py         # composition hiérarchique + nettoyage/validation jsonschema
│   ├── prompts/           # prompts par défaut + manifest.toml + schemas/ + ateliers/
│   ├── examples/          # exemple de brouillon sandbox Code
│   ├── VERSION            # version SemVer de travail de nexAgent (0.7.0)
│   ├── version.py         # lecture/validation de VERSION
│   ├── settings.example.toml
│   ├── tools.example.toml
│   └── README.md          # doc du nœud
├── web/                   # assets web servis par SpaghUI
│   ├── assets/
│   │   ├── tokens.css     # design tokens --nex-* (dark + light, PRD-039)
│   │   ├── nex-ui.css     # styles des composants du pack (PRD-039)
│   │   ├── README.md      # conventions tokens / thèmes / gates
│   │   └── icons/         # pack d'icônes SVG (un fichier par icône + icons.css)
│   ├── shared/            # pack-level uniquement (≥ 2 nœuds)
│   │   ├── icons.js       # helper partagé du pack d'icônes (iconSvg/iconEl/iconUrl)
│   │   ├── render-source.js # import/récupération de rendus (nex_agent + nex_loader)
│   │   ├── styles.js      # chargeur des feuilles + helpers data-theme
│   │   └── README.md      # règle de propriété pack-level
│   ├── nex_loader/
│   │   ├── index.js       # panneau du nœud
│   │   └── workflow-images.js # inventaire images workflow (interne loader)
│   └── nex_agent/
│       ├── index.js       # orchestrateur mince (mini-carte, shell, onglets, glue)
│       ├── shell.js       # coquille modale commune (onglets, overlays, els)
│       ├── atelier-template.js # gabarit d'atelier (sidebar, composer, slots)
│       ├── selection-bar.js # barre provider/modèle/Thinking mutualisée
│       ├── shared/        # interne nexAgent (shell + ateliers)
│       │   ├── active-atelier.js, atelier-mounts.js, autoscroll.js
│       │   ├── compaction.js, composer-attachments.js, context-stats.js, flow-status.js, format.js, http.js
│       │   ├── markdown.js, message-actions.js, message-attachments.js
│       │   ├── message-nav.js, message-view.js, modal-controls.js
│       │   ├── provider-config.js, search-bar.js, selection-actions.js, segments.js
│       │   ├── session-state.js, session-turn.js, thinking.js, toast.js
│       ├── ateliers/
│       │   ├── prompt.js  # atelier Prompt (pane, sessions, images, validation)
│       │   ├── chat.js    # atelier Chat (sessions, brouillon, titre)
│       │   └── code.js    # atelier Code (sessions, sandbox, approbations)
└── examples/
    └── icons.html         # bibliothèque compacte d'icônes (grille, recherche/filtres, détail)
```


## Organisation des modules web (PRD-037, 2027-01-02)

Règle de propriété **souple** : un composant spécifique à un nœud vit dans le
dossier de ce nœud (`web/<node>/`, ou `web/<node>/shared/` s'il est partagé
entre plusieurs ateliers/écrans du même nœud) ; dès qu'un composant devient
utile à plusieurs nœuds, il migre dans `web/shared/` (pack-level). Aucun
module propre à un seul nœud ne réside dans `web/shared/`.

- `web/shared/` : `icons.js`, `render-source.js`, `styles.js` (consommés par
  `nex_agent` et `nex_loader`) — voir `web/shared/README.md`.
- `web/nex_agent/shared/` : modules internes partagés entre le shell
  `nex_agent` et ses ateliers (gabarit/Chat/Prompt/Code), dont
  `message-actions.js` (barre d'actions de message PRD-035),
  `message-attachments.js` (icône/badge + popover/zoom pièces jointes PRD-038)
  et `composer-attachments.js` (sélecteur unique + tri automatique + contrôleur
  partagé composeur/édition PRD-044/PRD-045) ; `search-bar.js` (barre de
  recherche partagée PRD-047, Chat + menu providers/models).
- `web/nex_loader/` : `index.js` + `workflow-images.js` (spécifique loader).
- `web/assets/icons/` : assets pack-level (PRD-036).
- `web/assets/tokens.css` + `web/assets/nex-ui.css` : design tokens et styles
  pack-level (PRD-039) — voir `web/assets/README.md` (catégories, thèmes
  dark/light, gates).
- Garde-fou : `custom_packs/tests/test_nex_web_structure.py` (liste blanche
  `web/shared/`, imports relatifs résolus, pas de dépendance loader →
  nex_agent).

## Version de `nexAgent`

`nexAgent` porte sa propre version de travail **SemVer** dans
`custom_packs/nex/nex_agent/VERSION` (actuellement **`0.7.0`**), indépendante
du `VERSION` racine de SpaghUI (version amont) et **sans tag git du dépôt**.
`nex_agent/version.py` lit et valide ce fichier, `/api/nex_agent/providers`
expose un champ additif `version`, et l'en-tête de l'éditeur affiche
discrètement `v0.7.0` à côté de `◉ nexAgent`.

Règles de bump : `PATCH` corrections/UI ; `MINOR` nouveau PRD/fonctionnalité
rétrocompatible ; `MAJOR` rupture session/API/structure. Le bump se fait dans
le même commit que le changement, avec mention dans `CHANGELOG.md` et le
README du nœud ; ne jamais toucher au `VERSION` racine ni créer de tag de
dépôt pour cela.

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

- [`examples/icons.html`](examples/icons.html) — bibliothèque autonome
  (offline) des icônes SVG du cœur (`spaghui_app/web/`) et des assets du pack
  `nex` (`web/assets/icons/`) : grille compacte de cartes centrées 24×24,
  recherche en en-tête et filtres (portée Cœur/Pack nex/Legacy, node/usage),
  colonne de détail escamotable en overlay (3 tailles 24/48/96, métadonnées,
  nodes/usages, tags, code SVG copiable), thèmes **sombre/clair** avec bascule
  en en-tête et préférence persistée (`spaghui.icons.theme`). À ouvrir
  directement dans un navigateur ou depuis la carte
  [`docs/README.md`](../../docs/README.md).
- [`web/assets/icons/README.md`](web/assets/icons/README.md) — conventions
  d'ajout d'une icône, usage JS inline (`iconSvg`) et CSS (`mask`), provenance.

## Pack d'icônes (PRD-036, 2027-01-02)

Toutes les icônes SVG de l'UI `nex` sont centralisées dans
`web/assets/icons/` (un fichier `name.svg` par icône, `viewBox 24×24`,
`id="icon-name"`, `currentColor`, sans `width`/`height` fixes) et servies sans
modification du cœur via `/nodes/<kind>/web/assets/icons/...`.

- **JS inline** : `web/shared/icons.js` expose `iconSvg(name, options)`
  (retourne un `<svg><use href="…/name.svg#icon-name">` synchrone),
  `iconEl(name)` / classes `.nxi .nxi-<name>` pour les masques CSS,
  `iconUrl(name)` et `ensureIconStyles()` (injection unique de `icons.css`),
  avec validation stricte des noms `[a-z0-9-]+`.
- **CSS** : `icons.css` définit `.nxi-svg` (taille `1em`, `currentColor`) et
  les classes `.nxi-<name>` (`-webkit-mask`/`mask` + `background-color:
  currentColor`) pour une utilisation directe dans les feuilles de style.
- **Périmètre migré** : icônes du gabarit d'atelier (send/stop, chevrons
  sidebar/navigation), Chat (sessions, nouvelle session, recherche, globe web
  tools, settings), barre de sélection provider/modèle (en-têtes et capacités),
  Prompt/Code legacy et boutons du panneau `nex_loader` (upload, galerie,
  preview). Glyphes Unicode et disques CSS du rail restent inchangés.
- **Garde-fous/tests** : `test_nex_icons_pack.py` valide conventions SVG/CSS,
  absence de chemins SVG inline dans les consommateurs, helper Node et rendu
  headless (`<use>` + `currentColor`, masque CSS, service HTTP des assets) ;
  catalogue `examples/icons.html` synchronisé.
