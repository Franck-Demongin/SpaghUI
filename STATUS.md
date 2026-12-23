# STATUS — SpaghUI (fork local)

> **Point de reprise unique du projet.** Protocole : `AGENTS.md` (§ Organisation
> du travail) et `docs/PROCESS.md`. Vivier d'idées : `BACKLOG.md`. Conventions :
> `CONVENTIONS.md` (lire avant toute modification de code). Dernière mise à jour :
> 2026-12-23 (agent — initiation du cadre, setup git/fork et workflow PR amont).
>
> **Règle de minceur** : ce fichier reste ≤ ~150 lignes. Détail et historique :
> dossiers PRD/études, `CHANGELOG.md`, `git log`.

## État courant

- **Environnement de travail initialisé** (2026-12-23) : fork `origin`
  (`Franck-Demongin/SpaghUI`) + remote `upstream` (`orion4d/SpaghUI`, lecture
  seule), worktree PR `/home/franck/Dev/SpaghUI-upstream`, hook pré-commit brain
  actif (`core.hooksPath = scripts/git-hooks`), `uv sync` avec torch
  `2.16.0+cu132`, `requirements.txt` re-pinné (`2.16.0`/`0.29.2`) et aligné.
- **Cadre de travail en place** : `AGENTS.md`, `CONVENTIONS.md`, `GLOSSARY.md`,
  `STATUS.md`, `BACKLOG.md`, `CHANGELOG.md`, `docs/PROCESS.md`, templates
  PRD/TICKET/ETUDE, `brain/` (6 notes initiales), skills `documentaliste`,
  `relecteur`, `upstream-pr`. Kit source conservé dans `.agent-workflow-kit/`
  (hors PR amont).
- **Workflow PR amont** documenté dans le brain
  (`brain/notes/procedure-pr-amont.md`) et outillé par le skill `upstream-pr`
  (`pr_workflow.py status|start|check|cleanup`) : PR toujours créée depuis
  `upstream/main` dans le worktree dédié, garde-fou de chemins interdisant
  l'organisation et la config locale dans le diff.
- **Modèles partagés** : Settings > Model directories pointe la racine partagée
  `/home/franck/Applications/ComfyUI/models` + override `BiRefNet` →
  `.../background_removal` (`data/model_paths.json`). Voir
  `brain/notes/modeles-partages-comfyui.md`.
- **Gates** : `unittest` 43/43 OK ; `check_install.py --mode cuda --require-cuda`
  OK (369 nœuds, kernel INT8 ConvRot OK, CUDA 13.2, RTX 5080 Laptop) ; lint brain
  0 erreur. `tesseract` absent du PATH (OCR indisponible, non bloquant).
- Points bloquants : aucun.

## Prochaine action

Aucun chantier lancé. **Prochaine action proposée (sur accord explicite)** :
lancer l'**ETUDE-001 — Support NVFP4 pour FIBO 2.0** (faisabilité : shapes
packées dans `layout()`, adaptateur de projection `NVFP4Linear`/fallback,
budget VRAM/RAM dynamique, qualité vs INT8 ConvRot, tests sans GPU + benchmark
borné), puis un PRD et une PR amont propre si concluant.

## Situation des chantiers

| Réf | Titre | État | Branche / commit | Dernière maj |
|---|---|---|---|---|
| — | (aucun chantier lancé — voir `BACKLOG.md`) | — | — | 2026-12-23 |

## Comment reprendre

1. Lire `STATUS.md` + `AGENTS.md` + `CONVENTIONS.md` + `BACKLOG.md` +
   `git log --oneline -10` + `git status` (+ `git worktree list`).
2. S'il existe un ticket « en cours », lire sa section « Notes / décisions ».
3. Connaissance : `brain/INDEX.md` puis les notes (`skills/documentaliste`).
4. PR amont : lire `brain/notes/procedure-pr-amont.md` et le skill
   `upstream-pr` ; ne jamais coder une PR dans le workspace principal.
5. Mettre ce fichier à jour à chaque jalon.
