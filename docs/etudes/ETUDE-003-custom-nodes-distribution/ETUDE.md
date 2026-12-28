# ETUDE-003 — Diffusion de nos custom nodes (SpaghUI-Registry)

> Mécanisme « Étude » : demandes exploratoires ou sujets flous/vaste, plus
> légers qu'un PRD. Pas de tickets ; le livrable est le document ci-dessous +
> l'implémentation si validée. Numérotation `ETUDE-NNN` attribuée au lancement
> (compteur propre, distinct du `PRD-NNN`). Conduite du mécanisme et frontière
> étude-vs-PRD : `docs/etudes/README.md`.
>
> **Gate (C-003)** : une étude à l'état `brouillon` est une **proposition**.
> Aucune implémentation (§6), aucune branche et aucun code/commit avant validation
> explicite de l'utilisateur (accord sur §4-§5).

- Référence : ETUDE-003
- État : brouillon
- Date : 2026-12-28
- Demandeur : utilisateur
- Validée par l'utilisateur le : —
- Branche (si implémentation) : —

## 1. Demande

Pause côté produit : l'utilisateur veut étudier la **diffusion de nos nodes**,
en particulier le dépôt communautaire [`tritant/SpaghUI-Registry`](https://github.com/tritant/SpaghUI-Registry)
(tenu par tritant, contributeur actif de SpaghUI). Questions : comment le
registre fonctionne, ce qu'il faut fournir/exécuter pour y publier notre pack
`nex`, les contraintes de compatibilité/versionnage, et si c'est pertinent et
faisable sans casser notre organisation locale.

Contraintes : pas de publication ni dépôt externe sans accord explicite de
l'utilisateur ; le fork local garde son organisation (`custom_packs/nex/` reste
la source de développement) ; le code publié doit être compatible avec SpaghUI
amont (pas seulement notre fork).

Points à trancher (voir §5) : dépôt dédié et nom, licence/notices, périmètre du
pack (`nex` unique vs split), version minimale SpaghUI, version initiale/tag,
catégorie/description, stratégie de synchronisation fork ↔ dépôt public,
validation amont avant publication.

## 2. Recherches

Sources : `brain/notes/spagh-ui-registry.md` +
`brain/raw/2026-12-28-spagh-ui-registry.md` (dépôt registre, README,
CONTRIBUTING, schema, catalog), code local `spaghui_app/registry_browser.py`,
`pack_installer.py`, `pack_versions.py`, `custom_nodes_manager.py`,
`web/custom-nodes-manager.js`, état du pack `custom_packs/nex/` et comparaison
`upstream/main` (tags 0.1.4–0.1.8).

### 2.1 Le registre

- Indépendant du cœur, dépôt `tritant/SpaghUI-Registry` (MIT), catalogues générés
  sur la branche `catalog` : `registry.json` et `releases.json` (URLs raw lues
  par SpaghUI 0.1.8).
- Manifeste source par auteur : `packs/<github-login>/<pack-id>.json`, schéma v1
  strict : `id` (slug lowercase 1–48), `name`, `author`, `description` ≤ 500,
  `repository` (URL GitHub publique), `category` dans
  `Image|Video|Audio|Text|3D|Models|Utilities|Other`, `license`,
  `min_spaghui_version` (`X.Y.Z`), `nodes` (`[{id, name}]`, 1–1000, IDs
  globalement uniques).
- Soumission par formulaire d'issue GitHub (`submit.yml`) : identité = compte
  GitHub auteur de l'issue ; vérifications automatiques dépôt public +
  propriétaire + dernière **release stable** + métadonnées/doublons → PR →
  revue d'un mainteneur → merge → régénération du catalogue. Dépôts
  d'organisation/transferts/retraits : revue mainteneur séparée. Mises à jour :
  nouvelle release stable dans le dépôt du pack (pas de nouvelle soumission),
  sauf changement description/compatibilité/liste de nœuds (formulaire update).
- Ce n'est pas une revue de code/sécurité : packs exécutés avec les droits de
  SpaghUI, sans sandbox ; le mainteneur relit le pack à la soumission.
- État du catalogue au 2026-12-28 : 4 packs (`spaghui_comfy_converter`,
  `spaghui_creaprompt`, `spaghui_custom_switch`, `spaghui_minimax_h3_extender`),
  aucun `nex` ; tags avec ou sans préfixe `v` (ex. `2.0.6`, `v1.2.7`). Le
  README du registre dit encore que l'installation/MAJ du Manager est « in
  development », alors que SpaghUI 0.1.8 l'implémente déjà.

### 2.2 Ce que le Manager SpaghUI 0.1.8 exige

- Release GitHub **stable** (`draft=false`, `prerelease=false`), résolue en
  commit SHA ; téléchargement du ZIP source (`codeload.github.com/.../zip/<sha>`),
  extraction d'un unique dossier racine, **`__init__.py` à la racine du dépôt du
  pack** ; installation dans `data/custom_nodes/<pack-id>`, activation,
  provenance `.spaghui-install.json` (repository, version, commit, source).
- `requirements.txt` optionnel : seules de nouvelles distributions compatibles
  peuvent être ajoutées (pas de remplacement de paquets installés, pas d'URL
  directe) ; un échec n'est pas rollbacké.
- Vérification de version : `VERSION` SpaghUI (ici `0.1.8`) comparée à
  `min_spaghui_version` (partie numérique X.Y.Z) ; refus des collisions d'ID de
  nœuds déjà chargés ; gestion des versions précédentes/MAJ via releases.
- Aucun `pack.json`/version interne demandé : la version du pack est le tag de
  release. `NODES` doit correspondre aux `nodes[].id` déclarés ;
  `WEB_MODULES` et `ROUTES` (node_extensions.Routes) sont supportés.

### 2.3 État de notre pack `nex`

- Source suivie : `custom_packs/nex/` (fork `Franck-Demongin/SpaghUI`), pas un
  dépôt autonome ; racine avec `__init__.py` exportant `NODES`
  (`nex_agent`, `nex_loader`, `nex_ksampler`), `WEB_MODULES`, `ROUTES`, `web/`,
  READMEs, `nex_agent/providers/LICENSE-AI_Studio.txt`, `examples/icons.html` ;
  pas de `LICENSE` racine propre ni `requirements.txt`.
- Le dépôt du fork SpaghUI n'a **pas** `__init__.py` à sa racine (c'est
  l'application) : le Manager refuse un ZIP sans `__init__.py` racine. Un dépôt
  public **dédié au pack** est donc nécessaire (racine = contenu de
  `custom_packs/nex/`), avec release stable.
- Dépendances : aucune pip propre au-delà du cœur SpaghUI (`PIL`, `torch`,
  `safetensors`, `jsonschema` déjà dans `requirements.txt` ; `comfy_kitchen`
  optionnel en try/except) → `requirements.txt` a priori inutile.
- Compatibilité cœur : diff fork vs `upstream/main` limité à
  `spaghui_app/web/index.html`/`style.css` (cosmétique) ; APIs utilisées :
  `node_extensions.Routes/web` (≥ 0.1.4), `getGraphSnapshot` (≥ 0.1.6),
  `getParams`/`setParams`/`getEditorState`/`replaceFields` + globals cœur
  (`iconButton`, `openImageMenu`, `openMaskPro`, `workflow()`, `graphNodes`,
  `definitions`) pour les UIs (0.1.8), internes `diffusion.qwen_runtime` /
  `krea2_weights` / `qwen_weights` / `sampling` pour `nex_ksampler` → viser
  **`min_spaghui_version = "0.1.8"`** par prudence.
- Points de fragilité à la relecture : `nex_ksampler` s'appuie sur des internes
  `diffusion` (risque de casse aux versions futures) ; `nex_loader`/`nex_agent`
  web utilisent des globals cœur non contractuels en plus du contexte
  d'extension ; `nex_agent` docs/exemples contiennent des chemins locaux
  (`/home/franck/Dev/SpaghUI`, `~/Dev/PolyStrata`, `~/Dev/Basalt`) à généraliser
  pour un dépôt public ; `README.md` du pack se dit « pack local au fork » à
  adapter ; tests actuellement dans `custom_packs/tests/test_nex_*.py` hors
  pack (à déplacer/adapter ou laisser hors dépôt public).

## 3. Analyse de faisabilité

| Point | Conclusion | Effort / risque |
|---|---|---|
| Visibilité communautaire | Réelle mais registre jeune (4 packs, 2 étoiles) ; installation intégrée au Manager 0.1.8 | faible |
| Dépôt dédié | **Obligatoire** (racine du dépôt = pack avec `__init__.py`, ZIP GitHub) ; dépôt personnel `Franck-Demongin/<nom>` public, pas d'organisation (revue mainteneur supplémentaire) | faible |
| Identifiants | `id = nex` valide et libre ; nœuds `nex_loader`, `nex_ksampler`, `nex_agent` valides et uniques (aucune collision dans le registre actuel) ; `nex`/`nex_loader`/etc. stables dans les workflows | faible |
| Licence/notices | Licence racine MIT à ajouter (le fork est MIT ; code providers adapté AI Studio MIT avec `providers/LICENSE-AI_Studio.txt` ; icônes SVG du cœur MIT) ; auteur/copyright à définir | faible |
| Dépendances | Aucune dépendance pip propre ; `requirements.txt` inutile | nul |
| Compatibilité | SpaghUI amont 0.1.8 suffit (API présentes), mais `nex_ksampler` dépend d'internes `diffusion` et les UIs de globals cœur → tester sur une installation amont propre avant publication ; risque de casse aux montées de version | moyen |
| Packaging/version | Release stable initiale (ex. `1.0.0`), pas de `pack.json` ; tag = version ; mises à jour par nouvelles releases | faible |
| Synchronisation | Source actuelle dans `custom_packs/nex/` du fork ; dépôt public séparé à tenir à jour (copie manuelle, script/subtree, ou développement dans le dépôt public puis copie runtime) ; risque de divergence | faible-moyen |
| Soumission | Formulaire d'issue GitHub par le compte propriétaire (`Franck-Demongin`) ; automatisation + revue mainteneur ; délai de propagation catalogue (jusqu'à ~24 h selon README) | faible, action humaine |
| Contenu/docs | Adapter README (`fork local` → `pack public`, installation Manager, `min_spaghui_version`, description, catégorie, mentions de `nexKSampler`/`nexAgent`/`nexLoader`) et généraliser les chemins locaux/exemples ; ne pas publier `data/` ni secrets | faible |
| Tests | Tests actuels `custom_packs/tests/test_nex_*.py` importent `custom_packs.nex...` ; les adapter au dépôt autonome si on les inclut (recommandé : tests/ dans le dépôt public) | faible |

**Verdict** : faisable sans difficulté technique majeure ; les seuls vrais
travaux sont (1) créer un dépôt public dédié au pack à la racine correcte,
(2) préparer licence/README/notices et vérifier la compatibilité amont 0.1.8,
(3) fabriquer une release stable et soumettre via le formulaire. Le registre
n'offre pas de canal de publication automatique depuis le fork local : la
publication reste une action humaine (compte GitHub, release, issue).

## 4. Proposition

Proposition en deux temps (à valider/ajuster) :

1. **Préparer le dépôt public `nex`** :
   - dépôt personnel public `Franck-Demongin/spaghui_nex` (ou nom à trancher),
     racine = contenu de `custom_packs/nex/` (sans `data/`, `__pycache__`, ni
     secrets), `LICENSE` MIT (avec notice AI Studio et attributions), README
     public (installation via Manager ou copie, `min_spaghui_version = 0.1.8`,
     description, limites, exemples génériques), `NODES`
     `nex_agent/nex_loader/nex_ksampler` inchangés.
   - release stable initiale taguée `1.0.0` (ou `v1.0.0`) avec notes ;
   - tests du pack adaptés/inclu (optionnel mais recommandé) ;
   - vérification sur une installation SpaghUI amont 0.1.8 propre (sans nos
     modifications locales) : chargement `[Custom Nodes] nex ... [OK]`, nœuds
     visibles, `nex_loader`/`nex_agent`/`nex_ksampler` de base.
2. **Soumettre au registre** via le formulaire d'issue `submit.yml` :
   `id=nex`, `name=nex` (ou titre ≤ 100), `author=Franck-Demongin`,
   `description` ≤ 500, `repository=https://github.com/Franck-Demongin/spaghui_nex`,
   `category` à choisir (`Utilities` ou `Other`/`Image` selon l'usage dominant),
   `license=MIT`, `min_spaghui_version=0.1.8`, nodes :
   `nex_loader | nexLoader`, `nex_ksampler | nexKSampler`, `nex_agent | nexAgent`.
   Laisser l'automatisation créer la PR, puis attendre la revue mainteneur et la
   régénération du catalogue (`registry.json`/`releases.json`).

Si validé, l'implémentation peut être un PRD court (préparation dépôt/licence/
README/tests/sync) + une action manuelle utilisateur (créer le dépôt public,
pousser, publier la release, ouvrir l'issue du registre). Aucune publication
automatique par l'agent sans accord explicite (`git push` externe).

### 4.1 Mécanique GitHub Actions et organisation locale (à mettre en place plus tard)

**Constat — le dépôt du fork ne peut pas être le dépôt du pack** : le Manager
télécharge le ZIP source du commit de release et exige un `__init__.py` à la
racine ; la racine du fork est l'application SpaghUI (`app.py`,
`spaghui_app/`, `custom_packs/…`). Il faut un dépôt public dédié dont la racine
est le pack (ex. `Franck-Demongin/spaghgui_nex`). Le Pack ID `nex` reste le nom
du dossier installé (`data/custom_nodes/nex`), indépendant du nom du dépôt.

**Question tranchée dans son principe** : peut-on avoir une Action GitHub dans
le dépôt du fork qui copie automatiquement `custom_packs/nex/` vers le dépôt
des nodes à chaque release du fork ? Oui, techniquement, avec des précautions :

| Point | Contrainte / option |
|---|---|
| Authentification cross-repo | Le `GITHUB_TOKEN` d'une Action est limité au dépôt où elle tourne : impossible de pousser directement dans le dépôt des nodes. Il faut un **fine-grained PAT** (`Contents: Read and write` sur le seul dépôt des nodes) en secret Actions du fork, ou une **GitHub App** (token d'installation), ou une **deploy key** SSH en écriture. |
| Alternative sans secret cross-repo | Action dans le **dépôt des nodes** (`workflow_dispatch` / `schedule` / `repository_dispatch`) qui clone le fork public en lecture et pousse dans son propre dépôt avec le `GITHUB_TOKEN` local ; moins instantané sans `repository_dispatch`. |
| Déclencheur | `release: types: [published]` sur le fork, ou tag dédié (éviter les tags amont hérités : préfixe propre ou `workflow_dispatch`). Ne pas déclencher sur `pull_request` pour ne pas exposer le secret. |
| Versionnage | Une release du fork = version de **SpaghUI** (`0.1.8`…), pas du pack `nex`. Ne pas transformer automatiquement chaque release du fork en release de pack : soit l'Action synchronise seulement le contenu de `main`, et la release du pack (`1.0.0`, `1.1.0`…) reste publiée séparément dans le dépôt des nodes ; soit elle tague à partir d'une version de pack explicite (`nex-v1.0.0` / champ `nex_version`). |
| Source canonique locale | Le **fork reste la source canonique** de développement (`custom_packs/nex/`, `origin` inchangé) ; le dépôt des nodes est un **miroir généré** (pas d'édition manuelle hors fichiers publics overlay, ou source inversée à trancher). `data/custom_nodes/nex/` reste la copie runtime ignorée du fork. |
| Fichiers publics | `LICENSE` MIT et README public à placer idéalement **dans `custom_packs/nex/`** pour que la copie soit complète ; les tests `custom_packs/tests/test_nex_*.py` sont aujourd'hui hors préfixe : soit les déplacer dans `custom_packs/nex/tests/` en les adaptant, soit les copier séparément dans `tests/` du dépôt nodes ; préserver les fichiers propres au dépôt nodes (`.github`, etc.) via exclusions. |
| Copie | `rsync`/copie de `custom_packs/nex/` vers la racine du dépôt nodes, exclusion `__pycache__`, `*.pyc`, `.git`, `.github` ; commit seulement s'il y a un diff ; push `main` ; pas de release automatique par défaut (voir versionnage). |
| Boucle | Le commit dans le dépôt des nodes ne redéclenche pas l'Action du fork ; limiter le déclenchement aux changements dans `custom_packs/nex/` ou à une release/tag dédié pour éviter le bruit. |

Recommandation pour plus tard : **fork canonique + miroir généré**, Action dans le fork sur release/tag ou `workflow_dispatch` avec un fine-grained PAT limité au dépôt des nodes (ou GitHub App), **sync du contenu uniquement** sans release de pack automatique ; releases de pack séparées dans le dépôt des nodes ; `LICENSE`/README public (et tests adaptés) dans `custom_packs/nex/` pour un miroir autonome.

## 5. Décisions

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre du pack publié | proposition (ouvert) | Publier un seul pack `nex` avec les 3 nœuds (`nex_loader`, `nex_ksampler`, `nex_agent`) ; un split pourra être envisagé plus tard mais les IDs de nœuds sont globaux et stables. | 2026-12-28 |
| 2 | Dépôt public | proposition (ouvert) | Dépôt personnel `Franck-Demongin/spaghui_nex` (ou `SpaghUI-nex`), racine = pack, licences/notices inclus. | 2026-12-28 |
| 3 | Version/compatibilité | proposition (ouvert) | `min_spaghui_version = "0.1.8"` ; première release stable `1.0.0` (tag sans `v` a priori). | 2026-12-28 |
| 4 | Catégorie/description/noms | proposition (ouvert) | Catégorie `Utilities` (ou `Image`/`Other` à trancher) ; noms `nexLoader`, `nexKSampler`, `nexAgent` ; description ≤ 500 orientée usage. | 2026-12-28 |
| 5 | Synchronisation fork ↔ dépôt public | proposition (ouvert) | Garder le développement dans le fork et publier par copie/subtree à chaque release, ou inverser la source canonique ; décision à prendre. | 2026-12-28 |
| 6 | Tests et compatibilité amont | proposition (ouvert) | Adapter `test_nex_*.py` au dépôt autonome et valider sur une installation SpaghUI 0.1.8 amont propre (surtout `nex_ksampler` internes `diffusion` et UIs globals). | 2026-12-28 |
| 7 | Publication | proposition (ouvert) | Actions humaines : création/push du dépôt public, release GitHub, soumission du formulaire d'issue ; l'agent prépare seulement (aucun push externe sans accord). | 2026-12-28 |
| 8 | Suite | proposition (ouvert) | Si validée : PRD court pour la préparation + checklist de publication ; pas de code dans l'étude. | 2026-12-28 |
| 9 | Automatisation GitHub Actions | proposition (ouvert) | Action dans le fork (release/tag/`workflow_dispatch`) pour copier `custom_packs/nex/` vers le dépôt public, avec fine-grained PAT ou GitHub App (pas de `GITHUB_TOKEN` cross-repo) ; alternative Action dans le dépôt nodes. | 2026-12-28 |
| 10 | Versionnage du pack | proposition (ouvert) | Sync du contenu seulement ; releases du pack (`1.0.0`…) publiées séparément dans le dépôt nodes, pas de conversion automatique des releases SpaghUI en releases de pack. | 2026-12-28 |
| 11 | Source canonique et miroir | proposition (ouvert) | `custom_packs/nex/` du fork reste la source ; dépôt nodes = miroir généré (pas d'édition manuelle hors overlay public). | 2026-12-28 |
| 12 | Fichiers publics et tests | proposition (ouvert) | `LICENSE`/README public dans `custom_packs/nex/` ; tests `test_nex_*.py` déplacés/adaptés dans `custom_packs/nex/tests/` ou copiés par l'Action vers `tests/`. | 2026-12-28 |
| 13 | Mise en pratique | ouvert | À mettre en place plus tard (décision utilisateur) : dépôt nodes, workflow Action, release initiale, soumission registre. | 2026-12-28 |

## 6. Implémentation et tests

Aucune implémentation — étude à l'état `brouillon` (gate C-003).

## 7. Suites possibles

- Mettre en place plus tard : dépôt public des nodes, `LICENSE`/README public +
tests dans `custom_packs/nex/`, Action GitHub de synchronisation (fork → miroir),
release initiale `1.0.0` et soumission au registre ; décider Action fork (PAT/App)
vs Action nodes (schedule/manual).
- Publier d'autres packs (ex. `nex_agent` séparé ou packs d'outils) avec un
  README/versioning propre.
- Workflow CI de test du pack contre SpaghUI amont (chargement/custom nodes,
  tests unitaires) avant release.
- Mettre à jour la fiche registre via le formulaire update si la liste de nœuds
  ou `min_spaghui_version` évolue.
- Éventuellement contribuer des correctifs amont si `nex_ksampler` ou les
  globals utilisés par les UIs nécessitent des APIs publiques stables.
