# PRD-003 — Pack custom node `nex` et nœud `nexLoader`

- Référence : PRD-003
- Nature : `feat` (destination : `docs/prds/`) — fonctionnalité locale du fork
- État : terminé
- Date d'ouverture : 2026-12-26
- Validé par l'utilisateur le : 2026-12-26 (cadrage + décisions §5 ; tickets à exécuter sur accord / mode autonomie explicite)
- Branche : aucune PR — implémentation locale directe sur `main` (décision utilisateur, précédent PRD-002)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
>
> **Gate PRD (C-003)** : validé le 2026-12-26 par l'utilisateur (décisions §5
> tranchées). Les tickets sont détaillés et restent `à faire` jusqu'à leur
> exécution.

## 1. Contexte et objectif

Deuxième custom node du fork (après le PoC `hello_image_info`, PRD-002) et
premier nœud d'un **pack `nex`** : tous les futurs nœuds maison partageront le
préfixe `nex_` pour être regroupés dans un seul pack activable/désactivable
dans le Custom Nodes Manager.

**Objectif** : fournir `nexLoader`, un nœud de chargement d'image dont la
**source est modifiable via le serveur MCP** (`inspect_tab`, `describe_node`,
`edit_tab`), là où le nœud cœur `Ouvrir image` (`source`, affiché « Load
Image ») bloque aujourd'hui l'agent.

Faits observés (code + brain) :
- `nodes/source/__init__.py:141` : le nœud `source` a `editor="asset"` et
  **aucun champ déclaré** ; son état est `params.asset` (hash SHA-256 de 64 hex
  ou `"demo"`), `params.label`, `params.directory`, écrits uniquement par l'UI
  (`image-import.js` → `POST /api/assets` ou `/api/assets/pick`).
- `spaghui_app/web/mcp-graph.js:5-14` (`mcpCanSet`) : n'accepte que les champs
  déclarés de nature `text|select|number|boolean|color`, dont le nom ne contient
  pas `path|folder|directory|filename|filepath|file|url|code|…`.
- `mcp-live.js:154-165` (`inspect_tab`) classe les clés refusées dans `omitted`
  ; `mcp-graph.js:225-235` (`edit_tab`) lève `Unknown or protected parameter`.
- `mcp_server.py` n'expose aucun outil d'import média.
- Constat déjà consigné : `brain/notes/fibo2-prompt-vgl.md` § « Pièges outillage
  MCP / workflow » et `brain/raw/2026-12-26-fibo2-edit-reference-mcp.md`.
- Un nœud custom qui **déclare un champ texte au nom autorisé** (`source`)
  réintègre naturellement le champ dans `inspect_tab`/`describe_node` et le rend
  modifiable par `edit_tab` — c'est le levier retenu, sans toucher au cœur.
- Le store d'assets existant (`data/assets/`, hash SHA-256 → PNG/TIFF + sidecar)
  et le sélecteur Tkinter du cœur (`spaghui_app/pick_directory.py` mode `image`,
  appelé par `spaghui_app/media_picker.py` via `POST /api/assets/pick`, Tk 9.0
  disponible ici, `DISPLAY=:0`) sont réutilisés tels quels.
- Le pack `hello_image_info` (`custom_packs/hello_image_info/`) fournit le
  gabarit de contrat : `NODE`/`NODES`, `WEB_MODULES`, source suivie dans
  `custom_packs/` (jamais PR amont), copie runtime dans `data/custom_nodes/`
  (ignoré), activation dans `data/custom_nodes_manager.json`.

## 2. Périmètre

### Inclus

1. **Pack `nex`** (`custom_packs/nex/`) : premier nœud `nex_loader` (nom affiché
   « nexLoader »), export `NODES` (mapping) prêt à accueillir d'autres nœuds
   `nex_*`, README du pack, convention de nommage `nex_*` pour tous les types de
   nœuds et modules web du pack.
2. **Nœud `nex_loader`** :
   - **un seul champ déclaré** : `source` (nature `text`, requis, défaut
     `"demo"`) — nom volontairement sans mot-clé interdit par `mcpCanSet` ; pas
     de champ `label` ;
   - résolution de `source` :
     - `"demo"` → image d'exemple `nodes.source.DEMO` ;
     - hash asset de 64 hexadécimaux → asset existant du store `data/assets/`
       chargé via `nodes.source.load_asset` ;
     - toute autre valeur → erreur explicite et actionnable (asset inconnu ou
       identifiant invalide) ;
   - **sélection de fichier par Tkinter** : bouton **Browse…** dans le panneau
     du nœud → endpoint cœur existant `POST /api/assets/pick` (dialogue natif
     Tk mode `image`, copie dans le store d'assets, réponse
     `{asset, label, directory}`) → `params.source = asset` ; le nom de fichier
     d'origine (`label`, sans le chemin) est conservé dans le paramètre interne
     `params.label` uniquement pour l'affichage du panneau (non déclaré, non
     exposé comme champ MCP) ;
   - sorties **v1** : `out` (Image), `out_mask` (Mask = canal alpha ou blanc
     opaque, comme `Load Image`), `out_width` (number), `out_height` (number) ;
     les autres sorties de `Load Image` (`out_name`, `out_folder`,
     `out_metadata`) sont reportées au backlog v2 ;
   - `uses_node_context=True` : sauvegarde de `{width, height}` (et source) dans
     le contexte nœud pour l'affichage des dimensions dans le panneau ;
   - logique de décodage réutilisée (`nodes.source.load_asset`, `imaging`,
     `alpha_channel` selon besoin) ; aucune dépendance nouvelle ; tests
     unitaires sans GPU.
3. **Comportement MCP démontré** : `inspect_tab` expose `source` dans `params`
   (jamais dans `omitted`) ; `describe_node` liste `source` ;
   `edit_tab` (`{"op":"set", "params":{"source":"<asset hash>"}}`) modifie la
   source et le run suivant charge bien la nouvelle image ; `undo_edit` restaure
   la source précédente.
4. **UI / runtime** :
   - panneau web `custom_packs/nex/web/index.js` (`replaceFields = true`) :
     aperçu de l'image courante (via `/api/assets/{source}/preview` ou
     `/demo.png`), **nom de fichier seul** (pas le chemin), dimensions
     (`width × height`), bouton **Browse…** (appel `POST /api/assets/pick`) ;
     aucune route custom côté serveur n'est nécessaire (endpoints cœur) ;
   - README du pack (installation, activation Manager, redémarrage, usage) ;
   - copie runtime dans `data/custom_nodes/nex/` + activation, smoke serveur
     borné (port de test) et vérification IRL utilisateur.

### Exclus (hors périmètre)

- **Aucune modification du code cœur** (`nodes/`, `spaghui_app/`, `scripts/`,
  `workflow/`, catalogue, `mcp-*.js`, `mcp_server.py`) ; aucune dépendance
  ajoutée.
- Aucune PR amont, aucun worktree PR, aucun push vers `upstream` : pack local
  du fork sur `main`.
- **Pas d'accès à un chemin arbitraire du disque** : `source` n'accepte que
  `"demo"` ou un hash d'asset existant du store `data/assets/` ; pas de dossier
  d'entrées séparé, pas de copie hors store, pas de chemin dans un champ.
- Pas d'upload MCP, pas de champ `label` éditable, pas de refonte du Custom
  Nodes Manager, pas de compatibilité ComfyUI, pas de remplacement du nœud
  `Load Image` cœur.
- Pas de changement du comportement de `hello_image_info` ; pas de publication
  registry.

## 3. Contraintes techniques

- Python 3.13, PIL + stdlib uniquement ; pas de réseau.
- Contrat `CustomNodesManager` : dossier `custom_packs/nex/__init__.py`
  exportant `NODES` (mapping), IDs de nœuds globalement uniques préfixés
  `nex_`, `WEB_MODULES` pour le JS, `web/` dans le pack.
- **Compatibilité MCP obligatoire** : champ `source` déclaré `text` (ou
  `select`), nom hors liste noire `mcpCanSet` (regex
  `path|folder|directory|filename|filepath|file|url|code|…`), pas de
  `hidden`/`readOnly`. Ce critère fait partie de la recette.
- Validation de `source` : `"demo"` ou hash strictement `[a-f0-9]{64}` existant
  dans `data/assets/` (contrôle délégué à `nodes.source.load_asset`, qui lève
  une erreur si l'asset manque) ; aucune lecture de chemin fourni par
  l'utilisateur ou l'agent en dehors du store.
- Aucune route serveur custom : réutilisation de `POST /api/assets/pick`,
  `GET /api/assets/{asset}/preview`, `GET /demo.png`.
- `data/` reste ignoré (assets, custom nodes runtime) ; `custom_packs/nex/` est
  suivi sur `main` local uniquement.
- Tests sans serveur pour la logique Python (`custom_packs/tests/test_nex_loader.py`) ;
  smoke serveur borné sur port de test dédié (pas de perturbation de la config
  utilisateur au-delà de l'activation du pack) ; `unittest` cœur et lint brain
  restent au vert.
- Aucun secret, poids, image utilisateur ni fichier de `data/` commité.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Script de synchronisation `custom_packs/` → `data/custom_nodes/` (mutualisé avec `hello_image_info`) | reporté | déjà noté au PRD-002 ; à évaluer si le pack `nex` accumule des nœuds |
| Découverte des assets (hashes disponibles) via MCP | reporté | aujourd'hui l'agent obtient le hash depuis `source` courant ou l'utilisateur ; un outil/listing MCP serait un ajout cœur, hors périmètre |
| Sorties `Load Image` complètes (`out_name`, `out_folder`, `out_metadata`) | reporté v2 | décision utilisateur : v1 = `out`, `out_mask`, `out_width`, `out_height` |
| Support des vidéos/audios dans `nex_loader` | reporté | hors objectif image ; futurs nœuds `nex_*` dédiés |
| Galerie multi-images / lot dans un seul nœud | reporté | à réévaluer après usage MCP réel |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision | Date |
|---|---|---|---|---|
| 1 | Nommage pack/nœud | tranché (validé utilisateur) | pack `nex` (`custom_packs/nex/`), ID `nex_loader`, nom affiché `nexLoader`, préfixe `nex_` imposé à tous les futurs nœuds du pack | 2026-12-26 |
| 2 | Sémantique de `source` | tranché (validé utilisateur) | `"demo"` ou hash d'asset (64 hex) du store `data/assets/` ; aucune autre valeur ; pas de dossier d'entrées séparé | 2026-12-26 |
| 3 | Champs | tranché (validé utilisateur) | `source` seul (text, requis, défaut `"demo"`) ; pas de champ `label` éditable ; nom de fichier conservé dans un champ caché `label` (`hidden: True`, refusé par `mcpCanSet`) pour l'affichage seulement | 2026-12-26 |
| 4 | Sorties v1 | tranché (validé utilisateur) | `out` (Image), `out_mask` (Mask, canal alpha/blanc opaque comme `Load Image`), `out_width`, `out_height` ; `out_name`/`out_folder`/`out_metadata` reportés v2 | 2026-12-26 |
| 5 | Sélecteur Tkinter | tranché (validé utilisateur) | bouton **Browse…** → `POST /api/assets/pick` (dialogue Tk mode `image` du cœur) → store d'assets → `source` = hash ; aucune route custom | 2026-12-26 |
| 6 | Panneau web | tranché (validé utilisateur) | aperçu image + nom de fichier seul (pas le chemin) + dimensions (`width × height`) + bouton Browse… | 2026-12-26 |
| 7 | Branche d'implémentation | tranché (validé utilisateur) | implémentation directe sur `main` locale (précédent PRD-002), sans PR amont | 2026-12-26 |
| 8 | Test de recette MCP | tranché (proposé) | smoke navigateur : `inspect_tab` (`source` dans `params`), `describe_node` (champ listé), `edit_tab` set `source` → `run_tab` charge la nouvelle image, `undo_edit` restaure | 2026-12-26 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | `tickets/TICKET-01-pack-nex-loader-python.md` — pack `nex`, nœud `nex_loader` (résolution `source` demo/asset, sorties `out`/`out_width`/`out_height`, validation), tests unitaires | — | validé |
| T02 | `tickets/TICKET-02-panneau-web-readme.md` — `web/index.js` (aperçu, nom de fichier, dimensions, bouton Browse… via `/api/assets/pick`), README du pack | T01 | validé |
| T03 | `tickets/TICKET-03-runtime-smoke-mcp.md` — copie runtime + activation, smoke serveur borné, preuve MCP (`inspect_tab`/`describe_node`/`edit_tab`/`run_tab`/`undo_edit`), mise à jour `STATUS.md`/`CHANGELOG.md`/brain | T01, T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur le 2026-12-26.
- [x] Tous les tickets validés (gate au vert, commit référencé `[PRD-003/TICKET-NN]`).
- [x] Critères de réussite observés : tests unitaires du pack OK (14/14), `unittest` cœur OK (168/168), lint brain 0 erreur, smoke serveur (pack chargé, `nex_loader` visible, runs demo/asset/erreur), recette IRL utilisateur OK (source changée via MCP, aperçu cliquable, glisser-déposer, dimensions, sortie `out_mask`).
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, `docs/prds/README.md`, README du pack, `brain/notes/nex-loader.md` + sources brutes).
- [x] Aucune modification du cœur ; `data/` non commité.

## 7. Validation et clôture

PRD terminé et validé par l'utilisateur le 2026-12-26. Livré : pack `nex`
(`custom_packs/nex/`, copie runtime `data/custom_nodes/nex/`), nœud `nex_loader`
(`source` modifiable via MCP, sorties `out`/`out_mask`/`out_width`/`out_height`),
panneau web (aperçu cliquable → dialogue Tkinter, glisser-déposer, nom de
fichier seul, dimensions en JS), README, 14 tests pack.

Commits : `6c57811` (cadrage), `1769849` (T01), `8bba244` (T02), `6302ba0`
(T03 + brain/docs), puis ajustements IRL `36c7e6e` (dimensions JS), `fa89342`
(aperçu cliquable), `e892858` + `ce778bf` (dépôt d'image, retrait Browse,
README), `7778ede` (sortie masque). Gates : `custom_packs/tests` 14/14,
`unittest` cœur 168/168, `check_install.py --mode cuda --require-cuda` OK,
lint brain 0 erreur, smoke serveur 8190 OK (372 types, `nex ... [OK]`).
Recette IRL utilisateur validée le 2026-12-26. Aucun push vers `origin/main`
en attente d'accord explicite.
