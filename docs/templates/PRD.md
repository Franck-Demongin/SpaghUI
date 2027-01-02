# PRD-NNN — <titre de l'initiative>

- Référence : PRD-NNN
- Nature : `feat` | `tech` | `docs` | `process` (destination : `docs/prds/` ou `docs/process/`)
- État : brouillon | validé | en cours | terminé | mergé
- Date d'ouverture : AAAA-MM-JJ
- Validé par l'utilisateur le : AAAA-MM-JJ (obligatoire avant tout ticket `en cours`, toute branche, tout code/commit — renseigné par l'utilisateur ou sur son accord explicite)
- Branche : `feat/<slug>` (ou `fix/<slug>`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-NNN/TICKET-NN]`.
>
> **Gate PRD (C-003)** : un PRD naît à l'état `brouillon` avec des tickets `à
> faire`. À l'état `brouillon`, c'est une **proposition** : l'agent s'arrête
> après sa rédaction et attend l'accord explicite de l'utilisateur. Aucune
> branche, aucun code, aucun commit de ticket avant que le PRD soit passé à
> `validé` (sauf mode autonomie explicitement accordé).

## 1. Contexte et objectif

<Pourquoi cette initiative ; objectif unique et vérifiable. Faits observés
(liens vers brain/notes, docs, logs) — pas de suppositions.>

## 2. Périmètre

### Inclus

- <axes fonctionnels numérotés, avec critères observables>

### Exclus (hors périmètre)

- <ce qui est explicitement refusé, et pourquoi>

## 3. Contraintes techniques

<Stack, qualité (commandes de gate réelles), dépendances autorisées,
architecture existante à préserver, limites de performance/resources,
contraintes de compatibilité (fork/upstream, formats, API…).

Stratégie de gates : set ciblé par ticket (commandes exactes dans chaque
ticket) ; batterie complète au ticket de finalisation et sur changement de
contrat partagé — voir `docs/prds/README.md`.>

## 4. Backlog du PRD

<Propositions non retenues pour l'instant, à réévaluer après usage ;
tableau : proposition | statut | note.>

## 5. Décisions et points ouverts

<Journal des décisions prises pour cette initiative : numéro, date, décision,
justification, qui a tranché. Les points encore ouverts sont numérotés avec
propositions de l'agent ; rien ne doit rester flou à l'ouverture d'un ticket.>

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | | | | |

## 6. Plan d'attaque

<Tickets atomiques, dépendances, ordre d'exécution, vérification globale.
Chaque ligne pointe vers `tickets/TICKET-NN-<slug>.md`. Statut initial de chaque
ticket : `à faire` ; aucun ticket ne passe `en cours` avant la validation du PRD.>

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | | — | à faire |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate ciblée au vert, commit référencé).
- [ ] Batterie complète exécutée au ticket de finalisation (et sur changement
      de contrat partagé), preuves consignées.
- [ ] Critères de réussite observés (décrire la preuve : tests, smoke, IRL).
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, `GLOSSARY.md`,
      `brain/` si connaissance durable, docs de référence).
- [ ] Merge vers la branche stable **après accord explicite**.

## 7. Validation et clôture

<Ce qui a été livré, résultats des tests/validations (dates, preuves),
réserves éventuelles, commit de merge, release associée. Rappeler la date de
validation explicite de l'utilisateur.>

<!-- À la clôture : mettre à jour l'état du PRD dans STATUS.md, CHANGELOG.md
     et, le cas échéant, l'index docs/prds/README.md ou docs/process/README.md. -->
