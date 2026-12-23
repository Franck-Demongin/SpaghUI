---
name: upstream-pr
description: >
  Prépare, vérifie et suit une pull request propre vers le dépôt amont
  (`orion4d/SpaghUI`) depuis le fork local : branche créée depuis `upstream/main`
  dans le worktree dédié `/home/franck/Dev/SpaghUI-upstream`, sans aucun fichier
  d'organisation ni config locale. Utiliser pour toute PR amont, toute
  synchronisation amont, ou pour contrôler qu'une branche PR ne contient que du
  code upstream-compatible.
---

# Upstream PR — PR amont propre et semi-déterministe

But : pousser une contribution à `orion4d/SpaghUI` **sans jamais polluer** la PR
avec le cadre de travail local (`AGENTS.md`, `CONVENTIONS.md`, `GLOSSARY.md`,
`STATUS.md`, `BACKLOG.md`, `CHANGELOG.md`, `brain/`, `docs/PROCESS.md`,
`docs/prds|process|etudes|templates/`, `.agents/`, `.agent-workflow-kit/`,
`_pending/`, `scripts/git-hooks/`) ni avec la configuration locale du fork
(`pyproject.toml`, `uv.lock`, `.python-version`, pins `requirements.txt`,
`main.py`, `MANIFEST.sha256`).

Lire d'abord `brain/notes/procedure-pr-amont.md` (procédure détaillée) et
`CONVENTIONS.md` C-008/C-009.

## Topologie Git

- `origin` = `Franck-Demongin/SpaghUI` (fork, inscriptible).
- `upstream` = `orion4d/SpaghUI` (**lecture seule**, jamais de `git push upstream`).
- Workspace principal `/home/franck/Dev/SpaghUI` : branche locale `main`
  (organisation + config locale + code du fork). Sert de base de connaissance et
  d'environnement de test (`.venv`, torch cu132).
- Worktree PR `/home/franck/Dev/SpaghUI-upstream` : **toujours** créé depuis
  `upstream/main` ; n'y vivent que des branches `feat/<slug>` (ou `fix/<slug>`)
  à destination de l'amont.

## Outil : `pr_workflow.py`

Depuis le workspace principal :

```bash
python3 .agents/skills/upstream-pr/scripts/pr_workflow.py status
python3 .agents/skills/upstream-pr/scripts/pr_workflow.py start <slug> [--no-fetch]
python3 .agents/skills/upstream-pr/scripts/pr_workflow.py check [--path <worktree>]
python3 .agents/skills/upstream-pr/scripts/pr_workflow.py sync-main [--path <worktree>]
python3 .agents/skills/upstream-pr/scripts/pr_workflow.py cleanup
```

- `status` — lecture seule : remotes, branches, worktrees, avance/retard de
  `main` vs `upstream/main`, état du worktree PR (branche, propreté).
- `start <slug>` — `git fetch upstream` puis crée (ou réutilise un worktree PR
  détaché et propre) `feat/<slug>` (ou `fix/...` si le slug est préfixé) depuis
  `upstream/main`. Refuse un worktree sale ou une branche déjà existante.
- `check` — garde-fou de PR : exécuté dans le worktree PR (ou via
  `--path ../SpaghUI-upstream`). Vérifie :
  - branche ≠ `main`/`dev`, pas de HEAD détaché ;
  - `upstream/main` est ancêtre de HEAD (branche bien basée sur l'amont) ;
  - arbre de travail propre ;
  - diff non vide ;
  - **aucun fichier interdit** (organisation, config locale, secrets, poids) ;
  - pas de fichier > 5 Mio ;
  - messages de commit sans référence `[PRD-…]` / `TICKET-…` ;
  - avertissements (revue humaine) pour `requirements.txt`, `VERSION`,
    `scripts/installer_linux.sh`, etc.
  Code de sortie 1 si erreur ; 0 sinon.
- `sync-main` — **intégration locale obligatoire (C-010)** : exécute d'abord
  `check`, exige `main` propre et sur `main`, puis fusionne `--no-ff` la branche de
  travail dans `main` local **sans push** ; en cas de conflit, `merge --abort` et
  échec sans rien forcer. À exécuter **après chaque commit** de la branche de
  travail (gates vertes) pour que le serveur du workspace principal serve le code
  courant.
- `cleanup` — après merge/fermeture : retire le worktree s'il est propre et
  supprime la branche locale si elle est fusionnée (`-d` seulement).

Si la session agent démarre dans le worktree PR, invoquer le script par chemin
absolu :
`python3 /home/franck/Dev/SpaghUI/.agents/skills/upstream-pr/scripts/pr_workflow.py check`.

## Procédure de PR

1. **Vérifier l'état** : `pr_workflow.py status` (workspace principal).
2. **Démarrer la branche** : `pr_workflow.py start <slug>` → aller dans
   `../SpaghUI-upstream`.
3. **Implémenter** uniquement le code/tests/docs upstream-compatibles :
   - suivre le style du fichier touché, pas de reformatage ;
   - tests `unittest` dans `spaghui_app/tests/`, sans GPU si possible ;
   - toute nouvelle architecture/quantification/format → mettre à jour
     `spaghui_app/model_catalog/*.json` (+ `docs/MODELS.md`/`README.md` si
     pertinent, en anglais, style de l'auteur) ;
   - commits factuels style amont (ex. `Add native FIBO 2.0 NVFP4 support`), sans
     `[PRD/TICKET]` ni vocabulaire du cadre.
4. **Tester** avec l'environnement du fork sans polluer la branche :
   ```bash
   cd /home/franck/Dev/SpaghUI-upstream
   ../SpaghUI/.venv/bin/python -m unittest discover -s spaghui_app/tests
   ```
   Pour un checkpoint NVFP4, tester d'abord sans GPU (rejet/validation), puis un
   test CUDA borné et annoncé si nécessaire. Vérifier la compatibilité PyTorch
   amont (2.15) autant que possible.
5. **Contrôler et intégrer localement** : `pr_workflow.py check` doit sortir 0.
   Relire aussi `git diff --name-only upstream/main...HEAD` et
   `git diff --stat upstream/main...HEAD`. Puis, **après chaque commit** (gates
   vertes, `main` propre), exécuter `pr_workflow.py sync-main` : merge local
   `--no-ff` dans `main`, **sans push** (C-010). Conflit → ne rien forcer,
   s'arrêter et demander. Ne jamais amend/rebase une branche déjà intégrée.
6. **Proposer** à l'utilisateur : titre de PR, fichier `references/PR_TEMPLATE.md`
   rempli, résultat des tests, limites. **Ne pousser qu'après feu vert explicite.**
7. **Pousser** (après feu vert) depuis le worktree :
   `git push -u origin feat/<slug>` puis ouvrir la PR GitHub avec base
   `orion4d/SpaghUI:main` et tête `Franck-Demongin/SpaghUI:feat/<slug>`
   (l'utilisateur peut le faire ou autoriser `gh pr create` s'il est installé).
8. **Retours de revue** : modifier dans le même worktree/branche, relancer
   tests + `check`, commit, push (feu vert). Ne jamais merger la PR amont
   soi-même sans accord.
9. **Après merge/fermeture** : `pr_workflow.py cleanup` puis
   `git switch main && git fetch upstream && git merge upstream/main` (workspace
   principal, sur accord si des conflits sont possibles).

## Synchronisation amont

- Ne jamais utiliser `git pull` sur une branche `feat/*` ni rebaser le `main`
  local sans accord.
- Mettre à jour le fork : workspace principal, `main` propre, `git fetch upstream`
  puis `git merge upstream/main` ; résoudre les conflits éventuels (souvent
  `requirements.txt` si l'amont change les pins) et relancer les tests.
- Les branches PR repartent toujours de `upstream/main` (pas de `main` local).

## Garde-fous

- `upstream` est en lecture seule : aucune commande `git push upstream`.
- Ne jamais copier un fichier d'organisation ou de config locale dans le
  worktree PR ; ne pas éditer `MANIFEST.sha256` (généré par
  `scripts/build_release.py` à la release).
- Ne pas exécuter **Settings > Updates** du fork contre les releases amont sans
  vérifier (`updates.py` cible `orion4d/SpaghUI` et écraserait le fork).
- Pas de poids, secrets, gros fichiers, venv dans le worktree PR.
- Ne pas oublier `sync-main` après un commit de travail (le serveur de dev du
  workspace principal tourne sur `main`) ; ne jamais réécrire une branche déjà
  intégrée dans `main` (les retours passent par de nouveaux commits).
- Une PR = un sujet ; une correction annexe (ex. `installer_linux.sh`) fait
  l'objet d'une PR séparée.
