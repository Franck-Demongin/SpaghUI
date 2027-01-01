# TICKET-03 — Cycle de vie différé : brouillon local et création au premier message

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : à faire
- Dépend de : T01, T02
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Ne plus créer de session backend au clic Nouvelle session : état brouillon
local, puis création avec titre auto généré au premier message.

## Périmètre

- `chat.js` :
  - `newSession` : passe en **brouillon** (`state.draft=true`, `state.session=null`,
    `state.sessionId=""`, chat/composer/pièces jointes vidés, pas de `POST
    /session/new`, aucune entrée créée) ; les sélecteurs affichent les défauts
    payload (ou config par défaut) sans session ; le brouillon n'est pas dans
    la liste et n'est pas persisté (pas de clé localStorage) ;
  - premier envoi (`sendMessage`) en brouillon : conserve le message optimiste,
    crée la session avec la config sélectionnée via `/session/new` **avec un
    titre auto généré du premier message** (déterministe : normalisé, première
    ligne/tronqué ~60 chars, fallback `New session`), puis envoie `/chat` ;
    la liste est rafraîchie et la nouvelle session apparaît titrée ; aucun
    doublon de message ;
  - abandon du brouillon si changement de session/click Nouvelle session/
    fermeture sans envoi : rien persisté ; `refreshSessions` ne remplace pas un
    brouillon actif par une session existante ; sélection d'une session
    existante quitte le brouillon ;
  - cas limites : `/compact` sans session ne crée rien ; erreur de création/
    envoi : brouillon conservé avec message/erreur, pas de session vide ;
  - persistance session active PRD-026 inchangée pour les sessions réelles.
- Tests statiques + headless : aucun POST `/session/new` au clic Nouvelle
  session ; création+envoi+titre au premier message ; abandon brouillon sans
  session ; nouvelle session après brouillon ; reprise session existante ;
  erreur ; aucune session vide dans la liste.

Hors périmètre : génération LLM du titre, backend titre/rename (T01), menu/
modal (T02), états/accessibilité (T04), providers/modèles (PRD-032).

## Plan d'attaque

- Contexte / faits observés : `chat.js` `newSession`/`ensureSession`/
  `createSession`/`sendMessage`/`refreshSessions`/`loadSession`, message
  optimiste PRD-029, payload sessions T01.
- Étapes : introduire l'état brouillon → adapter rendu/liste/sélecteurs →
  création+titre au premier envoi → cas limites → tests headless.
- Vérification prévue : test qui échoue si `/session/new` est appelé avant le
  premier message, si une session vide apparaît, ou si le titre auto manque à
  la création.

## Critères d'acceptation

- [ ] PRD-031 validé par l'utilisateur avant exécution.
- [ ] Nouvelle session = brouillon local sans session backend ; premier
      message → création avec titre auto + envoi ; aucune session vide.
- [ ] Abandon/changement/erreur gérés ; sessions existantes/PRD-026 intactes.
- [ ] Tests headless ajoutés ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-031/TICKET-03]`.

## Notes / décisions

- Règle de titre auto v1 validée : normaliser le premier message (première
  ligne non vide, espaces compactés, ~60 chars + `…`), fallback `New session`
  uniquement si le texte normalisé est vide ; génération LLM = backlog.
