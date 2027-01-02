# TICKET-03 — Mutualiser le cycle session/tour (Prompt, Code, Chat)

- PRD : `PRD-040-nex-agent-ui-refactor`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-040 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Extraire le cycle session/tour commun aux trois ateliers (chargement/création
de session, envoi optimiste, polling/streaming, stop, compaction, édition,
états busy/erreur) dans des modules partagés consommés par Prompt, Code et Chat.

## Périmètre

- Créer le(s) module(s) partagé(s) (proposition : `shared/session-client.js`
  pour les appels session/turn + `shared/turn-controller.js` pour l'état de
  tour, le polling et les transitions) couvrant :
  - chargement/nouvelle/renommage/suppression/reset de session, restauration
    de config, session active vs brouillon ;
  - envoi d'un message (optimiste/pending user), suivi de tour
    (`POST /chat` + polling `/poll`, phases, statuts, stats, compaction),
    stop, `Save & regenerate` (édition), garde tour actif, gestion d'erreurs
    et notifications ;
  - hooks/options pour les spécificités : Prompt (profil/validation/
    finalize), Code (HITL/approbations, sandbox, tools), Chat (sidebar
    sessions, recherche/pagination, web tools, notifications).
- Refactorer `ateliers/chat.js`, `ateliers/code.js` et `ateliers/prompt.js`
  pour consommer ce contrôleur au lieu de leurs boucles/états dupliqués ;
  supprimer les états et fonctions devenus redondants dans chaque atelier.
- Tests : tests headless existants des 3 ateliers au vert ; ajouter des tests
  Node/headless du contrôleur (séquences envoi→poll→stream→fin, stop, erreur,
  compaction, édition, brouillon) ; migrer les assertions statiques touchées.

Hors périmètre : rendu DOM des messages (T04), simplification du shell
`index.js` (T05), changement d'API HTTP/backend, nouveaux comportements.

## Plan d'attaque

- Contexte / faits observés : Chat, Code et Prompt réimplémentent chacun
  l'envoi/poll/stop/chargement de session avec des variantes
  (états, libellés, garde busy) ; les tests headless simulent `fetch` et le
  DOM.
- Étapes :
  1. Cartographier les trois cycles actuels (fonctions, états, endpoints
     appelés, transitions) et lister les différences réelles à paramétrer.
  2. Extraire le noyau commun sans changer les séquences d'appels réseau ni
     les états visibles.
  3. Migrer un atelier à la fois (Chat puis Code puis Prompt), en gardant les
     tests headless verts après chaque migration.
  4. Supprimer le code dupliqué résiduel et les états morts.
- Vérification prévue : tests headless des 3 ateliers + nouveaux tests
  unitaires contrôleur ; preuve qu'un scénario (stop en cours de stream,
  édition pendant busy, erreur de poll) garde le même comportement ; IRL.

## Critères d'acceptation

- [ ] PRD-040 validé par l'utilisateur (date) avant exécution.
- [ ] Cycle session/tour mutualisé consommé par Prompt, Code et Chat ; plus de
      logique dupliquée correspondante dans les ateliers.
- [ ] Tests headless/unitaires au vert (scénarios de cycle couverts) ;
      assertions statiques migrées.
- [ ] Gates `custom_packs/tests` + `node --check` au vert ; traces et commit
      atomique `[PRD-040/TICKET-03]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `5162109`.

- <Journal de reprise : cartographie des différences, hooks retenus.>
