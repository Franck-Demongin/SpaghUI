# INDEX — second cerveau (brain/)

> Catalogue généré par `.agents/skills/documentaliste/scripts/index.py` — ne pas éditer à la main.
> Généré le 2026-12-28 22:48 — 13 note(s).

## Entités

- [Catalogue de modèles et Model Manager](notes/catalogue-modeles-model-manager.md) — Catalogue statique JSON, Model Manager et correspondance des fichiers de modèles avec les workflows. — catalogue · model-manager · modeles · workflows
- [Fork SpaghUI — topologie et règles locales](notes/fork-spaghui.md) — Topologie du fork SpaghUI : origin, upstream, main locale d'organisation et worktree PR dédié. — fork · git · upstream · organisation · workflow
- [Krea 2 FP8 scaled et support nex_ksampler](notes/krea2-fp8-scaled.md) — Format FP8 scaled ComfyUI sans .comfy_quant, bruit silencieux du KSampler cœur, contournement nex_ksampler. — krea2 · fp8 · quantification · custom-node · nex · checkpoint
- [Modèles partagés avec ComfyUI](notes/modeles-partages-comfyui.md) — Partage de la bibliothèque ComfyUI via Settings > Model directories : roots, overrides, pièges. — modeles · comfyui · model-paths · partage · catalogue
- [Pack nex et nœud nexLoader (source d'image via MCP)](notes/nex-loader.md) — Pack nex_* et nexLoader : source MCP, sélecteur natif, galerie workflow, masque alpha. — custom-node · mcp · nex · load-image · pack
- [Scripts d'installation et de lancement Linux](notes/scripts-installation-linux.md) — Scripts d'installation, dépendances (pins torch/cu132) et lancement Linux de SpaghUI. — installation · scripts · dependances · torch · linux
- [SpaghUI-Registry — registre communautaire des packs de nœuds](notes/spagh-ui-registry.md) — SpaghUI-Registry : catalogue JSON, soumission par issue, releases GitHub et règles d'installation du Manager. — registry · custom-nodes · distribution · github · manager · fork

## Concepts

- [Chargement quantifié des modèles de diffusion](notes/chargement-quantifie-diffusion.md) — Formats quantifiés (BF16, INT8 ConvRot, NVFP4, W4A8, FP8) et chemins de chargement par backend. — quantification · nvfp4 · convrot · diffusion · dynamic-vram
- [Cycle de vie mémoire des workflows (VRAM/RAM)](notes/memoire-vram-ram-workflows.md) — Libération par nœud/famille ; caches CPU et VRAM persistants entre les runs. — memoire · vram · ram · dynamic-vram · workflow · runtime
- [Format de prompt JSON VGL de FIBO 2.0](notes/fibo2-prompt-vgl.md) — Prompts FIBO 2.0 : texte libre et JSON VGL structuré (édition, text_render, références, limites). — fibo2 · prompt · vgl · json · format · conditionnement · nex-agent
- [Procédure PR amont propre (worktree + garde-fou)](notes/procedure-pr-amont.md) — Procédure de PR amont propre : worktree dédié, branche depuis upstream/main, garde-fou et checklist. — git · github · pull-request · fork · workflow · worktree
- [Vision dans PolyStrata (configuration et API)](notes/polystrata-vision.md) — PolyStrata : vision configurée dans le run config, exposée par /props et /health. — polystrata · vision · images · api · configuration

## Expériences

- [FIBO 2.0 et NVFP4 — causes du rejet et pistes](notes/fibo2-nvfp4-limites.md) — FIBO 2.0 n'accepte que BF16/INT8 ConvRot ; causes du rejet NVFP4 et pistes de support. — fibo2 · nvfp4 · quantification · limites · backend
