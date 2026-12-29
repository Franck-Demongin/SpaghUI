# TICKET-01 — Runtime et session : segments ordonnés

- PRD : `PRD-021-nex-agent-segments`
- Statut : terminé
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-021 validé le 2026-12-29 ; ticket exécuté en mode autonome.

## Objectif

Enregistrer et persister la suite ordonnée des segments `reasoning`/`content`
d'un tour, tout en conservant les champs agrégés actuels.

## Périmètre

- Ajouter `segments: []` dans l'état initial du tour (`runtime.py`) et un helper
  d'ajout qui fusionne les segments consécutifs de même type **dans une même
  étape**, mais ouvre un nouveau segment après chaque exécution d'outil (même
  type et sans contenu entre eux).
- Alimenter les segments dans `_consume_stream` à partir des événements
  `reasoning`/`content` ; conserver strictement la logique actuelle
  d'agrégation `turn["reasoning"]`/`turn["content"]` avec séparation `\n\n`
  pour le modèle, les stats et Copier/Utiliser.
- Persister `segments` dans le message assistant via `_commit_turn` /
  `SessionStore.append_message` (champ optionnel rétrocompatible) ; ne pas
  inclure les réponses d'outils dans `segments` ; tool messages/session_tools
  inchangés.
- Compatibilité : anciens messages sans `segments` intacts ; si `segments`
  absent/vide, le comportement agrégé reste la référence. Répondre aux
  scénarios : thinking→tool→thinking (deux segments reasoning distincts),
  thinking→content→tool→content (ordre segmenté), plusieurs chunks dans une
  même phase (un seul segment), tour sans outil (un reasoning + un content).
- Tests Python runtime/session : état live, sérialisation JSON, relecture
  session, non-régression boucle outils/HITL.

Hors périmètre : UI, routes, audit, format des messages `tool`, stats par
segment.

## Plan d'attaque

- Faits : `_consume_stream` reçoit `event.phase` (`reasoning`/`content`/
  `tool_call`) par étape (`separate=step > 0`) ; `_commit_turn` agrège
  actuellement un message assistant unique avec `content`/`reasoning`.
- Étapes :
  1. Ajouter `segments` au tour et un helper `_append_segment(turn, kind,
     text)` avec frontière d'étape (`separate`/après outil).
  2. Brancher dans `_consume_stream` sans modifier les chaînes agrégées.
  3. Persister via `append_message(..., segments=...)` ; vérifier la
     compatibilité JSON et la taille.
  4. Ajouter les tests runtime/session ciblés et vérifier la suite complète.
- Vérification prévue : tests multi-étapes et compatibilité ancienne session ;
  `custom_packs/tests` au vert.

## Critères d'acceptation

- [x] PRD-021 et ce ticket validés par l'utilisateur (2026-12-29).
- [x] Un tour multi-étapes produit `segments` ordonnés, avec frontière après
      outil, sans changer `content`/`reasoning` agrégés.
- [x] Le message assistant persisté porte `segments` ; anciennes sessions
      sans champ restent valides.
- [x] Tests runtime/session et gates au vert ; commit
      `[PRD-021/TICKET-01]`.

## Notes / décisions

- Implémentation : `turn["segments"]` initialisé dans `runtime.py`,
  `_append_segment` fusionne les chunks d'une même étape et force une nouvelle
  frontière au premier segment d'une étape suivant un outil (`separate=True`).
  `_commit_turn` transmet `segments` ; `SessionStore.append_message` filtre et
  persiste `segments` (types `reasoning`/`content` non vides).
- `content`/`reasoning` agrégés inchangés (séparation `\n\n`).
- Tests ajoutés dans `test_nex_agent_tools.py` : ordre reasoning/content,
  frontière reasoning→outil→reasoning, persistance/legacy, suite
  `custom_packs/tests` 214/214 OK.
