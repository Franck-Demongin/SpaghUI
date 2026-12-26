---
type: entity
title: Modèles partagés avec ComfyUI
summary: Partage de la bibliothèque ComfyUI via Settings > Model directories : roots, overrides, pièges.
tags: [modeles, comfyui, model-paths, partage, catalogue]
created: 2026-12-23
updated: 2026-12-26
sources: [raw/2026-12-23-modeles-partages-comfyui.md, raw/2026-12-26-fibo2-edit-reference-mcp.md]
---

# Modèles partagés avec ComfyUI

SpaghUI réutilise une bibliothèque de poids existante sans copie, via la
configuration `data/model_paths.json` (**Settings > Model directories**). Voir
[fork-spaghui](fork-spaghui.md) et [catalogue-modeles](catalogue-modeles-model-manager.md).

## Mécanisme

- `root` = racine partagée absolue ; `folders` = overrides par catégorie
  (remplacent `root/<alias>` pour la catégorie). Relu à chaque requête (pas de
  redémarrage) ; l'UI se rafraîchit via `spaghui:model-paths-changed`.
- Catégories : `diffusion_models` (`unet`), `text_encoders` (`clip`), `vae`,
  `loras`, `upscale_models`, `latent_upscale_models`, `BiRefNet` (alias
  `RMBG/BiRefNet`).
- Ordre de résolution : `models/<local>` d'abord, puis override, sinon
  `root/<alias>`. `resolve_model` accepte aussi les chemins absolus (Browse).
- Symlinks : les sous-dossiers symlinkés et fichiers dont `resolve()` sort de la
  racine sont ignorés → utiliser root/override, pas de ferme de liens.

## Configuration locale validée

```json
{
  "root": "/home/franck/Applications/ComfyUI/models",
  "folders": {
    "BiRefNet": "/home/franck/Applications/ComfyUI/models/background_removal"
  }
}
```

- Un `root` sur `/home/franck/Applications/ComfyUI` (sans `/models`) donne des
  listes vides : vérifier que `root/diffusion_models`, `root/vae`… existent.
  Cas revu le 2026-12-26 : le fichier local contenait encore
  `/home/franck/Applications/ComfyUI` ; corrigé via l'API `/api/model-paths`,
  les pickers `vae` listent alors les fichiers ComfyUI.
- Écart de nom VAE pour FIBO 2.0 (revu le 2026-12-26) : les quatre workflows
  `workflow/FIBO2/` attendent `fibo2_flux2_vae.safetensors` (nom de l'asset
  catalogue `fibo2_vae`), absent de `SpaghUI/models/vae` (vide). ComfyUI fournit
  `flux2_ae.safetensors` (336 211 292 octets, même taille que l'asset
  catalogue) : le sélectionner manuellement en chemin relatif
  (`flux2_ae.safetensors`) fonctionne via `<root>/vae/`, ou installer l'asset
  catalogue sous `SpaghUI/models/vae/`. Voir
  [fibo2-prompt-vgl](fibo2-prompt-vgl.md).
- ComfyUI range BiRefNet dans `background_removal/` ; SpaghUI attend
  `<root>/BiRefNet` → override nécessaire (ou Browse).
- Dossiers ComfyUI hors catégories : `checkpoints/`, `clip_vision/`, `sams/`
  (SAM1 `.pth`, pas SAM3.1), `model_patches/` (ControlNet Z-Image),
  `frame_interpolation/`, `detection/`, `geometry_estimation/`.
- Le Model Manager onglet **Installed** liste aussi les fichiers partagés et
  peut les supprimer après confirmation : vérifier le chemin avant suppression
  (risque pour ComfyUI).
