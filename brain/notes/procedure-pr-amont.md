---
type: concept
title: Procédure PR amont propre (worktree + garde-fou)
summary: Procédure de PR amont propre : worktree dédié, branche depuis upstream/main, garde-fou et checklist.
tags: [git, github, pull-request, fork, workflow, worktree]
created: 2026-12-23
updated: 2026-12-23
sources: [raw/2026-12-23-fork-pr-amont.md, raw/2026-12-23-integration-locale-main.md]
---

# Procédure PR amont propre (worktree + garde-fou)

Objectif : contribuer à `orion4d/SpaghUI` **sans jamais** mettre dans la PR
l'organisation locale ni la config du fork. Voir [fork-spaghui](fork-spaghui.md)
et `CONVENTIONS.md` C-008/C-009.

## Topologie

- `origin` = `Franck-Demongin/SpaghUI` (fork, inscriptible) ;
  `upstream` = `orion4d/SpaghUI` (**lecture seule**).
- `/home/franck/Dev/SpaghUI` : workspace principal, branche `main` locale
  (organisation `AGENTS.md`, `brain/`, `docs/process/`… + config `pyproject.toml`,
  `uv.lock`, `.python-version`, pins `requirements.txt` + code).
- `/home/franck/Dev/SpaghUI-upstream` : worktree PR, **toujours** créé depuis
  `upstream/main`, ne contient jamais les fichiers d'organisation/config locale.

## Commandes (skill `upstream-pr`)

```bash
cd /home/franck/Dev/SpaghUI
python3 .agents/skills/upstream-pr/scripts/pr_workflow.py status
python3 .agents/skills/upstream-pr/scripts/pr_workflow.py start <slug>
cd /home/franck/Dev/SpaghUI-upstream
# coder, tester
/home/franck/Dev/SpaghUI/.venv/bin/python -m unittest discover -s spaghui_app/tests
python3 /home/franck/Dev/SpaghUI/.agents/skills/upstream-pr/scripts/pr_workflow.py check
# proposer titre/description (references/PR_TEMPLATE.md) → attendre le feu vert
git push -u origin feat/<slug>
# PR GitHub : base orion4d/SpaghUI:main, tête Franck-Demongin/SpaghUI:feat/<slug>
# après merge/fermeture :
python3 /home/franck/Dev/SpaghUI/.agents/skills/upstream-pr/scripts/pr_workflow.py cleanup
```

- `start` : `git fetch upstream`, crée/réutilise un worktree PR propre et
  détaché en `feat/<slug>` depuis `upstream/main` ; refuse worktree sale ou
  branche existante.
- `check` : branche ≠ `main`/`dev`, HEAD non détaché, `upstream/main` ancêtre de
  HEAD, arbre propre, diff non vide ; **interdit** les chemins d'organisation et
  config locale, secrets/poids/binaires, fichiers > 5 Mio, références
  `[PRD/TICKET]` dans les commits ; avertit pour `requirements.txt`, `VERSION`,
  `installer_linux.sh`, etc. Code 1 si erreur.
- `sync-main` : exécute `check` puis fusionne `--no-ff` la branche de travail
  dans `main` local (exigences : worktree PR propre, `main` propre, pas de
  conflit) ; c'est l'**intégration locale obligatoire après chaque commit**
  (C-010) pour que le serveur du workspace principal serve le code courant.
- `cleanup` : retire le worktree propre et supprime la branche locale fusionnée.

## Checklist PR

1. Une PR = un sujet (ex. NVFP4 FIBO 2.0 ; le correctif `installer_linux.sh` à
   part).
2. Contenu upstream-compatible uniquement : style local du fichier, pas de
   reformatage, tests `unittest` dans `spaghui_app/tests/`, catalogue
   `spaghui_app/model_catalog/*.json` mis à jour pour tout nouveau format,
   docs en anglais style auteur si concernées.
3. Commits factuels style amont (ex. `Add native FIBO 2.0 NVFP4 support`), sans
   `[PRD/TICKET]` ni vocabulaire du cadre. **Après chaque commit** : intégrer dans
   `main` local via `pr_workflow.py sync-main` (C-010, sans push).
4. `pr_workflow.py check` sort 0 ; tests exécutés avec le Python du fork
   (`../SpaghUI/.venv/bin/python`) sans modifier l'environnement de la PR.
5. Push/PR seulement après feu vert explicite ; description basée sur
   `references/PR_TEMPLATE.md` (résumé, motivation, changements, tests matériel/
   versions, compatibilité/limites, checklist).
6. Retours de revue : modifier la même branche, retester, re-check, push après
   feu vert. Jamais de merge de la PR amont sans accord.
7. Après merge : `cleanup`, puis sur `main` local : `git fetch upstream` +
   `git merge upstream/main` (résoudre les conflits, souvent `requirements.txt`),
   relancer les tests.

## Intégration locale dans `main` (C-010)

- Le workspace principal `/home/franck/Dev/SpaghUI` (branche `main`) est
  l'intégration locale testée par le serveur de dev : après chaque commit sur
  `feat/*`/`fix/*`, exécuter `pr_workflow.py sync-main` (merge `--no-ff` dans
  `main`, sans push) dès gates vertes et `main` propre.
- En cas de conflit : `git merge --abort`, s'arrêter et demander.
- Ne jamais réécrire (amend/rebase) une branche déjà intégrée : nouveaux commits.
- Push/PR/merge amont restent sur accord explicite.
- Après merge amont : `git fetch upstream` + `git merge upstream/main` sur `main`,
  puis `cleanup`.

## Garde-fous

- Ne jamais pousser vers `upstream` ; ne pas éditer `MANIFEST.sha256` (généré à la
  release) ; ne pas lancer Settings > Updates du fork contre l'amont.
- Ne pas copier `AGENTS.md`, `brain/`, `.agents/`, `.agent-workflow-kit/`,
  `pyproject.toml`, `uv.lock`, etc. dans le worktree PR.
- Les branches PR repartent toujours de `upstream/main`, jamais de `main` local.
