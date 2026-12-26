# PRD-002 — PoC custom node « Hello Image Info »

- Référence : PRD-002
- Nature : `feat` (destination : `docs/prds/`) — fonctionnalité locale du fork
- État : abandonné (PoC supprimé le 2026-12-26)
- Date d'ouverture : 2026-12-23
- Validé par l'utilisateur le : 2026-12-23 (tickets validés + mode autonomie explicitement accordé ; validation finale du PRD après tests IRL)
- Branche : aucune branche PR ; implémentation directe sur `main` locale (pas de worktree, pas de PR amont)
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
>
> **Gate PRD (C-003)** : validé le 2026-12-23 par l'utilisateur (tickets
> validés, mode autonomie explicitement accordé pour ce PRD).
>
> **Abandonné le 2026-12-26 (décision utilisateur)** : le PoC « Hello Image
> Info » n'avait qu'une valeur de test ponctuel et n'est pas utilisé ; pack
> `custom_packs/hello_image_info/`, test et copie runtime supprimés. L'historique
> du dossier reste comme trace.

## 1. Contexte et objectif

Premier test du mécanisme de **node packs natifs** de SpaghUI (équivalent de nos
propres custom nodes, distinct des custom nodes ComfyUI) sans modifier le code
cœur. Le pack `hello_image_info` prend une image en entrée (tout format supporté
par SpaghUI), affiche ses informations (dimensions, mode, canaux, profil ICC,
statistiques, métadonnées) directement dans le nœud, et émet une sortie texte
JSON.

Faits observés (code) :
- `spaghui_app/node_extensions.py` fournit `web.json_response`, `Routes`,
  `EditorContext` (`node_context.save(ui)`), `adapt_node` ; `nodes/__init__.py`
  fournit `Node` (`ports`, `fields`, `outputs`, `port_types`, `output_types`,
  `optional_ports`, `uses_node_context`…).
- `spaghui_app/server.py` charge `data/custom_nodes/<pack>/__init__.py` via
  `CustomNodesManager` (après les nœuds intégrés), expose `/nodes/<id>/web/...`
  à partir de `WEB_MODULES` et charge les modules JS custom.
- `nodes/source/__init__.py` (`Load Image`) décodé en PIL, et produit les
  métadonnées originales (EXIF/ICC/texte) sur la sortie séparée `out_metadata`
  (JSON texte). L'image seule ne porte pas ces métadonnées originales → une
  entrée `metadata` optionnelle est nécessaire pour les afficher.
- `/data/` est ignoré par `.gitignore` (runtime : config, packs installés,
  assets, outputs, caches). Le code du pack sera donc versionné dans
  `custom_packs/hello_image_info/` (suivi sur `main` local) puis copié vers
  `data/custom_nodes/hello_image_info/` pour exécution.
- Le Manager (dossier `data/custom_nodes/`, activation/redémarrage) exige que le
  pack exporte `NODE`/`NODES` et reste dans son dossier ; exécution en processus,
  non sandboxée (code de confiance).

## 2. Périmètre

### Inclus

- **T01 — Pack Python** `custom_packs/hello_image_info/__init__.py` :
  - nœud `hello_image_info` : nom « Hello Image Info », catégorie « Test »,
    icône `ℹ` ;
  - entrées : `image` (obligatoire, type `image`, toute image du graphe) et
    `metadata` (optionnel, type `text`, à connecter à `out_metadata` de
    `Load Image`) ;
  - sortie : `out` (type `text`) = JSON indenté (`ensure_ascii=False`);
  - `uses_node_context=True` : sauvegarde de l'info dans
    `node_context.save({"image_info": info})` pour l'affichage dans le nœud ;
  - contenu JSON :
    `width`, `height`, `pixels`, `megapixels`, `aspect_ratio` (ratio réduit
    `w:h`), `mode`, `bands`, `channels`, `has_alpha`, `alpha` (`min`/`max` ou
    `null`), `pixel_stats` (`min`/`max`/`mean` par canal), `icc_profile`
    (`present`/`bytes`/`sha256` ou `null`), `image_info` (dict sanitisé de
    `image.info` : bytes résumés, valeurs sérialisables), `metadata` (objet JSON
    parsé depuis l'entrée optionnelle, `null` si absente/invalide),
    `metadata_error` (`null` ou message si JSON invalide) ;
  - validation : image PIL obligatoire, entrée `metadata` texte ou `None`,
    aucune dépendance nouvelle (PIL/json/stdlib) ;
  - test unitaire du calcul JSON (image générée RGBA/L, alpha, metadata JSON
    valide, metadata absente, metadata invalide).
- **T02 — UI custom + intégration runtime** :
  - `custom_packs/hello_image_info/web/index.js` (`replaceFields = true`) :
    panneau dans la carte du nœud affichant les infos clés (dimensions, pixels,
    mode/canaux, alpha, ICC, métadonnées) + JSON lisible dans un `<pre>` scrollable,
    message « Run the workflow to compute image info. » avant le premier run,
    lecture de l'état via `getEditorState()` (rafraîchi au redraw après exécution) ;
  - `custom_packs/hello_image_info/README.md` (description, installation/sync
    runtime, activation Manager, redémarrage) ;
  - copie du pack vers `data/custom_nodes/hello_image_info/` (runtime ignoré) et
    activation dans le Custom Nodes Manager ; vérification serveur de test
    (port 8190) : pack chargé, nœud visible et exécutable ;
  - vérification IRL : `Load Image` (image avec métadonnées) + `out_metadata` →
    `Hello Image Info` → `Show Text`.

### Exclus (hors périmètre)

- Aucune modification du code cœur (`nodes/`, `spaghui_app/`, `scripts/`,
  `workflow/`, catalogue) ; aucune dépendance ajoutée.
- Aucune PR amont, aucun push vers `upstream`, aucun worktree PR : le pack vit
  sur `main` locale du fork (`custom_packs/` + copie `data/`).
- Pas de route HTTP custom, pas de compatibilité ComfyUI, pas de refactor du
  `Custom Nodes Manager`, pas de publication registry.
- Pas de support du format brut (pas de ré-ouverture du fichier original) :
  les métadonnées originales viennent de `out_metadata` de `Load Image`.

## 3. Contraintes techniques

- Python 3.13, PIL/image + stdlib uniquement ; pas d'accès réseau.
- Pack conforme au contrat `CustomNodesManager` : dossier
  `hello_image_info/__init__.py` exportant `NODE` (ou `NODES`) et `WEB_MODULES`,
  IDs globaux uniques (`hello_image_info`), `web/index.js` dans le dossier `web/`.
- Aucun secret, poids, image utilisateur ou fichier de `data/` commité ;
  `custom_packs/` est suivi, `data/` reste ignoré.
- Tests sans serveur pour la logique Python ; smoke serveur borné sur port 8190 ;
  pas de modification de la config runtime de l'utilisateur au-delà de
  l'activation du pack (via Manager/API ou config `data/custom_nodes_manager.json`).
- Aucun impact sur les tests existants (`unittest` 43) ni sur le lint brain.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Ajouter une route `/api/hello-image-info/stats` pour recalculer sans run | reporté | inutile pour le PoC, l'état `node_context` suffit |
| Ajouter un bouton « Copier le JSON » dans le panneau web | reporté | nice-to-have après validation IRL |
| Généraliser un script de synchronisation `custom_packs/` → `data/custom_nodes/` | reporté | à évaluer si d'autres packs suivent |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Emplacement source | tranché | `custom_packs/hello_image_info/` versionné sur `main` (jamais PR amont) ; copie runtime dans `data/custom_nodes/hello_image_info/` (ignoré) | 2026-12-23 |
| 2 | PR amont | tranché | aucune : custom node fork-local, directement sur `main` ; worktree PR réservé aux modifs destinées à `orion4d/SpaghUI` | 2026-12-23 |
| 3 | Entrée métadonnées | tranché (proposé) | port `metadata` optionnel (texte) à connecter à `out_metadata` de `Load Image`, en plus de l'image | 2026-12-23 |
| 4 | Schéma JSON | tranché (proposé) | schéma détaillé §2 (bytes sanitisés/résumés, stats par canal, `metadata_error` si JSON invalide) | 2026-12-23 |
| 5 | UI dans le nœud | tranché (proposé) | panneau `web/index.js` lisant `getEditorState()` (état sauvé par `node_context.save`), pas de route serveur | 2026-12-23 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | `tickets/TICKET-01-pack-python-json.md` | — | validé (`afd8445`) |
| T02 | `tickets/TICKET-02-panneau-web-smoke.md` | T01 | en cours (technique OK, IRL en attente) |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur le 2026-12-23 (tickets + mode autonomie).
- [x] `custom_packs/hello_image_info/` créé (Python + web + README), copié dans
      `data/custom_nodes/hello_image_info/` et activé.
- [x] Test unitaire du process Python au vert (5 tests) ; `unittest` cœur 43/43 OK.
- [x] Smoke serveur port 8190 : pack chargé (370 nœuds), nœud visible, web asset
      servi ; évaluation serveur : JSON émis et `ui.image_info` sauvé.
- [ ] Vérification IRL (utilisateur, après redémarrage du serveur 8189) : panneau
      dans le nœud + sortie texte JSON (image avec `out_metadata` + image sans
      métadonnées).
- [x] Aucune modification du cœur ; `data/` non commité.

## 7. Validation et clôture

Implémentation technique terminée le 2026-12-23 (T01 `afd8445`, T02 ci-dessous) ;
tests unitaires, smoke serveur et évaluation en processus OK. Validation IRL
jamais réalisée : **PoC abandonné et supprimé le 2026-12-26** (décision
utilisateur — valeur de test ponctuel seulement, remplacé par le pack `nex` /
`nexLoader`, PRD-003).
