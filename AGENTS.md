# AGENTS.md — SpaghUI (fork local)

Fork local de [`orion4d/SpaghUI`](https://github.com/orion4d/SpaghUI) : éditeur de
nœuds web (interface JS servie par un serveur Python local) pour workflows
image/vidéo/audio, avec moteur de diffusion natif, catalogue de modèles et MCP.
Les poids de modèles sont externes (Model Manager ou bibliothèque partagée).
Ce dépôt n'est pas le moteur d'inférence `PolyStrata` d'un autre projet.

## Stack

- Python 3.13, gestionnaire `uv` (`uv sync`, `uv run`, `uv add`) + `pyproject.toml`
  / `uv.lock` ; `requirements.txt` reste la source des scripts amont
  (`scripts/update_dependencies.py`, `scripts/check_install.py`) et doit rester
  **pinné et aligné** sur `pyproject.toml`.
- PyTorch `2.16.0+cu132` / torchvision `0.29.2+cu132` via l'index
  `https://download.pytorch.org/whl/cu132` (déclaré dans `pyproject.toml`).
- Frontend : JS vanilla dans `spaghui_app/web/` (pas de build Node).
- Cibles : Linux/CUDA 13.2 (RTX 5080 Laptop, 16 Go VRAM ici), CPU possible.
- Outils externes optionnels : FFmpeg/ffprobe, Ollama, Tesseract (absent ici).

## Commandes utiles

| But | Commande |
|---|---|
| Synchroniser l'environnement | `uv sync` |
| Lancer l'app | `bash scripts/lancer_linux.sh` (ou `uv run app.py --supervise-console --console`) |
| Vérifier l'installation | `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda` (ou `--mode cpu`) |
| Tests unitaires (sans GPU) | `.venv/bin/python -m unittest discover -s spaghui_app/tests` (43 tests) |
| Brain : index / lint / recherche | `.venv/bin/python .agents/skills/documentaliste/scripts/index.py` · `lint.py` · `search.py "<requête>"` |
| Vérifier une branche PR amont | `python3 .agents/skills/upstream-pr/scripts/pr_workflow.py check` (depuis le worktree PR) |
| Hook git (déjà installé) | `git config core.hooksPath` → `scripts/git-hooks` |
| Vérifier `STATUS.md` | `.venv/bin/python scripts/check_status.py` (gate hook pré-commit) |

## Règles de code

- **Suivre le style local du fichier/dossier touché** (certains modules amont
  sont denses : `nodes/image_models/`, `spaghui_app/diffusion/`). Ne jamais
  reformater massivement hors périmètre — les PR amont doivent rester des diffs
  minimaux.
- Pas de code mort, pas de TODO non daté ; docstrings sur modules/fonctions
  publiques ; commentaires utiles en anglais dans le code existant.
- Tests : `unittest` (stdlib), un fichier par fonctionnalité dans
  `spaghui_app/tests/test_<sujet>.py` ; privilégier les tests **sans GPU** pour
  les formats/validations, tests CUDA bornés et annoncés sinon.
- Toute nouvelle architecture, quantification ou format de checkpoint doit
  mettre à jour `spaghui_app/model_catalog/*.json` en même temps que le renderer
  (règle amont : `spaghui_app/model_catalog/README.md`).
- Dépendances : uniquement via `uv add` (jamais à la main) puis `uv lock` ;
  garder `requirements.txt` synchronisé (pins exacts `torch==2.16.0`,
  `torchvision==0.29.2`) sous peine de casser `scripts/update_dependencies.py`.
- Pas de modification du comportement amont sans test ni justification dans le
  ticket/PRD.

## Qualité et gates

- Gates locales : `unittest` (43 tests), `scripts/check_install.py`
  (`--require-cuda` si GPU disponible), hook pré-commit brain
  (`scripts/git-hooks/pre-commit`), `pr_workflow.py check` avant toute PR amont.
- Pendant un PRD : tests ciblés par ticket ; batterie complète au ticket de
  finalisation et sur changement de contrat partagé (voir `docs/prds/README.md`).
- Une PR amont ne contient **que** du code/tests/docs upstream-compatibles ;
  voir `CONVENTIONS.md` C-008 et le skill `upstream-pr`.
- Contournement du hook (`git commit --no-verify`) : dérapage assumé, justifié
  dans la note de reprise.
- Il n'y a pas encore de CI sur le fork.

## Politique de versioning et de git

- Amont : version dans `VERSION` (`0.1.7`), releases `docs/RELEASE_NOTES_*.md`,
  `MANIFEST.sha256` généré par `scripts/build_release.py` (jamais édité à la main).
  Le fork tient son historique dans `CHANGELOG.md` (`[Unreleased]`) ; ne pas
  modifier `VERSION` sans décision explicite.
- Remotes : `origin` = `git@github.com:Franck-Demongin/SpaghUI.git` (fork,
  inscriptible) ; `upstream` = `https://github.com/orion4d/SpaghUI.git`
  (**lecture seule**, jamais de push).
- Branches :
  - `main` locale/fork = intégration de l'organisation (`AGENTS.md`, `brain/`,
    `docs/process/`, `docs/prds/`, `docs/etudes/`, `.agents/`, `.agent-workflow-kit/`),
    de la config locale (`pyproject.toml`, `uv.lock`, `.python-version`, pins
    `requirements.txt`) et du code du fork ;
  - `feat/<slug>` (ou `fix/<slug>`) pour les PR amont : créée depuis
    `upstream/main`, développée dans un **worktree dédié**
    `../SpaghUI-upstream` (voir skill `upstream-pr`), sans aucun fichier
    d'organisation ni config locale ;
  - supprimer la branche après merge.
- Commits locaux fork : Conventional Commits (`docs:`, `feat:`, `chore:`,
  `test:`…) avec référence `[PRD-NNN/TICKET-NN]` si applicable. Commits d'une
  **PR amont** : style de l'auteur, factuels, **sans** `[PRD/TICKET]` ni
  vocabulaire du cadre (`feu vert`, `gate`, `brain`).
- Un merge vers `main` local exige un accord explicite. Toute PR/push vers
  `origin` est une action externe : feu vert explicite requis ; jamais vers
  `upstream`.

## Fichiers ressources

- `docs/PROCESS.md` — méthode de travail complète (artefacts, cycle de vie, protocoles).
- `CONVENTIONS.md` — règles et leçons (`C-NNN`, gate/checklist/jugement). **À lire avant toute modification de code.**
- `GLOSSARY.md` — vocabulaire normatif.
- `STATUS.md` — **point de reprise unique** (état courant + prochaine action uniquement, ≤ 150 lignes).
- `BACKLOG.md` — vivier d'idées **anonymes** (PRD ou étude à lancer).
- `CHANGELOG.md` — historique du fork.
- `brain/` — second cerveau : `SCHEMA.md`, `raw/`, `notes/`, `INDEX.md`, `LOG.md`.
- `.agents/skills/documentaliste/` — ingestion/recherche/lint du brain (scripts stdlib).
- `.agents/skills/relecteur/` — relecture du brain (auteur ≠ juge).
- `.agents/skills/upstream-pr/` — workflow PR amont propre (worktree + garde-fou).
- `.agent-workflow-kit/` — kit générique d'origine (hors code source, jamais dans une PR amont).
- `docs/prds/` — PRD produit/tech/docs ; `docs/process/` — PRD process ; `docs/etudes/` — études.
- `docs/templates/` — `PRD.md`, `TICKET.md` ; `docs/etudes/templates/ETUDE.md`.
- `docs/README.md` — carte de la documentation ; docs amont existantes conservées
  (`docs/MCP.md`, `docs/MODELS.md`, `docs/UPDATES.md`, `docs/PUBLISHING.md`,
  `INSTALLATION.md`, `README.md`).
- Code : `spaghui_app/` (serveur, runtime diffusion, web, catalogue, tests),
  `nodes/` (nœuds natifs), `scripts/` (installation, release, hooks),
  `workflow/` (exemples), `lists/`, `models/` et `data/` (ignorés), `app.py`.

## Organisation du travail

- L'état vit dans le dépôt : `STATUS.md` est le **point de reprise unique**.
- Idées : `BACKLOG.md`, entrées anonymes ; numéro `PRD-NNN` attribué au lancement
  (max des dossiers `docs/prds/` et `docs/process/` + 1, jamais réutilisé ;
  `ETUDE-NNN` a son propre compteur). **Lancement d'une initiative (PRD, tickets,
  étude) : sur accord explicite de l'utilisateur (C-003).**
- **Intégration locale (C-010)** : après chaque commit sur une branche de
  travail `feat/*`/`fix/*` du worktree PR, intégrer dans `main` locale via
  `pr_workflow.py sync-main` (merge `--no-ff`, sans push) dès que gates vertes et
  `main` propre ; conflit → `merge --abort` et demander. Ne jamais réécrire une
  branche déjà intégrée.
- **Gate PRD** : un PRD naît à l'état `brouillon` avec des tickets `à faire`.
  L'agent propose le cadrage puis **s'arrête et attend** ; aucun ticket n'est
  exécuté, aucune branche créée, aucun code écrit ni commité avant validation
  explicite de l'utilisateur (PRD passé à `validé`, champ « Validé par
  l'utilisateur le » renseigné). Sauf mode autonomie explicitement accordé
  (C-003).
- Une nature `process` (méthode, outillage, skills, brain) va dans
  `docs/process/` ; `feat`/`tech`/`docs` dans `docs/prds/`. Templates dans
  `docs/templates/`.
- Études (`docs/etudes/`) pour creuser/arbitrer un sujet flou ou vaste ; pas de
  tickets, livrable = document.
- **Décisions dans les PRD/études**, jamais dans `brain/` ; connaissance
  uniquement dans `brain/` (consulter `brain/` d'abord, toute recherche externe
  est ensuite ingérée).
- **Mettre `STATUS.md` à jour avant de clore tout jalon** ; il contient
  uniquement l'état courant et la prochaine action (+ court « comment
  reprendre »), jamais d'historique, de récit ou de tableau de PRD/études
  (statuts → `docs/prds/README.md` / `docs/etudes/README.md` ; gate
  `scripts/check_status.py`).
- Reprise à froid : `STATUS.md` → `AGENTS.md` → `CONVENTIONS.md` →
  `GLOSSARY.md` si besoin → `git log --oneline -10` → ticket en cours.

## Protocole de l'agent

- **Feu vert** : acquiescement clair portant sur une **proposition précise** ;
  son périmètre est exactement celui consenti. Un impératif **orphelin**
  (« continue », « ok », « vas-y » ou une demande de cadrage sans proposition
  préalable) n'est pas un feu vert : reconnaître, **proposer en décrivant le
  périmètre (quoi, fichiers, vérification, suite)**, attendre. Un accord
  partiel ou nuancé s'arrête là où l'accord explicite s'arrête.
- **Cadrage ≠ implémentation** : l'agent propose le cadrage (étude, PRD
  `brouillon`, tickets `à faire`) puis **s'arrête et attend**. Aucune branche,
  aucun code, aucun commit avant validation explicite du cadrage/PRD par
  l'utilisateur.
- **Mode autonomie** : enchaîner seul les tickets d'un PRD **validé** uniquement
  sur consigne explicite le nommant (« travaille en autonomie », « enchaîne les
  tickets et rapporte à la fin », « mode autonome activé ») ; jamais inféré d'un
  feu vert ni d'un PRD validé. Dans le doute, ne pas enchaîner. Arrêt si :
  changement de comportement, échec non mécanique, périmètre qui déborde,
  jugement hors règles pré-agréées ; arrêt au dernier ticket, rapport et remise
  de la main pour validation finale.
- **Merge local `main`** : automatique/obligatoire après chaque commit de
  branche de travail (C-010, sans push). **Merge amont / push / PR GitHub** :
  toujours accord explicite, même PRD complet et tickets validés ; l'agent
  prépare, teste, vérifie et propose.
- **Livraison** : l'agent écrit le code **et le valide lui-même** (unittest,
  check_install, garde-fou PR) — après accord seulement — avant de rendre la main.
- **Tâche non triviale ou initiative** : analyser, vérifier la forme réelle,
  proposer un cadrage/plan validé avant de coder, consigner le plan dans le
  ticket.
- **Hors périmètre** : ne pas implémenter ; inscrire l'idée au `BACKLOG.md`.

## Interdits pour les agents

- Ne pas modifier de fichiers en dehors de `/home/franck/Dev/SpaghUI/` et du
  worktree PR dédié `/home/franck/Dev/SpaghUI-upstream/` (et des dépôts voisins en
  lecture seule, ex. `~/Applications/ComfyUI`).
- Ne jamais committer de secrets (`.env`), poids de modèles (`*.safetensors`,
  `*.ckpt`, `*.pth`, `*.gguf`…), `models/`, `data/`, `cache/`, `tmp/` ni de venv.
- Ne jamais pousser vers `upstream` ; ne jamais mettre de fichiers
  d'organisation, de config locale (`pyproject.toml`, `uv.lock`,
  `.python-version`, pins `requirements.txt` non justifiés) ni `.agent-workflow-kit/`
  dans une branche PR amont.
- Ne pas éditer `MANIFEST.sha256` à la main ; ne pas lancer **Settings > Updates**
  du fork contre les releases amont sans vérifier (`spaghui_app/updates.py` pointe
  `orion4d/SpaghUI` et écraserait les modifications locales).
- Ne jamais lancer un PRD/tickets/étude, créer une branche PR, écrire du code
  ou commiter sans accord explicite de l'utilisateur sur un cadrage précis ; ne
  jamais passer d'un cadrage à une implémentation commitée dans le même tour
  (C-003/C-002).
- Ne jamais réécrire (amend/rebase) une branche déjà intégrée dans `main`
  (C-010) ; ne pas oublier d'intégrer chaque commit de travail dans `main`.
- Ne pas reformater massivement le code amont ; ne pas modifier `VERSION` sans tag.
- Ne pas lancer de téléchargement/chargement de gros modèles ni de benchmarks
  longs sans nécessité ni bornage.

## Mode de fonctionnement

- L'agent agit de manière autonome **pour l'exécution uniquement** : outils
  statiques, tests, scripts du dépôt, outils brain, lecture des logs, charges
  bornées et annoncées.
- Sont soumis à un accord explicite : lancement d'une initiative (PRD, étude,
  tickets), création d'une branche, implémentation/commits de code, merge vers
  la branche stable **amont**, `git push`, ouverture de PR GitHub, suppression de
  fichiers suivis, changement lourd de dépendance, exécution GPU longue.
- L'intégration locale d'une branche de travail dans `main` est automatique et
  obligatoire après chaque commit (C-010).
- **Mode PRD en autonomie totale** (C-003) : sur autorisation explicite nommant
  le mode, l'agent enchaîne seul les tickets d'un PRD validé (dépendances
  respectées, gates au vert, un commit par ticket, `STATUS.md` à jour). Il
  s'arrête à la consommation du dernier ticket, rapporte les modifications et
  attend le retour final de l'utilisateur. Aucun merge vers `main` sans accord
  explicite, même PRD complet.
- Annoncer tout workload lourd et le borner.
- En cas de doute sur le périmètre ou une décision : demander plutôt qu'inférer.
