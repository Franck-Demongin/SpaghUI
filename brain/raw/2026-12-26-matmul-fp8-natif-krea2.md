# Source — Matmul FP8 natif pour nex_ksampler (2026-12-26)

> Session PRD-006 : optimisation du GEMM Krea 2 FP8 scaled via `torch._scaled_mm`
> sur RTX 5080 Laptop 16 Go. Source brute, immuable.

## Contexte / PRD-005

- Conversion FP8→BF16 négligeable devant le GEMM (0,16–0,30 ms vs 5–10 ms sur
  projections 6144²) ; GEMM ≈ 80 % du DiT.
- `comfy_kitchen.dequantize_per_tensor_fp8` : 2–10 % par projection seulement
  (sous seuil) ; fusions cœur (attention Kitchen INT8, RoPE/pointwise) sans gain.
- Pièges de mesure constatés : deux serveurs SpaghUI chargeant le modèle (30 Go
  RAM) → swap massif et temps ×2–3 ; thermique laptop 83–85 °C → throttling.
  Toujours un seul serveur modèle + relever température/clocks.

## Étude `_scaled_mm` (T01)

- Modes : TensorWise (`scale_a`, `scale_b` scalaires `[]`) ; RowWise exige
  `scale_a` `(M,1)` et `scale_b` `(1,N)` **contigus** (broadcast non contigu
  refusé) ; BlockWise existe mais hors format (poids per-tensor scalaire).
- Couche réelle `blocks.0.attn.wq` (6144×6144, scale scalaire 0.00415, M=4096,
  ~62–66 °C) : BF16 4,72 ms ; FP8 TensorWise (quant `comfy_kitchen` incluse)
  1,53 ms (**3,08×**), `rel_l2` 0,0267 ; RowWise 3,02 ms (quant rowwise 1,07 ms)
  avec la même erreur → écarté. `use_fast_accum` sans effet sur l'erreur.

## Implémentation (T02)

- `Fp8MatmulLinear` dans `custom_packs/nex/nex_ksampler/krea2_fp8.py` :
  quantification activation per-tensor → `torch._scaled_mm(q, weight.t(), ...,
  out_dtype=bf16, use_fast_accum=False)`, reshape 2D/ND, biais ajouté ; fallback
  BF16 exact si CPU/dtype/erreur (OOM re-levé) ; kill-switch `NEX_FP8_MATMUL=0`.
- Piège corrigé : les activations Krea2 sont souvent 3D → reshape `(-1, in)` avant
  `_scaled_mm` puis reshape retour, sinon l'exception était avalée par le fallback
  (image identique, aucun gain).
- Micro-bench module : 5,00 ms → **1,50 ms** (**3,33×**), `rel_l2` 0,02669.

## Validation (T03, protocole allégé anti-surchauffe)

- Un seul serveur modèle, 1024² seed 42, 8 steps CFG 1, euler/simple ;
  1216×1664 non re-mesuré (consigne utilisateur).
- Baseline (2 runs, 70/82 °C) : DiT 19,95/23,43 s (médiane 21,69 s), total médian
  26,73 s. Natif (1 run, 74→80 °C) : DiT **9,92 s**, total **15,36 s** → **−54 %
  DiT / −43 % total**. Qualité : PSNR 32,58 dB, MSE 35,9, erreur moyenne abs
  1,76/255 (~0,7 %), image visuellement propre.
- Gates : pack 29/29, cœur 168/168, check_install OK, lint brain 0 erreur.
