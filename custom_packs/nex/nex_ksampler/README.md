# `nex_ksampler` — nexKSampler (pack `nex`)

KSampler « drop-in » du pack `nex` : mêmes ports, champs et comportement que le
`KSampler` cœur, avec en plus le support des checkpoints **Krea 2 FP8 scaled**
dont les métadonnées de quantification ne contiennent pas de clés
`.comfy_quant` par tenseur. Doc du pack : [`../README.md`](../README.md).

## Contrat

- Ports : `model` (diffusion_model), `positive`, `negative` (optionnel lazy),
  `latent` ; sortie `out` (latent).
- Champs : `seed`, `steps`, `cfg`, `sampler_name`, `scheduler`, `denoise` —
  identiques au `KSampler` cœur. `denoise <= 0` retourne le latent sans sampler.
- Comportement : appelle `diffusion.qwen_runtime().sample()` exactement comme le
  KSampler cœur. Tous les modèles supportés par le cœur (SDXL, FLUX.2 Klein,
  Qwen Image 2.1, Krea 2 INT8 ConvRot, Z-Image, MOSS-Image, SeedVR2, backends
  enregistrés) restent inchangés : le patch n'est appliqué que si
  `model.family == "krea2"`, et le loader délègue au loader cœur dès que le
  checkpoint possède ses `.comfy_quant` natifs.

## Krea 2 FP8 scaled

`krea2_turbo_fp8_scaled.safetensors` (Comfy-Org) décrit ses 256 projections
quantifiées uniquement dans `__metadata__._quantization_metadata`
(`{"layers": {"<couche>": {"format": "float8_e4m3fn", ...}}}`) avec des
tenseurs `.weight_scale` scalaires, **sans** clés `.comfy_quant`. Le loader
cœur (`diffusion/qwen_weights.py::load_weights`) exige ces clés et saute sinon
les projections → bruit statique silencieux.

`krea2_fp8.py` :

- détecte les métadonnées `_quantization_metadata` sans `.comfy_quant` et
  valide chaque couche (`format: float8_e4m3fn`, `<layer>.weight` et
  `<layer>.weight_scale` présents) ;
- expose un wrapper de checkpoint qui ajoute les clés `.comfy_quant`
  synthétiques et retourne le descripteur JSON en tenseur `uint8` ;
- recharge le transformer avec les helpers cœur (`transformer_key_map`,
  `load_linear`→`ScaledLinear`, `load_weights`, `fp32_norm`, `lora_aliases`) ;
- pour tout autre checkpoint (métadonnées absentes ou `.comfy_quant` natifs),
  délègue au loader cœur ;
- `patched_loader(model)` remplace `krea2_weights.load_transformer` uniquement
  pendant l'appel `qwen_runtime().sample()` et restaure l'original en `finally`.

## Limites / performances

- `ScaledLinear.forward` convertit le poids FP8 en BF16 à chaque projection ;
  sur `krea2_turbo_fp8_scaled` : run 1216×1664, 8 steps, CFG 1, euler/simple →
  ~45 s au total (DiT 37,5 s), Dynamic VRAM 5079/12534 MiB résident, aucun OOM
  sur RTX 5080 Laptop 16 Go.
- LoRA sur Krea 2 FP8 scaled non validé (stack vide dans le workflow de
  référence).
- Un correctif cœur amont (lecture de `_quantization_metadata`) rendrait ce
  node inutile ; backlog PRD-004.

## Tests

```bash
.venv/bin/python -m unittest discover -s custom_packs/tests
```
