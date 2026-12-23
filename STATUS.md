# STATUS — SpaghUI (fork local)

> **Point de reprise unique du projet.** Protocole : `AGENTS.md` (§ Organisation
> du travail) et `docs/PROCESS.md`. Vivier d'idées : `BACKLOG.md`. Conventions :
> `CONVENTIONS.md` (lire avant toute modification de code). Dernière mise à jour :
> 2026-12-23 (agent — initiation du cadre, setup git/fork, PRD-001 terminé, PRD-002 en brouillon).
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
- **Règle C-010 (2026-12-23)** : après chaque commit sur une branche de travail
  `feat/*`/`fix/*` du worktree PR, intégration locale obligatoire dans `main`
  via `pr_workflow.py sync-main` (`merge --no-ff`, sans push ; conflit → abort +
  demande ; jamais de réécriture d'une branche intégrée). Outil/tests/skill/kit
  alignés. PRD-001 intégré dans `main` par merge `2cec99d`.
- **Conventions/kit durcis (2026-12-23, incident PRD-001)** : `CONVENTIONS.md`
  C-003 réécrite (feu vert / cadrage ≠ implémentation / PRD `brouillon` → `validé` /
  mode autonomie explicite / arrêt dernier ticket / merge-push-PR sur accord),
  C-002 élargie à toute tâche non triviale ou initiative ; `AGENTS.md` (autonomie
  restreinte à l'exécution, interdiction de lancer/implémenter sans validation) ;
  templates PRD/TICKET/ETUDE (naissance `brouillon`, date de validation, gate) ;
  `PROCESS.md`, `BACKLOG.md`, `GLOSSARY.md`, docs prds/process/etudes et kit
  `.agent-workflow-kit/` alignés. Vérifié : `verify_kit.py` OK, lint brain 0 erreur.
- **PRD-001 — Finitions UI minimales : terminé (validé 2026-12-23, poussé sur
  `origin/main`)** (`docs/prds/PRD-001-ui-minimal-polish/`). T01 : alignement du
  label/sélecteur de checkpoint (« Model ») sur le padding des champs
  (`style.css`, `c21c70b`). T02 : `type="button"` sur les boutons statiques,
  infobulles cohérentes, placeholders `Search nodes…`/`Search workflows…`
  (`index.html`, `7a9d7ea`). Intégré dans `main` (merge `2cec99d`, C-010),
  branche et worktree PR nettoyés. **Pas de PR amont** (décision utilisateur :
  changement minime). Gates : `unittest` 43/43, check statique HTML/CSS, smoke
  serveur worktree, `pr_workflow.py check`, lint brain 0 erreur.
- **PRD-002 — PoC custom node « Hello Image Info » : brouillon (cadrage proposé,
  en attente de validation)** (`docs/prds/PRD-002-hello-image-info/`). Pack
  source prévu dans `custom_packs/hello_image_info/` (suivi sur `main`, sans PR
  amont), copie runtime dans `data/custom_nodes/hello_image_info/` (ignoré).
  Nœud `hello_image_info` : entrées `image` + `metadata` optionnel, sortie JSON
  texte + panneau custom dans le nœud. 2 tickets `à faire` (T01 Python+JSON,
  T02 UI+smoke) ; aucun code écrit avant validation du PRD.
- Points bloquants : aucun.

## Prochaine action

1. **PRD-002 — valider le cadrage** (ou demander des ajustements) ; après
   passage à `validé` + date, exécuter T01 (pack Python + JSON + test) puis T02
   (panneau web + copie runtime + smoke).
2. Ensuite, sur accord explicite : lancer l'**ETUDE-001 — Support NVFP4 pour
   FIBO 2.0** (faisabilité : shapes packées, adaptateur de projection, budget
   DynamicVRAM, qualité vs INT8 ConvRot, tests sans GPU + benchmark borné).

## Situation des chantiers

| Réf | Titre | État | Branche / commit | Dernière maj |
|---|---|---|---|---|
| PRD-001 | Finitions UI minimales | terminé (validé, poussé sur `origin/main`, pas de PR amont) | `main` · merge `2cec99d` (code `c21c70b`, `7a9d7ea`) | 2026-12-23 |
| PRD-002 | PoC custom node « Hello Image Info » | brouillon (validation attendue) | `main` (local, sans PR amont) | 2026-12-23 |

## Comment reprendre

1. Lire `STATUS.md` + `AGENTS.md` + `CONVENTIONS.md` + `BACKLOG.md` +
   `git log --oneline -10` + `git status` (+ `git worktree list`).
2. S'il existe un ticket « en cours », lire sa section « Notes / décisions ».
3. Connaissance : `brain/INDEX.md` puis les notes (`skills/documentaliste`).
4. PR amont : lire `brain/notes/procedure-pr-amont.md` et le skill
   `upstream-pr` ; ne jamais coder une PR dans le workspace principal.
5. Mettre ce fichier à jour à chaque jalon.
