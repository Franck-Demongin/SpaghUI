# Source — Vision dans PolyStrata (vérification code et profils, 2026-12-27)

> Extrait d'introspection de `~/Dev/PolyStrata` (lecture seule) : `terminal/serve/server.py`,
> `terminal/serve/server_parts/http_api.py`, `terminal/strata_cli/cli.py`,
> `terminal/strata_cli/launch/*`, `terminal/setup.py`, `docs/TROUBLESHOOTING.md`,
> `docs/IMAGES.md` et les run configs `terminal/strata-*.json`.

## Configuration de la vision

- `strata.py serve --profile CONFIG` (options : `--profile/--config`, `--port`,
  `--parallel`, `--host`, `--batch-groups`, `--max-queue`, `--queue-timeout`,
  `--offline`, `--ready-file`, `--shutdown-timeout`, `--plan`, `--output`, `--quiet`) :
  **pas de drapeau `--vision` sur `serve`**.
- La vision se configure dans le run config du modèle (section `"vision"` :
  `exe`, `mmproj`, `model`, `gpu`, `max_tokens`, …). `setup` l'écrit via
  `--vision yes|no|gpu|cpu` ; `strata launch` via `--vision on|gpu|cpu|off`
  (défaut : ON si le modèle et l'engine savent lire les images, OFF sinon).
- Au démarrage, `serve/server.py::engine_args` ajoute `--vision` (et
  `--vram-reserve-mib 700` si lecteur GPU sans réserve) à l'engine si le run
  config contient une section `"vision"` et que `args` ne l'a pas déjà ; une
  config sans lecteur renvoie « this server was started without the vision
  encoder » / « started without --vision ».
- `strata-poly` (moteur `poly`) lit les images dès qu'une requête en porte ;
  les autres moteurs ont besoin de `--vision` + encodeur.

## Exposition runtime (API OpenAI-compatible)

- `GET /health` : `images: true|false` (`svc.vision is not None or
  svc.has_vision()`), plus `model`, `max_context`, `loaded`.
- `GET /props` : `modalities: {"vision": bool}`.
- `GET /v1/models` / `/models` : `architecture.input_modalities` vaut
  `["text", "image"]` si vision active, `["text"]` sinon.
- Requêtes chat : parts OpenAI `image_url` (data URI/URL) ou blocs Anthropic ;
  les images passent par `strata-vision` (mmproj) et rejoignent l'engine.
- `GET /metrics` : `engine.images` (bool) et compteurs lecteur.

## Profils locaux inspectés (2026-12-27)

- `strata-nemochonk-nemochonk-nano-95b-a7b-preview-ud-iq2_xxs.json` :
  section `vision` présente (`gpu: false`, CPU), `mmproj-BF16.gguf` présent.
- `strata-qwen4-ud-iq4_xs.json` : section `vision` présente (`gpu: true`),
  `mmproj-BF16.gguf` présent.
- `strata-qwen4-ud-q3_k_xl.json` : section `vision` présente (`gpu: true`),
  mais `mmproj-BF16.gguf` absent au chemin configuré.
- Aucun des trois `args` ne contient `--vision` : l'ajout est fait par
  `engine_args` à partir de la section `vision`.
