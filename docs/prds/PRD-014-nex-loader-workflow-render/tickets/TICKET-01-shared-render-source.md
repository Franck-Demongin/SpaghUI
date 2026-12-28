# TICKET-01 — Module partagé de rendu (`web/shared`) et migration `nexAgent`

- PRD : PRD-014-nex-loader-workflow-render
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket (statut `en cours`, code,
> commit) avant que le PRD-014 soit passé à `validé` par accord explicite de
> l'utilisateur.

## Objectif (atomique)

La détection du dernier rendu du workflow et le flux fetch/validation/upload
vers `/api/assets` vivent dans un module partagé
`custom_packs/nex/web/shared/render-source.js`, et `nexAgent` l'utilise sans
changement de comportement (PRD-011).

## Périmètre

- `custom_packs/nex/web/shared/render-source.js` (nouveau module ES) :
  - `currentEditorTab()` et `currentRender(context)` — mêmes règles que
    PRD-011 : onglet actif, `cacheId` du graphe vérifié, ids du graphe courant via
    `context.getGraphSnapshot()`, candidats image de `tab.previews` (exclusion
    `comparison`/`audio`/`empty`/`value`), priorité au `tab.viewer` si son
    nœud correspond, fallback `tab.viewer` si `viewer.image` et nœud du graphe,
    sinon dernière preview image ;
  - flux rendu : fetch de `render.url` (`cache:"no-store"`), validation
    `response.ok`/blob non vide/MIME image, upload `POST /api/assets`
    (`Content-Type: application/octet-stream`), retour `{asset, width, height}`
    ou erreur explicite (messages PRD-011 conservés ou équivalents) ;
- `custom_packs/nex/web/nex_agent/index.js` : importer le module partagé
  (`../shared/render-source.js`), supprimer les copies locales de
  `currentEditorTab`/`currentRender`/fetch/upload du rendu ; conserver
  `nextRenderLabel` (`rendu.png`/`rendu-<n>.png`), la déduplication par asset,
  `addRenderAttachment`, `syncControls`, `startRenderPolling`/cleanup et tous
  les statuts/UX PRD-011 inchangés ;
- tests statiques mis à jour/ajoutés : `test_nex_agent_ui_images.py` (vérifie
  l'import du module partagé et le maintien des marqueurs PRD-011 dans
  `nex_agent` + le module partagé), tests statiques du module partagé.

Hors périmètre : le bouton `nexLoader` (T02), docs/brain/runtime/IRL (T03),
changement de comportement de `nexAgent`, cœur SpaghUI.

## Plan d'attaque

- Faits observés : `custom_packs/nex/web/nex_agent/index.js` contient
  `currentEditorTab`/`currentRender`/`addRenderAttachment` ; le serveur sert
  tout le dossier `web/` du pack sous `/nodes/<kind>/web/...` (sous-dossiers
  autorisés), donc `../shared/render-source.js` est servi depuis les deux
  routes `nex_agent`/`nex_loader` ; `test_nex_agent_ui_images.py` vérifie
  aujourd'hui la présence de `currentRender`/`tab.previews`/`tab.viewer` dans
  `index.js`.
- Étapes :
  1. Créer `web/shared/render-source.js` en déplaçant la logique à
     l'identique (signatures adaptées au `context` de l'extension).
  2. Brancher `nex_agent/index.js` sur le module partagé, sans changer les
     labels/dédup/statuts.
  3. Adapter/ajouter les tests statiques et lancer `node --check`.
- Vérification prévue : tests statiques qui échouent si le module partagé
  n'est pas importé ou si les règles PRD-011 manquent ; `node --check` des
  deux fichiers ; non-régression PRD-011 (statuts, labels, dédup).

## Critères d'acceptation

- [x] PRD-014 validé par l'utilisateur (2026-12-28) avant exécution.
- [x] Module partagé `web/shared/render-source.js` créé et importé par
      `nexAgent` sans changement de comportement PRD-011.
- [x] Tests statiques verts, `node --check` OK, suite pack/cœur au vert,
      `check_install.py` OK.
- [x] Traces : `STATUS.md`, PRD (décisions/notes) ; commit atomique
      `[PRD-014/TICKET-01]`.

## Notes / décisions

Créé `custom_packs/nex/web/shared/render-source.js` : `currentEditorTab`,
`currentRender(context)`, `fetchRenderBlob(render)`, `uploadRenderAsset(render)`
(règles PRD-011 et validation fetch/blob/MIME/upload `/api/assets`).
`custom_packs/nex/web/nex_agent/index.js` importe `currentRender` et
`uploadRenderAsset` (`currentRender(state.context)`), conserve
`nextRenderLabel`, déduplication, attachments et polling. Tests :
`test_nex_render_source.py` (statique + comportement Node : règles de
sélection, filtres, viewer/fallback, cacheId, fetch/upload/erreurs) et
`test_nex_agent_ui_images.py` adapté. Gates : pack 174/174, cœur 168/168,
`node --check` OK, `check_install.py --mode cuda --require-cuda` OK.
