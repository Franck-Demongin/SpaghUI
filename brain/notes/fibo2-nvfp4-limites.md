---
type: experience
title: FIBO 2.0 et NVFP4 — causes du rejet et pistes
summary: FIBO 2.0 n'accepte que BF16/INT8 ConvRot ; causes du rejet NVFP4 et pistes de support.
tags: [fibo2, nvfp4, quantification, limites, backend]
created: 2026-12-23
updated: 2026-12-26
sources: [raw/2026-12-23-fibo2-nvfp4.md]
---

# FIBO 2.0 et NVFP4 — causes du rejet et pistes

Contexte : un checkpoint `fibo2_dev_nvfp4.safetensors` (ComfyUI) n'est pas
utilisable par le backend FIBO 2.0 du fork (`spaghui_app/diffusion/fibo2/`). Voir
[chargement-quantifie](chargement-quantifie-diffusion.md) et
[fork-spaghui](fork-spaghui.md).

## Ce qui se passe

- `weights.py::linear()` exige `format == "int8_tensorwise"` → un `.comfy_quant`
  `nvfp4` lève « Choose BF16 or INT8 ConvRot for FIBO 2.0. ».
- `weights.py::layout()` valide des shapes **denses** (`x_embedder.weight ==
  (3584, 128)`, largeur interne `w2` ∈ [9500, 9728]) : en NVFP4 les poids uint8
  sont packés (entrée /2) → rejet de dimensions avant même `linear()`.
- `assign()` ne connaît que dense BF16 ou `.comfy_quant` → `linear()`
  (INT8 ConvRot/ScaledLinear) ; aucun `NVFP4Linear`.
- `network.py::MLP.forward` n'a le chemin SwiGLU fusionné (`input_act="swiglu"`)
  que pour ConvRot ; `runtime.py` étiquette tout `.comfy_quant` comme « INT8 ».
- `validate_encoder` rejette les encodeurs dont le nom contient `fp8|int4|w4a4`
  (FIBO exige Qwen3-VL 4B BF16 ou INT8 ConvRot).
- Le catalogue `fibo2.json` ne déclare que BF16 et INT8 ConvRot (pas d'asset
  NVFP4) ; le NVFP4 est pourtant supporté ailleurs (image_models, H3).

## Ce qu'il faut retenir

Support NVFP4 FIBO 2.0 = chantier ciblé : (1) lecture des shapes packées dans
`layout()` ; (2) projection NVFP4 validée (contrat comfy-quants, noyau + fallback,
buffers compatibles `DynamicVRAM`) ; (3) chemin MLP fusionné `w13` (chunk(2) ou
noyau SwiGLU NVFP4) ; (4) log/format explicite ; (5) catalogue `fibo2.json` +
docs + tests sans GPU (validation/rejet) + benchmark CUDA borné (qualité vs
INT8 ConvRot/BF16). Suite suggérée au backlog : étude préalable ETUDE-001.

## Relations

- [fibo2-prompt-vgl](fibo2-prompt-vgl.md) — format de prompt texte/VGL du même
  nœud FIBO 2.0 (indépendant du support de quantification des poids).
