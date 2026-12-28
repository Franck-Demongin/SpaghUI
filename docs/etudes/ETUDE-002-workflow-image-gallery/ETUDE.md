# ETUDE-002 — Sélecteur visuel des images du workflow (galerie de vignettes, entrées et previews)

> Mécanisme « Étude » : demandes exploratoires ou sujets flous/vaste, plus
> légers qu'un PRD. Pas de tickets ; le livrable est le document ci-dessous +
> l'implémentation si validée. Numérotation `ETUDE-NNN` attribuée au lancement
> (compteur propre, distinct du `PRD-NNN`). Conduite du mécanisme et frontière
> étude-vs-PRD : `docs/etudes/README.md`.
>
> **Gate (C-003)** : une étude à l'état `brouillon` est une **proposition**.
> Aucune implémentation (§6), aucune branche et aucun code/commit avant validation
> explicite de l'étude par l'utilisateur (accord sur §4-§5).

- Référence : ETUDE-002
- État : validé
- Date : 2026-12-28
- Demandeur : utilisateur
- Validée par l'utilisateur le : 2026-12-28
- Branche (si implémentation) : —

## 1. Demande

Contexte : `nexLoader` sait charger une image par sélecteur natif/glisser-déposer
(PRD-013) ou par le dernier rendu du workflow (bouton-icône, PRD-014). Dans un
workflow à plusieurs passes, plusieurs entrées et plusieurs nœuds de preview,
l'utilisateur aimerait un **sélecteur visuel présentant une liste de vignettes**
(« sous la forme d'une nodal » — à préciser : nœud-carte avec galerie ou modale
de sélection) pour retrouver et charger toutes les images **référencées dans le
workflow, entrées et sorties**, et relancer un travail d'édition sur l'une
d'elles.

Questions posées :

- Peut-on référencer sans trop galérer toutes les images référencées dans le
  workflow (entrées + sorties) ?
- Quelles images sont réellement accessibles/référencées aujourd'hui (assets
  d'entrée, previews, sorties sauvegardées, images intermédiaires) ?
- Quel niveau d'effort, quelles limites, quelles options d'UI (modale/popover,
  galerie intégrée au panneau, nouveau nœud) ?
- Suite : étude validée → PRD (proposition PRD-015) ou implémentation légère.

Contraintes : rester dans le pack `nex` si possible, **sans modification du
cœur** sauf nécessité démontrée ; JS vanilla sans build ni dépendance ;
fonctionner offline ; ne rien implémenter avant validation de l'étude.

Points à trancher :

- **Bloquants** : aucun pour ouvrir l'étude. À trancher avant implémentation :
  forme UI, périmètre exact des images (voir §5).
- **Non bloquants** : libellés, inclusion de `demo`, format des vignettes,
  rafraîchissement (défauts proposés §4-§5).
- **Arbitrages** : client-only vs petite route pack pour l'inventaire du cache ;
  batch (dernière image vs toutes les frames) ; nœud dédié vs galerie dans
  `nex_loader`.

Hors périmètre : capture de **toutes** les images intermédiaires calculées par
les nœuds sans preview (nécessiterait de persister chaque tenseur/image) ;
historique persistant multi-runs ; gestionnaire global de tous les assets du
workspace (hors images référencées par le workflow) ; toute implémentation avant
validation.

## 2. Recherches

Méthode : code du dépôt (cœur + pack `nex`), docs PRD-010/011/013/014, notes
`brain/notes/nex-loader.md` ; pas de recherche web nécessaire.

### 2.1 Graphe et accès client

- Le workflow actif (`activeTab.root`, `workflow()`) est un DAG ; `graphNodes()`
  aplatit les clusters avec des **ids qualifiés** `chemin/nœud` (profondeur
  jusqu'à 8) ; limite d'éditeur ~100 nœuds.
- Les extensions web reçoivent `context.getParams()` (nœud courant),
  `getGraphSnapshot()` (id, type, titre, ports/inputs, **pas les params**) et
  `context.cacheId` ; elles accèdent déjà aux globals du cœur (`nodes`,
  `workflow()`, `connection`, `button`, `iconButton`, `openImageMenu`,
  `openMaskPro`) — cf. `nex_loader/index.js`, `nex_agent/index.js`.
- Le serveur sert tout `custom_packs/nex/web/` sous `/nodes/<kind>/web/...`
  (sous-dossiers autorisés) et les routes pack via `node_extensions.Routes`
  (précédent : `/api/nex_agent/*` dans `routes.py`), sans modification du cœur.

### 2.2 Images d'entrée référencées

- **`source`** (« Ouvrir image », `nodes/source/__init__.py`, `editor="asset"`) :
  params `asset` (`"demo"` ou hash SHA-256 64 hex), `label`, `directory`
  (dossier d'origine) ; `Load Image` du cœur stocke ses images dans le même
  store.
- **`nex_loader`** (`custom_packs/nex/nex_loader/__init__.py`) : params `source`
  (`"demo"` ou hash 64 hex) + `label` caché.
- Store : `data/assets/<sha256>.png|.tif` + sidecar `<hash>.json` (métadonnées) ;
  routes existantes `/api/assets/<asset>/preview` (miniature 480×320,
  `display_image`), `/image`, `/mask`, `/sample`, `/clipboard` ; `demo` via
  `/demo.png` ; `store_asset()` est content-addressed (hash des octets bruts) et
  ré-encode PNG/TIFF ; `load_asset()` résout `tif` puis `png`.
- **Aucun autre nœud ne stocke de hash d'asset image dans ses params** : les
  nœuds `image_batch`/`directory`/`clone_*` référencent des dossiers/chemins
  filesystem, MaskPro/`image_comparer`/etc. consomment des entrées connectées,
  les loaders audio/vidéo sont séparés. Donc « entrées image du workflow » =
  principalement les nœuds `source` et `nex_loader` (dédoublonnage par hash).

### 2.3 Sorties et previews disponibles

- **En mémoire éditeur** : `activeTab.previews` (`Map` id qualifié → `{url, size,
  batch?, cached?}` ou `{comparison}`, `{value}`, `{audio}`, `{empty}`), rempli
  par `run-results.js::receiveRun` pour les cibles inline
  (`preview`/`display`/`image-compare`/`listen-audio`) et par
  `restoreCachedPreviews()` au chargement d'onglet (uniquement `editor ===
  "preview"`, via `/api/previews/.../thumbnail`) ; `activeTab.viewer` contient
  l'image affichée (`{url,image:true,node?}`).
- **Cache serveur persistant** (`preview_cache.py`) :
  `cache/previews/<cacheId>/<node path>/{image.png, mask.png, batch.json,
  batch-<rev>/{N.png,tile-N.png}}` ; namespace = `workflow.cacheId` (ou hash des
  ids) ; routes `/api/previews/<cacheId>/<NODE_PATH>/(image|thumbnail|tile|mask|
  mask-thumbnail|clear|paste)` ; **aucune route de listing** ; `original()`
  accepte `index=-1` (dernière frame d'un batch) et `tile=true` renvoie la tuile
  précalculée 224×224 d'un batch ; `thumbnail` passe par `result_payload(...,
  preview=True)` (miniature ~1000 px max) ; `save()` écrase l'image précédente
  du nœud (pas d'historique par run) ; un batch ne garde que les frames du
  dernier batch.
- **Producteurs de previews** : `nodes/output` (« Prévisualisation »,
  `editor="preview"`, terminal), `auto_cached_preview` (`editor="preview"`,
  volatile, run_target, cache image + masque via `preview_cache.save`),
  `image_comparer` (`editor="image-compare"`, comparaison A/B), `show_text` /
  `display_any` (`editor="display"`, texte), `listen_audio` (audio),
  `save_image` (fichiers dans `data/outputs`, **pas** de cache preview),
  `super_saver`, etc.
- Conséquences : sont référençables sans nouveau stockage les **assets d'entrée
  explicites** et les **previews en cache des nœuds à éditeur preview** ; ne sont
  pas disponibles les images intermédiaires des nœuds sans preview/auto-cache,
  ni les sorties `save_image` (pas de lien dans le workflow), ni l'historique
  des runs précédents (cache écrasé). Des répertoires de cache orphelins
  (nœuds supprimés/renommés) peuvent subsister.
- Existant UI : PRD-011 (`currentRender` viewer→dernière preview), PRD-013
  (input fichier natif), PRD-014 (`web/shared/render-source.js`, icônes SVG),
  catalogue d'icônes `custom_packs/nex/examples/icons.html`, précédent de modale
  d'extension (`nex_agent`, bouton « Open APP »).

## 3. Analyse de faisabilité

| Source | Accès | Effort | Limites |
|---|---|---|---|
| Assets d'entrée (`source`, `nex_loader`) | params du graphe + `/api/assets/<hash>/preview` | faible | hash manquant/asset supprimé → placeholder ; `demo` à caser ; doublons à dédupliquer |
| Previews en cache (nœuds `editor="preview"`) | cacheId + ids qualifiés + `/api/previews/...` (tile/thumbnail/index=-1) | moyen | existence à détecter (404), batch = dernière frame (+ compteur), orphelins, cache écrasé à chaque run, pas de listing standard |
| `activeTab.previews` (blob live) | Map en mémoire | faible | non persistant, seules previews restaurées au reload ; URLs blob à ne pas dupliquer |
| Sorties `data/outputs` (`save_image`…) | non liées au JSON du workflow | élevé | nécessite index/historique serveur ou parcours manuel des runs |
| Images intermédiaires sans preview | non persistées | très élevé | nécessite capture runtime de chaque image (hors périmètre) |
| Masques/comparaisons/audio/texte | routes cache existantes | moyen | v1 centrée « images » : exclure ou reporté |

**Accès aux métadonnées** — options :

- **A. Client-only** : l'extension lit le workflow via les globals existants
  (`workflow()`, `nodes`, `graphNodes`), filtre `source`/`nex_loader` et nœuds
  `editor="preview"`, construit les URLs `/api/assets/...` et
  `/api/previews/<cacheId>/<id>/tile?index=-1` (ou `thumbnail`), charge en lazy
  avec fallback 404. Zéro backend/cœur, effort minimal ; mais détection de
  batch/orphelins/404 par essais, couplage aux globals non contractuels,
  rafraîchissement à gérer (cache-bust/rev).
- **B. Petite route pack** (`Routes` du pack `nex`, comme `nex_agent`) :
  `GET /api/nex_gallery/previews?cacheId=...` (ou POST avec liste d'ids) qui
  valide `cacheId`/chemins et inspecte `preview_cache` côté serveur pour renvoyer
  les nœuds réellement en cache, leur révision, le nombre de frames de batch et
  des URLs de vignettes ; le client fournit types/noms/libellés du graphe.
  Toujours sans cœur ; tests Python possibles ; plus robuste pour batch,
  existence, orphelins (filtrables par ids du graphe) et cache-busting.
- **C. Extension du contexte cœur** (params dans `getGraphSnapshot`, endpoint
  core de listing) : propre mais touche le cœur/upstream ; à éviter si A ou B
  suffisent.

**Formes UI** — options :

1. **Modale/popover « Galerie d'images »** ouverte depuis un bouton-icône de
   `nex_loader` (les trois actions actuelles — clic aperçu, upload, dernier
   rendu — restent) : grille scrollable de vignettes, groupes « Entrées » /
   « Rendus », clic → sélection → fermeture. Précédent : modale `nex_agent`.
2. **Galerie intégrée au panneau `nex_loader`** (section repliable, hauteur
   max + scroll) : pas de nouvelle modale, mais la carte devient haute avec
   beaucoup d'images.
3. **Nœud dédié `nex_gallery`/`nex_picker`** : carte nœud avec galerie ;
   il expose ses propres sorties image/masque/dimensions (ou un asset hash),
   mais duplique le contrat de `nex_loader` et ne remplit pas le `source` d'un
   `nexLoader` existant sans câblage/port (son `source` n'est pas un port).

**Faisabilité** : oui, « sans trop galérer » pour les entrées assets + les
previews en cache du workflow actif ; l'essentiel du travail est l'UI de galerie
(grille, vignettes lazy, sélection, états vides/erreurs, accessibilité) et le
rafraîchissement ; l'inventaire se fait sans modification du cœur (A ou B).
**Non** pour « littéralement toutes les images produites » (intermédiaires non
persistées, `save_image`, historique multi-runs) sans chantier runtime dédié.

## 4. Proposition

Proposition v1 **validée par l'utilisateur le 2026-12-28** :

- **Forme** : fenêtre **modale/popover** « Galerie d'images » ouverte par un
  bouton-icône dans le panneau `nex_loader` (icône SVG style cœur,
  tooltip/`aria-label`), **pas de nouveau nœud** : c'est une fonctionnalité de
  `nex_loader` ; le clic aperçu / upload / dernier rendu restent inchangés.
- **Contenu** :
  - **Entrées** : images référencées par les nœuds **Load Image** (`source`,
    params `asset`) et **`nex_loader`** (`source`) de l'onglet actif, hash +
    label, dédupliquées par hash ; `demo` inclus s'il est référencé (une seule
    fois) ; vignette `/api/assets/<hash>/preview` ; badge type de nœud/libellé ;
    placeholder si asset manquant ;
  - **Rendus** : images en cache des nœuds de l'onglet actif dont l'éditeur est
    `preview` (`output`, `auto_cached_preview`, custom équivalents) ; vignette
    cache (`tile`/`thumbnail`), pour un batch dernière frame + badge `N` images,
    nom du nœud + id court, placeholder si cache absent ; pas d'entrée pour les
    comparaisons/audio/texte/masques en v1.
- **Sélection** : clic vignette → utilisation directe comme `source`
  (`setParams({source: hash, label: ...})` ; label existant pour les entrées,
  `rendu-<nœud>.png` pour une preview), surbrillance de la source courante,
  fermeture de la galerie, `undo` respecté ; aucune écriture de fichier
  supplémentaire (asset/cache déjà stockés).
- **Inventaire** : **client-only** (option A) avec les globals du cœur
  (`workflow()`, `nodes`, `graphNodes`) + routes existantes
  `/api/assets/<hash>/preview` et `/api/previews/<cacheId>/<id>/...` ; pas de
  route pack ni de modification cœur en v1.
- **Rafraîchissement** : chargement à l'ouverture ; rafraîchissement au
  changement d'onglet et à la fin d'un run (poll léger ou événement + bouton
  refresh), cache-bust par révision/horodatage ; `loading="lazy"` et plafond
  raisonnable (100 nœuds max) pour la perf.
- **Vérification** : tests statiques JS + tests Node de l'helper d'inventaire
  (entrées/previews, dédup, filtres, cacheId/onglet, batch) ; IRL workflow
  multi-passes avec 2 entrées, plusieurs previews dont batch et cluster imbriqué,
  vérif vignettes/sélection/labels/refresh/états manquants, `nexAgent` inchangé.

## 5. Décisions

| # | Décision | Par | Date |
|---|---|---|---|
| 1 | **Forme UI** : fenêtre modale/popover depuis `nex_loader`, pas de nouveau nœud — fonctionnalité de `nex_loader` | tranché (utilisateur) | 2026-12-28 |
| 2 | **Périmètre images** : images des nœuds Load Image (`source`) et `nex_loader` + previews en cache (`editor="preview")` ; le reste exclu (audio/vidéo/comparaisons/masques, `save_image`, intermédiaires) | tranché (utilisateur) | 2026-12-28 |
| 3 | **Inventaire** : client-only (A) via globals + routes existantes ; pas de route pack ni de cœur en v1 | tranché (utilisateur) | 2026-12-28 |
| 4 | **Vignettes / batch** : `/api/assets/<hash>/preview` pour entrées ; `/api/previews/<cacheId>/<id>/tile?index=-1` ou `thumbnail` pour rendus ; batch = dernière frame + badge compteur | tranché (PRD validé avec l'étude) | 2026-12-28 |
| 5 | **Libellés de sélection** : conserver le `label` d'entrée ; preview → `rendu-<nœud>.png` (dédup si conflit) | tranché (PRD validé avec l'étude) | 2026-12-28 |
| 6 | **Rafraîchissement** : à l'ouverture + changement d'onglet/fin de run + bouton ; cache-bust ; lazy loading | tranché (PRD validé avec l'étude) | 2026-12-28 |
| 7 | **`demo` et entrées non image** : `demo` inclus s'il est référencé (une fois) ; pas d'audio/vidéo | tranché (PRD validé avec l'étude) | 2026-12-28 |
| 8 | **Suite** : PRD-015 (tickets UI/inventaire/tests/docs/IRL) — lancé, exécuté et validé IRL le 2026-12-28 | réalisé | 2026-12-28 |

## 6. Implémentation et tests

Étude validée le 2026-12-28, implémentée via PRD-015 (T01–T02 validés le
2026-12-28) : module client-only `web/shared/workflow-images.js`
(`collectWorkflowImages`, `sanitizeLabelPart`), bouton-icône galerie et modale
`nex_loader` (un seul conteneur `flex-wrap`, largeur de carte fixe calculée,
hauteur 2–3 rangées + gaps avant scroll, alignement en haut, badges
`Entrée`/`Rendu`), sélection entrée/rendu (import asset `rendu-<nœud>.png`),
refresh/cleanup, README/brain/catalogue d'icônes/CHANGELOG/STATUS. Tests Node
du helper (`test_nex_workflow_images.py`), statiques `test_nex_loader.py`,
gates vertes (pack 177/177, cœur 168/168, JS OK, `check_install.py` cuda OK,
lint brain 12 notes / 0 erreur), validation IRL utilisateur (« Parfait, c'est
validé ! »). Commits : `2c109b8` (T01), `9d5c776` (T02 préparation),
`037fdbf`/`defe6f5`/`923c0e3`/`fe6cb2e` (ajustements UI), clôture PRD-015.

## 7. Suites possibles

- Galerie partagée avec `nex_agent` (sélection de pièces jointes par vignettes)
  et/ou `nex_gallery` comme nœud source autonome.
- Vue globale des assets du workspace (tous les `data/assets`), recherche,
  métadonnées, tags, historique des derniers runs.
- Index serveur des sorties `save_image` / `data/outputs` et des previews par
  run (historique) — nécessite un chantier cœur/runtime séparé.
- Actions depuis la galerie : drag-and-drop vers un autre nœud, copier le hash,
  ouvrir en MaskPro, multi-sélection.
