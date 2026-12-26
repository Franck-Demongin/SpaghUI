# Source — Krea 2 FP8 scaled : diagnostic et node `nex_ksampler` (2026-12-26)

> Session PRD-004 : rendre `workflow/Local/Krea2/Krea2 Turbo (local).json`
> fonctionnel avec `krea2_turbo_fp8_scaled.safetensors` sans modifier le cœur.
> Source brute, immuable.

## Symptôme

Run du workflow Krea 2 avec `krea2_turbo_fp8_scaled.safetensors` : `completed`
sans erreur mais image de bruit statique.

## Diagnostic (code + en-têtes de checkpoints)

- `load_diffusion_model`, `load_text_encoder`, `load_vae`, `qwen_text_encode`,
  `qwen_empty_latent`, `model_only_lora_stack`, `qwen_vae_decode` : OK.
  - `checkpoint_family` détecte `krea2` pour
    `krea2_turbo_fp8_scaled.safetensors`, `qwen3vl_4b_fp8_scaled.safetensors` et
    `qwen_image_vae.safetensors`.
  - Text encoder : 252 clés `.comfy_quant` (`float8_e4m3fn`, scale scalaire F32)
    → `krea2_weights.load_linear` (ScaledLinear) les supporte.
  - VAE `qwen_image_vae.safetensors` : BF16 non quantifié.
- **KSampler** : `qwen21.prepare_transformer` → `krea2_weights.load_transformer`
  → `qwen_weights.load_weights` (`qwen_weights.py:54`) ne charge une projection
  quantifiée que si `<couche>.comfy_quant` existe dans le fichier.
- `krea2_turbo_fp8_scaled.safetensors` : 0 `.comfy_quant`, 256 `.weight_scale`
  scalaires F32 + `__metadata__._quantization_metadata` (`layers` de 256
  couches `float8_e4m3fn`, 96 avec `full_precision_matrix_mult: true`) ; les
  256 couches sont exactement les 256 projections linéaires mappées par
  `transformer_key_map` (0 manquante, 0 hors mapping). Sans `.comfy_quant`,
  `load_weights` ignore/caste les poids FP8 sans appliquer `weight_scale` →
  bruit silencieux.

## Implémentation PRD-004

- Node `nex_ksampler` (pack `nex`, affiché `nexKSampler`) : schéma identique au
  `KSampler` cœur via `utility_fields` ; `sample` appelle
  `diffusion.qwen_runtime().sample()` sous `krea2_fp8.patched_loader(model)` si
  `model.family == "krea2"`.
- `custom_packs/nex/nex_ksampler/krea2_fp8.py` : détecte
  `_quantization_metadata` sans `.comfy_quant`, valide les couches, expose
  `_MetadataCheckpoint` qui synthétise les `.comfy_quant` JSON en tenseurs
  `uint8` et recharge le transformer avec les helpers cœur
  (`transformer_key_map`, `load_linear`, `load_weights`, `fp32_norm`,
  `lora_aliases`). Délègue au loader cœur sinon. `patched_loader` restreint le
  remplacement de `krea2_weights.load_transformer` à l'appel, restauration
  `finally`.
- Tests : `custom_packs/tests/test_nex_ksampler.py` (13 tests) ; total pack
  22/22, cœur 168/168, lint brain 0 erreur.

## Validation GPU (RTX 5080 Laptop 16 Go)

- Serveur de test 8190 (config `data/server.json` restaurée sur 8189) :
  `[Custom Nodes] nex ... [OK] (0.00s, 2 node(s))`, 372 types,
  `nex_ksampler` exposé.
- Run workflow `Local/Krea2/Krea2 Turbo (local).json` (`nex_ksampler`, 1216×1664,
  8 steps, CFG 1, euler/simple) : `completed` en 45,11 s (nexKSampler 39,89 s,
  DiT 37,54 s dont prepare 2,32 s, VAE 1,01 s) ; Dynamic VRAM transformer
  5079/12534 MiB résident, 32 layers, transferts fixes (reused=144, skips=0),
  free 9581 MiB après ; aucun OOM. Image cohérente (montagne/lac/lever de
  soleil), plus de bruit.
- Limites : conversion FP8→BF16 à chaque projection (~37 s pour 8 steps),
  LoRA FP8 non validé, correctif cœur amont possible (repli
  `_quantization_metadata` dans `krea2_weights`).
