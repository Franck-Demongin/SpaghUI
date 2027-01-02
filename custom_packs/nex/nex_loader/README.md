# `nex_loader` — nexLoader (pack `nex`)

Chargeur d'image dont la source est modifiable via le serveur MCP, contrairement
au nœud cœur `Load Image`. Doc du pack : [`../README.md`](../README.md).

## Contrat

- **Champs** :
  - `source` (texte, requis, défaut `"demo"`) :
    - `"demo"` → image d'exemple ;
    - hash d'asset de 64 caractères hexadécimaux → image du store local
      `data/assets/` (celles importées par `Load Image` ou via le panneau de
      `nexLoader`) ;
    - toute autre valeur → erreur explicite.
  - `label` (champ **caché**, non exposé au MCP) : nom de fichier d'origine
    pour l'affichage seulement.
- **Éditeur MaskPro** : `preview_provider=True` comme `Load Image`, pour que
  MaskPro puisse résoudre les entrées image/masque via `out`/`out_mask` sans run
  préalable.
- **Sorties** : `out` (Image), `out_mask` (Mask : canal alpha, ou masque blanc
  opaque si l'image n'a pas d'alpha), `out_width` (Width), `out_height`
  (Height).
- **Panneau du nœud** (`web/nex_loader/index.js`, `replaceFields = true`) :
  aperçu de l'image, nom de fichier seul, dimensions lues côté navigateur
  (`naturalWidth`/`naturalHeight`), clic sur l'aperçu (**sélecteur de fichier
  natif navigateur/OS** via un `<input type="file">` caché de l'extension) ou
  **glisser-déposer** une image sur le nœud (`POST /api/assets`) ; dans les deux
  cas l'image est copiée dans le store d'assets et `source` reçoit son hash.
  Plus aucun appel `/api/assets/pick` (dialogue Tkinter serveur) depuis
  `nex_loader`.
- **Bouton-icône « preview active »** (`web/nex_loader/index.js`, module partagé
  `web/shared/render-source.js` avec `nexAgent`) : icône SVG du cœur « Ouvrir un
  cluster » (sans label, tooltip/`aria-label` « Charger la preview active du
  workflow actif »), charge la preview active du workflow actif — image
  actuellement affichée dans la preview/le viewer de l'éditeur (dernier rendu
  après un run, ou rendu précédent/image affichée depuis un nœud du workflow) —
  même règle que « Ajouter la preview » de `nexAgent` : onglet et graphe
  courants, `previews` image + `viewer`, priorité viewer, fallback
  viewer/dernière preview. Pour un nœud de preview en cache, récupère l'original
  pleine résolution `/api/previews/.../image` (index et révision de la frame
  batch courante), pas la vignette plafonnée à 1000 px ; fallback sur le blob de
  preview sinon. Upload `POST /api/assets`, `source` = hash et
  `label = "preview.png"`. Désactivé avec tooltip explicite sans preview
  accessible (aucun nœud d'aperçu exécuté ou aucun run image) ; état rafraîchi
  par poll léger (~700 ms) nettoyé au dispose ; si le hash est déjà le `source`
  courant, message « déjà chargée » sans réécriture. La preview devient un asset
  normal `data/assets/<hash>`. Un second
  bouton-icône « Upload depuis le navigateur » (icône SVG du cœur, sans label)
  ouvre le même sélecteur natif que le clic sur l'aperçu (comportement du clic
  conservé).
- **Galerie d'images** (bouton-icône style image, sans label, tooltip/
  `aria-label` « Voir la galerie d'images » ; `web/nex_loader/workflow-images.js`) :
  fenêtre modale (Échap/clic fond/×) de vignettes dans **un seul flux flex
  `flex-wrap`** (largeur de carte fixe calculée pour remplir les rangées ;
  badge `Entrée`/`Rendu` sur chaque carte, Entrées puis Rendus ; hauteur du corps
  entre 2 rangées + gap et 3 rangées + gaps, scroll au-delà) —
  **Entrées** : images des nœuds Load Image (`source`) et `nex_loader` de
  l'onglet actif, dédupliquées par hash (`demo` une fois, label d'origine,
  provenance, placeholder si asset manquant) ; **Rendus** : images en cache des
  nœuds `editor="preview"` du workflow actif (`thumbnail?index=-1`, batch =
  dernière frame + badge compteur, nom du nœud, placeholder si cache absent).
  Clic entrée → `source`/`label` directs ; clic rendu → import pleine résolution
  `/api/previews/.../image?index=-1` vers `POST /api/assets` puis
  `source`/`label = rendu-<nœud>.png` ; source courante surlignée, modal fermée,
  undo respecté. Rafraîchissement : ouverture, bouton « Rafraîchir » et poll
  léger (signature graphe/previews/onglet) ; timers/listeners/URLs blob
  nettoyés au dispose. Limites v1 : onglet actif uniquement, pas d'images
  intermédiaires non preview, pas de `save_image`/`data/outputs`, pas d'audio/
  comparaisons/masques, inventaire client-only.
- **Menu contextuel de l'image** (clic droit sur l'aperçu d'une image importée,
  comme `Load Image` ; pas sur l'image d'exemple `demo`) :
  **Copy Image** (clipboard navigateur, fallback `POST /api/assets/{asset}/clipboard`),
  **Open** (image pleine taille dans un nouvel onglet), **Open in MaskPro**
  (crée/ouvre un nœud MaskPro relié à `out` + `out_mask`) ; ailleurs sur la
  carte, le menu générique du nœud (`Run to this node`, `Rename`, `Clone`…) reste
  celui du cœur.

## Utilisation MCP

`source` est un champ texte déclaré, aux noms acceptés par le filtre MCP :

1. Inspecter : `inspect_tab` (le champ `source` apparaît dans `params`, jamais
   dans `omitted`) et `describe_node("nex_loader")`.
2. Changer d'image : `edit_tab` avec
   `{"op": "set", "id": "<node_id>", "params": {"source": "<asset hash>"}}`.
3. Relancer : `run_tab` charge la nouvelle image ; `undo_edit` restaure la
   source précédente.

Le hash d'un asset s'obtient depuis le champ `source` courant, depuis le nœud
`Load Image` équivalent, ou en important l'image via l'aperçu (sélecteur de
fichier natif) ou le glisser-déposer sur `nexLoader`.

## Limites

- L'agent MCP ne connaît que les hashes qu'il voit (source courante, autre
  nœud, ou fournis par l'utilisateur) ; lister les assets demanderait un ajout
  cœur hors PRD-003.
- Sorties `out_name`, `out_folder`, `out_metadata` non exposées (le masque est
  livré).
