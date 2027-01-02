# TICKET-02 — Extraire l'atelier Prompt de `index.js` vers `ateliers/prompt.js`

- PRD : `PRD-040-nex-agent-ui-refactor`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-040 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Sortir tout le pane et la logique de l'atelier Prompt de `nex_agent/index.js`
vers `web/nex_agent/ateliers/prompt.js`, monté via le registre d'ateliers, avec
parité de comportement.

## Périmètre

- Créer `web/nex_agent/ateliers/prompt.js` :
  - montage du pane Prompt (`createLegacyPromptPane` et HTML associé) via
    `mount(container, api)` ;
  - logique sessions (new/list/delete/load), inputs source/instructions,
    badges/warnings, pièces jointes images (upload, add render), envoi/poll/
    stop, validation de prompt, compaction, profils, actions/footer messages
    — tout ce qui today vit dans `index.js` pour l'atelier Prompt.
- Enregistrer l'atelier Prompt dans le registre avec son `mount` (comme Code
  et Chat) ; `index.js` se contente de laisser le registre monter le pane.
- Retirer d'`index.js` le HTML/les fonctions de l'atelier Prompt une fois les
  consommateurs migrés ; conserver les helpers d'état strictement partagés
  dans les modules dédiés (T03/T04 les reprendront).
- Adapter les tests statiques qui cherchaient le HTML/les fonctions du pane
  Prompt dans `index.js` ; les tests headless/UI restent la référence de
  comportement. Ajouter/migrer un test headless ciblé Prompt (sessions,
  envoi/poll simulé, validation/compaction) si la couverture existante
  dépendait du source.

Hors périmètre : mutualisation session/tour et rendu (T03/T04), simplifier les
branches shell/onglets (T05), tout changement visuel ou de libellé.

## Plan d'attaque

- Contexte / faits observés : `index.js` contient `createLegacyPromptPane` +
  ~25 fonctions de l'atelier Prompt ; le registre supporte déjà `mount` ;
  Prompt est déclaré `legacy: true` et monté en dur dans `createModal`.
- Étapes :
  1. Déplacer le HTML du pane Prompt dans `ateliers/prompt.js` avec un point
     d'entrée `mount` et un état local (pas de nouvelles globales).
  2. Déplacer pas à pas les fonctions Prompt ; à chaque groupe, vérifier les
     références restantes dans `index.js`.
  3. Brancher le montage via le registre ; retirer les branches Prompt en dur
     du shell si elles deviennent inutiles (sans toucher Code/Chat).
  4. Migrer les assertions statiques vers `ateliers/prompt.js` ; passer les
     tests Node/headless.
- Vérification prévue : tests headless Prompt + statiques existants migrés,
  `node --check`, `custom_packs/tests` complet, contrôle IRL du Prompt
  (session, envoi, image, validation, compaction).

## Critères d'acceptation

- [ ] PRD-040 validé par l'utilisateur (date) avant exécution.
- [ ] `ateliers/prompt.js` porte l'atelier Prompt, monté via le registre ;
      `index.js` ne contient plus sa logique.
- [ ] Comportement et textes identiques ; tests migrés/ajoutés au vert.
- [ ] Gates `custom_packs/tests` + `node --check` au vert ; traces et commit
      atomique `[PRD-040/TICKET-02]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `e289a57`.

- <Journal de reprise : fonctions déplacées, dépendances restantes vers
  `index.js`.>
