---
type: concept
title: Vision dans PolyStrata (configuration et API)
summary: "PolyStrata : vision configurée dans le run config, exposée par /props et /health."
tags: [polystrata, vision, images, api, configuration]
created: 2026-12-27
updated: 2026-12-27
sources: [raw/2026-12-27-polystrata-vision.md]
---

# Vision dans PolyStrata

PolyStrata lit les images via son encodeur `strata-vision` (ou le moteur
`strata-poly`, qui les lit nativement quand une requête en porte) ; voir
[source brute](../raw/2026-12-27-polystrata-vision.md).

## Configuration

- `strata.py serve --profile CONFIG` **n'a pas** d'option `--vision` : la
  vision vient du run config du modèle (section `"vision"`, `strata launch
  --vision on|gpu|cpu|off`, setup `--vision yes|no|gpu|cpu`).
- Si la section `"vision"` existe sans `--vision` dans `args`, `engine_args`
  ajoute `--vision` (et `--vram-reserve-mib 700` pour un lecteur GPU sans
  réserve). Une config sans lecteur refuse les images (« this server was
  started without the vision encoder »).
- Profils locaux : nemochonk (CPU) et qwen4 `ud-iq4_xs` (GPU) ont leur
  `mmproj` ; qwen4 `ud-q3_k_xl` référence un `mmproj` absent.

## Exposition API

- `GET /props` → `modalities.vision` (bool) : sonde la plus directe.
- `GET /health` → `images` (bool).
- `GET /v1/models` → `architecture.input_modalities` (`["text","image"]` ou
  `["text"]`).
- `/v1/chat/completions` accepte les parts OpenAI `image_url` (data URI/URL) et
  les blocs image Anthropic.

## Relations

- [fibo2-prompt-vgl](fibo2-prompt-vgl.md) — format de prompt d'un modèle
  génératif voisin (sans lien avec la vision PolyStrata).
- [catalogue-modeles-model-manager](catalogue-modeles-model-manager.md) —
  catalogue et bundles de modèles.
