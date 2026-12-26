# TICKET-02 — Panneau web `nexLoader` + README du pack

- PRD : PRD-003-nex-loader
- Statut : validé
- Dépend de : `TICKET-01`
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-003
> et clôture de T01 (sauf mode autonomie explicitement accordé).

## Objectif (atomique)

Le panneau web du nœud `nex_loader` (`custom_packs/nex/web/index.js`) affiche
l'aperçu de l'image courante, son nom de fichier seul et ses dimensions, avec un
bouton **Browse…** qui ouvre le dialogue Tkinter du cœur ; le README du pack
documente installation, activation et usage.

## Périmètre

- `custom_packs/nex/web/index.js` (`replaceFields = true`) : aperçu
  (`/api/assets/{source}/preview` ou `/demo.png`), nom de fichier seul
  (`params.label`, sans chemin), dimensions (`width × height`) lues via
  `getEditorState()` (état sauvé par `node_context`), bouton **Browse…**
  appelant `POST /api/assets/pick` (dialogue Tkinter natif du cœur) et écrivant
  `params.source = asset` + `params.label = label`.
- `custom_packs/nex/README.md` : présentation du pack `nex` et du préfixe
  `nex_*`, installation locale (`cp -r custom_packs/nex data/custom_nodes/nex`),
  activation dans le Custom Nodes Manager, redémarrage, usage, tests.
- `WEB_MODULES = {"nex_loader": "index.js"}` dans `custom_packs/nex/__init__.py`
  si non déjà fait en T01.

Hors périmètre : routes serveur custom, sélecteur de galerie, sorties v2,
modification du cœur, `hello_image_info`.

## Plan d'attaque

- Contexte / faits observés :
  - `custom_packs/hello_image_info/web/index.js` fournit le gabarit de panneau
    custom (`replaceFields = true`, `getEditorState()`, styles existants).
  - `spaghui_app/web/image-import.js` montre l'appel
    `request("/api/assets/pick", { method: "POST" })` → réponse
    `{asset, label, directory}` ; `request` est global côté web.
  - Vues : `/api/assets/{asset}/preview` (miniature 480×320) et `/demo.png`.
- Étapes :
  1. Écrire `web/index.js` (panneau : `<img>` aperçu, ligne nom de fichier
     tronqué, dimensions, bouton Browse… ; état vide/erreur lisible ;
     redraw compatible avec le rendu des nœuds).
  2. Écrire le README du pack.
- Vérification prévue : service statique du module par le serveur de test
  (smoke T03), rendu navigateur sans erreur console ; pas de test unitaire
  navigateur dédié en v1.

## Critères d'acceptation

- [x] Panneau affiche aperçu + nom de fichier seul + dimensions + Browse…
- [x] Browse… ouvre le dialogue Tk et met à jour `source` (hash) et `label` (champ caché).
- [x] README complet (installation, activation, usage, tests).
- [x] Gate(s) au vert : `unittest` cœur, `custom_packs/tests`, lint brain.
- [x] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [x] Commit atomique référencé `[PRD-003/TICKET-02]`.

## Notes / décisions

- Implémenté : `custom_packs/nex/web/index.js` (`replaceFields = true`, panneau
  aperçu `/demo.png` ou `/api/assets/{source}/preview`, nom de fichier seul via
  `params.label`, dimensions via `getEditorState()` `ui.width/height`, bouton
  **Browse…** → `POST /api/assets/pick` → `context.setParams({source, label})`).
- `label` est déclaré comme champ **caché** (`hidden: True`) : `context.setParams`
  exige un champ déclaré, `hidden` le garde hors de portée MCP (`mcpCanSet`
  refuse `spec.hidden`) ; il ne stocke que le basename pour l'affichage.
- `WEB_MODULES = {"nex_loader": "index.js"}` ajouté dans `custom_packs/nex/__init__.py`.
- `custom_packs/nex/README.md` : pack/préfixe `nex_`, valeurs de `source`,
  installation runtime, activation Manager, exemples MCP, tests.
- Vérifié : `custom_packs/tests` 12/12, syntaxe JS (`node --check`).
