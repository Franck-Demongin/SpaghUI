# TICKET-01 — Inventaire images, icône galerie et fenêtre modale

- PRD : PRD-015-nex-loader-image-gallery
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : PRD-015 validé par l'utilisateur (2026-12-28, mode
> autonome).

## Objectif (atomique)

`nex_loader` expose un bouton-icône « Voir la galerie d'images » ouvrant une
fenêtre modale de vignettes des images d'entrée (Load Image/`nex_loader`) et des
previews en cache du workflow actif, et un clic sélectionne l'image comme
`source`.

## Périmètre

- `custom_packs/nex/web/shared/workflow-images.js` (nouveau module testable) :
  `collectWorkflowImages(root, definitions, {cacheId})` → entrées (nœuds
  `source` + `nex_loader`, hash/label dédupliqués par hash, `demo` une fois,
  valeurs invalides ignorées, origines/badges) et previews (nœuds
  `definitions[type].editor === "preview"`, id qualifié clusters, nom, URL
  cache `/api/previews/<cacheId>/<node>/thumbnail?index=-1`) ; helpers libellé
  `rendu-<nœud>.png` dédupliqué/sanitizé.
- `custom_packs/nex/web/nex_loader/index.js` :
  - bouton-icône SVG style cœur « image/galerie » (sans label, tooltip/
    `aria-label` « Voir la galerie d'images ») à côté des boutons upload/dernier
    rendu ;
  - modale « Galerie d'images » : backdrop/Échap/×, groupes Entrées/Rendus,
    grille vignettes scrollable, lazy/borné, placeholders assets/previews
    manquants, badges provenance et compteur batch (`X-Series-Length`) ;
  - sélection : entrée → `setParams({source: hash, label})` ; rendu → import
    pleine résolution `/api/previews/.../image?index=-1` via
    `uploadRenderAsset` → `setParams({source, label: "rendu-<nœud>.png"})` ;
    source courante surlignée ; fermeture ; garde `busy`/`disposed` ; erreurs ;
  - refresh : ouverture + bouton + poll léger tant que la modale est ouverte
    (signature workflow/previews/onglet), cache-bust ; nettoyage timers,
    listeners, URLs blob dans `onDispose`/fermeture ;
  - boutons/clic aperçu/drag-drop/menu/MCP existants inchangés.
- Tests : tests Node du helper d'inventaire (`collectWorkflowImages`,
  dédup/demo/invalides/previews/editor/cluster/libellés) + tests statiques
  `test_nex_loader.py` (icône/galerie/modale/import/setParams/cleanup, pas de
  nouveau nœud, absence de `/api/assets/pick`).

Hors périmètre : docs/brain/CHANGELOG/STATUS/runtime/IRL (T02), cœur SpaghUI,
route pack, nouveau nœud, `nexAgent`.

## Plan d'attaque

- Faits observés : les extensions accèdent aux globals `workflow()`,
  `graphNodes()`, `definitions`, `activeTab` ; `source` stocke `params.asset`,
  `nex_loader` `params.source` ; previews en cache par `cacheId` + id qualifié
  (`preview_cache.namespace`), route `thumbnail?index=-1` avec en-têtes
  `X-Series-Length` pour les batches ; `web/shared/render-source.js` fournit
  `uploadRenderAsset` pour importer un blob dans `data/assets`.
- Étapes :
  1. Module `workflow-images.js` + tests Node.
  2. Bouton-icône galerie + modale + sélection + refresh/cleanup dans
     `nex_loader/index.js`.
  3. Tests statiques, `node --check`, gates ; runtime recopié.
- Vérification prévue : tests Node/statiques qui échouent sans collecte
  (entrées/previews/dédup) ou sans modale/sélection ; `node --check`.

## Critères d'acceptation

- [x] PRD-015 validé (2026-12-28) avant exécution.
- [x] Bouton-icône galerie (style image, tooltip, sans label) ouvre la modale ;
      Entrées Load Image + `nex_loader` (dédup, `demo` une fois) et Rendus
      previews en cache avec vignettes/badges/placeholders.
- [x] Clic entrée/rendu : `source`/`label` mis à jour (rendu importé en asset),
      surbrillance, fermeture, undo ; refresh et cleanup sans fuite ; boutons
      existants/`nexAgent` inchangés.
- [x] Tests pack/cœur/JS verts, `check_install.py` OK ; traces et commit
      `[PRD-015/TICKET-01]`.

## Notes / décisions

Implémenté : `custom_packs/nex/web/shared/workflow-images.js`
(`collectWorkflowImages`, `sanitizeLabelPart` : entrées `source`/`nex_loader`
dédupliquées par hash, `demo` une fois, labels/previews `editor="preview"`,
ids qualifiés clusters, URLs `thumbnail/image?index=-1` + cache-bust) ; bouton-
icône SVG galerie `.nex-loader-gallery` (tooltip/`aria-label` « Voir la galerie
d'images ») ; modale `.nex-gallery-*` (backdrop/Échap/×, sections Entrées/Rendus,
grille vignettes, badges compteur batch via `X-Series-Length`, placeholders,
surbrillance source courante, sélection entrée directe / rendu via
`uploadRenderAsset` pleine résolution, status/busy, refresh bouton + poll 700 ms
signature workflow/previews/onglet, `onDispose` nettoie timer/listeners/URLs
blob). Tests : `test_nex_workflow_images.py` (statique + Node) et
`test_nex_loader.py` (statique). Gates : pack 177/177, cœur 168/168,
`node --check` OK (T02 pour `check_install.py`/runtime/IRL).
