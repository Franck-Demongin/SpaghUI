# docs/etudes/ — le mécanisme « étude »

Études exploratoires (hors initiative produit déjà cadrée), plus légères qu'un
PRD : **pas de tickets**, le livrable est un document de synthèse (+ une
implémentation légère si elle est validée). Ce fichier rappelle la conduite ; il
oriente et renvoie.

- **Template** : [`templates/ETUDE.md`](templates/ETUDE.md) — 7 sections
  (Demande, Recherches, Analyse de faisabilité, Proposition, Décisions,
  Implémentation et tests, Suites possibles).
- **Numérotation** : `ETUDE-NNN`, **compteur propre** (distinct du `PRD-NNN`
  partagé), attribuée **au lancement** (prochain libre = max existant + 1).
- **Emplacement** : un dossier par étude — `ETUDE-NNN-<slug>/ETUDE.md`.

## Quand une étude, quand un PRD ?

| | **Étude** (ici) | **PRD** (`docs/prds/`, `docs/process/`) |
|---|---|---|
| Intention | creuser, comprendre, arbitrer (exploratoire) | construire une initiative définie |
| Périmètre | sujet flou/vaste, ou processus/outillage hors produit | produit (`feat`/`tech`/`docs`) ou process outillé |
| Tickets | non | oui (atomiques) |
| Livrable | document de synthèse (+ implémentation si validée) | code + tests |

L'étude sert aux idées **trop vastes, floues, ou explorant des directions
intactes** — ou aux notions complexes à creuser **avant** tout PRD.
**Garde-fou** : l'étude ne doit pas devenir le moyen de *différer* une décision
qu'on pourrait trancher maintenant. Le choix étude-vs-PRD émerge de la discussion
à la saisie (jugement, pas règle mécanique) ; une entrée du `BACKLOG.md` peut
porter une suite suggérée.

**Étude de capacité** : si l'objet est une capacité qui pourrait devenir produit,
l'étude reste légitime ; le PoC demeure hors produit (script), la question
produit est arbitrée en §7, et un PRD peut être lancé après validation.

## Cycle de vie

> **Gate C-003** : une étude naît `brouillon` et reste une proposition ; aucune
> implémentation (§6), branche ou commit de code avant validation explicite de
> l'utilisateur.

1. **Lancement** — créer `ETUDE-NNN-<slug>/ETUDE.md` depuis le template,
   remplir §1 (Demande) ; retirer/marquer l'entrée du `BACKLOG.md` le cas
   échéant ; mettre à jour `STATUS.md`.
2. **Recherches** (§2) — via le skill `documentaliste` : brain d'abord
   (`INDEX.md` → `notes/` → `raw/`), puis web (toute recherche web est
   **ingérée** avant d'être citée, pour que la citation repose sur une base
   tracée).
3. **Analyse** (§3) — faisabilité, contraintes, risques, options. Tâche ardue :
   cf. `CONVENTIONS.md` C-002 (plan validé avant code).
4. **Proposition + décisions** (§4–§5) — solution retenue, arbitrages ; les
   décisions vivent au §5, pas dans le brain.
5. **Implémentation** (§6) si validée — PRD si l'initiative est définie (surtout
   avec impact produit), sinon implémentation légère ; tests.
6. **Suites possibles** (§7) — renvois vers PRD/BACKLOG.

**Granularité des tours** — un lancement ne se limite pas à §1 : selon la
demande, l'agent peut enchaîner §1–§4 en laissant §5 (décisions) ouvert. À
l'intake, trier les points ouverts — **bloquants** (demander), **non bloquants**
(procéder avec un défaut documenté + §5), **arbitrages** (résoudre et surfacer,
veto-able).
