# TICKET-01 — Sélecteur de fichier natif dans `nex_loader` (remplace Tkinter)

- PRD : PRD-013-nex-loader-native-picker
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket (statut `en cours`, code,
> commit) avant que le PRD-013 soit passé à `validé` par accord explicite de
> l'utilisateur.

## Objectif (atomique)

Le clic sur l'aperçu de `nex_loader` ouvre le sélecteur de fichier natif
navigateur/OS via un `<input type="file">` caché de l'extension et importe
l'image par le chemin `upload()` existant, sans plus appeler
`/api/assets/pick`.

## Périmètre

- `custom_packs/nex/web/nex_loader/index.js` :
  - `<input type="file">` caché sans `multiple`, `accept="image/*"`, créé
    dans `render()` et attaché au panneau de l'extension ;
  - clic sur l'aperçu → `input.click()` (suppression de `pick()` et de
    l'appel `/api/assets/pick`) ;
  - `change` → réutiliser `upload(file)` (même `POST /api/assets`, mêmes
    erreurs, même `context.setParams({source, label})`) ; reset
    `input.value = ""` après sélection/échec ; ignorer si `disposed` ;
  - pas de `busy`/`preview.disabled` avant l'ouverture du dialogue (annulation
    sans effet) ; drag-drop, menu contextuel, aperçu/dimensions/`label`
    inchangés.
- Tests statiques dans `custom_packs/tests/` (ex. `test_nex_loader.py` ou
  fichier UI dédié) : input file caché + `accept`, absence de
  `/api/assets/pick` dans le JS `nex_loader`, clic → `input.click()`,
  `change` → `upload`, reset `value`, drag-drop conservé,
  `setParams({source, label})`.

Hors périmètre : README/brain/CHANGELOG/STATUS/runtime/IRL (T02), code Python
`nex_loader`, cœur SpaghUI, suppression de `/api/assets/pick`.

## Plan d'attaque

- Faits observés : `upload(file)` existe déjà (drag-drop) et fait
  `POST /api/assets` octet-stream → `{asset, width, height}` → `setParams` ;
  `POST /api/assets` accepte 160 MiB et décode via Pillow/`store_asset` ;
  `nex_agent` utilise déjà un `<input type="file">` caché + reset `value` ;
  clic sur l'aperçu actuel = `pick()` → `/api/assets/pick` (Tkinter).
- Étapes :
  1. Ajouter l'input caché + listener `change` → `upload(file)` + reset.
  2. Remplacer le listener `click` de l'aperçu par `input.click()` et retirer
     `pick()` / statut « Waiting for the file dialog… ».
  3. Ajouter les checks statiques et vérifier `node --check`.
- Vérification prévue : tests statiques qui échouent si `/api/assets/pick`
  reste appelé ou si l'input/reset manque ; `node --check`.

## Critères d'acceptation

- [x] PRD-013 validé par l'utilisateur (2026-12-28) avant exécution.
- [x] Clic sur l'aperçu → sélecteur natif navigateur/OS, aucun appel
      `/api/assets/pick` depuis `nex_loader` ; import via `upload()` et
      `setParams({source, label})`.
- [x] Même fichier re-sélectionnable (reset `value`), annulation sans effet,
      drag-drop/menu contextuel/MCP inchangés.
- [x] Checks statiques verts, `node --check` OK, suite pack/cœur au vert,
      `check_install.py` OK.
- [x] Traces : `STATUS.md`, PRD (décisions/notes) ; commit atomique
      `[PRD-013/TICKET-01]`.

## Notes / décisions

Implémenté dans `custom_packs/nex/web/nex_loader/index.js` : `<input
fileInput.type = "file">` caché (`accept = "image/*"`, sans `multiple`) dans
le panneau, clic aperçu → `fileInput.click()`, `change` → reset `value` puis
`upload(file)` existant (`POST /api/assets`, `setParams({source, label})`),
suppression de `pick()` et de l'appel `/api/assets/pick` ; drag-drop et menu
contextuel inchangés. Test statique ajouté dans `test_nex_loader.py`.
Gates : pack 172/172, cœur 168/168, `node --check` OK,
`check_install.py --mode cuda --require-cuda` OK.
