---
type: entity
title: Krea 2 FP8 scaled et support nex_ksampler
summary: Format FP8 scaled ComfyUI sans .comfy_quant, bruit silencieux du KSampler cœur, contournement nex_ksampler.
tags: [krea2, fp8, quantification, custom-node, nex, checkpoint]
created: 2026-12-26
updated: 2026-12-26
sources: [raw/2026-12-26-krea2-fp8-scaled-nex-ksampler.md]
---

# Krea 2 FP8 scaled et support nex_ksampler

Le checkpoint Comfy-Org `krea2_turbo_fp8_scaled.safetensors` (13,1 Go) n'est pas
chargeable par le chemin Krea 2 cœur du KSampler : il décrit ses 256 projections
quantifiées uniquement dans `__metadata__._quantization_metadata`
(`{"layers": {… "format": "float8_e4m3fn"}}`) avec des `.weight_scale` scalaires,
au lieu de clés `<couche>.comfy_quant` par tenseur. `qwen_weights.load_weights`
exige ces clés et saute sinon les projections → **bruit statique sans erreur**.
Voir [nex-loader](nex-loader.md) pour le pack.

## Ce qui n'est pas en cause

- `load_diffusion_model`, `load_text_encoder`, `load_vae`, `qwen_text_encode`,
  `qwen_vae_decode` : OK. `qwen3vl_4b_fp8_scaled` a ses 252 `.comfy_quant`
  (`ScaledLinear` supporté), `qwen_image_vae` est en BF16.
- Seul le chargement du transformer Krea 2 dans le KSampler est bloqué.

## Contournement `nex_ksampler` (PRD-004)

- Node custom `nex_ksampler` (pack `nex`) : schéma identique au KSampler cœur,
  délègue à `qwen_runtime().sample()` avec `krea2_fp8.patched_loader(model)` si
  `family == krea2` ; sinon comportement cœur inchangé.
- `krea2_fp8.py` : `_MetadataCheckpoint` ajoute les `.comfy_quant` synthétiques
  (tenseurs `uint8` JSON) et recharge le transformer avec les helpers cœur ;
  délègue au loader cœur si `.comfy_quant` natifs (INT8 ConvRot) ou autres
  familles. Le patch est restauré en `finally`.
- Validé GPU (RTX 5080 16 Go) : 1216×1664, 8 steps CFG 1 → 45 s, Dynamic VRAM
  5079/12534 MiB résident, aucun OOM, image cohérente.

## Limites

- `ScaledLinear` convertit FP8→BF16 à chaque projection (coût ~37 s pour 8
  steps) ; LoRA FP8 non validé ; un repli `_quantization_metadata` dans
  `krea2_weights` cœur (PR amont) rendrait `nex_ksampler` inutile.
