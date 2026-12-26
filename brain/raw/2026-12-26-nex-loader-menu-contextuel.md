# Source — nexLoader : parité du menu contextuel image (2026-12-26)

> Complément IRL au PRD-003 : reproduction du menu contextuel de l'aperçu du
> `Load Image` cœur dans `nexLoader`. Source brute, immuable.

## Étude du menu original (`spaghui_app/web/image-import.js`)

- Deux menus distincts dans SpaghUI :
  - menu **nœud** générique (`app.js::openNodeContextMenu`, attaché à la carte
    `node-renderer.js:139`) : *Run to this node*, *Rename*, *Clone*, *Clone with
    inputs*, *Copy*, *Bypass/Mute*, *Collapse*, *Reset size*, *Disconnect*…
    automatique pour tout nœud, y compris `nex_loader` ;
  - menu **image** (`image-import.js::openImageMenu`) : seulement *Copy Image*,
    *Open*, et *Open in MaskPro* (réservé à `source.type === "source"`).
- `openImageMenu` fait `event.preventDefault()` : sur l'aperçu, seul le menu
  image s'ouvre (le listener de carte voit `defaultPrevented`).
- *Copy Image* : clipboard navigateur (`ClipboardItem` PNG depuis l'image
  pleine taille) avec fallback `POST /api/assets/{asset}/clipboard`
  (`nodes/copy_to_clipboard.copy` ; `wl-copy`/`xclip` présents ici).
- *Open* : lien nouvel onglet vers `/api/assets/{asset}/image` ou `/demo.png`.
- *Open in MaskPro* : si `nodeWeb.has("orion4d_maskpro")`, cherche les nœuds
  `orion4d_maskpro` liés à `out`, sinon `openMaskPro` crée le nœud à côté avec
  `inputs {image, mask: out_mask}`.

## Implémentation dans `nexLoader`

- `custom_packs/nex/web/nex_loader/index.js` : listener `contextmenu` sur le
  bouton d'aperçu (si image chargée), résolution du nœud local
  (`context.nodeId.split("/").at(-1)` dans `nodes` pour gérer les clusters),
  appel `openImageMenu(event, url, node)` puis ajout des entrées
  **Open in MaskPro** au menu `.image-menu` (le cœur ne les propose que pour
  `source.type === "source"`).
- Aucune modification du cœur ; le menu nœud générique reste actif ailleurs sur
  la carte. Vérifié : syntaxe JS (`node --check`), pack resynchronisé dans
  `data/custom_nodes/nex/`.
