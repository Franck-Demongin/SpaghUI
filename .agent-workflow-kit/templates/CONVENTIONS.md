# CONVENTIONS — {{PROJECT_NAME}}

> Règles et leçons de code du projet, accumulées à partir des échecs et réussites
> réels. **Protocole de lecture** : `AGENTS.md` (pointeur) — lire ce fichier
> avant toute modification de code. Chaque entrée déclare son mode d'application :
>
> - `gate` : mécanisable (lint / types / tests / hook) — la mémoire devient inutile ;
> - `checklist` : critère de revue, ajouté aux critères du ticket concerné ;
> - `jugement` : conscience de l'agent, lue à chaque tâche de code.
>
> **Règle d'or : une règle violée deux fois devient candidate à l'automatisation
> (`gate`) ou à la checklist.** Peu de règles au départ (5 à 8) ; n'ajouter une
> règle qu'à partir d'un incident ou d'une réussite observés.

## Format d'une entrée

```text
## C-NNN — Titre
- Date / Origine : AAAA-MM-JJ — <ticket/commit/incident d'où vient la règle>
- Règle : <énoncé court et impératif>
- Pourquoi : <panne ou réussite observée, factuelle>
- Application : gate | checklist | jugement
- Statut : active | migrée vers <gate/checklist> | dépréciée
```

---

<!-- Les règles ci-dessous sont des graines génériques, datées de l'initiation
     du cadre ({{DATE}}). Relire chacune : adapter l'énoncé au projet, supprimer
     celles qui ne s'appliquent pas, ou les remplacer par les leçons réelles du
     projet. -->

## C-001 — Vérifier la forme réelle avant de décider

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : avant toute décision touchant une API, un format de fichier, une
  config ou un appelant partagé, vérifier la forme réelle (réponse observée,
  code, log, capture) et inventorier les appelants ; ne jamais supposer une
  forme non observée. Si la forme est non observable, le déclarer et s'arrêter
  (ne pas combler par supposition).
- Pourquoi : une hypothèse sur une interface réelle produit des correctifs faux
  ou des diagnostics inutiles ; la vérification est presque toujours moins
  coûteuse que l'aller-retour.
- Application : jugement
- Statut : active

## C-002 — Tâche ardue : analyse, plan validé, puis code

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : face à un critère touchant une sémantique non triviale (système,
  concurrence, format binaire, algorithme), enchaîner : (1) reformuler problème
  et contraintes ; (2) collecter les faits (code, docs internes, brain, web) ;
  (3) énumérer les options avec bénéfices/risques ; (4) proposer un plan détaillé
  et le faire valider avant d'écrire du code ; (5) concevoir la vérification dès
  le départ, validité de la méthodologie incluse. Après un échec de
  vérification : s'arrêter, analyser la cause, choisir — jamais empiler des
  essais succédanés.
- Pourquoi : coder d'abord puis empiler les tests invalides transforme un
  problème en série de fausses pistes.
- Application : jugement
- Statut : active

## C-003 — Périmètre du feu vert, autonomie explicite, merge sur accord

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : distinguer trois notions :
  1. **Feu vert** — acquiescement clair portant sur une **proposition précise** ;
     son périmètre est exactement celui consenti. Un acquiescement générique
     (ou orphelin) n'étend jamais le périmètre par inférence : proposer et
     attendre.
  2. **Mode autonomie** — enchaîner seul les tickets d'un PRD, déclenché
     **uniquement** par une consigne explicite le nommant ; jamais inféré d'un
     feu vert. Dans le doute, ne pas enchaîner. Conditions d'arrêt :
     changement de comportement, échec non mécanique, périmètre qui déborde,
     jugement hors règles pré-agréées.
  3. **Merge** vers la branche stable — **toujours** accord explicite, même PRD
     complet et tickets validés.
- Pourquoi : un ticket non sollicité brouille la revue et casse la garantie
  « un ticket = une action validée ».
- Application : jugement
- Statut : active

## C-004 — Quatre natures, quatre foyers

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : **connaissance** → `brain/` ; **décision** → PRD ou étude en cours
  (résumé pré-PRD dans l'entrée du `BACKLOG.md` seulement) ; **règle/leçon** →
  `CONVENTIONS.md` ; **vocabulaire** → `GLOSSARY.md`. Une décision ne vit jamais
  dans une note de connaissance ; une règle ne vit pas dans `brain/`.
- Pourquoi : les décisions périment avec leur initiative, la connaissance doit
  survivre ; mélanger dégrade les deux.
- Application : jugement (+ checklist : à la rédaction d'un PRD, vérifier que
  ses décisions y sont ; à l'ingest, vérifier qu'aucune décision n'est déposée
  dans `brain/`).
- Statut : active

## C-005 — `STATUS.md` : point de reprise unique, mince, mis à jour à chaque jalon

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : `STATUS.md` est mis à jour **avant de clore tout jalon** (ticket
  validé, PRD mergé, release, décision codifiée, étude close) — ce n'est jamais
  une suite optionnelle. Il reste **mince** (ordre de grandeur ≤ ~150 lignes) :
  état courant + prochaine action + tableau synthétique des chantiers +
  « comment reprendre ». L'historique détaillé vit dans `git log`,
  `CHANGELOG.md` et les dossiers PRD/études.
- Pourquoi : un point de reprise périmé ou obèse égare la reprise à froid.
- Application : checklist (à chaque jalon) + jugement
- Statut : active

## C-006 — Un jalon non tracé n'est pas terminé

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : avant de déclarer une tâche finie, vérifier les traces : notes du
  ticket (`Notes / décisions`), `STATUS.md`, `CHANGELOG.md` si changement
  notable, PRD/étude si décision, `brain/` si connaissance durable, commit
  atomique référencé. Un run terminé non commité n'est pas livré.
- Pourquoi : le travail non tracé s'évapore à la compaction ou au changement de
  session et ne peut pas être repris à froid.
- Application : checklist
- Statut : active

## C-007 — Vérification valide avant conclusion

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : ne jamais conclure « test OK » sans avoir vérifié que le test peut
  échouer (bon environnement, état initial, mocks non complaisants, signaux
  isolés). Toute correction de bug apporte un test de non-régression ou une
  preuve bornée reproductible. Privilégier les tests sans ressources rares
  (GPU, réseau, services) ; les tests lourds sont isolés, bornés et annoncés.
- Pourquoi : une vérification invalide produit une fausse confiance et des
  régressions invisibles.
- Application : checklist + jugement
- Statut : active

## C-008 — Dépendances et environnement : source unique, commandes reproductibles

- Date / Origine : {{DATE}} — initiation du cadre.
- Règle : une seule source de vérité pour les dépendances et versions
  (<!-- ADAPTER : ex. pyproject.toml + uv.lock ; si un requirements.txt coexiste,
  il doit rester synchronisé et pinné -->) ; toute installation passe par le
  gestionnaire du projet ; les commandes de `AGENTS.md` sont copiées de la
  configuration réelle et exécutables sur un clone propre.
- Pourquoi : des commandes ou versions divergentes cassent la reproductibilité
  et la reprise à froid.
- Application : gate (vérification en CI/hook si possible) + checklist
- Statut : active

---

## Règles retirées / migrées

<!-- Tenir ici la liste courte des règles dépréciées ou migrées (numéro, raison),
     ne pas effacer silencieusement une règle. -->
