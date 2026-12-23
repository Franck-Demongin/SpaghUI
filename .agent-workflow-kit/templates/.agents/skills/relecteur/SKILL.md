---
name: relecteur
description: >
  Relecteur (reviewer) du brain {{PROJECT_NAME}} (`brain/`) : relecture
  post-ingestion des notes selon une grille à 7 critères (périmètre,
  anti-fragmentation, contradictions, intégration, utilité, fidélité du
  summary, traçabilité). Jugement seulement — ne réécrit jamais une note
  (séparation auteur/juge, comme une PR). Invoquer à la fin d'un run du
  documentaliste modifiant le brain (message de correction), ou à la demande
  (`/skill:relecteur`, langage naturel) pour relire des notes ou vérifier que
  le brain est en bon ordre (rapport).
---

# Relecteur — relecture post-ingestion du brain

Mission **unique** : **relire les notes de `brain/` après un ingest** (ou à la
demande, sur le périmètre voulu). Lire d'abord `brain/SCHEMA.md` (conventions).

**Séparation auteur/juge** : le documentaliste *écrit* les notes, le relecteur
les *relit* — comme une PR, celui qui écrit ≠ celui qui relit. Le relecteur
**ne corrige jamais** : il signale, l'auteur (documentaliste ou utilisateur)
corrige à partir de sa sortie.

## Division du travail avec `lint.py`

Les règles mécaniques (summary ≤ 120, format des tags, `sources` sous `brain/`,
kebab-case, doublons, liens cassés, `INDEX.md`) relèvent de
`.agents/skills/documentaliste/scripts/lint.py` et du gate pré-commit. Le
relecteur les **suppose vertes et ne les refait pas** : sa grille cible le
**jugement** — ce qu'un linter ne peut pas encoder. Si `lint.py` n'est pas
vert, couche mécanique d'abord.

## Grille de relecture (7 critères)

Pour chaque note relue :

1. **Périmètre** — la note tient-elle à *un* champ cohérent ? Ni fourre-tout
   (sujets disparates mêlés), ni éclatée (contenu qui relève d'ailleurs).
   *Exemple* : « mêle config serveur + format de fichier — deux champs ;
   scinder ou déplacer ».
2. **Anti-fragmentation** — une note existante n'aurait-elle pas dû être
   *amendée* plutôt qu'une nouvelle créée ? La note redit-elle l'existant ?
   Concepts cités sans page ? *Exemple* : « doublon de `sujet-existant.md` —
   amender plutôt que dupliquer ».
3. **Contradictions** — la note contredit-elle une existante ? **Flagger, jamais
   écraser.** *Exemple* : « contredit `autre-note.md` sur X — réconcilier ».
4. **Intégration** — maillons entrants présents (pas d'orpheline), renvois
   corrects, `INDEX.md`/`LOG.md` à jour. *Exemple* : « page orpheline — lier
   depuis une note liée ou l'INDEX ».
5. **Utilité** — connaissance actionnable, répond-elle à une vraie question ?
   *Exemple* : « transcription pure sans enseignement — valeur de wiki
   incertaine ».
6. **Fidélité du summary** — summary fidèle au contenu de la note (longueur ≤ 120
   = mécanique → `lint.py` ; fidélité = jugement). *Exemple* : « summary annonce
   X, la note dit Y — reformuler ».
7. **Traçabilité** — affirmations remontant à une source `brain/raw/` ? limites
   énoncées ? *Exemple* : « affirmation Z sans source `raw/` — ajouter la source
   ou la marquer inférence ».

## Contrat de sortie

- **Jamais de correction** : pas de réécriture de note, pas de marqueur
  frontmatter « à revoir » (pollution). Le relecteur signale ; l'auteur corrige.
- Chaque check indique **positif** ou **bloquant** + les **modifications
  souhaitées** (concrètes, applicables). **Binaire strict** : pas de sévérité
  intermédiaire — un point mineur reste `bloquant`, la nuance s'exprime dans le
  texte libre, jamais dans le statut.
- **Deux modes** si le contexte permet de les dissocier, sinon **rapport unique** :
  - **message de correction** — appelé par le `documentaliste` (handoff
    post-ingestion) : instructions de correction concises sur les notes venant
    d'être modifiées, que l'auteur applique ;
  - **rapport** — appelé directement (`/skill:relecteur` ou langage naturel) :
    rapport structuré (par note × critère), verdict global, modifications
    souhaitées.
- Les corrections, une fois appliquées, sont tracées par une entrée `revise` de
  `brain/LOG.md` (travail de l'auteur, pas du relecteur).
- **Un seul passage par run** : pas de ré-audit après correction — la correction
  est tracée par l'entrée `revise` et validée par `lint.py`. Une boucle de
  ré-audit pilotée uniquement par un LLM est hors périmètre.

## Déclenchement

- **Automatique** (handoff) : à la fin d'un run du `documentaliste` modifiant
  `brain/` (ingest et toute modification) — le câblage vit dans le `SKILL.md` du
  documentaliste. Les runs query (ne modifiant pas `brain/`) ne déclenchent pas
  de relecture.
- **Manuel** : `/skill:relecteur` ou langage naturel — relecture du périmètre
  demandé (notes précises ou brain entier), mode rapport.

## Garde-fous

- Ne jamais réécrire une note, ne jamais ré-ingérer, ne jamais réorganiser
  sémantiquement le brain (signaler, ne pas restructurer).
- Ne pas refaire le travail mécanique de `lint.py` (division ci-dessus).
- `brain/raw/` est immuable (lecture seule) ; le relecteur ne le modifie pas.
