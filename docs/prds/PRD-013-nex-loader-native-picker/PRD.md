# PRD-013 — `nexLoader` : sélecteur de fichier natif navigateur/OS à la place de Tkinter

- Référence : PRD-013
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé
- Date d'ouverture : 2026-12-28
- Validé par l'utilisateur le : 2026-12-28
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-013/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-28. Les
> tickets restent `à faire` jusqu'à leur exécution.

## 1. Contexte et objectif

Le panneau web de `nex_loader` (`custom_packs/nex/web/nex_loader/index.js`)
propose deux façons d'importer une image : le **glisser-déposer** sur le nœud
(`POST /api/assets`) et le **clic sur l'aperçu**, qui appelle aujourd'hui
`POST /api/assets/pick` → dialogue **Tkinter sur la machine serveur**
(`spaghui_app/media_picker.py` / `pick_directory.py`). Le flux `nex_agent`
(PRD-010) a déjà abandonné Tkinter au profit d'un `<input type="file">` caché
possédé par l'extension, avec upload navigateur/OS via `POST /api/assets`.

Objectif : pour `nex_loader` uniquement, remplacer le sélecteur Tkinter par le
**sélecteur de fichier natif du navigateur/OS** (même modèle que `nex_agent`),
sans changer le comportement du nœud (mêmes champs `source`/`label`, même
store d'assets, même MCP, même drag-drop, même menu contextuel).

Faits observés :

- `nex_loader` web : `pick()` appelle `/api/assets/pick` ; `upload(file)` fait
  déjà `POST /api/assets` (`Content-Type: application/octet-stream`) puis
  `context.setParams({source: asset, label: basename(file.name)})` ; le
  drag-drop passe par `upload()`.
- `POST /api/assets` (`spaghui_app/media_routes.py`) accepte un octet-stream
  jusqu'à 160 MiB et `nodes.source.store_asset()` décode avec Pillow
  (png/jpg/webp/tif/bmp/gif…), gère EXIF, calcule le SHA-256 des octets bruts
  et stocke dans `data/assets` + sidecar métadonnées — c'est déjà le chemin
  utilisé par le drag-drop et par `nex_agent`.
- `nex_agent` web utilise un `<input type="file">` caché dans la modale, un
  `change` → upload, et remet `input.value = ""` pour permettre de rechoisir
  le même fichier ; il n'appelle jamais `/api/assets/pick`.
- Le picker Tkinter cœur reste utilisé ailleurs (`Load Image` cœur au clic,
  pickers audio/vidéo/dossier/modèles, `ultimate_sd_upscale`) : ce PRD ne
  supprime pas Tkinter de SpaghUI, seulement son usage dans `nex_loader`.

## 2. Périmètre

### Inclus

1. **Sélecteur natif dans le panneau `nex_loader`** (T01) :
   - `<input type="file">` caché, propriété de l'extension, sans `multiple`,
     `accept="image/*"` (filtre indicatif ; la validation réelle reste
     `store_asset`/Pillow) ;
   - clic sur l'aperçu → `input.click()` synchrone (geste utilisateur), **plus
     aucun appel `/api/assets/pick`** depuis `nex_loader` ;
   - `change` → réutiliser le chemin `upload(file)` existant (même upload,
     mêmes erreurs, même `setParams({source, label})`) ; remise à zéro
     `input.value = ""` après sélection/échec pour re-sélectionner le même
     fichier ; ignorer si `disposed` ;
   - annulation du dialogue : aucun `change`, aucun état `busy` bloqué ;
   - drag-drop, menu contextuel (Copy/Open/MaskPro), aperçu, dimensions,
     `label` caché, MCP `source` et sorties inchangés.
2. **Tests statiques et vérification JS** (T01) : checks statiques dans
   `custom_packs/tests/` (input file caché + `accept`, absence de
   `/api/assets/pick` dans le JS `nex_loader`, clic → `input.click()`,
   `change` → `upload`, reset `value`, drag-drop conservé,
   `setParams({source, label})`), `node --check` du JS.
3. **Documentation, runtime et validation IRL** (T02) :
   - `custom_packs/nex/nex_loader/README.md` (panneau : sélecteur natif
     navigateur/OS + drag-drop, plus de Tkinter) ;
   - connaissance durable : `brain/notes/nex-loader.md` (remplacer le flux
     Tkinter par le sélecteur natif), index/lint brain et entrée de journal ;
   - `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md` ;
   - runtime recopié dans `data/custom_nodes/nex/` (redémarrage SpaghUI à la
     charge de l'utilisateur) ;
   - gates (pack, cœur, JS, `check_install.py`, lint brain) et validation IRL
     (clic aperçu → sélecteur navigateur/OS, pas de fenêtre Tk ; import,
     aperçu/nom/dimensions/hash `source` ; même fichier rechoisi ; annulation
     sans effet ; drag-drop ; MCP ; MaskPro ; menu contextuel).

### Exclus (hors périmètre)

- Modification du cœur SpaghUI (`spaghui_app/web/image-import.js`, `Load Image`
  cœur, pickers audio/vidéo/dossier/modèles) ; suppression de
  `/api/assets/pick` ou de Tkinter dans SpaghUI (option B/C du cadrage,
  chantier séparé).
- Changement du code Python `nex_loader` (`process`, champs, sorties, MCP),
  du format d'asset ou du store `data/assets`.
- Upload multi-fichiers, gestion d'un dossier mémorisé côté serveur pour
  `nex_loader` (le sélecteur navigateur garde sa propre mémoire), nouveau
  bouton dédié ou refonte du panneau.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (web `nex_loader`, tests, docs) ; JS vanilla
  sans build ; aucune route custom ; aucune dépendance ajoutée.
- Réutiliser `upload(file)` et `POST /api/assets` tels quels (même hash
  d'asset et même normalisation que le drag-drop actuel).
- Tests sans navigateur, sans GPU, sans réseau : checks statiques + `node
  --check` ; validation IRL manuelle (redémarrage SpaghUI à la charge de
  l'utilisateur).
- Gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `node --check custom_packs/nex/web/nex_loader/index.js`,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`),
  `.agents/skills/documentaliste/scripts/index.py` + `lint.py` si `brain/`
  modifié.
- Ne pas reformater massivement ; hook pré-commit brain actif.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Basculer aussi `Load Image` cœur (`image-import.js`) vers le sélecteur navigateur par défaut | écarté v1 | option B, touche le cœur/upstream, à traiter séparément |
| Supprimer Tkinter de SpaghUI (audio/vidéo/dossier/modèles) | écarté v1 | option C, gros chantier cœur hors pack `nex` |
| Réutiliser l'input global `#image-file` du cœur | écarté v1 | lié au flux `asset` des nœuds cœur ; l'extension possède son propre input comme `nex_agent` |
| Multi-sélection de fichiers | écarté v1 | un seul nœud = une image |
| Mémoriser côté serveur le dernier dossier du sélecteur navigateur | écarté v1 | impossible sans accès au chemin local côté navigateur |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre | tranché (utilisateur) | Option A : `nex_loader` seul, pas de changement cœur. | 2026-12-28 |
| 2 | Mécanisme | tranché (PRD validé) | `<input type="file">` caché possédé par l'extension, clic aperçu → `input.click()`, `change` → `upload(file)` existant ; plus d'appel `/api/assets/pick` depuis `nex_loader`. | 2026-12-28 |
| 3 | Filtre de fichiers | tranché (PRD validé) | `accept="image/*"` (comme le cœur), validation réelle `store_asset`/Pillow inchangée. | 2026-12-28 |
| 4 | Annulation / même fichier | tranché (PRD validé) | Aucun `busy` avant ouverture du dialogue ; reset `input.value = ""` après sélection/échec ; annulation sans changement d'état. | 2026-12-28 |
| 5 | Vérification | tranché (PRD validé) | Checks statiques JS + `node --check` + gates existantes + IRL après recopie runtime (pas de harnais DOM). | 2026-12-28 |
| 6 | Branche | tranché (PRD validé) | Implémentation locale directe sur `main` sans PR (précédent pack `nex`). | 2026-12-28 |
| 7 | Brain | tranché (PRD validé) | Mettre à jour `brain/notes/nex-loader.md` (le flux Tkinter disparaît de `nex_loader`) + index/lint/LOG. | 2026-12-28 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Sélecteur de fichier natif dans `nex_loader` (remplace Tkinter)](tickets/TICKET-01-selecteur-natif.md) | — | validé |
| T02 | [Documentation, brain, runtime et validation IRL](tickets/TICKET-02-docs-brain-runtime-irl.md) | T01 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-28).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Critères de réussite observés (test statique + IRL) : clic aperçu ouvre
      le sélecteur natif navigateur/OS (pas de fenêtre Tkinter), import →
      `source`/`label`/aperçu/dimensions corrects, même fichier rechoisi,
      annulation sans effet, drag-drop/MCP/MaskPro/menu contextuel inchangés
      (IRL utilisateur validé le 2026-12-28).
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, README
      `nex_loader`, `brain/notes/nex-loader.md`, PRD/tickets).
- [x] Merge vers la branche stable **après accord explicite** — sans objet :
      implémentation locale directe sur `main` (décision D6), aucun push.

## 7. Validation et clôture

Validé et terminé le 2026-12-28 : T01–T02 livrés (sélecteur de fichier natif
navigateur/OS dans `nex_loader` à la place de Tkinter/`/api/assets/pick`, test
statique, README, note brain + index/log/lint, CHANGELOG/STATUS, runtime
recopié). Gates vertes (pack 172/172, cœur 168/168, `node --check` JS
`nex_loader` OK, `check_install.py --mode cuda --require-cuda` OK, lint brain
12 notes / 0 erreur). Validation IRL utilisateur confirmée le 2026-12-28
(« Parfait ! t'imagine pas le confort à l'usage par rapport au widget
Tkinter ! »). Commits : `8087bee` (T01), `da2b55f` + commit de clôture (T02).
Aucun push.
