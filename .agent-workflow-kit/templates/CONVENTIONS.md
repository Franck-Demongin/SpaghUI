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

## C-002 — Tâche non triviale ou initiative : analyse, plan validé, puis code

- Date / Origine : {{DATE}} — initiation du cadre ; précisé après un incident de
  cadrage (implémentation lancée sans validation préalable).
- Règle : face à toute tâche non triviale (sémantique système, format, UI,
  architecture) ou à toute initiative (PRD, étude, branche, PR), enchaîner :
  (1) reformuler problème + contraintes ; (2) collecter les faits (code, docs
  internes, brain, web) ; (3) énumérer les options avec bénéfices/risques ;
  (4) proposer un cadrage/plan détaillé (périmètre, fichiers, vérification) et le
  faire valider **avant** d'écrire du code, créer une branche ou commiter ;
  (5) concevoir la vérification dès le départ. Après un échec de vérification :
  s'arrêter, analyser la cause, choisir — jamais empiler des essais succédanés.
- Articulation avec le mode autonome (C-003) : en mode autonome, la validation
  du plan est portée par le PRD et les tickets validés (section « Plan
  d'attaque » du ticket) ; si un ticket ardu se présente sans plan validé en son
  sein, s'arrêter et demander.
- Pourquoi : coder d'abord ou enchaîner cadrage → code sans validation transforme
  un problème en série de fausses pistes et prive l'utilisateur de sa revue.
- Application : jugement
- Statut : active

## C-003 — Une requête, une action ; feu vert à périmètre déterminé (mode autonome sur consigne explicite)

- Date / Origine : {{DATE}} — initiation du cadre ; durci après un incident de
  cadrage (PRD/tickets + branche + code + commits sans validation).
- Règle : l'agent agit dans le périmètre autorisé et **ne l'étend jamais par
  inférence**. Quatre notions distinctes, à ne pas confondre :
  1. **Feu vert** — acquiescement clair portant sur une **proposition précise** ;
     son périmètre est exactement celui de la proposition consentie. Un impératif
     **orphelin** (« continue », « ok », « bien », « vas-y » ou une demande de
     cadrage sans proposition préalable) n'est pas un feu vert : reconnaître,
     **proposer en décrivant le périmètre (quoi, fichiers, vérification, suite)**,
     attendre. Si l'acquiescement **conditionne, nuance, ou ne couvre qu'une
     partie** de la proposition, le feu vert s'arrête là où l'accord explicite
     s'arrête.
  2. **Cadrage ≠ implémentation** — le cadrage (étude, PRD, tickets, périmètre,
     plan) et l'exécution (branche, code, tests, commits) sont **deux actions
     distinctes**. L'agent propose le cadrage (dans la réponse ou un PRD à l'état
     `brouillon`, tickets `à faire`) puis **s'arrête et attend l'accord explicite
     de l'utilisateur**. Il ne crée **aucune** branche, n'écrit aucun code et ne
     commite aucun ticket avant validation explicite du cadrage/PRD (passage à
     `validé`, champ « Validé par l'utilisateur le » renseigné). Un PRD `brouillon`
     est une proposition, pas un ordre d'exécution.
  3. **Mode autonomie** — enchaîner seul les tickets d'un PRD **validé**, sans
     point d'étape intermédiaire. Mode **distinct**, déclenché **uniquement** par
     une consigne explicite nommant le mode ou l'enchaînement (« travaille en
     autonomie », « enchaîne les tickets et rapporte à la fin », « mode autonome
     activé ») ; il n'est **jamais inféré** d'un feu vert sur la tâche ni d'un PRD
     validé. Un acquiescement générique (« vas-y », « ok, c'est bon pour moi »,
     « proposition acceptée ») ne le déclenche **pas** : à défaut de consigne
     claire, demander des précisions et attendre. **Dans le doute, ne pas
     enchaîner.** Une fois accordé : dépendances respectées, gates au vert par
     ticket, un commit par ticket, `STATUS.md` à jour ; arrêt à la consommation du
     **dernier ticket**, rapport des modifications et **remise de la main** pour
     validation finale.
  4. **Merge / push / PR** — merge vers la branche stable, `git push` et PR vers
     un dépôt distant : **toujours** l'accord explicite de l'utilisateur, quel que
     soit le mode, même PRD complet et tickets validés. L'agent prépare, teste,
     vérifie et propose.
- Conditions d'arrêt du mode autonome : l'agent s'arrête et demande si (a) un
  changement de comportement devient nécessaire, même minime ; (b) un test échoue
  pour une raison non mécanique ou l'oracle doit changer au-delà d'une
  redirection mécanique de cible ; (c) le périmètre grossit hors PRD ; (d) un
  jugement hors règles pré-agréées est requis. Escalade **événementielle**, pas
  comptable.
- Pourquoi : un ticket non sollicité brouille la revue et casse la garantie
  « un ticket = une action validée » ; passer d'un cadrage à une solution
  implémentée et commitée sans feu vert prive l'utilisateur de la décision de
  périmètre.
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

## C-009 — Fork : intégration locale automatique de la branche de travail

- Date / Origine : {{DATE}} — adaptation fork/worktree (optionnelle, à garder si
  le projet utilise un worktree PR et une branche locale d'intégration).
- Règle : si le dépôt est un fork avec un worktree PR et une branche locale
  d'intégration (ex. `main` du workspace principal), chaque commit d'une branche
  de travail (`feat/*`/`fix/*`) est **intégré dans la branche locale après chaque
  commit** (au plus tard après chaque ticket validé), dès gates vertes et branche
  locale propre : `merge --no-ff` local, **sans push**. Conflit → `merge --abort`,
  s'arrêter et demander. Ne jamais réécrire (amend/rebase) une branche déjà
  intégrée. `git push`, PR et merge amont restent sur accord explicite (C-003).
  Après merge amont : fetch + merge upstream dans la branche locale, puis cleanup.
- Pourquoi : le serveur/workspace de dev doit servir le code courant ; sans
  intégration, la branche locale et le worktree divergent.
- Application : gate (outil de contrôle/merge local) + checklist (vérifier que la
  branche locale contient chaque commit de travail).
- Statut : active

---

## Règles retirées / migrées

<!-- Tenir ici la liste courte des règles dépréciées ou migrées (numéro, raison),
     ne pas effacer silencieusement une règle. -->
