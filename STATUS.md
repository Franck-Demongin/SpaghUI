# STATUS — SpaghUI (fork local)

> **Point de reprise unique du projet.** Protocole : `AGENTS.md` (§ Organisation
> du travail) et `docs/PROCESS.md`. Vivier d'idées : `BACKLOG.md`. Conventions :
> `CONVENTIONS.md` (lire avant toute modification de code). Dernière mise à jour :
> 2026-12-23 (agent — initiation du cadre, setup git/fork, workflow PR amont, PRD-001 en cours).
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
- **PRD-001 — Finitions UI minimales : en cours**
  (`docs/prds/PRD-001-ui-minimal-polish/`), branche PR `feat/ui-minimal-polish`
  dans le worktree `/home/franck/Dev/SpaghUI-upstream` (`c21c70b`, `7a9d7ea`).
  T01 : alignement du label/sélecteur de checkpoint (« Model ») sur le padding des
  champs (`style.css`). T02 : `type="button"` sur les boutons statiques,
  infobulles cohérentes, placeholders `Search nodes…`/`Search workflows…`.
  Gates : `unittest` 43/43 OK ; `pr_workflow.py check` OK (2 commits, 2 fichiers,
  aucun fichier interdit). Validation visuelle et push/PR en attente.
- Points bloquants : aucun.

## Prochaine action

1. **PRD-001 — validation visuelle** du rendu (nœud « Load Diffusion Model » :
   label « Model » aligné ; champ checkpoint exposé dans un cluster) puis, sur
   **feu vert explicite**, push de `feat/ui-minimal-polish` sur `origin` et
   ouverture de la PR amont (`orion4d/SpaghUI:main` ←
   `Franck-Demongin/SpaghUI:feat/ui-minimal-polish`).
2. Ensuite, sur accord explicite : lancer l'**ETUDE-001 — Support NVFP4 pour
   FIBO 2.0** (faisabilité : shapes packées, adaptateur de projection, budget
   DynamicVRAM, qualité vs INT8 ConvRot, tests sans GPU + benchmark borné).

## Situation des chantiers

| Réf | Titre | État | Branche / commit | Dernière maj |
|---|---|---|---|---|
| PRD-001 | Finitions UI minimales | en cours (implémenté, validation/push en attente) | `feat/ui-minimal-polish` · `c21c70b`, `7a9d7ea` | 2026-12-23 |

## Comment reprendre

1. Lire `STATUS.md` + `AGENTS.md` + `CONVENTIONS.md` + `BACKLOG.md` +
   `git log --oneline -10` + `git status` (+ `git worktree list`).
2. S'il existe un ticket « en cours », lire sa section « Notes / décisions ».
3. Connaissance : `brain/INDEX.md` puis les notes (`skills/documentaliste`).
4. PR amont : lire `brain/notes/procedure-pr-amont.md` et le skill
   `upstream-pr` ; ne jamais coder une PR dans le workspace principal.
5. Mettre ce fichier à jour à chaque jalon.
