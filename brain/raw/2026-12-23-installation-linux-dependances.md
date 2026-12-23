# Source — installation Linux et dépendances (analyse de session, 2026-12-23)

> Compte rendu d'analyse du dépôt fork SpaghUI (lecture des scripts et essais
> locaux). Source brute, immuable.

## Scripts amont

- `scripts/installer_linux.sh` : crée `.venv` (Python 3.12/3.13, `--without-pip`),
  installe/upgrade pip/setuptools/wheel, choisit `--mode auto|cpu|cuda`
  (`auto` → `cuda` si `nvidia-smi` répond), appelle
  `scripts/update_dependencies.py --mode <mode>`, crée
  `models/{diffusion_models,text_encoders,clip,vae,loras,upscale_models,birefnet}`
  + `data/` + `cache/`, lance `scripts/check_install.py --mode cuda --require-cuda`,
  signale tkinter manquant, et invite à lancer `scripts/lancer_linux.sh`.
- `scripts/update_dependencies.py` : lit dans `requirements.txt` les pins
  `^(torch|torchvision)==…`, l'index `# cuda-index: https://download.pytorch.org/whl/cu132`
  et les lignes `# optional-tensorrt:`. Sans pins exacts, échoue :
  « requirements.txt must pin torch and torchvision. ». Il installe torch/vision
  depuis l'index cu132 puis `pip install -r requirements.txt` puis `pip check`.
- `scripts/lancer_linux.sh` : `cd` à la racine (readlink -f), cherche `.venv`
  puis `venv`, unset PYTHONHOME/PYTHONPATH, exécute Python avec `-X utf8
  -X faulthandler -u -B app.py`, passe `--supervise-console --console` (sauf
  `--mcp`, `--stop-server`, `--supervise-console`, `-h/--help`), ajoute
  `--no-browser` si ni DISPLAY ni WAYLAND_DISPLAY. La supervision relance le
  serveur sur code 75/76 (Settings > Updates), réutilise le port bindé.
- `scripts/check_install.py` : importe 34 modules, charge les nœuds (≥ 300 ;
  369 observés), vérifie diffusers/transformers (dont `Qwen3_5Model`), teste le
  kernel CUDA INT8 ConvRot et `torch.cuda.is_available()`.
- `scripts/build_release.py` génère `MANIFEST.sha256` et le ZIP de release ;
  `spaghui_app/updates.py` pointe `REPOSITORY = "orion4d/SpaghUI"`.

## Environnement local fork (2026-12-23)

- Machine : RTX 5080 Laptop 16 Go VRAM, driver 595.112.07 (CUDA 13.2),
  ffmpeg/ffprobe et ollama présents, tesseract absent, tkinter OK.
- `uv add -r requirements.txt` a créé `pyproject.toml`, `uv.lock`, `.venv`
  (Python 3.13.13) et un `main.py` résiduel de `uv init`. Torch/torchvision
  installés en `2.16.0+cu132` / `0.29.2+cu132` après ajout de l'index cu132 dans
  `pyproject.toml` (`[[tool.uv.index]]` explicite + `[tool.uv.sources]`) et
  re-pin de `requirements.txt` en `torch==2.16.0` / `torchvision==0.29.2`.
- Validation : `check_install.py --mode cuda --require-cuda` OK (CUDA 13.2,
  kernel INT8 ConvRot OK, 369 nœuds) ; `python -m unittest discover -s
  spaghui_app/tests` : 43 tests OK (sans GPU).
- `docs/UPDATES.md` et `updates.py` ciblent le dépôt amont : ne pas lancer
  Settings > Updates depuis le fork sans précaution (écraserait les
  modifications locales).
- Bug amont repéré : `installer_linux.sh` crée `models/birefnet` (minuscules)
  alors que `model_paths.py` attend `BiRefNet` (sensible à la casse sous Linux).
