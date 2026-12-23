# TICKET-02 — Panneau web dans le nœud + copie runtime + smoke

- PRD : PRD-002-hello-image-info
- Statut : en cours (technique OK, validation IRL utilisateur en attente)
- Dépend de : TICKET-01
- Dernière maj : 2026-12-23

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-002 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Le nœud `hello_image_info` affiche dans sa carte les informations de l'image
(panneau custom) et le pack copié dans `data/custom_nodes/` est chargé par un
serveur de test, avec sortie JSON vérifiée.

## Périmètre

- `custom_packs/hello_image_info/web/index.js` (`replaceFields = true`) et
  `custom_packs/hello_image_info/__init__.py` (`WEB_MODULES`) :
  panneau dimensions/pixels/mode/canaux/alpha/ICC/métadonnées + `<pre>` JSON,
  état lu via `context.getEditorState()` (clé `ui.image_info`), message avant le
  premier run, `onDispose` propre.
- `custom_packs/hello_image_info/README.md` : sync
  `custom_packs/hello_image_info/` → `data/custom_nodes/hello_image_info/`,
  activation dans Custom Nodes Manager, redémarrage requis, exemple de workflow.
- Copie runtime dans `data/custom_nodes/hello_image_info/` (ignoré par git) et
  activation ; smoke serveur de test port 8190 (chargement du pack, nœud dans le
  catalogue, exécution via workflow minimal ou test équivalent).

Hors périmètre : route HTTP custom, bouton copier, publication registry,
modification du code cœur, PR amont.

## Plan d'attaque

- `web/index.js` : module ESM sans dépendance ; construction du panneau,
  `getEditorState()` async, garde `onDispose`, affichage compact et scrollable
  compatible thème sombre existant (styles inline simples).
- Vérification prévue : lint/parse JS (node --check si Node dispo, sinon revue),
  smoke serveur : activer le pack, redémarrer, vérifier le chargement
  (`[Custom Nodes] hello_image_info ... [OK]`) et l'absence d'erreur, tester le
  JSON et le panneau sur une image avec/sans métadonnées.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2026-12-23 (tickets + mode autonomie).
- [x] Pack copié et chargé par `CustomNodesManager` sans erreur ; nœud visible (`[Custom Nodes] hello_image_info ... [OK]`, 370 nœuds au total, `/api/nodes` et `/nodes/hello_image_info/web/index.js` servis).
- [ ] Panneau web rendu dans le nœud (état pré-run + état post-run) — à confirmer IRL (JS syntaxe OK via `node --input-type=module --check`, état `ui.image_info` vérifié dans `cache/node-editors/.../state.json`).
- [x] Sortie JSON vérifiée par évaluation serveur (image source 768×528, JSON 15 clés, `ui.image_info` sauvé) ; test avec métadonnées réelles à confirmer IRL avec `Load Image.out_metadata`.
- [x] README du pack clair (sync, activation, redémarrage) ; `data/` non commité ;
      `unittest` 43/43 OK + 5 tests pack OK ; commit atomique sur `main`.

## Notes / décisions

- `web/index.js` (ESM, `replaceFields = true`) : panneau dimensions/pixels/mode/
  alpha/ICC/métadonnées + JSON scrollable, lit `ui.image_info` via
  `getEditorState()`, message avant run, `onDispose`.
- `WEB_MODULES = {"hello_image_info": "index.js"}` ajouté ; README du pack
  (sync `custom_packs/` → `data/custom_nodes/`, activation, test IRL).
- Runtime : copie dans `data/custom_nodes/hello_image_info/` (ignoré) +
  `data/custom_nodes_manager.json` activé. Smoke serveur port 8190 : pack chargé
  (370 nœuds), web asset servi, puis serveur arrêté et `data/server.json` restauré
  sur 8189.
- Évaluation serveur en processus : `evaluate()` sur `source` demo → `hello_image_info`
  produit le JSON attendu et écrit `cache/node-editors/.../info/state.json` avec
  `ui.image_info`. Reste la validation visuelle/IRL utilisateur (panneau dans le
  navigateur, image réelle avec `out_metadata`).
