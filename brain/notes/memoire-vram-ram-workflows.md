---
type: concept
title: Cycle de vie mémoire des workflows (VRAM/RAM)
summary: Libération par nœud/famille ; caches CPU et VRAM persistants entre les runs.
tags: [memoire, vram, ram, dynamic-vram, workflow, runtime]
created: 2026-12-27
updated: 2026-12-27
sources: [raw/2026-12-27-tests-memoire-workflows.md]
---

# Cycle de vie mémoire des workflows (VRAM/RAM)

SpaghUI n'a **aucun hook de libération en fin de workflow ou de run** : la
mémoire est rendue nœud par nœud selon la famille/le backend, et des caches
restent entre les runs. Mesures et protocole dans
[la source](../raw/2026-12-27-tests-memoire-workflows.md).

## Chargement des modèles

- Les nœuds `load_*` ne chargent rien : ils produisent des descripteurs
  (`QwenCheckpoint`/`QwenModels` : chemin, signature, budgets, `memory_mode`),
  voir [chargement-quantifie](chargement-quantifie-diffusion.md).
- Le chargement est paresseux dans les nœuds de calcul via le singleton
  `diffusion/qwen21.py::QwenRuntime`. Il réutilise un composant tant que la
  signature du checkpoint n'a pas changé ; un changement de checkpoint libère
  l'ancien (`use()` → `release(*names)`).
- `dynamic` (défaut) : chargement direct GPU s'il y a la place, sinon backing
  CPU + streaming `DynamicVRAM` (budget VRAM, cache de couches). `resident`
  (Full GPU) garde le composant sur GPU jusqu'au changement/OOM/éviction.
- Le **text encoder** est libéré dans un `finally` après chaque encodage ;
  `memory.end()` en fin d'opération ne décharge rien.

## Qui libère la VRAM, quand

- **Krea 2 dynamic** : `@release_after` sur `sample`/`decode` offloade ou
  libère le composant après chaque nœud → VRAM rendue (382 Mio après run),
  backing CPU conservé (mmap fichier de 12,24 GiB en RSS ici).
- **Backends scopés par phase** (FIBO 2.0, Ideogram, ERNIE, LTX, H3, Wan 2.2,
  SDXL) : `phase`/`residency` avec `remove()` + `empty_cache()` en fin de nœud
  → VRAM libérée ; FIBO ne retient pas non plus de modèle en RAM.
- **Qwen 2.1 / Z-Image / Klein / MOSS** via `QwenRuntime` : pas de release après
  `sample`/`decode`. Ici Z-Image garde son transformer + VAE jusqu'à ce que le
  VAE decode appelle `park_inactive()` (faute de VRAM) : le transformer passe en
  **copie CPU anonyme de 11,7 GiB**, retenue en RAM, et 4,8 GiB de VRAM restent
  occupés (VAE + réserve de l'allocateur).
- **Nodes ponctuels** : BiRefNet garde le modèle en RAM CPU (`_cached`, renvoie
  sur CPU en fin de nœud si `keep_on_gpu=False`) ; Spandrel (`read_model`,
  `lru_cache(1)`) et TensorRT (`load_engine`, `lru_cache(2)`) gardent leur
  modèle/moteur chargé, Spandrel sur CUDA (option « Release model » des nœuds
  tiled/pixel shift seulement).

## Ce qui reste en RAM entre les runs

- Backing CPU `DynamicVRAM` (Krea 2 : mmap ~12,8 GiB ; Z-Image : anonyme
  ~12,2 GiB), libéré seulement au changement de checkpoint/famille.
- `server.py::CACHE` (192 Mio de sorties graphe), `Run.results` (≤ 128 Mio),
  caches de prompts/conditionnement (≤ 64 Mio chacun), tokenizer, modèles CPU
  BiRefNet/Spandrel/TensorRT. RIFE libère ses stores au boundary de job.
- `/api/resources` expose la RAM **système**, pas le RSS du processus.

## Conséquences pour une libération à la demande

- Cible principale : la **RAM** (backing CPU 12+ GiB, caches) et la VRAM
  résiduelle de l'allocateur (~4,4 GiB après Z-Image) ; pour Krea 2 la VRAM GPU
  est déjà rendue par nœud.
- Hooks existants réutilisables : `QwenRuntime.release` (à compléter pour
  purger `prompts`/`tokenizer`/`models`), `image_models.runtime.release()`,
  `birefnet.release_model()`, `read_model.cache_clear()`,
  `load_engine.cache_clear()`, `ltx25.clear_text_cache()`, caches
  `ideogram46`/`qwen_edit`, `server.CACHE` ; puis `gc.collect()` +
  `torch.cuda.synchronize()/empty_cache()/ipc_collect()`.
- Un déclenchement doit rester hors run actif (ou différé en fin de job) : les
  hooks `DynamicVRAM` sont actifs pendant l'exécution.
- ComfyUI fait l'équivalent via `unload_all_models()` +
  `soft_empty_cache()` et `POST /free` consommé entre deux prompts.

## Limites

- Mesures limitées à Krea 2 et Z-Image Turbo (8 steps, 1216 × 1664, une
  session) ; pas de test Spandrel/TensorRT ni de release explicite.
- Reclaimabilité du mmap Krea 2 sous pression mémoire non testée.

## Relations

- [chargement-quantifie-diffusion](chargement-quantifie-diffusion.md) — formats
  et chemins de chargement des checkpoints.
- [krea2-fp8-scaled](krea2-fp8-scaled.md) — checkpoint Krea 2 FP8 scaled et
  temps d'inférence associés.
