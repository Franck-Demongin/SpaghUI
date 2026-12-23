---
name: documentaliste
description: >
  Gère le second cerveau du projet {{PROJECT_NAME}} (`brain/`) : ingestion de
  sources documentaires, réponse aux demandes de recherche à partir de la base
  (notes indexées en priorité, puis sources brutes, puis web), maintenance de
  l'index, du journal et de la cohérence. Utiliser pour TOUTE demande
  documentaire ou de recherche (composants, concepts, intégration, historique
  du projet), pour archiver une source, ou pour répondre à une question
  technique susceptible de mériter une page de wiki.
---

# Documentaliste — second cerveau {{PROJECT_NAME}}

La base vit dans `brain/` à la racine du dépôt. **Lire `brain/SCHEMA.md` avant
toute opération** : il porte les conventions (frontmatter, types de pages,
workflows, format du log). Ce skill décline ces workflows avec les outils.

Scripts (depuis la racine du dépôt, ou via chemin absolu ; stdlib uniquement) :

- `.agents/skills/documentaliste/scripts/index.py` — régénère `brain/INDEX.md`
  depuis le frontmatter des notes ; `--check` pour vérifier la désynchronisation
  (code de sortie 1).
- `.agents/skills/documentaliste/scripts/search.py "<requête>" [--limit N] [--raw]`
  — recherche déterministe (mots-clés, score par occurrences) : notes par
  défaut, `--raw` pour inclure `brain/raw/`.
- `.agents/skills/documentaliste/scripts/lint.py [--stale-days N]` — santé de la
  base (frontmatter, liens cassés, orphelins, index, log, périmées, doublons,
  tags, sources).

Adaptateur d'interpréteur : `python3` (ou l'interpréteur du projet, ex.
`.venv/bin/python` / `uv run python`) — les scripts n'utilisent que la stdlib.

## Workflow « ingest » (nouvelle source)

1. Archiver la source dans `brain/raw/AAAA-MM-JJ-<slug>.md` (pour le web :
   extraire le texte d'abord). **Immuable** : ne plus jamais y modifier.
2. Lire la source ; extraire thèse, points clés, faits vérifiables, limites.
3. Créer la page `source` puis mettre à jour les pages `entity`/`concept`
   touchées ; signaler les contradictions avec l'existant au lieu d'écraser.
4. Mettre à jour `updated` et `sources` dans les frontmatter modifiés.
5. `python3 .agents/skills/documentaliste/scripts/index.py`
6. Entrée dans `brain/LOG.md` : `## [AAAA-MM-JJ] ingest | <titre>`.
7. **Handoff** : terminer par le marqueur « prêt pour relecture » + invocation
   du skill `relecteur` (cf. section « Handoff ») ; appliquer les corrections,
   tracer l'entrée `revise`, relancer `index.py` + `lint.py`.
8. **Commit** de la sortie du run (`docs(brain): <titre>`) — le hook pré-commit
   (`scripts/git-hooks/pre-commit`) valide le lint. Ne jamais laisser un run
   terminé en attente de commit.

## Workflow « query » (répondre à une demande)

Priorité stricte (cf. `brain/SCHEMA.md`) :

1. `scripts/search.py "<mots-clés>"` (ou lire `INDEX.md` directement) ;
2. lire les pages retenues, synthétiser **avec citations** (liens relatifs vers
   notes et sources) ;
3. si insuffisant : `scripts/search.py "…" --raw`, puis `brain/raw/` ;
4. en dernier recours web — toute recherche complémentaire est ensuite
   **ingérée** (workflow ingest) : la base ne fait que grossir.

Réponse substantielle (synthèse, comparatif, connexion) → re-ficher en page
`synthesis` + entrée de log `query`.

## Workflow « lint » (santé)

`scripts/lint.py` pour le mécaniquement vérifiable ; ajouter au rapport les
constats de jugement : contradictions entre pages, concepts cités sans page,
trous de données à combler par recherche. Entrée de log `lint`.

## Handoff vers le `relecteur` (fin de run modifiant le brain)

Comme une PR : **celui qui écrit ≠ celui qui relit**. À la fin de **tout run
ayant créé ou modifié une note** de `brain/` (ingest, re-fichage d'une
`synthesis`, correction lors du lint), terminer par :

1. le marqueur **« prêt pour relecture »** ;
2. l'invocation du skill **`relecteur`**, en lui passant les notes modifiées —
   il applique sa grille (7 critères) et rend un **message de correction**
   (jamais de correction par le relecteur ; chaque check indique
   positif/bloquant + les modifications souhaitées). C'est l'auteur (ce run)
   qui applique les corrections, puis une entrée `revise` au `LOG.md`.

Un run **query pur** (ne créant ni ne modifiant de note) ne déclenche **pas**
de relecture. Le `relecteur` reste invocable **à la demande** pour vérifier que
le brain est en bon ordre (mode rapport), indépendamment du handoff.

**Limite assumée** : un skill inline s'exécute dans le même contexte que
l'auteur (les skills partagent le contexte de la conversation ; il n'existe pas
d'agent natif à contexte isolé). Le relecteur voit donc le travail de l'auteur,
pas seulement sa production : la séparation auteur/juge est un garde-fou
minimal. Pour une relecture indépendante, l'invoquer dans une **session
vierge**.

## Garde-fous

- `brain/raw/` en lecture seule après dépôt (exception : correction factuelle
  d'une erreur de transcription, journalisée).
- Jamais de réponse « de mémoire » quand la base contient la réponse : la base
  prime, sinon on régresserait vers le one-shot.
- Toute note respecte le frontmatter du SCHEMA (sinon `lint.py` la signale).
- Ne jamais écrire de décision d'initiative dans `brain/` (→ PRD/étude).
