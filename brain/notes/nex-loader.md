---
type: entity
title: Pack nex et nœud nexLoader (source d'image via MCP)
summary: Pack nex_* et nexLoader : source MCP, sélecteur natif, galerie workflow, masque alpha.
tags: [custom-node, mcp, nex, load-image, pack]
created: 2026-12-26
updated: 2026-12-28
sources: [raw/2026-12-26-nex-loader.md, raw/2026-12-26-nex-loader-ajustements-irl.md, raw/2026-12-26-nex-loader-menu-contextuel.md, raw/2026-12-26-nex-loader-preview-provider.md]
---

# Pack nex et nœud nexLoader (source d'image via MCP)

Premier nœud du pack custom local `nex` (`custom_packs/nex/` avec un sous-dossier par nœud `nex_loader/`, copie runtime
`data/custom_nodes/nex/`), préfixe `nex_` imposé à tous les nœuds maison. Voir
[fork-spaghui](fork-spaghui.md) et [fibo2-prompt-vgl](fibo2-prompt-vgl.md) pour
le constat initial du blocage MCP.

## Pourquoi le `Load Image` cœur est bloqué par MCP

- Le nœud `source` (`nodes/source/__init__.py`) a `editor="asset"` et **aucun
  champ déclaré** : `inspect_tab` classe `asset` dans `omitted`, `edit_tab`
  lève `Unknown or protected parameter`.
- `spaghui_app/web/mcp-graph.js::mcpCanSet` n'accepte que les champs déclarés
  `text|select|number|boolean|color` dont le nom évite
  `path|folder|directory|filename|file|url|code|…`.
- Aucun outil MCP n'importe de média : le hash d'asset doit déjà exister dans
  `data/assets/`.

## Fonctionnement de `nex_loader` (« nexLoader »)

- Champ déclaré **`source`** (text, défaut `"demo"`) : passe la liste blanche
  MCP → inspectable et modifiable via `edit_tab`, réversible par `undo_edit`.
- Valeurs : `"demo"` (image d'exemple) ou hash d'asset `[a-f0-9]{64}` du store
  `data/assets/` (chargé par `nodes.source.load_asset`) ; toute autre valeur
  échoue avec un message explicite.
- Sorties : `out` (Image), `out_mask` (Mask = `alpha_channel(image)` ou
  `Image.new("L", size, 255)` si pas d'alpha, comme `Load Image`), `out_width`,
  `out_height`. `uses_node_context=True` sauve `{source, width, height}`.
- Champ caché `label` (`hidden: True`) : `context.setParams` l'exige déclaré,
  `hidden` le refuse au MCP ; il ne stocke que le basename du fichier choisi
  pour l'affichage.
- Panneau web (`custom_packs/nex/web/nex_loader/index.js`, `replaceFields = true`) :
  aperçu (`/demo.png` ou `/api/assets/{source}/preview`), nom de fichier seul,
  dimensions lues en JS via `new Image()` sur `/demo.png` ou
  `/api/assets/{source}/image` (`naturalWidth`/`naturalHeight`, sans run) ;
  pas de bouton Browse : clic sur l'aperçu → **sélecteur de fichier natif
  navigateur/OS** (`<input type="file">` caché de l'extension, PRD-013
  2026-12-28) ou glisser-déposer sur le nœud → `POST /api/assets` (upload) ;
  plus d'appel `/api/assets/pick`/Tkinter depuis `nex_loader` ; `source` =
  hash, `label` = basename. Clic droit sur l'aperçu → menu image du cœur
  `openImageMenu` (Copy Image, Open) + **Open in MaskPro** (nœuds liés
  `out`/`out_mask`) ; le menu nœud générique reste celui du cœur ailleurs sur
  la carte. Aucune route custom.
- **Dernier rendu du workflow** (PRD-014, 2026-12-28) : bouton-icône « dernier
  rendu » (icône SVG cœur « Ouvrir un cluster », sans label, tooltip) + bouton-
  icône « Upload depuis le navigateur » (icône SVG cœur upload, sans label) dans
  le panneau ; la détection et l'import blob → `POST /api/assets` sont partagés
  avec `nexAgent` via `web/shared/render-source.js` (`currentRender(context)` +
  `uploadRenderAsset(render)`, règles PRD-011 : onglet/graphe actif, `previews`
  image + `viewer`, viewer prioritaire, pas de comparaison/audio/valeur) ;
  importé en asset normal `data/assets`, `source` = hash, `label =
  "rendu.png"`, déduplication « déjà chargé », poll 700 ms nettoyé au dispose.
  Sans nœud d'aperçu/run image : bouton dernier rendu désactivé avec tooltip.
  Le clic sur l'aperçu ouvre toujours le sélecteur natif.
- **Galerie d'images du workflow** (PRD-015, 2026-12-28) : bouton-icône
  « Voir la galerie d'images » (SVG style cœur) ouvrant une modale dans
  `nex_loader` (pas de nouveau nœud) ; inventaire client-only
  (`web/shared/workflow-images.js` : `collectWorkflowImages`, sans route pack
  ni cœur) — **Entrées** = assets des nœuds Load Image (`source`) et
  `nex_loader` dédupliqués par hash (`demo` une fois), **Rendus** = previews en
  cache des nœuds `editor="preview"` de l'onglet actif (`thumbnail?index=-1`,
  batch dernière frame + badge via `X-Series-Length`) ; **un seul flux flex
  `flex-wrap`** avec largeur de carte fixe calculée (badge `Entrée`/`Rendu`
  par carte, Entrées puis Rendus). Clic entrée → `source`/
  `label` ; clic rendu → import pleine résolution `image?index=-1` → asset →
  `source`/`rendu-<nœud>.png` ; surbrillance source, fermeture, undo ; refresh
  bouton + poll 700 ms signature graphe/previews/onglet, nettoyage au dispose.
  Limites v1 : onglet actif seul, pas d'intermédiaires non preview, pas de
  `save_image`/`data/outputs`/audio/comparaisons/masques.
- `preview_provider=True` (comme `Load Image`) : requis pour que
  `/api/node-editor-inputs/resolve` évalue `nex_loader` en amont d'un MaskPro
  sans run préalable (sinon popup MaskPro refermé).

## Voir aussi

- [spagh-ui-registry](spagh-ui-registry.md) : registre communautaire des packs de nœuds (diffusion de `nex`, ETUDE-003).
- [krea2-fp8-scaled](krea2-fp8-scaled.md) : autre nœud du pack `nex`
  (`nex_ksampler`) et format Krea 2 FP8 scaled.

## Limites

- L'agent MCP ne connaît que les hashes qu'il voit (source courante, autre
  nœud, ou fournis par l'utilisateur) ; lister les assets demanderait un ajout
  cœur hors PRD-003.
- Sorties `out_name`, `out_folder`, `out_metadata` reportées v2 (le masque est livré).
