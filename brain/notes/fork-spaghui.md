---
type: entity
title: Fork SpaghUI — topologie et règles locales
summary: Topologie du fork SpaghUI : origin, upstream, main locale d'organisation et worktree PR dédié.
tags: [fork, git, upstream, organisation, workflow]
created: 2026-12-23
updated: 2026-12-27
sources: [raw/2026-12-23-fork-pr-amont.md]
---

# Fork SpaghUI — topologie et règles locales

SpaghUI est un fork local de `orion4d/SpaghUI` (éditeur de nœuds web + moteur
de diffusion natif, voir [scripts-installation](scripts-installation-linux.md),
[modeles-partages](modeles-partages-comfyui.md) et
[catalogue-modeles](catalogue-modeles-model-manager.md)).

## Topologie Git

- `origin` : `git@github.com:Franck-Demongin/SpaghUI.git` — fork inscriptible.
- `upstream` : `https://github.com/orion4d/SpaghUI.git` — **lecture seule**,
  base des PR (`upstream/main`).
- `/home/franck/Dev/SpaghUI` : workspace principal ; branche `main` = intégration
  locale (organisation + config `uv`/cu132 + code du fork).
- `/home/franck/Dev/SpaghUI-upstream` : worktree PR (HEAD détachée sur
  `upstream/main` ou branche `feat/<slug>`), dédié aux PR amont — procédure :
  [procedure-pr-amont](procedure-pr-amont.md).

## Règles locales

- Workflows personnels : jamais dans les fichiers amont `workflow/FIBO2/...` ;
  copie fork-local dans `workflow/Local/` (voir `CONVENTIONS.md` C-011) pour
  survivre à `git merge upstream/main` (chemins modèles relatifs, assets
  `data/assets/` non versionnés).
- Custom nodes maison : pack `nex` (`custom_packs/nex/`, préfixe `nex_`), voir
  [nex-loader](nex-loader.md) et [krea2-fp8-scaled](krea2-fp8-scaled.md).
  Provider local PolyStrata : configuration/API de la vision dans
  [polystrata-vision](polystrata-vision.md). Chaque pack est un petit projet autonome
  (`custom_packs/<pack>/README.md`, index dans `custom_packs/README.md`) ;
  sources suivies dans `custom_packs/`, copie runtime dans `data/custom_nodes/`,
  jamais de PR amont.

- L'organisation (`AGENTS.md`, `CONVENTIONS.md`, `GLOSSARY.md`, `STATUS.md`,
  `BACKLOG.md`, `CHANGELOG.md`, `brain/`, `docs/PROCESS.md`, `docs/prds|process|
  etudes|templates/`, `.agents/`, `.agent-workflow-kit/`, `scripts/git-hooks/`)
  reste sur la branche locale `main` du fork, **jamais** dans une branche PR
  amont (détail : `CONVENTIONS.md` C-008).
- Config locale : `pyproject.toml` + `uv.lock` (index PyTorch cu132 explicite),
  `.python-version` 3.13, `requirements.txt` re-pinné `torch==2.16.0` /
  `torchvision==0.29.2` pour rester compatible avec
  `scripts/update_dependencies.py`. `main.py` est un artefact `uv init` inutile.
- `spaghui_app/updates.py` cible `orion4d/SpaghUI` et `MANIFEST.sha256` est
  généré par `scripts/build_release.py` : ne pas utiliser **Settings > Updates**
  du fork contre l'amont, ne pas éditer le manifeste.
- Gate locale : hook `scripts/git-hooks/pre-commit` (lint brain, configuré via
  `core.hooksPath`), tests `unittest` (43), `check_install.py`, garde-fou
  `pr_workflow.py check` avant PR. Pas encore de CI sur le fork.
