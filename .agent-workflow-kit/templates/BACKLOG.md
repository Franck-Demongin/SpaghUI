# BACKLOG — Initiatives anonymes

> Vivier d'initiatives qui pourraient devenir un PRD **ou une étude**.
> **La numérotation `PRD-NNN` est attribuée au lancement, jamais à l'idéation.**
> Ne pas réserver de numéro dans `STATUS.md`.
>
> `STATUS.md` reste le point de reprise unique ; ce fichier n'est pas un état.

## Format d'une entrée

```markdown
### <Titre> — <nature> — <date d'ajout>

2 à 3 lignes : quoi, pourquoi, contexte (décisions déjà tranchées, dépendances).
Suite suggérée : PRD direct | étude préalable.
```

Natures : `feat` (fonctionnalité) | `process` (méthode, outillage) |
`tech` (dette technique, refactor) | `docs` (documentation).

## Procédure de lancement

> **Accord explicite requis (C-003)** : une initiative (PRD ou étude) ne se lance
> qu'avec l'accord explicite de l'utilisateur sur un cadrage proposé. L'agent
> propose le cadrage, puis s'arrête et attend.

1. Vérifier la nature et l'arbre de destination : `process` →
   `docs/process/PRD-NNN-<slug>/` ; `feat`/`tech`/`docs` →
   `docs/prds/PRD-NNN-<slug>/`. **Numérotation globale partagée** : prochain
   `PRD-NNN` libre = max des dossiers de `docs/prds/` et `docs/process/` + 1,
   jamais réutilisé.
2. Créer le dossier depuis `docs/templates/` (PRD + tickets atomiques).
   Pour une étude : suivre `docs/etudes/README.md` (compteur `ETUDE-NNN` propre).
3. Retirer l'entrée de ce fichier et l'inscrire dans le journal des lancements
   ci-dessous (une ligne, sans pavé d'historique).
4. Mettre à jour `STATUS.md` (état courant + tableau des chantiers).

## Journal des lancements

| Date | Réf | Titre | Destination |
|---|---|---|---|
| — | — | (aucun lancement) | — |

## Entrées

<!-- Exemple à supprimer :
### <Titre> — feat — {{DATE}}

<Quoi, pourquoi, contexte, suite suggérée.>
-->
