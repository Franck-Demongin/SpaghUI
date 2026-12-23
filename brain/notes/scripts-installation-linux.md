---
type: entity
title: Scripts d'installation et de lancement Linux
summary: Scripts d'installation, dépendances (pins torch/cu132) et lancement Linux de SpaghUI.
tags: [installation, scripts, dependances, torch, linux]
created: 2026-12-23
updated: 2026-12-23
sources: [raw/2026-12-23-installation-linux-dependances.md]
---

# Scripts d'installation et de lancement Linux

Ensemble des scripts amont qui installent et lancent le serveur local ; le fork
les conserve et les vérifie avec l'environnement `uv`. Voir
[fork-spaghui](fork-spaghui.md).

## Faits clés

- `scripts/installer_linux.sh` crée `.venv`, choisit `cpu`/`cuda` (détection
  `nvidia-smi`), appelle `update_dependencies.py`, crée `models/…`, `data/`,
  `cache/` et lance `check_install.py --mode cuda --require-cuda`.
- `scripts/update_dependencies.py` lit dans `requirements.txt` les **pins exacts**
  `torch==…`/`torchvision==…`, l'index `# cuda-index: …/whl/cu132` et les options
  TensorRT ; sans pins exacts il échoue (« must pin torch and torchvision »).
- `scripts/lancer_linux.sh` lance `app.py` avec `-X utf8 -X faulthandler -u -B`,
  `--supervise-console --console` (relance après update 75/76, console
  attachée), et `--no-browser` si pas de `DISPLAY`/`WAYLAND_DISPLAY`. Cas
  spéciaux : `--mcp`, `--stop-server`, `--supervise-console`, `-h/--help`.
- `scripts/check_install.py` : 34 imports, catalogue de nœuds (≥ 300, 369
  observés), architectures diffusion, kernel CUDA INT8 ConvRot.
- `scripts/build_release.py` génère `MANIFEST.sha256` ; `updates.py` cible
  `orion4d/SpaghUI` (attention aux mises à jour depuis un fork).
- Bug amont : `installer_linux.sh` crée `models/birefnet` (minuscules) alors que
  le code attend `models/BiRefNet` (casse sensible sous Linux).

## Environnement local (fork)

- Python 3.13 via `uv` ; torch `2.16.0+cu132` / torchvision `0.29.2+cu132` via
  l'index PyTorch cu132 déclaré dans `pyproject.toml` ; `requirements.txt`
  aligné sur les mêmes pins pour ne pas casser les scripts amont.
- `check_install.py --mode cuda --require-cuda` OK (RTX 5080 Laptop, CUDA 13.2,
  kernel INT8 ConvRot OK) ; 43 tests `unittest` OK
  (`.venv/bin/python -m unittest discover -s spaghui_app/tests`).
- Outils externes : ffmpeg/ffprobe et ollama présents ; tesseract absent.
