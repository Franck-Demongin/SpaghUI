# STATUS — {{PROJECT_NAME}}

> **Point de reprise unique du projet.** Protocole : `AGENTS.md` (§ Organisation
> du travail) et `docs/PROCESS.md`. Vivier d'idées : `BACKLOG.md`. Conventions :
> `CONVENTIONS.md` (lire avant toute modification de code). Dernière mise à jour :
> {{DATE}} (initiation du cadre — aucun chantier lancé).
>
> **Règle de minceur** : ce fichier n'excède pas ~150 lignes. Il contient l'état
> courant, la prochaine action et un tableau synthétique des chantiers. Le
> détail et l'historique vivent dans les dossiers PRD/études, `CHANGELOG.md` et
> `git log`.

## État courant

- Cadre de travail initialisé le {{DATE}} : `AGENTS.md`, `CONVENTIONS.md`,
  `GLOSSARY.md`, `STATUS.md`, `BACKLOG.md`, `CHANGELOG.md`, `docs/` (templates
  PRD/TICKET/ETUDE), `brain/` et skills `documentaliste` / `relecteur`.
- Brain : 0 note (ingestion initiale à faire — voir `BOOTSTRAP.md` §3).
- Aucun PRD/étude lancé.
- Points bloquants : aucun.

<!-- ADAPTER : remplacer/compléter par l'état réel du projet (description 3-5
     lignes par chantier actif, dates, commits, résultats des gates). -->

## Prochaine action

<!-- ADAPTER : une seule action claire, avec la condition (feu vert requis ou
     mode autonomie explicite). Si rien n'est prévu : "RIEN — voir BACKLOG.md". -->
1. Compléter l'adaptation du cadre (`grep -rn "ADAPTER" AGENTS.md CONVENTIONS.md GLOSSARY.md docs/`),
   ingérer les premières notes dans `brain/` puis lancer la vérification de
   reprise à froid (`prompts/reprise.md`).
2. Choisir dans `BACKLOG.md` la première initiative (étude ou PRD) sur accord
   explicite.

## Situation des chantiers

| Réf | Titre | État | Branche / commit | Dernière maj |
|---|---|---|---|---|
| — | (aucun chantier lancé) | — | — | {{DATE}} |

<!-- Une ligne par PRD/étude (état, branche, commit, date). Le détail est dans
     le dossier PRD ou l'étude, pas ici. -->

## Comment reprendre

1. Lire ce fichier (`STATUS.md`) + `AGENTS.md` + `CONVENTIONS.md` +
   `BACKLOG.md` + `git log --oneline -10` + `git status`.
2. S'il existe un ticket « en cours », ouvrir sa section « Notes / décisions ».
3. Pour une question de connaissance : `brain/INDEX.md` puis les notes
   (skill `documentaliste`).
4. **Mettre ce fichier à jour à chaque jalon (commit inclus).**
