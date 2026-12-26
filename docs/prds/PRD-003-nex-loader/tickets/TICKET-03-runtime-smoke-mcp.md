# TICKET-03 — Runtime, smoke serveur et preuve MCP de `nexLoader`

- PRD : PRD-003-nex-loader
- Statut : validé
- Dépend de : `TICKET-01`, `TICKET-02`
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-003
> et clôture de T01/T02 (sauf mode autonomie explicitement accordé).

## Objectif (atomique)

Le pack `nex` est installé/activé dans le runtime local, le serveur de test le
charge, et la recette MCP navigateur démontre que `source` est inspectable,
modifiable et réversible via `inspect_tab`/`describe_node`/`edit_tab`/
`run_tab`/`undo_edit`.

## Périmètre

- Copie `custom_packs/nex/` → `data/custom_nodes/nex/` (ignoré) et activation
  dans `data/custom_nodes_manager.json` (pack `nex` ajouté à `enabled`).
- Smoke serveur borné sur port de test dédié : pack chargé (`[Custom Nodes] nex
  ... [OK]`), nœud `nex_loader` visible dans le catalogue (total +1), asset web
  servi.
- Recette MCP dans le navigateur (Live MCP) : `describe_node("nex_loader")`
  liste le champ `source` ; `inspect_tab` montre `source` dans `params` (jamais
  dans `omitted`) ; `edit_tab` `{"op":"set","params":{"source":"<autre asset>"}}`
  change la source ; `run_tab` charge la nouvelle image (dimensions/rendu
  distincts) ; `undo_edit` restaure la source précédente.
- Documentation : `STATUS.md` (PRD-003), `CHANGELOG.md`, `docs/prds/README.md`
  (état), note brain sur le contournement MCP (`Load Image` cœur) et le pack
  `nex`.

Hors périmètre : modification du cœur, PR amont, publication registry.

## Plan d'attaque

- Contexte / faits observés :
  - `data/custom_nodes_manager.json` :
    `{"safeMode": false, "enabled": [...], "pendingUninstall": []}` ;
    `hello_image_info` déjà activé.
  - Smoke modèle PRD-002 : serveur de test port 8190, config `data/server.json`
    restaurée après arrêt.
- Étapes :
  1. Copier le pack et activer ; redémarrer le serveur de test ; vérifier les
     logs de chargement et `/api/mcp/nodes` (via `inspect_tab`/`describe_node`).
  2. Exécuter la recette MCP navigateur avec un workflow temporaire
     `nexLoader` → `Preview Image` (ou workflow de test) et deux images
     distinctes dans le store.
  3. Rédiger la note brain (connaissance durable : `Load Image` cœur non
     modifiable par MCP, `nexLoader` comme contournement) ; mettre à jour
     `STATUS.md`, `CHANGELOG.md`, `docs/prds/README.md`.
  4. Arrêter le serveur de test, restaurer la config runtime.
- Vérification prévue : logs `[Custom Nodes] nex ... [OK]`, réponses MCP
  ci-dessus, `unittest` cœur, `custom_packs/tests`, lint brain.

## Critères d'acceptation

- [x] Pack copié et activé ; serveur de test le charge (`[OK]`).
- [x] `describe_node`/`inspect_tab` exposent `source` (pas dans `omitted`).
- [x] `edit_tab` change `source` et `run_tab` charge la nouvelle image ;
      `undo_edit` restaure (recette IRL utilisateur 2026-12-26, y compris
      aperçu cliquable, glisser-déposer et sortie `out_mask`).
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`,
      `docs/prds/README.md`, note brain).
- [x] Gate(s) au vert : `unittest`, `custom_packs/tests`, lint brain.
- [x] Commit atomique référencé `[PRD-003/TICKET-03]`.

## Notes / décisions

- Runtime : `custom_packs/nex/` copié dans `data/custom_nodes/nex/` ; `"nex"`
  ajouté à `enabled` de `data/custom_nodes_manager.json` (activé pour le
  redémarrage du serveur 8189 de l'utilisateur).
- Smoke serveur de test (port 8190, `data/server.json` sauvegardé puis restauré
  sur 8189, serveur de test arrêté) :
  - logs : `[Custom Nodes] nex ... [OK] (0.00s, 1 node(s))` ;
  - `/api/nodes` : 372 types ; `/api/nodes["nex_loader"]` et `/api/mcp/nodes`
    exposent `nexLoader` (champ `source` text défaut `demo`, `label` hidden,
    sorties `out`/`out_width`/`out_height`) ;
  - runs HTTP `/api/runs` : `source="demo"` → `output` terminé avec preview ;
    asset 64×48 importé via `POST /api/assets` → run terminé ; `source="nope"`
    → échec `Source must be "demo" or an imported image ID (64 hexadecimal
    characters).` ;
  - `mcpCanSet` (Node vm) : `source` → `true`, `label` (hidden) → `false`.
- Brain : source brute `raw/2026-12-26-nex-loader.md`, note
  `notes/nex-loader.md`, liens depuis `fibo2-prompt-vgl.md` et
  `fork-spaghui.md`, index/lint régénérés (9 notes, 0 erreur).
- **Correction IRL (2026-12-26)** : le panneau lisait les dimensions depuis
  `getEditorState()` et affichait « Run the workflow to measure. » avant le
  premier run. Corrigé : dimensions lues côté navigateur via `Image()` sur
  `/demo.png` ou `/api/assets/{source}/image` (`naturalWidth` × `naturalHeight`),
  sans run préalable.
- **Ajustement IRL (2026-12-26)** : l'aperçu est un bouton cliquable
  (`.asset-preview`) qui ouvre aussi le sélecteur de fichier Tkinter, comme
  **Browse…** (même garde anti double-dialogue).
- **Ajustement IRL (2026-12-26)** : le bouton **Browse…** est supprimé ;
  l'aperçu reste cliquable (dialogue Tkinter) et le nœud est une **zone de
dépôt** pour glisser-déposer une image (`POST /api/assets`, `dragenter/over/
  leave/drop` avec `stopPropagation` pour ne pas déclencher le drop du canvas).
- **Ajout IRL (2026-12-26)** : sortie `out_mask` ajoutée comme dans
  `nodes/source/__init__.py` (`alpha_channel` ou `Image.new("L", size, 255)`),
  libellé « Mask » ; tests alpha/opaque/démo ajoutés (`custom_packs/tests`
  14/14 OK).
- **Recette IRL validée par l'utilisateur (2026-12-26)** : le nœud fonctionne
  (changement de source via MCP, aperçu cliquable + glisser-déposer, dimensions,
  sortie masque) ; T03 clos.

- **Parité menu contextuel image (2026-12-26)** : clic droit sur l'aperçu →
  `openImageMenu` du cœur (Copy Image, Open) complété par **Open in MaskPro**
  si `orion4d_maskpro` est disponible (nœuds liés sur `out` + `out_mask`, un ou
  plusieurs) ; le menu générique du nœud (`Run to this node`, `Rename`,
  `Clone`…) reste celui du cœur ailleurs sur la carte.

- **Correctif MaskPro IRL (2026-12-26)** : « Open in MaskPro » ajoutait et liait
  le nœud mais le popup se fermait aussitôt (`/api/node-editor-inputs/resolve`
  refusait : `nex_loader · Run the upstream image nodes once to cache this editor
  input.`). Cause : `nex_loader` n'avait pas `preview_provider=True` (présent
  sur `Load Image`). Ajouté à la définition du nœud ; résolution MaskPro vérifiée
  en serveur de test.

- **Ajustement IRL (2026-12-26)** : le menu contextuel image n'est plus proposé
  sur l'image d'exemple (`source="demo"`) — clic droit → menu générique du nœud,
  comme une absence d'image ; il reste actif sur les images importées.
