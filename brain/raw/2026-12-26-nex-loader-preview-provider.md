# Source — nexLoader : `preview_provider=True` requis pour l'éditeur MaskPro (2026-12-26)

> Correctif IRL après ajout du menu contextuel image (PRD-003, T03). Source
> brute, immuable.

- Symptôme : « Open in MaskPro » ajoutait et liait bien le nœud
  `orion4d_maskpro` (inputs `image` + `mask` depuis `out`/`out_mask`), mais
  l'éditeur ne s'ouvrait pas (popup ouvert puis refermé).
- Diagnostic : `POST /api/node-editor-inputs/resolve` sur le MaskPro retournait
  400 `nex_loader [loader] · Run the upstream image nodes once to cache this
  editor input.` — `spaghui_app/graph_evaluation.py:109` exige
  `definition.preview_provider` (ou `control_provider`) pour évaluer un nœud
  amont en mode `preview_only`.
- Cause : le nœud cœur `Load Image` fait `replace(NODE, preview_provider=True)`
  (`nodes/source/__init__.py`), `nex_loader` ne l'avait pas.
- Correctif : `preview_provider=True` ajouté à la définition de `NODE`
  (`custom_packs/nex/nex_loader/__init__.py`) ; test ajouté
  (`NODE.preview_provider is True`).
- Vérifié en serveur de test 8190 : workflow synthétique `nex_loader` (demo) →
  `orion4d_maskpro` (`image`+`mask`) → `/api/node-editor-inputs/resolve` OK
  (`inputs: image, mask` ; `images: input_image, input_mask`).
