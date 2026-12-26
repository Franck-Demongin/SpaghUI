# Source — nexLoader : ajustements IRL (dimensions, sélection, dépôt, masque) (2026-12-26)

> Retours d'usage réels de l'utilisateur sur `nexLoader` (PRD-003, T03), après
> la première recette. Source brute, immuable.

## Retours et corrections

- **Dimensions sans run** : le panneau affichait « Run the workflow to measure. »
  alors que `/api/assets/{asset}/image` sert l'image pleine taille ; corrigé en
  lisant `naturalWidth`/`naturalHeight` via `new Image()` côté navigateur
  (démo : `/demo.png`). Libellés `Measuring…` / `Dimensions unavailable.`.
- **Clic sur l'aperçu** : l'aperçu est un `<button class="asset-preview">` qui
  ouvre le dialogue Tkinter (`POST /api/assets/pick`), comme l'ancien bouton
  **Browse…**.
- **Zone de dépôt + suppression de Browse…** : le bouton **Browse…** est retiré ;
  le nœud entier est une zone de glisser-déposer (`dragenter/over/leave/drop`,
  upload `POST /api/assets`, `stopPropagation` pour ne pas déclencher le drop du
  canvas) ; un seul fichier à la fois ; garde `busy` partagée avec le clic.
- **Sortie masque** : demande utilisateur de reproduire le nœud original
  `Load Image`. Implémenté comme `nodes/source/__init__.py` : sortie
  `out_mask` (type image) = `alpha_channel(image)` (canal alpha, y compris
  `CMYK_ALPHA` pour CMYK) ou `Image.new("L", image.size, 255)` si l'image n'a
  pas d'alpha. Libellé « Mask ». Sorties actuelles : `out`, `out_mask`,
  `out_width`, `out_height`.
- Vérifié : `custom_packs/tests` 14/14 OK (tests masque alpha 128, image opaque,
  démo), `unittest` cœur 168/168 OK ; `custom_packs/nex/` resynchronisé dans
  `data/custom_nodes/nex/`.
