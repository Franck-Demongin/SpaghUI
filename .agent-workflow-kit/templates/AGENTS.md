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

- **Feu vert** : acquiescement clair portant sur une **proposition précise** ; son
  périmètre est exactement celui consenti. Un impératif **orphelin** (« continue »,
  « ok », « vas-y » ou une demande de cadrage sans proposition préalable) n'est
  pas un feu vert : reconnaître, **proposer en décrivant le périmètre (quoi,
  fichiers, vérification, suite)**, attendre. Un accord partiel ou nuancé
  s'arrête là où l'accord explicite s'arrête.
- **Cadrage ≠ implémentation** : l'agent propose le cadrage (étude, PRD
  `brouillon`, tickets `à faire`) puis **s'arrête et attend**. Aucune branche,
  aucun code, aucun commit avant validation explicite du cadrage/PRD par
  l'utilisateur (statut `validé` + date de validation).
- **Mode autonomie** : enchaîner seul les tickets d'un PRD **validé** uniquement
  sur consigne explicite le nommant (« travaille en autonomie », « enchaîne les
  tickets et rapporte à la fin », « mode autonome activé ») ; jamais inféré d'un
  feu vert ni d'un PRD validé. Dans le doute, ne pas enchaîner. Arrêt si :
  changement de comportement, échec non mécanique, périmètre qui déborde,
  jugement hors règles pré-agréées ; arrêt au dernier ticket, rapport et remise
  de la main pour validation finale.
- **Merge / push / PR** : toujours accord explicite, même PRD complet et tickets
  validés ; l'agent prépare, teste, vérifie et propose.
- **Livraison** : l'agent écrit le code **et le valide lui-même** (gates, tests,
  smoke) — après accord seulement — avant de rendre la main. L'humain garde les
  décisions de périmètre, la config moteur et la validation réelle.
- **Tâche non triviale ou initiative** : analyser, consulter les faits réels
  (code, logs, docs, brain), proposer un cadrage/plan validé avant d'écrire du
  code, créer une branche ou commiter ; consigner le plan dans le ticket.
- **Hors périmètre** : ne pas implémenter ; inscrire l'idée dans `BACKLOG.md`
  (ou le « Backlog » du PRD).

## Interdits pour les agents

- Ne jamais modifier de fichiers en dehors des dépôts/périmètres autorisés :
  <!-- ADAPTER : lister les dépôts voisins en lecture seule, etc. -->
- Ne jamais lancer un PRD/tickets/étude, créer une branche, écrire du code ou
  commiter sans accord explicite de l'utilisateur sur un cadrage précis ; ne
  jamais passer d'un cadrage à une implémentation commitée dans le même tour.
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

<!-- ADAPTER : préciser ce que l'agent peut exécuter librement (outils statiques,
     tests, scripts, charges bornées) et ce qui exige un accord (lancement
     d'initiative, branche, code/commits, merge, push, PR, benchmarks lourds,
     suppression de données). -->
- L'agent agit de manière autonome **pour l'exécution uniquement** : outils
  statiques, tests, scripts du dépôt, lecture des logs, charges bornées et
  annoncées.
- Sont soumis à un accord explicite : lancement d'une initiative (PRD, étude,
  tickets), création d'une branche, implémentation/commits de code, merge vers
  la branche stable, `git push`, PR vers un dépôt distant, suppression de
  fichiers suivis, changement lourd de dépendance.
- **Mode PRD en autonomie totale** (C-003) : sur autorisation explicite nommant
  le mode, l'agent enchaîne seul les tickets d'un PRD validé (dépendances
  respectées, gates au vert, un commit par ticket, `STATUS.md` à jour). Il
  s'arrête à la consommation du dernier ticket, rapporte les modifications et
  attend le retour final de l'utilisateur. Aucun merge sans accord explicite,
  même PRD complet.
- En cas de doute sur le périmètre ou une décision : demander plutôt que
  d'inférer.
