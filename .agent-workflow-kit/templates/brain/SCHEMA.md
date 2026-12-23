# SCHEMA — conventions du second cerveau (`brain/`)

> Base de connaissances du projet {{PROJECT_NAME}}, inspirée du pattern
> « LLM Wiki » : trois couches (sources brutes / wiki / schéma), markdown + git
> + scripts déterministes, sans Obsidian ni moteur vectoriel.
> Ce fichier est le schéma du pattern : il définit la structure, les conventions
> et les workflows. Il évolue avec la base (co-édité par l'humain et l'agent).

## Trois couches

| Couche | Emplacement | Propriété | Règle |
|---|---|---|---|
| Sources brutes | `brain/raw/` | **immuable** | jamais modifiée après dépôt ; c'est la source de vérité |
| Wiki | `brain/notes/` | écrit par l'agent | l'humain lit, l'agent écrit et maintient |
| Schéma | `brain/SCHEMA.md` | co-édité | conventions et workflows (ce fichier) |

Fichiers spéciaux : `brain/INDEX.md` (catalogue généré, ne pas éditer à la
main), `brain/LOG.md` (journal chronologique append-only).

**Hors périmètre brain** : les **décisions** d'initiatives (arbitrages, choix,
périmètre) vivent dans les PRD ou les études, pas ici. Le brain ne conserve que
la **connaissance** ; les décisions pré-PRD transitent par l'entrée du
`BACKLOG.md`, puis sont transcrites au PRD au lancement. De même, les **règles**
vivent dans `CONVENTIONS.md` et le **vocabulaire** dans `GLOSSARY.md`.

## Nommage et langue

- Notes en français (ou langue choisie pour les docs de pilotage) ; fichiers en
  `kebab-case` (`sujet-en-court.md`).
- Sources brutes : `AAAA-MM-JJ-<slug>.md` (date de dépôt).
- Liens entre notes : chemins relatifs markdown (`[texte](autre-note.md)` depuis
  `notes/` ; `[source](../raw/AAAA-MM-JJ-slug.md)`).

## Frontmatter des notes (obligatoire)

```yaml
---
type: source | entity | concept | synthesis | experience
title: Titre lisible
summary: Une ligne pour l'index (≤ 120 caractères).
tags: [tag1, tag2]
created: AAAA-MM-JJ
updated: AAAA-MM-JJ
sources: [raw/AAAA-MM-JJ-slug.md, ...]
---
```

Contraintes mécaniques (vérifiées par `lint.py`) : fichier kebab-case ; tags en
kebab-case non vides ; `summary` ≤ 120 caractères, unique dans la base ;
`sources` ne contient que des chemins existants sous `brain/` (relatifs à
`brain/`, ex. `raw/2026-01-31-session.md`) ; dates `AAAA-MM-JJ`.

Types de pages :

- **source** — résumé structuré d'une source brute (thèse, points clés,
  citations utiles, limites) ;
- **entity** — une chose du projet ou de l'écosystème (composant, service,
  fichier, outil, dépôt, format) ;
- **concept** — un mécanisme général (protocole, algorithme, format, patron) ;
- **synthesis** — une analyse comparative ou une réponse re-fichée (les
  questions de l'utilisateur enrichissent la base) ;
- **experience** — une leçon vécue en session (bug, sémantique découverte,
  piège) ; source = la session elle-même, citée si reproductible.

Gabarits détaillés : `.agents/skills/documentaliste/references/gabarits.md`.

## Workflow « ingest » (dépôt d'une source)

1. Déposer la source dans `brain/raw/AAAA-MM-JJ-<slug>.md` (pour le web,
   archiver d'abord le texte extrait). **Immuable** dès le dépôt.
2. Lire la source ; en extraire thèse, points clés, faits vérifiables, limites.
3. Créer/mettre à jour les pages touchées : page `source`, pages
   `entity`/`concept` concernées ; signaler les **contradictions** avec
   l'existant (ne jamais écraser une affirmation sans la comparer).
4. Mettre à jour les liens entrants/sortants et les frontmatter (`updated`,
   `sources`) ; régénérer `INDEX.md` :
   `python3 .agents/skills/documentaliste/scripts/index.py`
5. Ajouter une entrée à `LOG.md` : `## [AAAA-MM-JJ] ingest | <titre>`.
6. **Handoff relecture** : terminer par le marqueur « prêt pour relecture » et
   l'invocation du skill `relecteur` sur les notes modifiées ; appliquer les
   corrections, tracer une entrée `revise`, relancer `index.py` et `lint.py`.
7. **Commit** de la sortie du run (ex. `docs(brain): <titre>`). Le hook
   pré-commit valide le lint quand `brain/` est modifié. Ne jamais laisser un
   run terminé en attente de commit.

## Workflow « query » (répondre à une demande)

Ordre de priorité **strict** :

1. `INDEX.md` (ou `scripts/search.py "<mots-clés>"`) pour identifier les pages ;
2. lire les pages `notes/` retenues → synthétiser avec citations (liens relatifs
   vers les notes et les sources brutes) ;
3. si insuffisant : `brain/raw/` (`--raw` pour la recherche) ;
4. en dernier recours : recherche externe/web — **toute recherche
   complémentaire est ensuite ingérée** (étape « ingest ») : la base ne fait
   que grossir.

Une réponse substantielle (synthèse, comparatif, connexion découverte) est
**re-fichée** comme page `synthesis` : les explorations composent.

## Workflow « lint » (santé de la base)

Script : `.agents/skills/documentaliste/scripts/lint.py`. Vérifie
mécaniquement : frontmatter complet et valide, liens cassés, pages orphelines
(aucun lien entrant), désynchronisation `INDEX.md`, entrées de log parsables,
notes périmées (> 90 jours sans mise à jour — avertissement), noms de fichiers,
summaries (longueur/unicité), tags, sources existantes. Les contradictions
sémantiques et les concepts cités sans page relèvent du **jugement de l'agent**
(les signaler dans le rapport). Code de sortie 1 s'il y a des erreurs.

## Journal (`LOG.md`)

Append-only, entrées parsables : `## [AAAA-MM-JJ] <op> | <titre>` où
`<op>` ∈ {ingest, query, lint, revise, init}. Les 5 dernières :
`grep "^## \[" brain/LOG.md | tail -5`.

## Recherche

Grep + index structuré d'abord (échelle visée : centaines de pages).
Script : `.agents/skills/documentaliste/scripts/search.py "<requête>" [--raw]`.
Une vectorisation (BM25/embeddings) ne se justifie que si le grep montre ses
limites — décision reportée, pas exclue.

## Ce que l'utilisateur garde

Curatelle des sources, orientation des analyses, bonnes questions, relecture.
Tout le reste (résumés, cross-références, index, log, cohérence) revient à
l'agent — principe fondateur du pattern : *les humains abandonnent les wikis
parce que la maintenance coûte plus cher que la valeur ; les LLM ne s'ennuient
pas.*
