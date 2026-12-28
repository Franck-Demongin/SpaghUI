# TICKET-02 — `nexLoader` : bouton « Dernier rendu » (détection, import, poll)

- PRD : PRD-014-nex-loader-workflow-render
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2026-12-28

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-014.

## Objectif (atomique)

Le panneau `nexLoader` expose un bouton « Dernier rendu » qui charge le dernier
rendu image du workflow actif comme `source` du nœud (asset `POST /api/assets`,
`label = "rendu.png"`), avec état actif/désactivé mis à jour et import sans
régression du sélecteur natif/drag-drop.

## Périmètre

- `custom_packs/nex/web/nex_loader/index.js` :
  - bouton compact `.nex-loader-render` (texte « Dernier rendu ») dans le
    panneau sous l'aperçu, avec titre explicite ;
  - état : `currentRender(context)` du module partagé ; désactivé + titre
    « Aucun rendu image disponible — lancez le workflow » sans rendu ; actif
    sinon ; désactivé pendant un import (`busy`) ;
  - clic → import du rendu via le flux partagé (`fetch` blob + validation +
    `POST /api/assets`) → `context.setParams({source: data.asset, label:
    "rendu.png"})` ; si `source === data.asset`, feedback « déjà chargé » sans
    réécriture ; statut « Importing render… » pendant l'opération ; erreur
    explicite si rendu expiré/vide/non image, `source` inchangé ; garde
    `disposed` ;
  - poll léger (~700 ms) pour recalculer l'état actif/désactivé pendant que le
    panneau est monté, nettoyé dans `context.onDispose` ; aucun timer orphelin ;
  - drag-drop, sélecteur natif (input file), menu contextuel Copy/Open/MaskPro,
    aperçu/dimensions/`label`, MCP `source` inchangés.
- Tests statiques dans `custom_packs/tests/test_nex_loader.py` : bouton/titre,
  utilisation de `currentRender`/module partagé, fetch/upload, `setParams`
  `{source, label: "rendu.png"}`, déduplication, poll + cleanup `onDispose`,
  absence de `/api/assets/pick`.

Hors périmètre : module partagé/migration `nexAgent` (T01), docs/brain/runtime/
IRL (T03), cœur SpaghUI, nouveau backend, sélection manuelle multi-rendus.

## Plan d'attaque

- Faits observés : `nex_loader/index.js` a déjà `upload(file)`/`setParams`,
  un input file natif et `context.onDispose` ; les URLs preview sont
  `blob:` ou `/api/previews/...` (fetch même origine) ; `nexLoader` n'a pas de
  rendu propre dans `tab.previews` (on cible les nœuds d'aperçu du graphe).
- Étapes :
  1. Importer le helper partagé et ajouter le bouton + états/titres.
  2. Brancher le clic sur l'import rendu → `/api/assets` → `setParams`.
  3. Ajouter le poll + cleanup `onDispose`, tests statiques, `node --check`.
- Vérification prévue : tests statiques qui échouent sans bouton/import/poll ;
  `node --check` ; non-régression PRD-013 (input file natif, drag-drop).

## Critères d'acceptation

- [x] PRD-014 validé (2026-12-28) avant exécution.
- [x] Bouton « Dernier rendu » présent/actif selon `currentRender`, chargement
      du rendu en asset + `setParams({source, label})`, déduplication et
      erreurs explicites.
- [x] Poll nettoyé (`onDispose`), aucun timer orphelin ; sélecteur natif,
      drag-drop, MCP/MaskPro inchangés.
- [x] Tests statiques verts, `node --check` OK, suite pack/cœur au vert,
      `check_install.py` OK.
- [x] Traces : `STATUS.md`, PRD (notes/décisions) ; commit atomique
      `[PRD-014/TICKET-02]`.

## Notes / décisions

Implémenté dans `custom_packs/nex/web/nex_loader/index.js` : bouton
`.nex-loader-render` « Dernier rendu » dans le panneau, `currentRender(context)`
et `uploadRenderAsset(render)` du module partagé, `setParams({source, label:
"rendu.png"})`, déduplication si `source === asset` (« Ce rendu est déjà
chargé. »), statut « Importing render… », garde `busy`/`disposed`, poll
700 ms nettoyé dans `context.onDispose` (`renderTimer`/`clearInterval`).
Sélecteur natif, drag-drop, menu contextuel et MCP inchangés. Test statique
ajouté dans `test_nex_loader.py`. Gates : pack 175/175, cœur 168/168,
`node --check` des 3 JS OK, `check_install.py --mode cuda --require-cuda` OK.
