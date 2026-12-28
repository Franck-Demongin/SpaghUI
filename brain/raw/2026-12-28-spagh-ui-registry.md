# Source brute — SpaghUI-Registry (tritant) : dépôt, schéma et soumission

Source consultée le 2026-12-28 : `https://github.com/tritant/SpaghUI-Registry`
(README, `CONTRIBUTING.md`, `schema.json`, branche `catalog` :
`registry.json` et `releases.json`), plus le code local SpaghUI
(`spaghui_app/registry_browser.py`, `pack_installer.py`, `pack_versions.py`,
`custom_nodes_manager.py`, `web/custom-nodes-manager.js`).

## Thèse

Registre public et communautaire des packs de nœuds natifs SpaghUI, indépendant
du cœur. Il ne stocke que des métadonnées ; le code, les releases, la licence et
le support restent dans le dépôt de chaque auteur.

## Points clés (registre distant)

- Dépôt `tritant/SpaghUI-Registry`, licence MIT, branche `main` (entrées
  `packs/<github-login>/<pack-id>.json`, `schema.json`, `CONTRIBUTING.md`) ;
  branche générée `catalog` :
  - `https://raw.githubusercontent.com/tritant/SpaghUI-Registry/catalog/registry.json`
  - `https://raw.githubusercontent.com/tritant/SpaghUI-Registry/catalog/releases.json`
- Schéma v1 (`registry.json`) : `schema_version: 1`, `packs[]` avec exactement
  `id`, `name`, `author`, `description` (≤ 500), `repository`
  (`https://github.com/<owner>/<repo>`), `category`
  (`Image|Video|Audio|Text|3D|Models|Utilities|Other`), `license`,
  `min_spaghui_version` (`X.Y.Z`), `nodes` (`[{id, name}]`, 1–1000, ids
  globalement uniques, regex `[a-zA-Z0-9_-]{1,48}`).
- `id` de pack : `^[a-z0-9][a-z0-9_-]{0,47}$` (nom du dossier d'installation).
- Soumission : formulaire d'issue GitHub (`issues/new?template=submit.yml`),
  identité GitHub de l'auteur de l'issue ; l'automatisation vérifie dépôt public
  + propriétaire + dernière release stable, métadonnées et doublons, puis crée
  une PR ; un mainteneur relit/merge ; le catalogue est régénéré après merge.
  Dépôts d'organisation, transferts, retraits : revue mainteneur séparée.
- Mises à jour : publier une nouvelle release stable dans son dépôt suffit
  (pas de nouvelle soumission), sauf changement de description/compatibilité/
  liste de nœuds (formulaire update).
- Releases actuelles du catalogue (2026-12-28) : 4 packs seulement —
  `spaghui_comfy_converter` 2.0.6, `spaghui_creaprompt` 1.0.4,
  `spaghui_custom_switch` 1.0.0, `spaghui_minimax_h3_extender` 1.2.9
  (tags avec ou sans `v`).
- Le registre ne télécharge/exécute pas le code à la validation ; ce n'est pas
  une certification de sécurité ; les packs tournent avec les privilèges de
  SpaghUI (pas de sandbox). Les erreurs ordinaires vont dans le dépôt du pack.

## Points clés (installation / Manager local SpaghUI 0.1.8)

- Le Manager installe depuis une **release GitHub stable** (`draft=false`,
  `prerelease=false`) : résout le tag → commit SHA, télécharge le ZIP source
  (`codeload.github.com/<owner>/<repo>/zip/<sha>`), exige un unique dossier
  racine et un **`__init__.py` à la racine du pack**, l'extrait dans
  `data/custom_nodes/<pack-id>`, écrit `.spaghui-install.json`
  (`repository`, `version`, `commit`, `source`), active le pack.
- `requirements.txt` optionnel : seules de nouvelles distributions compatibles
  peuvent être ajoutées (pas de remplacement de paquets installés, pas d'URL
  directe) ; l'échec n'est pas rollbacké.
- Vérifie la version SpaghUI (`VERSION`, ex. `0.1.8`) contre
  `min_spaghui_version` (partie numérique `X.Y.Z`) et refuse les collisions
  d'ID de nœuds déjà chargés. Le Manager gère aussi les versions précédentes
  et la mise à jour d'un pack installé (provenance `.spaghui-install.json`).
- `NODES` (mapping `id → Node`) doit correspondre aux `nodes[].id` déclarés ;
  `WEB_MODULES` mappe vers `web/` ; `ROUTES` optionnel via
  `node_extensions.Routes`.
- Le registre ne demande pas de `pack.json` ni de numéro de version interne :
  la version du pack = tag de release GitHub.

## Faits locaux sur notre pack `nex`

- Source dans `custom_packs/nex/` du fork `Franck-Demongin/SpaghUI` (pas un
  dépôt autonome) ; racine avec `__init__.py` (`NODES` : `nex_agent`,
  `nex_loader`, `nex_ksampler` ; `WEB_MODULES`, `ROUTES`), `web/`, READMEs,
  `providers/LICENSE-AI_Studio.txt`, exemples, mais pas de `LICENSE` propre ni
  `requirements.txt` ni `.spaghui-install.json` (normal, installé à la main).
- Le dépôt `SpaghUI` du fork n'a pas `__init__.py` à sa racine (c'est
  l'application) : il n'est pas installable tel quel par le Manager ; il faut
  un dépôt public dédié dont la racine est le pack.
- Dépendances : aucune dépendance pip propre au pack au-delà du cœur SpaghUI
  (`PIL`, `torch`, `safetensors`, `jsonschema` déjà dans `requirements.txt` ;
  `comfy_kitchen` est optionnel en try/except).
- APIs cœur utilisées : `node_extensions.Routes/web` (présent depuis 0.1.4),
  `getGraphSnapshot` (0.1.6+), `getParams`/`setParams`/`getEditorState`/
  `replaceFields`/`icons`/`openImageMenu`/`openMaskPro` (0.1.8), internes
  `diffusion.qwen_runtime` / `krea2_weights` / `qwen_weights` / `sampling`
  pour `nex_ksampler`, `utility_fields`, `color_models`, `nodes.source`.
  Diff fork vs `upstream/main` sur le cœur : uniquement `index.html`/`style.css`
  (cosmétique) ; le pack vise donc SpaghUI ≥ 0.1.8 par prudence.
- `nex_loader`/`nex_agent` web utilisent des globals cœur (`workflow()`,
  `graphNodes`, `definitions`, `iconButton`, `openImageMenu`, `openMaskPro`) en
  plus du contexte d'extension ; `nex_ksampler` s'appuie sur des internes
  `diffusion` (risque de compatibilité aux versions futures).

## Limites

- Le registre README indique encore « Manager installation and updates are
  still in development » alors que le Manager SpaghUI 0.1.8 code déjà
  l'installation/mise à jour depuis `registry.json`/`releases.json`.
- Aucune vérification de code/sécurité par le registre ; les noms/descriptions
  et la compatibilité sont déclaratifs, testés par le mainteneur à la revue.
- Les règles exactes du formulaire d'issue (workflow d'automatisation) n'ont
  pas été lues au-delà de `CONTRIBUTING.md` et du schéma.
