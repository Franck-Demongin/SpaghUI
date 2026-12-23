# CONVENTIONS — SpaghUI (fork local)

> Règles et leçons de code du projet, accumulées à partir des échecs et réussites
> réels. **Protocole de lecture** : `AGENTS.md` (pointeur) — lire ce fichier
> avant toute modification de code. Chaque entrée déclare son mode d'application :
>
> - `gate` : mécanisable (tests / script / hook) — la mémoire devient inutile ;
> - `checklist` : critère de revue, ajouté aux critères du ticket concerné ;
> - `jugement` : conscience de l'agent, lue à chaque tâche de code.
>
> **Règle d'or : une règle violée deux fois devient candidate à l'automatisation
> (`gate`) ou à la checklist.** Peu de règles : n'ajouter qu'à partir d'un
> incident ou d'une réussite observés.

## Format d'une entrée

```text
## C-NNN — Titre
- Date / Origine : AAAA-MM-JJ — <ticket/commit/incident d'où vient la règle>
- Règle : <énoncé court et impératif>
- Pourquoi : <panne ou réussite observée, factuelle>
- Application : gate | checklist | jugement
- Statut : active | migrée vers <gate/checklist> | dépréciée
```

---

## C-001 — Vérifier la forme réelle avant de décider

- Date / Origine : 2026-12-23 — initiation du cadre (fork SpaghUI) ; incidents
  observés en session : `data/model_paths.json` avec un root erroné, hypothèses
  sur les formats de checkpoints.
- Règle : avant toute décision touchant une API, un format de fichier, une config
  ou un appelant partagé, vérifier la forme réelle (code, fichier observé, log,
  capture) et inventorier les appelants ; ne jamais supposer une forme non
  observée. Si la forme est non observable, le déclarer et s'arrêter.
- Pourquoi : une hypothèse sur une interface réelle produit des diagnostics faux
  et des correctifs inutiles.
- Application : jugement
- Statut : active

## C-002 — Tâche ardue : analyse, plan validé, puis code

- Date / Origine : 2026-12-23 — initiation du cadre.
- Règle : face à un critère touchant une sémantique non triviale (formats
  quantifiés, VRAM dynamique, noyaux CUDA, concurrence), enchaîner : (1)
  reformuler problème et contraintes ; (2) collecter les faits (code, docs
  internes, brain, web) ; (3) énumérer les options avec bénéfices/risques ; (4)
  proposer un plan détaillé et le faire valider avant d'écrire du code ; (5)
  concevoir la vérification dès le départ. Après un échec de vérification :
  analyser la cause, choisir — jamais empiler des essais succédanés.
- Pourquoi : coder d'abord puis empiler les tests invalides transforme un
  problème en série de fausses pistes.
- Application : jugement
- Statut : active

## C-003 — Périmètre du feu vert, autonomie explicite, merge sur accord

- Date / Origine : 2026-12-23 — initiation du cadre.
- Règle : distinguer trois notions :
  1. **Feu vert** — acquiescement clair portant sur une **proposition précise** ;
     son périmètre est exactement celui consenti. Un acquiescement générique ou
     orphelin n'étend jamais le périmètre : proposer et attendre.
  2. **Mode autonomie** — enchaîner seul les tickets d'un PRD, déclenché
     **uniquement** par une consigne explicite le nommant ; jamais inféré d'un
     feu vert. Dans le doute, ne pas enchaîner. Arrêt si : changement de
     comportement, échec non mécanique, périmètre qui déborde, jugement hors
     règles pré-agréées.
  3. **Merge** vers `main` (local ou amont), **push** et **PR GitHub** —
     toujours accord explicite, même PRD complet et tickets validés.
- Pourquoi : un ticket non sollicité ou un push non demandé brouille la revue et
  casse la garantie « un ticket = une action validée ».
- Application : jugement
- Statut : active

## C-004 — Quatre natures, quatre foyers

- Date / Origine : 2026-12-23 — initiation du cadre.
- Règle : **connaissance** → `brain/` ; **décision** → PRD ou étude en cours
  (résumé pré-PRD dans `BACKLOG.md` seulement) ; **règle/leçon** →
  `CONVENTIONS.md` ; **vocabulaire** → `GLOSSARY.md`. Une décision ne vit jamais
  dans le brain ; une règle ne vit pas dans le brain.
- Pourquoi : les décisions périment avec leur initiative, la connaissance doit
  survivre ; mélanger dégrade les deux.
- Application : jugement (+ checklist : vérifier à la rédaction d'un PRD et à
  l'ingest brain)
- Statut : active

## C-005 — `STATUS.md` : point de reprise unique, mince, mis à jour à chaque jalon

- Date / Origine : 2026-12-23 — initiation du cadre.
- Règle : `STATUS.md` est mis à jour **avant de clore tout jalon** (ticket
  validé, PRD mergé, release, décision codifiée, étude close). Il reste mince
  (≤ ~150 lignes) : état courant + prochaine action + tableau synthétique des
  chantiers + « comment reprendre ». L'historique détaillé vit dans `git log`,
  `CHANGELOG.md` et les dossiers PRD/études.
- Pourquoi : un point de reprise périmé ou obèse égare la reprise à froid.
- Application : checklist (à chaque jalon) + jugement
- Statut : active

## C-006 — Un jalon non tracé n'est pas terminé

- Date / Origine : 2026-12-23 — initiation du cadre.
- Règle : avant de déclarer une tâche finie, vérifier les traces : notes du
  ticket (`Notes / décisions`), `STATUS.md`, `CHANGELOG.md` si changement
  notable, PRD/étude si décision, `brain/` si connaissance durable, commit
  atomique référencé. Un run terminé non commité n'est pas livré.
- Pourquoi : le travail non tracé s'évapore à la compaction ou au changement de
  session et ne peut pas être repris à froid.
- Application : checklist
- Statut : active

## C-007 — Vérification valide avant conclusion

- Date / Origine : 2026-12-23 — initiation du cadre.
- Règle : ne jamais conclure « test OK » sans avoir vérifié que le test peut
  échouer (bon environnement, état initial, mocks non complaisants). Toute
  correction de bug apporte un test de non-régression ou une preuve bornée
  reproductible. Privilégier les tests sans GPU ; les tests CUDA/lourds sont
  isolés, bornés et annoncés.
- Pourquoi : une vérification invalide produit une fausse confiance.
- Application : checklist + jugement
- Statut : active

## C-008 — Fork : PR amont propre, organisation locale hors PR

- Date / Origine : 2026-12-23 — initiation du cadre ; analyse du risque de
  pollution du dépôt amont par l'outillage local.
- Règle : l'organisation (`AGENTS.md`, `CONVENTIONS.md`, `GLOSSARY.md`,
  `STATUS.md`, `BACKLOG.md`, `CHANGELOG.md`, `brain/`, `docs/PROCESS.md`,
  `docs/prds|process|etudes|templates/`, `.agents/`, `.agent-workflow-kit/`,
  `_pending/`, `scripts/git-hooks/`) et la config locale (`pyproject.toml`,
  `uv.lock`, `.python-version`, pins `requirements.txt` non justifiés, `main.py`)
  vivent sur la branche locale `main` du fork, **jamais** dans une branche PR.
  Toute PR amont part de `upstream/main` dans le worktree dédié
  `/home/franck/Dev/SpaghUI-upstream`, contient uniquement code/tests/docs
  upstream-compatibles (style de l'auteur, pas de `[PRD/TICKET]` dans les
  commits), et passe le garde-fou
  `python3 .agents/skills/upstream-pr/scripts/pr_workflow.py check`.
  `upstream` est en lecture seule : jamais de push.
- Pourquoi : l'auteur doit recevoir une PR minimale, testable et réversible ;
  un fichier d'organisation dans le diff est du bruit voire un motif de refus.
- Application : gate (`pr_workflow.py check` + garde-fou de chemins avant push) +
  checklist (relecture de `git diff --name-only upstream/main...HEAD`)
- Statut : active

## C-009 — Dépendances : fork et amont ne se contaminent pas

- Date / Origine : 2026-12-23 — initiation du cadre ; `uv add` a généré
  `pyproject.toml`/`uv.lock` et `requirements.txt` a dû être re-pinné pour rester
  compatible avec `scripts/update_dependencies.py`.
- Règle : côté fork, `uv sync`/`uv add` fait foi et `requirements.txt` garde des
  pins exacts alignés (`torch==2.16.0`, `torchvision==0.29.2`, index cu132) sous
  peine de casser les scripts amont ; côté PR amont, ne pas embarquer
  `pyproject.toml`/`uv.lock`/`.python-version` ni de changement de pins sans
  nécessité liée à la PR (le mentionner dans la description). Une dépendance
  ajoutée localement passe toujours par `uv add` + `uv lock`.
- Pourquoi : deux sources de vérité non alignées cassent la reproductibilité ;
  l'amont n'utilise pas `uv` et une PR ne doit pas imposer l'outillage du fork.
- Application : gate (lint du dépôt/PR) + checklist
- Statut : active

---

## Règles retirées / migrées

- Aucune pour l'instant.
