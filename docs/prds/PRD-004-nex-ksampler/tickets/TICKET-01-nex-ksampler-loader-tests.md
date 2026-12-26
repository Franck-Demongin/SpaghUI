# TICKET-01 — Node `nex_ksampler` + loader Krea 2 FP8 scaled + tests

- PRD : PRD-004-nex-ksampler
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-26

> **Prérequis (C-003)** : PRD-004 validé le 2026-12-26 ; ne pas exécuter avant
> engagement de l'exécution (ou mode autonomie explicite).

## Objectif (atomique)

Le pack `nex` expose le node `nex_ksampler` (mêmes ports/champs que le KSampler
cœur) qui échantillonne un workflow Krea 2 avec un checkpoint FP8 scaled en
surchargeant temporairement le loader transformer, avec tests unitaires sans
GPU.

## Périmètre

- `custom_packs/nex/nex_ksampler/__init__.py` : node `nex_ksampler`
  (« nexKSampler ») défini via `utility_fields.utility` avec les mêmes inputs
  que `nodes/ksampler/__init__.py` (`slot model`, `positive`, `negative` lazy
  optionnel, `latent`, `seed/steps/cfg/sampler_name/scheduler/denoise`), sortie
  `out` latent, catégorie « Diffusion », `uses_checkpoint=True`, volatile.
- `custom_packs/nex/nex_ksampler/krea2_fp8.py` : wrapper du loader transformer
  Krea 2 FP8 scaled + context manager de patche borné.
- `custom_packs/tests/test_nex_ksampler.py` : tests unitaires sans GPU.
- `custom_packs/nex/__init__.py` : ajout de `nex_ksampler` dans `NODES`.

Hors périmètre : copie runtime/smoke/GPU (T02), workflow local/docs (T03),
modification cœur, backend global, LoRA FP8, pré-déquantification.

## Plan d'attaque

- Contexte / faits observés :
  - `qwen21.prepare_transformer` : `loader = backend.load_transformer if
    backend else krea2.load_transformer if model.family == "krea2" else …` ;
    `qwen21` importe `from . import krea2_weights as krea2` → patcher
    `spaghui_app.diffusion.krea2_weights.load_transformer` affecte le chemin
    cœur pendant l'appel.
  - `krea2_weights.load_transformer` ouvre `safe_open`, `keys=set(keys())`,
    `mapping=transformer_key_map(keys)`, `model.lora_aliases`, puis
    `common.load_weights(model, checkpoint, keys, mapping.get, device, check,
    linear_loader=load_linear, prepare=prepare, fp32_norm=True)`.
  - `common.load_weights` ligne 54 teste
    `source.removesuffix(".weight") + ".comfy_quant" in keys` ;
    `quantization_config` lit un tenseur `uint8` 1D JSON
    (`{"format":"float8_e4m3fn"}` attendu par `load_linear`).
  - `krea2_turbo_fp8_scaled.safetensors` : `__metadata__._quantization_metadata`
    = `{"layers": {"<source>": {"format": "float8_e4m3fn", ...}}}` (256
    couches, 0 `.comfy_quant`, 256 `.weight_scale` scalaires F32).
  - `safe_open.metadata()` expose `__metadata__`.
- Étapes :
  1. `krea2_fp8.py` :
     - détecter un checkpoint nécessitant la synthèse (metadata avec `layers`
       et absence de `.comfy_quant`) ; lister/valider les couches (weight +
       weight_scale présents, format `float8_e4m3fn`) ;
     - classe `_MetadataCheckpoint` : `keys()` = clés réelles ∪
       `<layer>.comfy_quant` ; `get_tensor(name)` synthétise un tenseur `uint8`
       1D du JSON de config pour `.comfy_quant` absent, sinon délègue ;
     - `load_transformer(path, device, check)` : si métadonnées valides →
       répliquer `krea2_weights.load_transformer` avec ce wrapper (réutiliser
       `transformer_key_map`, `load_linear`, `common.load_weights`,
       `prepare`, `fp32_norm`, `lora_aliases`) ; sinon déléguer au loader cœur ;
     - context manager `patched_loader()` qui remplace temporairement
       `krea2_weights.load_transformer` et restaure en `finally` ;
     - erreurs explicites (métadonnées invalides/couche incomplète).
  2. `nex_ksampler/__init__.py` : `utility(..., uses_checkpoint=True)` +
     fonction `sample` identique au KSampler cœur (retourne `latent` si
     `denoise <= 0`, `for_full_frame`, appelle
     `qwen_runtime().sample(...)` avec `negative() if cfg != 1 else None`,
     sous `with patched_loader():`).
  3. Ajouter `nex_ksampler` dans `NODES` du pack `nex`.
  4. Tests : `describe()` identique au KSampler cœur (ports/champs/lazy neg),
     détection métadonnées + wrapper (fichier safetensors temporaire factice ou
     fake checkpoint), rejet métadonnées invalides, fallback délégué (monkeypatch
     loader cœur), restauration du patch après succès et après exception,
     `denoise=0` retourne latent sans patch.
- Vérification prévue : `custom_packs/tests` (nouveaux tests + existants),
  `unittest` cœur, lint brain.

## Critères d'acceptation

- [x] PRD-004 validé (2026-12-26) avant exécution.
- [x] `nex_ksampler` exporté par le pack, schéma aligné sur le KSampler cœur.
- [x] Chargement FP8 scaled via `.comfy_quant` synthétiques testé sans GPU ;
      fallback délégué pour `.comfy_quant` natif ; patch restauré sur erreur.
- [x] Gate(s) au vert : `custom_packs/tests`, `unittest`, lint brain.
- [x] Traces mises à jour : `STATUS.md`, PRD, ticket.
- [x] Commit atomique référencé `[PRD-004/TICKET-01]`.

## Notes / décisions

- Implémenté `custom_packs/nex/nex_ksampler/__init__.py` (node `nex_ksampler`
  via `utility_fields`, même schéma que le KSampler cœur) et
  `custom_packs/nex/nex_ksampler/krea2_fp8.py` (wrapper `_MetadataCheckpoint`
  synthétisant les `.comfy_quant` depuis `__metadata__._quantization_metadata`,
  fallback délégué au loader cœur, `patched_loader` borné).
- Détection : métadonnées `_quantization_metadata` + absence de clés
  `.comfy_quant` ; validation format `float8_e4m3fn`, présence
  `<layer>.weight`/`.weight_scale` ; erreurs explicites sinon.
- Le node `sample` appelle `qwen_runtime().sample()` sous `patched_loader(model)`
  uniquement si `model.family == "krea2"` ; sinon `nullcontext()` (comportement
  KSampler cœur). `denoise <= 0` retourne le latent sans patch.
- Tests : `custom_packs/tests/test_nex_ksampler.py` (13 tests) — total pack
  22/22 OK ; `unittest` cœur 168/168 OK ; lint brain 0 erreur.

