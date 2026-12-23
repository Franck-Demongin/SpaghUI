# AGENTS.md — {{PROJECT_NAME}}

<!-- ADAPTER : décrire le projet en 2-3 lignes (ce qu'il fait, ce qu'il n'est pas). -->
Projet <...>.

## Stack

<!-- ADAPTER : langage, version, gestionnaire de dépendances, cibles. -->
- Langage / version :
- Gestionnaire d'environnement :
- Lancement :
- Plateformes / contraintes matérielles :

## Commandes utiles

<!-- ADAPTER : commandes réellement vérifiées dans ce dépôt. -->
| But | Commande |
|---|---|
| Installer / synchroniser | |
| Lancer | |
| Tests | |
| Lint | |
| Format | |
| Typage | |
| Vérification d'installation / smoke | |

## Règles de code

<!-- ADAPTER : uniquement les règles propres au code de ce projet.
     Les règles générales de travail vivent dans CONVENTIONS.md. -->
- Style et largeur de ligne :
- Typage :
- Docstrings / commentaires :
- Tests (framework, emplacement, un fichier par module, tests sans ressources rares) :
- Pas de code mort, pas de TODO non daté.
- Chaque changement : gates au vert (voir « Qualité ») avant livraison.

## Qualité et gates

- Gates mécaniques : <!-- ADAPTER : lint, format, types, tests, smoke, lint brain -->
- Gate pré-commit : `scripts/git-hooks/pre-commit` (installer une fois :
  `git config core.hooksPath scripts/git-hooks`) — vérifie `brain/` quand il est
  modifié.
- Le contournement (`git commit --no-verify`) est un dérapage assumé, justifié
  dans la note de reprise.

## Politique de versioning et de git

<!-- ADAPTER : SemVer ou autre, branches réelles, tags, source de version. -->
- Versionnage : `MAJOR.MINOR.PATCH` (source unique : <!-- ADAPTER -->).
- Branches : `main` (stable, taguée), `dev` (intégration, optionnelle),
  `feat/<slug>`, `fix/<slug>` ; supprimer la branche après merge.
- Commits : [Conventional Commits](https://www.conventionalcommits.org/)
  (`feat:`, `fix:`, `docs:`, `test:`, `chore:`…) ; référencer
  `[PRD-NNN/TICKET-NN]` quand un ticket est concerné.
- `CHANGELOG.md` tenu à jour (Keep a Changelog).
- Un merge vers `main` exige un accord explicite (voir `CONVENTIONS.md`).

## Fichiers ressources

- `docs/PROCESS.md` — méthode de travail complète (artefacts, cycle de vie, protocoles).
- `CONVENTIONS.md` — règles et leçons de code/process (`C-NNN`, modes gate/checklist/jugement). **À lire avant toute modification de code.**
- `GLOSSARY.md` — vocabulaire normatif du projet (source unique du sens des mots).
- `STATUS.md` — **point de reprise unique** : état courant + prochaine action.
- `BACKLOG.md` — vivier d'initiatives **anonymes** (PRD ou étude à lancer).
- `CHANGELOG.md` — historique des versions.
- `brain/` — second cerveau (connaissance) : `SCHEMA.md`, `raw/`, `notes/`,
  `INDEX.md`, `LOG.md`. Géré avec les skills `documentaliste` et `relecteur`.
- `.agents/skills/documentaliste/` — skill d'ingestion/recherche/lint du wiki.
- `.agents/skills/relecteur/` — skill de relecture du wiki (auteur ≠ juge).
- `docs/prds/` — PRD produit/tech/docs (`PRD-NNN-<slug>/` + `tickets/`).
- `docs/process/` — PRD process (méthode, outillage, skills, brain).
- `docs/etudes/` — études exploratoires (`ETUDE-NNN-<slug>/ETUDE.md`).
- `docs/templates/` — gabarits `PRD.md` et `TICKET.md` ; `docs/etudes/templates/ETUDE.md`.
- `docs/README.md` — carte de la documentation.
- `scripts/git-hooks/` — hooks git versionnés.
- <!-- ADAPTER : code source, tests, scripts et docs existants à lister ici. -->

## Organisation du travail

- L'état du projet vit dans le dépôt : `STATUS.md` est le **point de reprise unique**.
- Idées non lancées : `BACKLOG.md`, entrées **anonymes** ; le numéro `PRD-NNN`
  est attribué **au lancement** (prochain libre = max des dossiers `docs/prds/`
  et `docs/process/` + 1, jamais réutilisé ; `ETUDE-NNN` a son propre compteur).
- PRD et tickets se rédigent depuis `docs/templates/` ; une nature `process`
  (méthode, outillage, skills, brain) va dans `docs/process/`, les autres
  (`feat`/`tech`/`docs`) dans `docs/prds/`.
- Études (`docs/etudes/`) : pour creuser/arbitrer un sujet flou ou vaste, ou
  une question de harness/process ; pas de tickets, livrable = document.
- Décisions : **dans le PRD ou l'étude**, jamais dans `brain/`.
- Connaissance : consulter `brain/` **d'abord** (skill `documentaliste`,
  priorité `INDEX.md` → `notes/` → `raw/` → web) ; toute recherche web
  complémentaire est ensuite ingérée.
- **Mettre `STATUS.md` à jour avant de clore tout jalon** (ticket validé, PRD
  mergé, release, décision codifiée, étude close).
- Reprise : lire `STATUS.md`, `CONVENTIONS.md`, `GLOSSARY.md` si besoin, puis
  `git log --oneline -10` et le ticket en cours. Travail sur branche `feat/*` ;
  merge vers `main` après validation d'un PRD complet et **accord explicite**.

## Protocole de l'agent

- **Feu vert** : un acquiescement porte sur une proposition précise et rien
  d'autre ; un « ok » / « continue » orphelin n'autorise pas une action :
  proposer, décrire le périmètre, attendre.
- **Mode autonomie** : enchaîner seul les tickets d'un PRD uniquement sur
  consigne explicite le nommant ; dans le doute, ne pas enchaîner. S'arrêter et
  demander si le comportement change, si un test échoue pour une raison non
  mécanique, si le périmètre déborde ou si un jugement hors règles est requis.
- **Merge vers `main`** : toujours accord explicite, même PRD complet.
- **Livraison** : l'agent écrit le code **et le valide lui-même** (lint, types,
  tests, smoke) avant de rendre la main. L'humain garde les décisions finales,
  la config moteur et la validation réelle.
- **Tâche non triviale** : analyser, consulter les faits réels (code, logs,
  docs, brain), proposer un plan validé avant d'écrire du code ; consigner le
  plan dans le ticket.
- **Hors périmètre** : ne pas implémenter ; inscrire l'idée dans `BACKLOG.md`
  (ou le « Backlog » du PRD).

## Interdits pour les agents

- Ne jamais modifier de fichiers en dehors des dépôts/périmètres autorisés :
  <!-- ADAPTER : lister les dépôts voisins en lecture seule, etc. -->
- Ne jamais committer de secrets (`.env`, clés), de poids de modèles, de
  données volumineuses ni d'environnements virtuels.
- Ne pas modifier la version sans tag correspondant.
- Ne pas ajouter de dépendance sans passer par le gestionnaire du projet
  (`uv add`, `poetry add`, `npm install`…) et sans le noter.
- Ne pas reformater massivement du code hors périmètre (surtout si le dépôt est
  un fork : garder des diffs minimaux pour la synchronisation amont).
- <!-- ADAPTER : ajouter les interdits spécifiques (updates amont, manifests,
     commandes destructrices, GPU partagé, etc.). -->

## Mode de fonctionnement

<!-- ADAPTER : préciser ce que l'agent peut exécuter librement (tests, scripts,
     installations bornées, instances de test isolées) et ce qui exige un accord
     (benchmarks lourds, services partagés, suppression de données, merge). -->
- L'agent agit de manière autonome dans le périmètre autorisé : outils
  statiques, tests, scripts du dépôt, lecture des logs.
- Les charges lourdes ou longues (GPU, benchmarks, tests longs) : ne les lancer
  que si utile, en les bornant, et l'annoncer dans la réponse.
- En cas de doute sur le périmètre ou une décision : demander plutôt que
  d'inférer.
