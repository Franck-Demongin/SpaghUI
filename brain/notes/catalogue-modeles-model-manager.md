---
type: entity
title: Catalogue de modèles et Model Manager
summary: Catalogue statique JSON, Model Manager et correspondance des fichiers de modèles avec les workflows.
tags: [catalogue, model-manager, modeles, workflows]
created: 2026-12-23
updated: 2026-12-23
sources: [raw/2026-12-23-modeles-partages-comfyui.md]
---

# Catalogue de modèles et Model Manager

Le catalogue (`spaghui_app/model_catalog/*.json`) décrit les fichiers de modèles
et les bundles par famille ; le Model Manager les liste, les télécharge, les
vérifie (taille/SHA-256) et aide à compléter un workflow. Voir
[modeles-partages](modeles-partages-comfyui.md) et
[fibo2-nvfp4](fibo2-nvfp4-limites.md).

## Faits clés

- Chaque asset porte au minimum `id`, `folder`, `file`, `url` (Hugging Face
  pinné sur un commit), `publisher` ; souvent `sha256`, `bytes`, `license`,
  `workflow_group`, `aliases`, `suggest_for`.
- **Règle amont** : toute nouvelle architecture, quantification ou format de
  checkpoint doit mettre à jour le catalogue en même temps que le renderer
  (`spaghui_app/model_catalog/README.md`).
- Le contrôle « Current workflow » compare les chemins des loaders aux assets du
  catalogue (via `model_manager.workflow_fields`) ; un fichier présent mais hors
  catalogue n'est pas reconnu comme « installed » du catalogue (sélection
  manuelle possible dans le loader).
- Exemples de fichiers ComfyUI hors catalogue : `fibo2_dev_nvfp4.safetensors`,
  `flux2_ae.safetensors`, `full_encoder_small_decoder.safetensors`,
  `triposplat_vae_decoder_fp16.safetensors`, `krea2_warmpastel.safetensors`,
  `Z-Image-Turbo-Fun-Controlnet-Union-2.1.safetensors`, `birefnet.safetensors`.
- FIBO 2.0 (`fibo2.json`) ne déclare que BF16 et INT8 ConvRot (Dev/Edit Turbo) ;
  son workflow attend `fibo2_dev_int8_convrot.safetensors`,
  `qwen3vl_4b_int8_convrot.safetensors`, `fibo2_flux2_vae.safetensors`
  (`vae/flux2_ae.safetensors` a la même taille que l'asset VAE catalogue).
