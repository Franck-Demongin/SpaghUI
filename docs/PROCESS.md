# PROCESS — Cadre de travail déterministe pour projets pilotés par un agent

> Document **agnostique d'un projet**. Il décrit le processus, les artefacts,
> les protocoles et les critères d'adaptation. Les valeurs propres à un projet
> (stack, commandes, interdits, périmètre) vivent dans ses fichiers `AGENTS.md`,
> `CONVENTIONS.md` et `GLOSSARY.md`.
>
> Cible : un agent de code (LLM) et un humain capables, à partir du seul dépôt,
> de savoir où en est le projet, ce qui est décidé, ce qui est appris, ce qui est
> prévu, et de continuer le travail sans dépendre de l'historique de conversation.

---

## 0. Objectif et invariants

**Déterminisme de pilotage** : à tout instant, un agent « à froid » (nouvelle
session, aucun historique) doit pouvoir reconstituer l'état exact du projet et
la prochaine action en lisant le dépôt, puis exécuter ou proposer la suite.

Invariants (à vérifier en cas de doute) :

- **I1 — Point de reprise unique et mince** : `STATUS.md` ne contient que l'état
  courant et la prochaine action (plus un court « comment reprendre ») ; jamais
  d'historique, de récit de PRD ni de tableau de chantiers (statuts →
  `docs/prds/README.md` / `docs/etudes/README.md`, historique → `git log`,
  `CHANGELOG.md`, PRD). Gate mécanique : `scripts/check_status.py`. Un jalon
  n'est pas terminé tant que `STATUS.md` est périmé.
- **I2 — Une information, un foyer** : jamais de règle dans `brain/`, de décision
  dans une note de connaissance, de connaissance dans `CONVENTIONS.md`.
- **I3 — Quatre natures séparées** :
  - *fait/connaissance* → `brain/` ;
  - *décision/arbitrage* → PRD ou étude en cours (ou résumé dans l'entrée du
    `BACKLOG.md` avant lancement) ;
  - *règle/leçon de code ou de process* → `CONVENTIONS.md` ;
  - *sens des mots* → `GLOSSARY.md` ;
  - *état courant* → `STATUS.md`.
- **I4 — Numérotation au lancement** : les identifiants (`PRD-NNN`, `ETUDE-NNN`,
  `TICKET-NN`) sont attribués quand l'initiative démarre, jamais à l'idéation, et
  ne sont jamais réutilisés. Le vivier `BACKLOG.md` est anonyme.
- **I5 — Un ticket = une action atomique = un commit** ; le commit référence
  `[PRD-NNN/TICKET-NN]`. Un PRD est une suite de tickets ordonnés par dépendances.
- **I6 — Gates avant mémoire** : ce qui est mécanisable est un gate exécutable
  (lint, types, tests, vérification d'index, hook, CI) ; le reste est checklist
  ou jugement écrit. **Une règle violée deux fois devient un gate ou une checklist.**
- **I7 — La connaissance s'accumule** : sources brutes immuables, notes wiki
  maintenues par l'agent, index généré, réponses substantielles re-fichées ;
  une recherche externe est toujours ingérée avant d'être citée.
- **I8 — Consentement et autonomie distincts** : un « feu vert » porte sur une
  **proposition précise** et n'autorise rien au-delà ; un impératif orphelin
  (« ok », « vas-y », « continue » sans proposition correspondante) n'est pas un
  feu vert : reconnaître, proposer en décrivant le périmètre, attendre ; un
  accord partiel ou nuancé s'arrête là où l'accord explicite s'arrête. Le mode
  « autonomie » (enchaîner seul les tickets d'un PRD **validé**) exige une
  consigne explicite le nommant ; il n'est jamais inféré d'un feu vert ni d'un
  PRD validé ; dans le doute, ne pas enchaîner ; il s'arrête au dernier ticket,
  rapporte et remet la main. Un merge vers la branche stable, un push et une PR
  exigent toujours un accord explicite.
- **I9 — Reprise à froid vérifiée** : un nouveau lecteur qui suit
  `STATUS.md` → `AGENTS.md` → `CONVENTIONS.md` → `git log` → ticket en cours
  doit pouvoir reprendre le travail sans question de clarification.
- **I10 — Diff maîtrisé** : sur un fork ou un code repris, les modifications
  restent minimales et isolées (faciliter la synchronisation amont) sauf
  décision explicite contraire.
- **I11 — Cadrage et implémentation sont deux actions distinctes** : l'agent
  propose un cadrage (étude, PRD à l'état `brouillon`, tickets `à faire`), puis
  **s'arrête et attend l'accord explicite** de l'utilisateur. Aucune branche,
  aucun code, aucun commit de ticket avant validation du cadrage/PRD (passage à
  `validé`), sauf mode autonomie explicitement accordé (I8). Un PRD `brouillon`
  est une proposition, pas un ordre d'exécution.

---

## 1. Architecture de l'information

```text
<racine>/
├── AGENTS.md                 # point d'entrée agent : stack, commandes, règles, pointeurs, interdits
├── CONVENTIONS.md            # règles C-NNN (gate | checklist | jugement)
├── GLOSSARY.md               # vocabulaire normatif (source unique du sens des mots)
├── STATUS.md                 # point de reprise unique (état courant + prochaine action)
├── BACKLOG.md                # vivier d'initiatives anonymes (PRD ou étude à lancer)
├── CHANGELOG.md              # historique des versions (Keep a Changelog)
├── brain/                    # base de connaissances (second cerveau)
│   ├── SCHEMA.md             # conventions et workflows du wiki
│   ├── INDEX.md              # catalogue généré (ne pas éditer à la main)
│   ├── LOG.md                # journal chronologique append-only
│   ├── raw/                  # sources brutes, immuables (AAAA-MM-DD-<slug>.md)
│   └── notes/                # wiki (source | entity | concept | synthesis | experience)
├── docs/
│   ├── PROCESS.md            # ce document (copie projet)
│   ├── README.md             # carte de docs/ (docs projet vs docs du produit)
│   ├── templates/            # PRD.md, TICKET.md
│   ├── etudes/               # ETUDE-NNN-<slug>/ETUDE.md + templates/ETUDE.md + README
│   ├── prds/                 # PRD-NNN-<slug>/ (produit, tech, docs) + tickets/
│   └── process/              # PRD-NNN-<slug>/ (process : méthode, outillage, harness, skills…)
├── .agents/skills/
│   ├── documentaliste/       # SKILL.md + scripts/{index,search,lint}.py + references/
│   └── relecteur/            # SKILL.md (grille de relecture, ne réécrit jamais)
├── scripts/git-hooks/        # pre-commit (gate mécanique)
└── <code source>, <tests>    # selon le projet
```

### 1.1 Rôle exact de chaque fichier

| Fichier | Contient | Ne contient jamais |
|---|---|---|
| `AGENTS.md` | identité du projet, stack, commandes de validation, règles agent, protocole de travail, interdits, carte des ressources | l'historique, le détail des règles de code (→ `CONVENTIONS.md`) |
| `CONVENTIONS.md` | règles numérotées `C-NNN` avec date/origine/pourquoi/application/statut | connaissance, vocabulaire, décisions d'initiative |
| `GLOSSARY.md` | termes canoniques, définitions, variantes à éviter, rangés par catégorie | règles, connaissance |
| `STATUS.md` | état courant (faits utiles : versions, gates, blocages), prochaine action, court « comment reprendre » | historique, récit/tableau des PRD, journal de décisions |
| `BACKLOG.md` | vivier d'idées **anonymes** + procédure de lancement + journal compact des lancements | numéros réservés, décisions détaillées |
| `CHANGELOG.md` | changements notables par version (`Added`/`Changed`/`Fixed`/`Removed`) | journal de tickets |
| `brain/SCHEMA.md` | conventions du wiki : couches, frontmatter, types, workflows, log, recherche | décisions d'initiatives |
| `brain/raw/` | sources brutes horodatées, **immuables** après dépôt | notes éditées |
| `brain/notes/` | wiki : synthèses, entités, concepts, expériences, sources résumées | décisions, règles |
| `docs/prds/` | PRD et tickets des initiatives **produit/tech/docs** | initiatives process |
| `docs/process/` | PRD et tickets des initiatives **process** (méthode, outillage, skills, brain) | initiatives produit |
| `docs/etudes/` | études exploratoires (pas de tickets, livrable = synthèse) | PRD |
| `.agents/skills/` | skills projet (SKILL.md + scripts déterministes) | code métier |
| `scripts/git-hooks/` | gates mécaniques locaux | logique métier |

---

## 2. Cycle de vie d'une initiative

```text
Idée
 └─► BACKLOG.md (anonyme, nature feat|tech|docs|process)
        │
        ├─► (option) ETUDE-NNN : creuser / arbitrer (exploratoire, sans tickets)
        │      └─► décisions dans l'étude (§5) ; PRD possible ensuite
        │
        └─► PRD-NNN (numéro attribué au lancement)
               ├─ dossier docs/prds/ ou docs/process/
               ├─ PRD.md + tickets/TICKET-NN-<slug>.md (un ticket = une action atomique)
               ├─ branche feat/<slug> (ou fix/<slug>)
               ├─ exécution ticket par ticket (gate au vert, un commit par ticket,
               │  STATUS.md à jour, notes de reprise dans le ticket)
               ├─ validation finale (critères du PRD)
               └─ merge vers la branche stable SUR ACCORD EXPLICITE, puis release éventuelle
```

### 2.1 Backlog (idéation)

Format d'entrée : titre, nature, date, 2–3 lignes (quoi, pourquoi, contexte,
suite suggérée : PRD direct ou étude préalable). Aucun numéro. Une entrée retirée
du vivier est tracée de façon compacte (tableau des lancements ou commentaire
court) — **pas de pavés d'historique**.

### 2.2 Étude (`docs/etudes/ETUDE-NNN-<slug>/ETUDE.md`)

Sert aux demandes **hors produit** ou aux sujets trop vastes/flous pour un PRD
immédiat : exploration, faisabilité, arbitrages, état de l'art. Pas de tickets.
Le livrable est le document (7 sections : Demande, Recherches, Analyse,
Proposition, Décisions, Implémentation et tests, Suites). Une étude ne doit pas
servir à *différer* une décision qu'on peut trancher maintenant. Si elle valide
une capacité produit, un PRD est lancé ensuite.

### 2.3 PRD (`docs/prds/` ou `docs/process/`)

- Un dossier par PRD : `PRD.md` + `tickets/TICKET-NN-*.md`.
- **Numérotation globale partagée** entre `docs/prds/` et `docs/process/`
  (prochain libre = max des deux arbres + 1 ; jamais réutilisé). La nature
  `process` va dans `docs/process/` ; `feat`/`tech`/`docs` dans `docs/prds/`.
- Sections du PRD : Contexte et objectif ; Périmètre (inclus/exclus) ;
  Contraintes techniques ; Backlog du PRD (propositions écartées) ; Décisions et
  points ouverts ; Plan d'attaque (tickets, dépendances, critères) ; Validation
  et clôture.
- **Toute décision prise pendant l'initiative est écrite dans le PRD** (ou à
  défaut dans l'étude en cours), pas dans une note de connaissance.
- **Gate PRD** : un PRD naît à l'état `brouillon` (tickets `à faire`). À cet
  état, c'est une **proposition** : l'agent s'arrête après sa rédaction et
  attend l'accord explicite de l'utilisateur. Aucun ticket n'est exécuté, aucune
  branche créée, aucun code écrit ni commité avant passage explicite à `validé`
  (champ « Validé par l'utilisateur le » renseigné), sauf mode autonomie
  explicitement accordé (I8).

### 2.4 Ticket (`TICKET-NN-<slug>.md`)

**Prérequis** : ne pas exécuter un ticket (statut `en cours`, branche, code,
commit) avant que son PRD soit passé à `validé` par accord explicite de
l'utilisateur, sauf mode autonomie explicitement accordé (I8/I11). Statut
initial : `à faire`.

Atomicité : une phrase d'objectif vérifiable, périmètre inclus/exclus, critères
d'acceptation cochables, plan d'attaque si la tâche est non triviale, et une
section **« Notes / décisions »** qui sert de journal de reprise à froid (choix
techniques, arbitrages, ce qui reste à faire en cas d'interruption). Statuts :
`à faire | en cours | validé | mergé`. Un ticket validé = un commit référencé
`[PRD-NNN/TICKET-NN]`.

### 2.5 Clôture et release

- Le PRD passe `terminé` quand tous les tickets sont validés et les critères
  généraux vérifiés ; `CHANGELOG.md` reçoit l'entrée correspondante.
- **Merge sur la branche stable uniquement sur accord explicite** (voir §4).
- Versionnage sémantique si le projet est versionné ; tags annotés sur la
  branche stable ; la source de version est unique (ex. `pyproject.toml`).

---

## 3. Protocole de l'agent (mode opératoire)

### 3.1 Reprise à froid (début de session)

1. Lire `AGENTS.md` (règles agent, commandes, interdits).
2. Lire `STATUS.md` (état courant + prochaine action) puis `BACKLOG.md` si besoin.
3. Lire `CONVENTIONS.md` **avant toute modification de code** et `GLOSSARY.md`
   en cas de doute de vocabulaire.
4. Pour toute question de connaissance : consulter `brain/INDEX.md` puis les
   notes (skill `documentaliste`) **avant** d'aller sur le web.
5. Lire `git status` et `git log --oneline -10` (ou équivalent).
6. Si un ticket est en cours, lire sa section « Notes / décisions ».
7. Résumer en une phrase l'état et la prochaine action ; ne pas coder hors du
   périmètre consenti.

### 3.2 Boucle d'exécution d'un ticket

**Précondition bloquante** : le PRD parent est `validé` (accord explicite de
l'utilisateur, champ de validation renseigné) — ou un mode autonomie explicite a
été accordé (I8). PRD `brouillon`/`en attente de validation` → **ne rien coder,
ne pas créer de branche, ne rien commiter** : proposer le cadrage et attendre.

1. **Comprendre** : relire le ticket, la convention applicable, les patrons
   existants du module touché (vision globale avant fix local).
2. **Vérifier la forme réelle** : API, sorties, logs, fichiers — ne jamais
   supposer une forme non observée (cf. C-001).
3. **Tâche non triviale** : reformuler problème + contraintes, collecter les
   faits, énumérer les options, proposer un plan et le consigner dans le ticket
   avant d'écrire du code ; concevoir la vérification dès le départ.
4. **Implémenter** dans le périmètre du ticket (pas d'extension par inférence).
5. **Vérifier** : gates mécaniques du projet au vert + critères d'acceptation +
   test de non-régression ou preuve bornée. En cas d'échec : analyser la cause
   avant d'empiler des essais.
6. **Tracer** : mettre à jour les notes du ticket (si interruption possible),
   la connaissance utile (`brain/` via le skill documentaire), `STATUS.md`,
   `CHANGELOG.md` si changement notable, le PRD si décision.
7. **Commiter** un seul changement atomique : `type(scope): résumé [PRD-NNN/TICKET-NN]`.
8. **Clore** le ticket (statut validé) et mettre à jour `STATUS.md`.

### 3.3 Feu vert, autonomie, escalation

- **Feu vert** : acquiescement clair portant sur une **proposition précise** ;
  son périmètre est exactement celui de la proposition consentie. Un impératif
  **orphelin** (« continue », « ok », « bien », « vas-y » ou une demande de
  cadrage sans proposition préalable) n'est pas un feu vert : reconnaître,
  **proposer en décrivant le périmètre (quoi, fichiers, vérification, suite)**, et
  attendre. Si l'acquiescement **conditionne, nuance, ou ne couvre qu'une partie**
  de la proposition, le feu vert s'arrête là où l'accord explicite s'arrête.
- **Cadrage ≠ implémentation** (I11) : proposer le cadrage (étude, PRD
  `brouillon`, tickets `à faire`) est une action ; créer une branche, écrire du
  code, tester/commiter un ticket en est une autre, qui exige la validation
  explicite du cadrage/PRD. Ne **jamais** passer de l'un à l'autre dans le même
  tour sans accord explicite.
- **Mode autonomie** : enchaîner seul les tickets d'un PRD **validé**, sans point
  d'étape intermédiaire. Déclenché **uniquement** par une consigne explicite
  nommant le mode ou l'enchaînement (« travaille en autonomie », « enchaîne les
  tickets et rapporte à la fin », « mode autonome activé ») ; jamais inféré d'un
  feu vert sur la tâche ni d'un PRD validé. Un acquiescement générique (« vas-y »,
  « ok, c'est bon pour moi », « proposition acceptée ») ne le déclenche **pas** :
  à défaut de consigne claire, demander des précisions et attendre. **Dans le
  doute, ne pas enchaîner.** Une fois accordé : dépendances respectées, gates au
  vert par ticket, un commit par ticket, `STATUS.md` à jour ; arrêt à la
  consommation du **dernier ticket**, rapport des modifications et **remise de la
  main** pour validation finale.
- **Merge / push / PR** vers la branche stable ou le dépôt distant : **toujours**
  accord explicite, même PRD complet et tickets validés. L'agent prépare, teste,
  vérifie et propose.
- **Conditions d'arrêt du mode autonome** (escalade événementielle, pas de
  checkpoint comptable) : l'agent s'arrête et demande si (a) un changement de
  comportement devient nécessaire, même minime ; (b) un test échoue pour une
  raison non mécanique ou l'oracle doit changer au-delà d'une redirection
  mécanique de cible ; (c) le périmètre grossit hors PRD ; (d) un jugement hors
  règles pré-agréées est requis.
- **Livraison** : l'agent écrit le code **et le valide lui-même** (gates
  mécaniques, tests, smoke) — après accord seulement — avant de rendre la main.
  L'humain garde : décisions de périmètre, config moteur, benchmarks de référence,
  validation réelle.

### 3.4 Rédaction des artefacts

- **PRD/étude/ticket** : partir des templates (`docs/templates/`), remplir toutes
  les sections, pas de section vide sans justification.
- **Toute idée nouvelle** hors périmètre du ticket : ne pas l'implémenter ;
  l'inscrire dans le `BACKLOG.md` (anonyme) ou dans le « Backlog » du PRD.
- **Toute décision** : dans le PRD/étude, numérotée et datée.
- **Commit** : Conventional Commits (`feat`, `fix`, `docs`, `refactor`, `test`,
  `chore`, `style`) + référence `[PRD-NNN/TICKET-NN]` quand applicable.
- **Branches** : branche stable `main`, intégration éventuelle `dev`,
  travail `feat/<slug>` ou `fix/<slug>` ; supprimer la branche après merge.

---

## 4. Base de connaissances (`brain/`)

Pattern « wiki persistant » (trois couches) :

| Couche | Emplacement | Propriété | Règle |
|---|---|---|---|
| Sources brutes | `brain/raw/` | **immuable** | jamais modifiées après dépôt ; source de vérité |
| Wiki | `brain/notes/` | agent | l'humain lit, l'agent écrit et maintient |
| Schéma | `brain/SCHEMA.md` | co-édité | conventions et workflows |

Fichiers dérivés : `INDEX.md` (généré, ne pas éditer), `LOG.md`
(append-only, entrées `## [AAAA-MM-JJ] <op> | <titre>`, op ∈
{ingest, query, lint, revise, init}).

Types de notes (frontmatter obligatoire : `type`, `title`, `summary`, `tags`,
`created`, `updated`, `sources`) : `source`, `entity`, `concept`, `synthesis`,
`experience`. Résumé ≤ 120 caractères ; tags kebab-case ; noms de fichiers
kebab-case ; liens relatifs.

Workflows :

- **ingest** : archiver la source dans `raw/` (immuable) → lire → créer/mettre
  à jour pages `source` et `entity`/`concept` (signaler les contradictions sans
  écraser) → régénérer `INDEX.md` → entrée `LOG.md` → handoff `relecteur`
  (auteur ≠ juge) → appliquer les corrections, entrée `revise`, relancer lint →
  commit.
- **query** : priorité stricte `INDEX.md` → `notes/` → `raw/` → web (en dernier
  recours, puis ingérer toute recherche web). Réponse substantielle → page
  `synthesis` + entrée `query`. Jamais de réponse « de mémoire » quand la base
  contient la réponse.
- **lint** : script mécanique (frontmatter, liens, orphelins, index, log,
  périmées, doublons, tags, sources) + constats de jugement (contradictions,
  concepts cités sans page). Le lint est un **gate pré-commit** quand `brain/`
  est modifié.
- **relecteur** : grille de 7 critères (périmètre, anti-fragmentation,
  contradictions, intégration, utilité, fidélité du summary, traçabilité),
  sortie binaire positif/bloquant, **ne réécrit jamais** une note. Un seul
  passage par run ; les corrections sont tracées par `revise`.

Scripts de référence (stdlib uniquement) :
`.agents/skills/documentaliste/scripts/{index,search,lint}.py`.
La recherche est volontairement simple (mots-clés, score, `--raw`) ; une
vectorisation ne se justifie que si le grep montre ses limites.

---

## 5. Conventions (`CONVENTIONS.md`)

Chaque entrée suit ce format :

```text
## C-NNN — Titre
- Date / Origine : AAAA-MM-DD — <ticket/commit/incident d'où vient la règle>
- Règle : <énoncé court et impératif>
- Pourquoi : <panne ou réussite observée, factuelle>
- Application : gate | checklist | jugement
- Statut : active | migrée vers <gate/checklist> | dépréciée
```

- `gate` : mécanisable (lint, types, tests, hook, CI) — la mémoire devient inutile.
- `checklist` : critère de revue ajouté aux tickets concernés.
- `jugement` : conscience de l'agent, relue à chaque tâche de code.

Règles d'hygiène :

- **Peu de règles au départ** (5 à 8) ; une règle sans incident d'origine n'a pas
  sa place. Ne pas transformer le fichier en roman.
- **Une règle violée deux fois** devient un gate ou une checklist — ou est
  supprimée si elle n'est pas applicable.
- Une règle dépréciée n'est pas effacée : statut `dépréciée` + raison.
- Ne pas dupliquer les règles dans `AGENTS.md` : y mettre un pointeur.
- Les règles d'un autre projet (ex. règles UI d'un CLI) ne sont **jamais**
  copiées sans vérifier leur pertinence.

---

## 6. Qualité et gates

Hiérarchie des vérifications :

1. **Gates mécaniques** (obligatoires, exécutables par l'agent et en CI) :
   formateur/lint, typage si en place, tests unitaires, test d'import/smoke,
   `brain` index + lint, gate pré-commit (`scripts/git-hooks/pre-commit` installé
   via `git config core.hooksPath scripts/git-hooks`).
2. **Checklists** (critères d'acceptation des tickets + grille de relecture).
3. **Jugement** (conventions `jugement`, revue humaine ciblée).

Principes :

- **Exécution par ticket** : un set de tests ciblé couvre le périmètre modifié
  (commandes exactes dans le ticket) ; la batterie complète est passée au
  ticket de finalisation du PRD et dès qu'un contrat partagé change — voir
  `docs/prds/README.md`.
- **Un test qui ne peut pas échouer ne prouve rien** : vérifier que la
  méthodologie de test est valide avant de conclure (signaux, environnement,
  mocks, état initial).
- **Tester sans les ressources rares** (GPU, serveur, réseau) quand c'est
  possible ; isoler les tests lourds, les borner, et les annoncer.
- **Un échec de gate bloque le commit** ; le contournement (`--no-verify`) est
  un dérapage assumé, justifié dans la note de reprise.
- **Toute correction de bug** apporte un test de non-régression ou une preuve
  bornée reproductible.
- **CI** (si le dépôt en dispose) : au minimum les gates mécaniques sur la
  branche de travail ; les workflows de release sont séparés.

---

## 7. Hygiène, versioning, fork

- `.gitignore` doit couvrir : environnements virtuels, caches, secrets (`.env`),
  poids de modèles et données volumineuses (`models/`, `*.safetensors`, etc.),
  artefacts de build. **Jamais de secret ni de poids dans l'historique.**
- `CHANGELOG.md` : Keep a Changelog + SemVer (si le projet est versionné) ; une
  entrée par release, `[Unreleased]` vidé à chaque tag.
- **Branches** : `main` stable taguée ; `dev` optionnelle ; `feat/*`, `fix/*`
  supprimées après merge.
- **Fork / dépôt repris** :
  - ajouter un remote `upstream` et documenter la procédure de synchronisation
    (jamais de rebase destructif sur la branche stable sans accord) ;
  - si le fork utilise un worktree PR + une branche locale d'intégration
    (ex. `main` du workspace principal) : après chaque commit de la branche de
    travail, intégrer dans la branche locale d'intégration dès gates vertes via
    `merge --no-ff` local **sans push** ; conflit → `merge --abort` et demander ;
    ne jamais réécrire (amend/rebase) une branche déjà intégrée ; push/PR/merge
    amont restent sur accord explicite ;
  - préférer des modules dédiés et des diffs minimaux sur le code amont ;
  - identifier les mécanismes d'auto-update / manifestes / release du dépôt
    amont et empêcher qu'ils écrasent les modifications du fork ;
  - documenter les divergences volontaires dans un doc dédié (ex.
    `docs/FORK.md`) et les référencer dans `AGENTS.md`.

---

## 8. Amorçage (bootstrap) d'un nouveau projet

Procédure détaillée : [`BOOTSTRAP.md`](BOOTSTRAP.md). Résumé :

1. **Décisions de départ** (humain + agent) : nom, stack, commandes de
   validation, langue des docs, emplacement des tests, périmètre/interdits,
   fork ou non, gates retenus, niveau de cérémonie.
2. **Socle de pilotage** : `AGENTS.md`, `CONVENTIONS.md` (seed 5–8 règles),
   `GLOSSARY.md`, `STATUS.md`, `BACKLOG.md`, `CHANGELOG.md`, templates PRD /
   TICKET / ETUDE, README des arbres `docs/`.
3. **Base de connaissances** : `brain/` (SCHEMA, INDEX, LOG, raw/, notes/),
   skills `documentaliste` (avec scripts + références) et `relecteur`.
4. **Gates** : hook pre-commit brain, script de validation, tests des outils
   d'outillage (au moins un test qui vérifie que le lint échoue sur une note
   invalide et passe sur une note valide).
5. **Ingestion initiale** : déposer dans `brain/raw/` les faits marquants de la
   phase d'analyse (architecture, décisions de cadrage, pièges connus) et créer
   les 4 à 8 premières notes. Mieux vaut peu de notes justes que zéro.
6. **Vérification de reprise à froid** : un lecteur sans contexte lit
   `STATUS.md`, `AGENTS.md`, `CONVENTIONS.md` et le ticket en cours, et doit
   pouvoir continuer (prompt `prompts/reprise.md`).
7. **Premier chantier** : inscrire 3 à 10 idées au `BACKLOG.md`, choisir la
   première action (étude ou PRD), créer le dossier depuis les templates.
8. **Commit** de l'amorçage séparé du code métier.

---

## 9. Matrice d'adaptation par type de projet

| Sujet | Questions à trancher | Impact |
|---|---|---|
| Stack & commandes | langage, gestionnaire de paquets, commande de test, de lint, de type, de lancement | `AGENTS.md` §Stack/Commandes ; gates |
| Tests | framework, emplacement, tests lourds/GPU/réseau, données factices | `AGENTS.md`, `CONVENTIONS.md`, CI |
| Langue | langue des docs de pilotage vs docs produit existantes | templates conservés dans la langue choisie ; ne pas traduire le code repris |
| Cérémonie | solo / petite équipe / fork ; études nécessaires ? | nombre de règles initiales, arbres `docs/prds` et `docs/process` |
| Dépôt repris / fork | remote `upstream`, updates intégrés, manifestes, licence | `AGENTS.md` §Fork, `docs/FORK.md`, diffs minimaux |
| Secrets & gros fichiers | `.env`, clés, poids, données, logs | `.gitignore`, interdits `AGENTS.md` |
| Releases | versionné ? SemVer ? tags annotés ? | `CHANGELOG.md`, `VERSION`/`pyproject.toml`, CI |
| Outils agent | harness, découverte des skills (`.agents/skills/`), hooks disponibles | chemins des skills, scripts, hook |

---

## 10. Anti-patterns et défauts à corriger

- **STATUS obèse** : récit détaillé des PRD fusionné dans `STATUS.md` → il cesse
  d'être lisible à froid. Interdit par C-005 ; gate `scripts/check_status.py`
  (≤ 150 lignes, sections état courant/prochaine action/comment reprendre
  seulement, pas de tableau) ; le détail vit dans les PRD, `CHANGELOG.md`,
  `git log`, et les statuts dans `docs/prds/README.md`.
- **Backlog pollué** : gros commentaires d'historique des entrées lancées →
  préférer un tableau compact des lancements.
- **Dérive documentaire** : chemins de scripts ou de fichiers cités dans les
  skills/docs qui ne correspondent plus à la réalité → vérifier les liens et
  ajouter un lint si possible.
- **Duplication de règles** entre `AGENTS.md`, `CONVENTIONS.md` et les PRD →
  pointeurs d'un seul côté.
- **Décisions dans le brain** : rendre le wiki décisionnel le périme à chaque
  initiative → déplacer les arbitrages dans le PRD.
- **Cérémonie excessive** : plus de règles à maintenir que de code → se limiter
  aux incidents vécus ; supprimer/déprécier ce qui n'est pas appliqué.
- **Branches zombies** : branches fusionnées conservées indéfiniment →
  supprimer après merge.
- **Journal de session non matérialisé** : un design discuté mais pas écrit
  disparaît à la compaction → l'écrire immédiatement dans le ticket, le PRD ou
  `_pending/` (tracé par le backlog).
- **Réponse de mémoire** : l'agent répond sans consulter le brain alors que la
  connaissance y est → priorité stricte du workflow query.
- **Cadrage → implémentation dans le même tour** : l'agent rédige un PRD/tickets
  et enchaîne branche, code et commits sans validation de l'utilisateur → le PRD
  doit naître `brouillon`, l'agent s'arrêter et attendre un accord explicite
  (I11, C-003).
- **PRD créé directement `en cours`** : contourne le gate de validation → un PRD
  reste `brouillon` (tickets `à faire`) jusqu'à l'accord explicite de
  l'utilisateur.
- **Vérification non valide** : conclure « test OK » avec un test qui ne peut pas
  échouer (mocks trop larges, mauvais environnement, signaux non isolés) →
  concevoir la validité de la mesure avant d'exécuter.

---

## 11. Vérification de conformité (audit rapide)

À dérouler par l'agent ou l'humain, périodiquement :

- [ ] `scripts/check_status.py` vert : `STATUS.md` ≤ 150 lignes, daté, sections
      état courant + prochaine action + comment reprendre uniquement, sans
      historique ni tableau, et reflète les commits récents.
- [ ] `AGENTS.md` pointe vers les autres artefacts sans dupliquer les règles.
- [ ] Chaque règle `CONVENTIONS.md` a date, origine, pourquoi, mode ; aucune
      règle violée deux fois n'est restée au stade « jugement ».
- [ ] `BACKLOG.md` : entrées anonymes, format respecté, aucun PRD lancé encore
      présent.
- [ ] Chaque PRD lancé a un dossier, ses tickets, ses décisions dans § décisions,
      et un état à jour ; aucun ticket « en cours » oublié.
- [ ] **Gate PRD** : chaque PRD `validé`/`en cours` porte une date de validation
      explicite de l'utilisateur ; aucun ticket n'a été exécuté (branche, code,
      commit) avant cette validation ; aucun PRD `brouillon` n'a de ticket
      `en cours`/`validé`.
- [ ] `brain/` : `index.py --check` vert, `lint.py` vert (0 erreur), `LOG.md`
      parsable, aucune note orpheline, contradictions signalées.
- [ ] Hook pré-commit installé (`git config core.hooksPath`), gates du projet au vert.
- [ ] Aucun secret, poids ou fichier volumineux suivi par git.
- [ ] Reprise à froid : un lecteur qui ne connaît pas le projet peut énoncer
      l'état courant et la prochaine action à partir des seuls fichiers.
- [ ] Branches fusionnées supprimées, `CHANGELOG.md` à jour.

---

## 12. Glossaire du cadre

- **Feu vert** — accord explicite portant sur une proposition précise ; son
  périmètre est exactement celui consenti. Un impératif orphelin n'est pas un
  feu vert : reconnaître, proposer en décrivant le périmètre, attendre.
- **Cadrage** — proposition de périmètre/plan (étude, PRD `brouillon`, tickets
  `à faire`). Action distincte de l'implémentation ; l'agent s'arrête après le
  cadrage et attend l'accord explicite.
- **Gate PRD** — point d'arrêt obligatoire entre `brouillon` et l'exécution : le
  PRD doit être passé à `validé` par accord explicite de l'utilisateur avant
  toute branche, tout code et tout commit de ticket.
- **Mode autonomie** — enchaînement des tickets d'un PRD sans point d'étape,
  déclenché uniquement par une consigne explicite le nommant.
- **PRD** — spécification d'une initiative (périmètre, décisions, tickets).
- **Ticket** — action atomique d'un PRD, un commit.
- **Étude** — document d'exploration/arbitrage sans tickets.
- **Jalon** — étape notable (ticket validé, PRD mergé, release, décision
  codifiée, étude close) imposant la mise à jour de `STATUS.md`.
- **Gate** — vérification mécanique bloquante.
- **Checklist** — critère de revue humain/agent ajouté aux tickets concernés.
- **Jugement** — règle de conscience relue à chaque tâche.
- **Brain** — base de connaissances du projet (wiki persistant).
- **Ingest / query / lint / revise** — opérations du brain.
- **Relecteur** — skill de jugement qui relit sans réécrire (séparation auteur/juge).
- **Reprise à froid** — reprendre le travail à partir du seul dépôt, sans
  historique de conversation.
