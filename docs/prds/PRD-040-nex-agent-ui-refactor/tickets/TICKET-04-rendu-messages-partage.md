# TICKET-04 — Mutualiser le rendu des messages et pièces jointes

- PRD : `PRD-040-nex-agent-ui-refactor`
- Statut : validé
- Dépend de : T03
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-040 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Mutualiser le rendu des messages et du bloc live entre Prompt, Code et Chat
(bulles, markdown, segments/thinking, stats, actions, pièces jointes,
compaction, autoscroll) dans un module partagé, sans changement visuel.

## Périmètre

- Créer le(s) module(s) de rendu partagé(s) (proposition :
  `shared/message-view.js`, réutilisant `segments.js`, `thinking.js`,
  `markdown.js`, `message-actions.js`, `message-attachments.js`,
  `context-stats.js`, `compaction.js`, `autoscroll.js`) couvrant :
  - rendu d'un message user/assistant (structure DOM, classes, markdown,
    segments, accordéon thinking, stats, footer, actions copie/édition,
    validation errors, pièces jointes popover/visionneuse) ;
  - rendu du tour live (pending user, timeline segments, flash tool call,
    statut/busy, autoscroll/sticky, badge jump-bottom) ;
  - options par atelier : langue des libellés (T01), actions activées,
    pièces jointes, boutons profil/validation, etc.
- Migrer `ateliers/chat.js`, `ateliers/code.js`, `ateliers/prompt.js` pour
  utiliser ce rendu ; supprimer les fonctions de rendu dupliquées
  (`renderMessages`, `appendMessageNode`, `appendPromptFooter`, live render…)
  et vérifier qu'il ne reste qu'un propriétaire des classes `nxa-msg*`.
- Tests : conserver tous les tests headless/UI existants ;
  ajouter/migrer des tests Node/headless du rendu partagé (message user/
  assistant/live, thinking, pièces jointes, édition, compaction) ; migrer les
  assertions statiques de structure/classes vers le nouveau module ; vérifier
  que les tests historiques de Prompt/Code/Chat restent verts sans
  affaiblissement.
- Mettre à jour les tests de structure web/README si ownership des classes
  change (documentation du possesseur des styles reste PRD-039).

Hors périmètre : changement de rendu/visuel, de classes CSS ou de libellés ;
changement du comportement d'autoscroll ; refonte de l'édition ou des
pièces jointes.

## Plan d'attaque

- Contexte / faits observés : `index.js` porte le rendu Prompt (~250 lignes),
  Chat et Code ont chacun leur rendu de messages/live avec des variantes ;
  plusieurs helpers partagés existent déjà (markdown/segments/thinking/
  actions/attachments/autoscroll) mais l'orchestration DOM est dupliquée.
- Étapes :
  1. Comparer les trois rendus actuels (Prompt/Chat/Code) et identifier le
     socle commun + options.
  2. Extraire `message-view.js` en gardant les classes et structures DOM
     strictement identiques (tests headless de DOM = filet).
  3. Migrer Chat puis Code puis Prompt, en supprimant les anciens rendus.
  4. Vérifier `grep` des classes/structures et passer les tests headless.
- Vérification prévue : tests headless/UI des 3 ateliers + tests dédiés
  rendu ; contrôle visuel IRL (Prompt/Code/Chat, segments, thinking,
  pièces jointes, édition).

## Critères d'acceptation

- [ ] PRD-040 validé par l'utilisateur (date) avant exécution.
- [ ] Rendu messages/live partagé consommé par les 3 ateliers ; plus de
      duplication d'orchestration DOM correspondante.
- [ ] DOM/classes/libellés identiques ; tests headless et statiques migrés au
      vert.
- [ ] Gates `custom_packs/tests` + `node --check` au vert ; traces et commit
      atomique `[PRD-040/TICKET-04]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `commit T04`.

- <Journal de reprise : options retenues, écarts DOM constatés.>
