# Source — Tests mémoire VRAM/RAM des workflows (2026-12-27)

> Session de prospection : comportement mémoire de SpaghUI entre les runs
> (question utilisateur « les WF libèrent-ils naturellement la VRAM ? »).
> Mesures bornées sur RTX 5080 Laptop 16 Go, serveur SpaghUI actif
> (`127.0.0.1:8189`, PID 14370, `app.py --console`). Source brute, immuable.

## Question

SpaghUI n'a pas de commande globale type ComfyUI « Unload Models / Free memory ».
Avant de cadrer une fonctionnalité, vérifier si la VRAM/RAM est réellement
libérée en fin de workflow, et comment les modèles sont chargés (à chaque run ?).

## Protocole de mesure

- Déclenchement MCP `run_workflow` sur les copies disque des workflows locaux,
  cible = nœud `qwen_vae_decode` (sortie `out`), donc sans fichier de sortie
  enregistré.
- Relevés avant/après : `VmRSS` de `/proc/14370/status`, VRAM du processus via
  `nvidia-smi --query-compute-apps=pid,used_memory`, VRAM GPU totale
  (`memory.used`), `/api/resources`, extrait de `/api/logs`.
- Workflows : `Local/Krea2/Krea2 Turbo (local)` (8 steps, CFG 1, scheduler
  turbo, 1216 × 1664 au log) et `Local/Z-Image/Z-Image Turbo (local)` (8 steps,
  CFG 1, 1216 × 1664 au log). Modèles partagés ComfyUI :
  `krea2_turbo_fp8_scaled.safetensors` (13 Go), `qwen3vl_4b_fp8_scaled` (4,9 Go),
  `qwen_image_vae` (243 Mo), `z_image_turbo_bf16.safetensors` (12 Go),
  `qwen_3_4b.safetensors` (7,5 Go), `ae.safetensors` (320 Mo).
- Base de départ : serveur inactif après deux runs FIBO 2.0 Dev IRL (logs
  10:09 et 10:17, 50 steps, ~170 s chacun) → RSS 2887 Mio, VRAM processus 314 Mio.

## Mesures

| État | RSS (Mio) | VRAM processus (Mio) | Durée run |
|---|---:|---:|---:|
| Baseline post-FIBO, idle | 2 887 | 314 | — |
| Après Krea 2 run 1 (froid) | 15 612 | 382 | 27,3 s |
| Après Krea 2 run 2 (chaud) | 15 641 | 382 | 21,2 s |
| Après Z-Image Turbo run 1 (froid) | 12 663 | 4 836 | 35,3 s |
| Après Z-Image Turbo run 2 (chaud) | 12 688 | 4 836 | 22,5 s |
| Après Krea 2 run 3 (retour famille) | 13 646 | 382 | 24,4 s |

Détail `smaps_rollup` (PID 14370) :

- Après Krea 2 run 1 : `Private_Clean` 13 161 232 ko (≈ 12,55 GiO), dont une
  mapping de `krea2_turbo_fp8_scaled.safetensors` avec `Rss` 12 833 660 ko
  (≈ 12,24 GiO) ; `Anonymous` faible (caches, Python/torch). La mémoire du
  modèle Krea 2 est donc du **mmap fichier** retenu en RSS entre les runs.
- Après Z-Image Turbo : `Anonymous` 12 752 744 ko (≈ 12,16 GiO),
  `Private_Dirty` 12 782 080 ko, `Swap` 1 901 624 ko. Le transformer Z-Image
  (11,7 GiB) est une **copie CPU anonyme** ; le `Rss` ne redescend pas après le
  run.
- Après Krea 2 run 3 : `Private_Clean` 12 794 740 ko, `Anonymous` 1 059 552 ko
  → le passage de famille a libéré la copie anonyme Z-Image et remappé Krea 2.

## Extraits de logs

- Krea 2 run 1 : `Dynamic VRAM · transformer · 10463 / 12534 MiB resident ·
  32 layer(s)` ; `Krea 2 · After transformer · allocated=0 MiB · reserved=2 MiB ·
  free=14685 MiB` ; `Krea 2 · After vae · allocated=0 MiB · reserved=2 MiB` ;
  `Job ... completed in 27.27 s`.
- Krea 2 run 2 : `Krea 2 · Reused prompt conditioning` ; `Dynamic VRAM ·
  transformer · 10049 / 12534 MiB resident` ; `prepare=0.72s` (contre `3.83s`
  au run 1) ; `completed in 21.19 s`.
- Z-Image Turbo run 1 : `VRAM · text_encoder · Full GPU residency` (5,1 s) ;
  `Z-Image · Loading diffusion model` (4 s) ; `VRAM · transformer · Full GPU
  residency` ; `KSampler · 24549.3 ms` ; `VRAM · Reserved GPU workspace for vae ·
  11842 MiB of inactive weights released` ; `VRAM · vae · Full GPU residency` ;
  `Qwen VAE Decode · 5569.0 ms` ; `completed in 35.28 s`.
- Z-Image Turbo run 2 : `Reused prompt conditioning` ; `Dynamic VRAM ·
  transformer · 11740 / 11740 MiB resident · 34 layer(s)` (streaming depuis le
  backing CPU) ; `KSampler · 21516.0 ms` ; `Reserved GPU workspace for vae ·
  11808 MiB of inactive weights released` ; `Qwen VAE Decode · 915.8 ms` ;
  `completed in 22.52 s`.
- Retour Krea 2 run 3 : `Krea 2 · Reused prompt conditioning` ; `Loading
  diffusion model krea2_turbo_fp8_scaled.safetensors` (2,9 s) ; `After
  transformer · allocated=165 MiB · reserved=170 MiB` ; `completed in 24.36 s`.
- FIBO 2.0 (logs antérieurs) : phases `Dynamic VRAM · fibo2.vision/text/
  vae_encoder/dit/vae_decoder` puis `FIBO · done` ; après les deux runs, RSS
  2 887 Mio et VRAM 314 Mio → aucun backing modèle retenu.

## Lecture du code (complément)

- Les nœuds `load_*` ne chargent rien : ils créent des descripteurs
  `QwenCheckpoint`/`QwenModels` (chemin, signature, budgets, `memory_mode`),
  cf. `spaghui_app/diffusion/values.py`, `diffusion/loader.py`.
- Chargement paresseux dans les nœuds de calcul via le singleton
  `spaghui_app/diffusion/qwen21.py::QwenRuntime` (`runtime`). `use()` libère les
  composants dont l'identité change (`release(*names)`). `operation()` fait
  `memory.end()` en `finally`, qui ne décharge aucune couche.
- `release_after` (`krea2_runtime.py:41`) n'agit que si `family == "krea2"` :
  offload/rélease après `sample`/`decode`. Les familles Qwen 2.1, Z-Image,
  Klein, MOSS passent par `QwenRuntime` sans release post-`sample`/post-`decode`
  (le text encoder, lui, est libéré dans un `finally` après encodage).
- `QwenRuntime.park_inactive()` (`qwen21.py:117`) est déclenché par
  `load_component()` pour le VAE quand la VRAM libre est insuffisante : il
  convertit les poids inactifs en backing CPU (`make_dynamic` + `offload`) et
  appelle `torch.cuda.empty_cache()` — c'est ce qui décharge le transformer
  Z-Image pendant le VAE decode tout en le gardant en RAM.
- Backends à résidence scopée par phase (libèrent la VRAM en fin de nœud) :
  `fibo2/weights.py::phase`, `ideogram46/probe.py::phase`,
  `ernie_image/weights.py::phase`, `ltx25/memory.py::residency`,
  `minimax_h3/backend.py::residency`/`clear_other_models`, `wan22/run.py`,
  `sdxl/run.py::stage`.
- Aucun nettoyage en fin de run dans `spaghui_app/workflow_runner.py` (seul
  `nodes/rife/cache.py::_JobBoundary` nettoie les stores RIFE au boundary de
  job). Caches CPU persistants : `server.py::CACHE` (192 Mio de sorties graphe),
  `Run.results` (≤ 128 Mio), caches de prompts/conditionnement (≤ 64 Mio
  chacun : `QwenRuntime.prompts`, `klein` `_PROMPTS`/`_REFERENCES`,
  `ideogram46._CACHE`, `ltx25._CACHE`, `qwen_edit._CACHE`), `runtime.tokenizer`.
- Nodes ponctuels : `nodes/birefnet/runtime.py::_cached` garde le modèle en RAM
  CPU (retour CPU + `empty_cache` si `keep_on_gpu=False`) ;
  `nodes/pytorch/inference.py::read_model` (`lru_cache(1)`) garde le modèle sur
  CUDA (sauf option « Release model ») ; `nodes/tensorrt/inference.py::
  load_engine` (`lru_cache(2)`) garde moteur/contexte.

## Limites

- Une seule session, deux workflows (Krea 2 et Z-Image Turbo), un retour de
  famille ; pas de test Spandrel/TensorRT ni de mesure d'un endpoint de release
  (inexistant).
- La reclaimabilité des pages mmap Krea 2 sous pression mémoire n'a pas été
  testée (le kernel peut les reprendre, mais elles comptent dans le RSS).
- `/api/resources` expose le pourcentage RAM **système** (29 % → 53 % ici), pas
  le RSS du processus : utiliser `/proc/<pid>/status` et `nvidia-smi` pour
  diagnostiquer.
