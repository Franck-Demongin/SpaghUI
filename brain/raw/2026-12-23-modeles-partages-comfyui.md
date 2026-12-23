# Source — Modèles partagés ComfyUI et catalogue (analyse de session, 2026-12-23)

> Compte rendu d'analyse du partage de bibliothèque de modèles dans SpaghUI.
> Source brute, immuable.

## Mécanisme `model_paths.py`

- Réglages dans **Settings > Model directories** (API `/api/model-paths`),
  persistés dans `data/model_paths.json` :
  `{"root": "<racine partagée absolue>", "folders": {"<catégorie>": "<override absolu>"}}`.
  Relu à chaque requête (aucun cache, pas de redémarrage nécessaire) ; UI
  rafraîchie via l'événement `spaghui:model-paths-changed`.
- Catégories (`FOLDERS`) : `diffusion_models` (alias `unet`), `text_encoders`
  (alias `clip`), `vae`, `loras`, `upscale_models`, `latent_upscale_models`,
  `BiRefNet` (alias `RMBG/BiRefNet`). S'y ajoutent les `COMPONENT_FOLDERS` de
  `diffusion/values.py` (`diffusion_models`, `text_encoders`, `vae`).
- Ordre de résolution (`model_paths.roots(folder)`) : `models/<alias>` locaux
  d'abord, puis l'override de la catégorie s'il est défini, sinon
  `root/<alias>`. Un fichier local gagne à chemin relatif égal.
- `resolve_model` retourne le premier fichier existant, sinon le chemin
  conventionnel manquant ; les chemins absolus dans les loaders/workflows sont
  acceptés (Browse). `list_models` énumère `.safetensors` récursivement.
- Symlinks : `list_models`/`library_files` ignorent les sous-dossiers symlinkés et
  les fichiers dont `resolve()` sort de la racine → pas de ferme de liens ;
  utiliser root/override.
- Le Model Manager (onglet **Installed**) liste aussi les fichiers du dossier
  partagé et peut les supprimer après confirmation (risque pour ComfyUI :
  vérifier le chemin). Il peut aussi télécharger vers le dossier partagé.

## Configuration locale validée

- Racine partagée : `/home/franck/Applications/ComfyUI/models`
  (avoir un root = `/home/franck/Applications/ComfyUI` sans `/models` donnait
  des listes vides).
- Override `BiRefNet` : `/home/franck/Applications/ComfyUI/models/background_removal`
  (ComfyUI y range `birefnet.safetensors`, SpaghUI attend `<root>/BiRefNet` ;
  l'override corrige l'écart).
- Fichiers ComfyUI directement listés : 5 `diffusion_models`, 3 `text_encoders`,
  5 `vae`, 10 `loras`, `birefnet.safetensors`. `upscale_models` et
  `latent_upscale_models` vides.
- Dossiers ComfyUI hors catégories SpaghUI : `checkpoints/`, `clip_vision/`,
  `sams/` (SAM1 `.pth`, incompatible SAM3.1), `model_patches/` (contient
  Z-Image-Turbo-Fun-Controlnet-Union-2.1), `frame_interpolation/`,
  `detection/`, `geometry_estimation/`.

## Catalogue et compatibilité

- Catalogue statique : `spaghui_app/model_catalog/*.json` (assets + bundles par
  famille). Règle amont (`model_catalog/README.md`) : toute nouvelle
  architecture, quantification ou format de checkpoint doit mettre à jour le
  catalogue en même temps que le renderer.
- Le catalogue FIBO 2.0 (`fibo2.json`) ne déclare que BF16 et INT8 ConvRot
  (Dev/Edit Turbo) ; `fibo2_dev_nvfp4.safetensors` n'y figure pas.
- Fichiers ComfyUI hors catalogue (non reconnus comme « installed » du
  catalogue, sélection manuelle possible) : `fibo2_dev_nvfp4`, `flux2_ae`,
  `full_encoder_small_decoder`, `triposplat_vae_decoder_fp16`,
  `krea2_warmpastel`, `Z-Image-Turbo-Fun-Controlnet-Union-2.1`, `birefnet.safetensors`.
- Le workflow FIBO 2.0 exemple attend les noms catalogue
  (`fibo2_dev_int8_convrot.safetensors`, `qwen3vl_4b_int8_convrot.safetensors`,
  `fibo2_flux2_vae.safetensors`) ; FIBO 2.0 refuse NVFP4 et l'encodeur FP8
  (`validate_encoder` rejette `fp8`), tandis que `vae/flux2_ae.safetensors` a la
  même taille que l'asset catalogue `fibo2_vae` (336 211 292 octets) et reste
  utilisable manuellement.
