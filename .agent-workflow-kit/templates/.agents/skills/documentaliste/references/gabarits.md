# Gabarits de pages du wiki (`brain/notes/`)

Les frontmatter respectent `brain/SCHEMA.md` (champs obligatoires : type,
title, summary, tags, created, updated, sources). `summary` ≤ 120 caractères ;
tags et noms de fichiers en kebab-case ; `sources` = chemins relatifs à `brain/`
(ex. `raw/2026-01-31-source.md`).

## Page source

```markdown
---
type: source
title: <Titre de la source>
summary: <une ligne, ≤ 120 caractères>
tags: [<sujet>, <sujet>]
created: AAAA-MM-JJ
updated: AAAA-MM-JJ
sources: [raw/AAAA-MM-JJ-<slug>.md]
---

# <Titre>

## Thèse

<La position défendue, en une phrase.>

## Points clés

- <Fait vérifiable, avec localisation dans la source si utile.>

## Citations utiles

> <Citation courte.>

## Limites / contradictions avec la base

- <Ce que la source ne couvre pas, ou contredit avec une note existante.>
```

## Page entity / concept

```markdown
---
type: entity
title: <Nom>
summary: <une ligne, ≤ 120 caractères>
tags: [<sujet>, <sujet>]
created: AAAA-MM-JJ
updated: AAAA-MM-JJ
sources: []
---

# <Nom>

<Définition / rôle en une phrase, avec lien vers la première source si elle
existe.>

## Faits clés

- <Fait, daté si vérifiable.>

## Relations

- lié à [autre page](autre-page.md) : <nature du lien>

## Historique

- AAAA-MM-JJ — <dernière évolution de la page>
```

(remplacer `type: entity` par `type: concept` pour un mécanisme général)

## Page synthesis (réponse re-fichée)

```markdown
---
type: synthesis
title: <Question traitée>
summary: <une ligne, ≤ 120 caractères>
tags: [<sujet>, <sujet>]
created: AAAA-MM-JJ
updated: AAAA-MM-JJ
sources: []
---

# <Question>

<Réponse synthétique, avec citations (liens vers notes et sources brutes).>

## Ouvertures

- <Questions nouvelles soulevées, sources à chercher.>
```

## Page experience (leçon de session)

```markdown
---
type: experience
title: <Ce qui a été appris>
summary: <une ligne, ≤ 120 caractères>
tags: [<sujet>, <sujet>]
created: AAAA-MM-JJ
updated: AAAA-MM-JJ
sources: []
---

# <Titre de la leçon>

## Contexte

<La tâche, le PRD/ticket, la date.>

## Ce qui s'est passé

<Symptôme, cause racine.>

## Ce qu'il faut retenir

<Règle applicable, en une phrase impérative.>
```
