---
type: concept
title: Chargement quantifié des modèles de diffusion
summary: Formats quantifiés (BF16, INT8 ConvRot, NVFP4, W4A8, FP8) et chemins de chargement par backend.
tags: [quantification, nvfp4, convrot, diffusion, dynamic-vram]
created: 2026-12-23
updated: 2026-12-27
sources: [raw/2026-12-23-fibo2-nvfp4.md]
---

# Chargement quantifié des modèles de diffusion

SpaghUI charge les checkpoints quantifiés selon le backend de la famille ; le
format est décrit par un fichier `.comfy_quant` (JSON) accolé à chaque
projection. Voir [fibo2-nvfp4](fibo2-nvfp4-limites.md).

## Formats et chemins

- **BF16 dense** : poids flottants sans `.comfy_quant`.
- **INT8 ConvRot** (`int8_tensorwise` + `convrot: true`) :
  `spaghui_app/diffusion/convrot.py` (`ConvRotLinear`, `ConvRotEmbedding`,
  `ConvRotW4A4Linear`) ; noyau `comfy_kitchen.int8_linear` (option
  `input_act="swiglu"` pour le MLP fusionné FIBO).
- **FP8** (`float8_e4m3fn`) : `ScaledLinear` (échelle `weight_scale`).
- **NVFP4** : poids uint8 packés (entrée /2), block scales swizzlées
  (`weight_scale`, fp8), échelle globale (`weight_scale_2`), `input_scale`
  optionnel. Deux implémentations : `nodes/image_models/quant.py::NVFP4Linear`
  (déquantification `dequantize_nvfp4` + `F.linear`, familles Klein/Z-Image/
  Qwen/MOSS) et `spaghui_app/diffusion/minimax_h3/nvfp4.py::H3NVFP4Linear`
  (noyau tensor-core `quantize_nvfp4` + `scaled_mm_nvfp4` sur Blackwell,
  capability ≥ 10, fallback déquantification).
- **W4A8** (`asym_w4a8_int8`) : `W4A8Linear` (`comfy_kitchen.w4a8_int8_linear`).

## Contraintes transverses

- Les backends dédiés (`fibo2`, `ernie_image`, `ltx25`, `ideogram46`, `h3`)
  **valident explicitement** les formats acceptés : un format non listé est
  rejeté avec un message clair (pas de chargement partiel).
- Certains valident les **shapes denses** avant chargement : un checkpoint packé
  (NVFP4, poids 4 bits) doit être interprété avec sa taille logique, sinon rejet
  de dimensions.
- `DynamicVRAM` compte les buffers réels (poids + échelles) pour déplacer les
  blocs et calculer la réserve ; un adaptateur NVFP4 doit exposer des buffers
  ordinaires déplaçables.
- Les noyaux NVFP4 dépendent du matériel (tensor cores FP4 = Blackwell) ; hors
  de là, le fallback déquantifie avant la multiplication.

## Relations

- [memoire-vram-ram-workflows](memoire-vram-ram-workflows.md) — cycle de vie
  mémoire (chargement paresseux, libération par famille, caches persistants).
