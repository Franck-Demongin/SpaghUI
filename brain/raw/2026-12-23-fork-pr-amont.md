# Source — Fork Git et procédure de PR amont propre (2026-12-23)

> Compte rendu de la mise en place du fork et de la réflexion sur les PR amont.
> Source brute, immuable.

## Topologie retenue

- Workspace principal : `/home/franck/Dev/SpaghUI` — dépôt git du fork.
  - `origin` = `git@github.com:Franck-Demongin/SpaghUI.git` (fork inscriptible).
  - `upstream` = `https://github.com/orion4d/SpaghUI.git` (lecture seule).
  - Branche locale `main` = intégration de l'organisation (`AGENTS.md`,
    `CONVENTIONS.md`, `GLOSSARY.md`, `STATUS.md`, `BACKLOG.md`, `CHANGELOG.md`,
    `brain/`, `docs/PROCESS.md`, `docs/{prds,process,etudes,templates}/`,
    `.agents/`, `.agent-workflow-kit/`) + config locale (`pyproject.toml`,
    `uv.lock`, `.python-version`, `requirements.txt` re-pinné, `main.py`) + code.
- Worktree PR : `/home/franck/Dev/SpaghUI-upstream` (créé avec
  `git worktree add --detach /home/franck/Dev/SpaghUI-upstream upstream/main`),
  destiné aux branches `feat/<slug>` créées depuis `upstream/main`.
- Raison : une PR compare la branche PR à la base `upstream/main` ; une branche
  issue de `upstream/main` ne contient aucun commit d'organisation, et un
  worktree séparé garantit physiquement l'absence des fichiers locaux.

## Règles de propreté d'une PR amont

- Fichiers interdits dans le diff : `AGENTS.md`, `CONVENTIONS.md`,
  `GLOSSARY.md`, `STATUS.md`, `BACKLOG.md`, `CHANGELOG.md`, `brain/`,
  `docs/PROCESS.md`, `docs/README.md`, `docs/prds|process|etudes|templates/`,
  `.agents/`, `.agent-workflow-kit/`, `_pending/`, `scripts/git-hooks/`,
  `pyproject.toml`, `uv.lock`, `.python-version`, `main.py`, `MANIFEST.sha256`,
  `models/`, `data/`, `cache/`, `tmp/`, et secrets/poids/binaires.
- Commit amont : style auteur (ex. `Add native ERNIE-Image Base and Turbo
  support with optional Prompt Enhancer`), sans `[PRD/TICKET]` ni vocabulaire du
  cadre ; une PR = un sujet.
- Vérification : `pr_workflow.py check` (branche non main, basée sur
  `upstream/main`, arbre propre, diff non vide, chemins/extensions/tailles/commits
  contrôlés) avant tout push. Le push/PR GitHub exige un feu vert explicite.
- Synchronisation : `git fetch upstream` + `git merge upstream/main` sur `main`
  local (jamais rebase sans accord) ; branches PR reparties de `upstream/main`.
- Après merge : `pr_workflow.py cleanup` (retire le worktree propre et supprime
  la branche locale fusionnée).
- Le script `spaghui_app/updates.py` cible `orion4d/SpaghUI` et
  `MANIFEST.sha256` est régénéré par `scripts/build_release.py` à la release.

## Mise en place effectuée

- Remote `upstream` ajouté + `git fetch upstream` (upstream/main = 83f8385).
- Worktree `/home/franck/Dev/SpaghUI-upstream` créé en HEAD détachée sur
  `upstream/main`.
- Skill `upstream-pr` et outil `.agents/skills/upstream-pr/scripts/pr_workflow.py`
  (`status`, `start`, `check`, `cleanup`) ajoutés dans le workspace principal.
