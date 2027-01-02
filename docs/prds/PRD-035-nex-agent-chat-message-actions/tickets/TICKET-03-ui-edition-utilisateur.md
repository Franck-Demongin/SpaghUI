# TICKET-03 — Chat : édition inline d'un message utilisateur et régénération

- PRD : `PRD-035-nex-agent-chat-message-actions`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-035 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Permettre dans Chat l'édition inline d'un message utilisateur persisté, avec
sauvegarde qui tronque l'historique postérieur, relance la génération sur le
message modifié et reconstruit l'affichage depuis la session mise à jour.

## Périmètre

- `custom_packs/nex/web/nex_agent/shared/message-actions.js` : support générique de
  l'action `Edit` (icône/tooltip, état éditeur, callbacks) pour tous les ateliers.
- `custom_packs/nex/web/nex_agent/ateliers/chat.js` (premier câblage) :
  - bouton `Edit` dans la barre d'actions T01 pour les messages user persistés
    avec `entry_id` (absent/désactivé sur pending user, brouillon et pendant un
    tour actif/envoi/compaction/upload) ;
  - éditeur inline (textarea préremplie, `Save & regenerate`, `Cancel`,
    mention des messages postérieurs supprimés, une seule édition à la fois) ;
  - clavier/accessibilité (`Ctrl/Cmd+Enter`, `Échap`, focus restitué, labels
    anglais, sauvegarde désactivée si vide) ;
  - appel `POST /api/nex_agent/chat/session/edit`, état occupé, affichage
    optimiste du message édité en attente et de l'historique tronqué, suivi du
    tour via `/poll`, `loadSession`/`refreshSessions` à la fin, gestion
    d'erreur (validation → restauration éditeur/historique ; génération →
    message édité conservé) ;
  - conservation visuelle des pièces jointes de la cible (non éditables),
    titre inchangé, mise à jour du rail PRD-034/scroll/badge après reconstruction.
- `custom_packs/nex/web/nex_agent/atelier-template.js` : styles éditeur/boutons
  et états désactivés discrets.
- `custom_packs/tests` : tests headless avec route d'édition mockée (bouton
  selon état, ouvrir/annuler/Échap, clavier, vide, garde tour actif, succès
  troncature + stream + reload session, erreur validation, échec génération,
  pièces jointes, non-régression rail/autoscroll/badge/sessions).

Hors périmètre : backend (T02), copie (T01), édition des pièces jointes,
Prompt/Code legacy.

## Plan d'attaque

- Contexte / faits observés : `renderMessages` reconstruit les messages depuis
  `state.session.messages` ; `userTurnElement` est aussi utilisé pour
  `state.pendingUser` ; le flux `sendMessage`/`pollTurn` gère déjà pending,
  démarrage de tour, polling et `loadSession` final ; les actions de session
  sont désactivées pendant un tour actif.
- Étapes :
  1. Ajouter le bouton `Edit` et l'état d'édition locale (id cible, texte,
     focus) sans casser le rendu user/attachments ni les ancres rail.
  2. Au clic : remplacer le contenu de la bulle par le formulaire inline,
     câbler Échap/Ctrl+Enter/Save/Cancel et les états occupés/désactivés.
  3. À la sauvegarde : appeler la route d'édition, appliquer la session
     tronquée + pending user (contenu édité, attachments conservés), lancer
     `pollTurn` sur le `turn` retourné, laisser le sticky suivre le stream,
     puis `loadSession`/`refreshSessions` ; gérer les erreurs sans corruption.
  4. Ajouter les tests headless et mettre à jour les tests existants impactés.
- Vérification prévue : tests headless Playwright (route mockée, session
  fictive), `node --check`, puis gates complètes.

## Critères d'acceptation

- [ ] PRD-035 validé par l'utilisateur (date) avant exécution.
- [ ] `Edit` uniquement sur message user persisté ; désactivé pendant
      génération/occupation, avec garde backend en secours.
- [ ] Éditeur inline accessible au clavier, sauvegarde vide bloquée, annulation
      sans effet de bord, un seul éditeur ouvert.
- [ ] Sauvegarde réussie : historique postérieur supprimé, message édité
      conservé/affiché, nouvelle réponse streamée suivie, session/liste
      rechargées, rail/autoscroll/badge cohérents.
- [ ] Erreur validation : aucun changement d'historique ; échec génération :
      message édité conservé + erreur visible.
- [ ] Tests ajoutés/mis à jour + gates au vert ; traces et commit atomique
      `[PRD-035/TICKET-03]`.

## Notes / décisions

- Édition inline Chat (éditeur `.nxa-msg-edit-*`, `Save & regenerate`/`Cancel`, `Ctrl/Cmd+Enter`/`Échap`, focus, garde busy, erreur sans mutation, pièces jointes en lecture seule, stream + reload session/liste) ; tests headless/statiques ; commit `2275f39`. UX exacte du bouton de sauvegarde et du
  message d'avertissement à confirmer au cadrage.
