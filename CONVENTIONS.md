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

## C-002 — Tâche non triviale ou initiative : analyse, plan validé, puis code

- Date / Origine : 2026-12-23 — initiation du cadre ; précisé après l'incident
  PRD-001 (implémentation lancée sans validation du cadrage).
- Règle : face à toute tâche non triviale (sémantique système, format, UI,
  architecture) ou à toute initiative (PRD, étude, branche, PR), enchaîner :
  (1) reformuler problème + contraintes ; (2) collecter les faits (code, docs
  internes, brain, web) ; (3) énumérer les options avec bénéfices/risques ;
  (4) proposer un cadrage/plan détaillé (périmètre, fichiers, vérification) et le
  faire valider **avant** d'écrire du code, créer une branche ou commiter ;
  (5) concevoir la vérification dès le départ. Après un échec de vérification :
  s'arrêter, analyser la cause, choisir — jamais empiler des essais succédanés.
- Articulation avec le mode autonome (C-003) : en mode autonome, la validation
  du plan est portée par le PRD et les tickets validés (section « Plan
  d'attaque » du ticket) ; si un ticket ardu se présente sans plan validé en son
  sein, s'arrêter et demander.
- Pourquoi : coder d'abord ou enchaîner cadrage → code sans validation transforme
  un problème en série de fausses pistes et prive l'utilisateur de sa revue.
- Application : jugement
- Statut : active

## C-003 — Une requête, une action ; feu vert à périmètre déterminé (mode autonome sur consigne explicite)

- Date / Origine : 2026-12-13 (principe repris de PolyStrata) — 2026-12-23
  initiation du cadre SpaghUI ; **incident PRD-001** : l'agent a enchaîné
  cadrage, création PRD/tickets, branche, implémentation et commits sans
  validation du cadrage.
- Règle : l'agent agit dans le périmètre autorisé et **ne l'étend jamais par
  inférence**. Quatre notions distinctes, à ne pas confondre :
  1. **Feu vert** — acquiescement clair portant sur une **proposition précise** ;
     son périmètre est exactement celui de la proposition consentie. Un impératif
     **orphelin** (« continue », « ok », « bien », « vas-y » ou une demande de
     cadrage sans proposition préalable) n'est pas un feu vert : reconnaître,
     **proposer en décrivant le périmètre (quoi, fichiers, vérification, suite)**,
     attendre. Si l'acquiescement **conditionne, nuance, ou ne couvre qu'une
     partie** de la proposition, le feu vert s'arrête là où l'accord explicite
     s'arrête.
  2. **Cadrage ≠ implémentation** — le cadrage (étude, PRD, tickets, périmètre,
     plan) et l'exécution (branche, code, tests, commits) sont **deux actions
     distinctes**. L'agent propose le cadrage (dans la réponse ou un PRD à l'état
     `brouillon`, tickets `à faire`) puis **s'arrête et attend l'accord explicite
     de l'utilisateur**. Il ne crée **aucune** branche, n'écrit aucun code et ne
     commite aucun ticket avant validation explicite du cadrage/PRD (passage à
     `validé`, champ « Validé par l'utilisateur le » renseigné). Un PRD à l'état
     `brouillon` est une proposition, pas un ordre d'exécution.
  3. **Mode autonomie** — enchaîner seul les tickets d'un PRD **validé**, sans
     point d'étape intermédiaire. Mode **distinct**, déclenché **uniquement** par
     une consigne explicite nommant le mode ou l'enchaînement (« travaille en
     autonomie », « enchaîne les tickets et rapporte à la fin », « mode autonome
     activé ») ; il n'est **jamais inféré** d'un feu vert sur la tâche ni d'un PRD
     validé. Un acquiescement générique (« vas-y », « ok, c'est bon pour moi »,
     « proposition acceptée ») ne le déclenche **pas** : à défaut de consigne
     claire, demander des précisions et attendre. **Dans le doute, ne pas
     enchaîner.** Une fois accordé : dépendances respectées, gates au vert par
     ticket, un commit par ticket, `STATUS.md` à jour ; arrêt à la consommation du
     **dernier ticket**, rapport des modifications et **remise de la main** pour
     validation finale.
  4. **Merge / push / PR** — le merge d'une branche de travail du fork
     (`feat/*`/`fix/*`) dans la branche locale `main` suit **C-010** (intégration
     locale automatique et obligatoire après commit, sans push). En revanche,
     merge vers la branche stable **amont**, `git push` et PR GitHub :
     **toujours** l'accord explicite de l'utilisateur, quel que soit le mode,
     même PRD complet et tickets validés. L'agent prépare, teste, vérifie et
     propose.
- Conditions d'arrêt du mode autonome : l'agent s'arrête et demande si (a) un
  changement de comportement devient nécessaire, même minime ; (b) un test échoue
  pour une raison non mécanique ou l'oracle doit changer au-delà d'une
  redirection mécanique de cible ; (c) le périmètre grossit hors PRD ; (d) un
  jugement hors règles pré-agréées est requis. Escalade **événementielle**, pas
  comptable.
- Pourquoi : un ticket non sollicité brouille la revue et casse la garantie
  « un ticket = un commit = une action validée » ; passer d'un cadrage à une
  solution implémentée et commitée sans feu vert prive l'utilisateur de la
  décision de périmètre.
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

- Date / Origine : 2026-12-23 — initiation du cadre ; **révisé 2027-01-02**
  après dérive constatée : `STATUS.md` à 278 lignes, historique des PRD fusionné
  par accumulation de blocs « Prochaine action », tableau des chantiers
  recopiant `docs/prds/README.md`.
- Règle : `STATUS.md` est mis à jour **avant de clore tout jalon** (ticket
  validé, PRD mergé, release, décision codifiée, étude close). Il ne contient
  **que** : un en-tête daté, **l'état courant** (faits utiles : dépôt/version,
  environnement, gates, points bloquants) et **la prochaine action** (ou
  « aucune »), plus un court « comment reprendre ». **Interdits** : historique,
  récit de PRD/tickets, listes de commits, tableau de chantiers ou de statuts
  PRD/études (→ `docs/prds/README.md`, `docs/etudes/README.md`), journal de
  décisions (→ PRD/études, `git log`, `CHANGELOG.md`). Cible ~40-60 lignes,
  plafond dur **150 lignes**.
- Pourquoi : un point de reprise périmé, obèse ou mélangé à l'historique égare
  la reprise à froid et perd sa fonction de synthèse immédiate.
- Application : gate (`scripts/check_status.py` + hook pré-commit si
  `STATUS.md` est stagé) + checklist (à chaque jalon) + jugement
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

## C-010 — Fork : intégration locale automatique dans `main` après chaque commit de travail

- Date / Origine : 2026-12-23 — demande utilisateur après PRD-001 : le workspace
  principal sert au dev/test (serveur) et doit rester synchronisé avec la
  branche de travail du worktree PR.
- Règle : dans ce fork, toute branche de travail `feat/*` ou `fix/*` développée
  dans le worktree PR est **intégrée dans la branche locale `main` du workspace
  principal après chaque commit** (au plus tard après chaque ticket validé), dès
  que les gates sont vertes et que `main` est propre : `merge --no-ff` local via
  `pr_workflow.py sync-main`, **sans push**. Si le merge produit un conflit :
  `git merge --abort`, ne rien forcer, s'arrêter et demander. Ne **jamais**
  réécrire (amend/rebase) une branche déjà intégrée dans `main` : les retours ou
  évolutions passent par de nouveaux commits, intégrés de la même façon.
  `git push`, PR GitHub et merge de la PR amont restent soumis à accord explicite
  (C-003). Après merge de la PR en amont : `git fetch upstream` +
  `git merge upstream/main` sur `main`, puis cleanup du worktree/branche.
- Pourquoi : le serveur de dev tourne depuis `main` ; sans intégration, les
  modifications restent invisibles dans le workspace principal et les deux
  arbres divergent. Le worktree reste ainsi dédié à la PR et `main` est
  l'intégration locale testable en continu.
- Application : gate (`pr_workflow.py sync-main`, qui exécute `check` puis le
  merge local) + checklist (après chaque commit de branche de travail, vérifier
  que `main` contient le commit).
- Statut : active

## C-011 — Workflows amont intacts ; workflows personnels dans `workflow/Local/`

- Date / Origine : 2026-12-26 — sauvegardes d'app dans
  `workflow/FIBO2/FIBO 2.0 - Dev - Edit.json` et `Text to Image.json` (hash
  d'asset local, chemin absolu machine, prompt de test) risquant conflit/perte
  à la prochaine synchro amont.
- Règle : ne **jamais modifier** les fichiers de workflow suivis de l'amont
  (`workflow/<dossier amont>/*.json`). Tout workflow personnalisé du fork vit
  dans `workflow/Local/<dossier>/`, suivi sur `main` fork uniquement, avec un nom
  distinct des fichiers amont ; y utiliser des chemins de modèles relatifs
  (`flux2_ae.safetensors`, résolus via `data/model_paths.json`) et non des
  chemins absolus machine. Les assets `data/assets/` restent ignorés : un
  workflow `nexLoader` qui référence un hash d'asset n'est portable que sur la
  machine qui possède ce store (`source: "demo"` pour un exemple partageable).
  En cas de modif accidentelle d'un workflow amont : copier vers
  `workflow/Local/`, puis `git restore` le fichier amont avant commit.
- Pourquoi : `git merge upstream/main` ne touche jamais des fichiers absents de
  l'amont ; les workflows perso survivent aux mises à jour sans conflit.
- Application : jugement + checklist (`git status` avant synchro amont : aucun
  fichier `workflow/` amont modifié).
- Statut : active

---

## Règles retirées / migrées

- Aucune pour l'instant.
