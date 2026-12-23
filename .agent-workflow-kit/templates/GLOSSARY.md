# GLOSSARY — Vocabulaire du projet {{PROJECT_NAME}}

> **Source unique du vocabulaire.** Ce fichier normatif définit *le sens des mots*
> du projet, rangés par catégorie d'usage. Pour chaque terme : le terme canonique,
> sa définition, et les **variantes à éviter**. En cas de doute, ce fichier fait foi.
>
> **Frontières (ne pas confondre)** :
> - `GLOSSARY.md` (ici) — **le sens des mots** ;
> - `CONVENTIONS.md` — **les règles de code et de process** (C-NNN) ;
> - `brain/` — **la connaissance ingérée** (faits, concepts, leçons) ;
> - PRD / études — **les décisions** d'une initiative.
>
> **Maintenance** : document vivant — tout terme forgé dans un PRD, une étude ou
> une discussion de design y est **ajouté** (ou signalé s'il contredit une entrée
> existante). Ne pas y déposer de règles ni de connaissance.

Dernière mise à jour : {{DATE}}.

---

<!-- ADAPTER : remplacer/ajouter les catégories et termes propres au projet.
     Format suggéré :
     **Terme canonique** — définition courte et précise.
     - À éviter : <synonymes ambigus ou faux amis>.
     Exemple minimal ci-dessous ; supprimer si non pertinent. -->

## 1. Pilotage du projet

**Jalon** — Étape notable (ticket validé, PRD mergé, release, décision
codifiée, étude close) qui impose la mise à jour de `STATUS.md`.
- À éviter : « milestone » pour désigner un simple commit.

**PRD (Product Requirements Document)** — Spécification d'une initiative :
contexte, périmètre inclus/exclus, contraintes, décisions, tickets.
- À éviter : « spec » vague, « doc de design » pour un document qui tranche le
  périmètre.

**Ticket** — Action atomique d'un PRD, un commit, avec critères d'acceptation et
section « Notes / décisions ».
- À éviter : « issue » pour un ticket du PRD, « tâche » quand elle couvre
  plusieurs commits.

**Étude** — Document d'exploration/arbitrage (sans tickets), en amont ou hors
initiative produit.
- À éviter : « PRD allégé ».

**Backlog** — Vivier d'idées anonymes (`BACKLOG.md`) ; à ne pas confondre avec
le « Backlog » d'un PRD (propositions écartées dans son cadre).

**Feu vert** — Accord explicite portant sur une proposition précise ; son
périmètre est exactement celui consenti. Un impératif orphelin (« ok »,
« vas-y », « continue » sans proposition préalable) n'est pas un feu vert :
proposer en décrivant le périmètre et attendre.

**Cadrage** — Proposition de périmètre/plan (étude, PRD `brouillon`,
tickets `à faire`). Action distincte de l'implémentation : l'agent
s'arrête après le cadrage et attend l'accord explicite de l'utilisateur.

**Gate PRD** — Point d'arrêt obligatoire entre `brouillon` et l'exécution :
le PRD doit passer à `validé` (date de validation utilisateur) avant toute
branche, tout code et tout commit de ticket.

**Intégration locale** — Merge `--no-ff` d'une branche de travail
(`feat/*`/`fix/*`) dans la branche locale d'intégration (ex. `main` du workspace
principal) après chaque commit, sans push, pour que le serveur de dev serve le
code courant (C-009).

**Mode autonomie** — Enchaînement des tickets d'un PRD sans point d'étape,
déclenché uniquement par une consigne explicite le nommant.

**Gate** — Vérification mécanique bloquante (lint, types, tests, hook, CI).

**Checklist** — Critère de revue ajouté aux tickets concernés.

**Jugement** — Règle de conscience relue à chaque tâche de code.

## 2. Connaissance (brain)

**Brain / second cerveau** — Base de connaissances du projet versionnée dans
`brain/` : sources brutes immuables, notes wiki, index généré, log.

**Ingest / query / lint / revise** — Opérations du brain : dépôt et résumé d'une
source ; réponse sourcée et re-fichage ; contrôle de santé ; correction tracée.

**Reprise à froid** — Reprendre le travail à partir du seul dépôt, sans
historique de conversation.

## 3. Domaine

<!-- ADAPTER : 5 à 15 termes propres au métier du projet. -->
