# TICKET-02 — Section Sessions : bouton icône, liste aérée et menu Renommer/Supprimer

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Refondre la section Sessions : bouton Nouvelle session icône+tooltip dans la
sidebar, suppression du bouton Delete global, liste aérée deux lignes avec
menu `⋯` Renommer/Supprimer et modal de confirmation.

## Périmètre

- `chat.js`/`atelier-template.js` :
  - bouton **Nouvelle session** icône (ex. `+`) + tooltip dans la section
    Sessions (sidebar) ; suppression du bouton **Delete** (toolbar principale
    nettoyée) ;
  - liste sobre et aérée : deux lignes par entrée — titre (`title`, sans
    fallback pour anciennes sessions) puis
    métadonnées (date/heure, nb de messages ; provider/model en tooltip/compact
    si place) ; session active discrète (`aria-current`) ; clic charge ;
  - icône discrète `⋯` à droite : menu **Renommer** / **Supprimer** ;
    - Renommer : champ/modal prérempli (validation 1–120), `POST .../session/rename`,
      mise à jour titre/liste ;
    - Supprimer : modal de confirmation (nom de session, Annuler/Supprimer),
      route delete existante, fallback après suppression (session suivante ou
      brouillon), feedback ;
  - actions désactivées pendant un tour actif ; sidebar fermée : icône section
    rouvre/déplie Sessions ; accordéon exclusif/footer conservés.
- Tests statiques + headless (liste 2 lignes, menu, rename, modal delete
  annuler/confirmer, fallback, désactivation tour, toolbar sans Delete) ;
  `node --check`.

Hors périmètre : brouillon différé (T03), états/accessibilité avancés (T04),
providers/modèles (PRD-032), suppression directe sans confirmation.

## Plan d'attaque

- Contexte / faits observés : `chat.js` `renderSidebar`, `newSession`,
  `deleteSession`, `refreshSessions`, `loadSession` ; template sections
  exclusives/icônes ; API sessions (T01 ajoute `title`).
- Étapes : bouton icône → structure d'entrée deux lignes + menu → modales
  rename/delete → fallback/état → tests.
- Vérification prévue : test qui échoue si Delete est encore dans la toolbar,
  si une entrée n'a pas titre/meta/menu, si Supprimer n'ouvre pas de modal, ou
  si le fallback après suppression est faux.

## Critères d'acceptation

- [x] PRD-031 validé par l'utilisateur avant exécution.
- [x] Bouton Nouvelle session icône+tooltip dans la sidebar ; Delete global
      supprimé ; liste deux lignes aérée avec titre/métadonnées.
- [x] Menu `⋯` Renommer/Supprimer fonctionnel ; modal de confirmation
      suppression ; renommage persistant ; fallback après suppression.
- [x] Tests ajoutés ; gates au vert ; Prompt/Code intacts.
- [x] Traces mises à jour ; commit atomique `[PRD-031/TICKET-02]`.

## Notes / décisions

- Le brouillon local (T03) remplacera la création immédiate ; coordonner
  `newSession` avec T03.

## Notes / décisions (exécution)

- Gabarit : en-tête de section avec zone d'actions (`addAction`), toolbar
  masquée automatiquement quand vide, styles liste sobre deux lignes + menu +
  modale ajoutés dans le style du gabarit.
- Chat : bouton `+` icône + tooltip `New session` dans l'en-tête de section
  `Sessions` ; suppression du slot toolbar et du bouton Delete ; liste en
  lignes `.nxa-session-row` (titre + méta date/nb messages, tooltip
  provider/model), menu `⋯` Rename/Delete, modales Renommer/Supprimer avec
  confirmation, `deleteSession(id)` avec sélection de remplacement.
- Tests : `test_nex_agent_ui_sessions.py` + `nex_agent_chat_sessions_check.mjs`
  (Playwright headless : action sidebar, lignes, menu, rename, modal
  delete annuler/confirmer/fallback) et tests UI existants mis à jour.
