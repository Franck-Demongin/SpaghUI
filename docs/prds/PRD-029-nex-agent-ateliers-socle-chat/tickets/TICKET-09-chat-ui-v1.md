# TICKET-09 — Atelier Chat UI v1

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T04, T05, T06, T08
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Livrer l'atelier Chat v1 dans l'UI (module branché sur le gabarit commun),
premier consommateur réel des notifications, pièces jointes, PoC outil et
sessions scopées.

## Périmètre

- `custom_packs/nex/web/nex_agent/ateliers/chat.js` (nouveau) : module
  enregistré via le registre, consommant le gabarit (T08) et les capacités Chat.
  - Sessions : sidebar/historique via `/api/nex_agent/chat/sessions`, New
    session (`.../session/new`), Delete, sélection de session active ; clé
    `localStorage` `spaghui.nex-agent.session.chat.<nodeId>` ; restauration
    après Close/Open et reload.
  - Configuration : sélecteurs provider/modèle/thinking en **projection de la
    session** (PRD-026) ; changement immédiat via
    `POST /api/nex_agent/chat/session/config`, verrouillés pendant un tour
    actif, retour aux valeurs de session en cas d'erreur ; sans session,
    défauts du payload providers.
  - Tour : composer auto-extensible, bouton unique Envoyer/Arrêter (icônes),
    `POST /api/nex_agent/chat/chat` + polling `.../poll`, `.../stop`,
    messages Markdown/segments/thinking/stats/auto-scroll/compaction (modules
    `web/shared/` existants), `Ctrl+Enter`.
  - Pièces jointes (T05) : bouton image (PNG/JPEG/WebP) + bouton/input fichier
    texte, upload via `POST /api/assets` / `POST /api/files` puis métadonnées
    d'attachement ; chips avec retrait, compteur max 4, erreurs explicites ;
    avertissement capacité vision si modèle sans vision.
  - Notifications (T04) : toasts globaux pour info/succès/avertissement/erreur,
    statut atelier intégré au gabarit.
  - Outil PoC (T06) : ligne éphémère `tool_call: <nom>` pendant un tour (sans
    persistance dans le fil, comme Code), avertissement non bloquant si le
    modèle n'a pas la capacité `tools`.
  - Onglet **Chat en premier** (ordre payload) et défaut des nouveaux nœuds
    (T03) ; aucun profil de prompt, aucune validation/finalisation, aucun
    sandbox/HITL/viewer.
- Tests : `custom_packs/tests/test_nex_agent_ui_chat.py` (statique : endpoints
  scopés `chat`, boutons/états, capacités, toasts, aucune fuite `/api/nex_agent/prompt`
  ni code atelier), helpers Node si extraits ; `node --check` ; non-régression
  des tests UI Prompt/Code.

Hors périmètre : outils web réels (PRD-030), profils/validation/sandbox/HITL,
pièces jointes pour Prompt/Code, migration de Prompt/Code, cœur.

## Plan d'attaque

- Contexte / faits observés : endpoints `/api/nex_agent/chat/*` générés (T01) ;
  `code.js` implémente déjà session/tour/composer/approbation séparément ;
  `index.js` gère la projection de configuration session pour Prompt
  (`/api/nex_agent/prompt/session/config`) ; `web/shared/` fournit autoscroll,
  markdown, segments, thinking, context-stats, compaction, session-state.
- Étapes : enregistrer le module Chat → monter le gabarit avec capacités Chat →
  brancher sessions/config/tour/streaming → pièces jointes + notifications +
  ligne tool → tests statiques/Node et non-régression.
- Vérification prévue : tests qui échouent si Chat appelle un endpoint hors
  scope, si les sélecteurs ne projettent pas `state.session`, si le bouton
  unique Envoyer/Arrêter perd un état, ou si les pièces jointes dépassent 4 ou
  acceptent un PDF ; recette IRL bornée en T10.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Atelier Chat opérationnel : sessions sidebar, nouveau/suppression,
      session active persistée, composer Envoyer/Arrêter, rendu messages
      (Markdown/segments/thinking/stats/auto-scroll), compactage disponible.
- [x] Config provider/modèle/thinking possédée par la session, projection
      immédiate, verrou tour actif (PRD-026).
- [x] Pièces jointes images + texte (max 4, refus explicites), toasts
      notifications, ligne tool éphémère, dégradation `tools=false` propre.
- [x] Chat premier/défaut nouveaux nœuds effectif ; Prompt/Code sans régression.
- [x] Tests ajoutés ; gates au vert ; `node --check` OK.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket.
- [x] Commit atomique référencé `[PRD-029/TICKET-09]`.

## Notes / décisions

- **Amendement IRL 2027-01-01 (message utilisateur optimiste)** : le message
  utilisateur n'apparaissait qu'à la fin du tour (via rechargement session).
  Ajout d'un message optimiste `state.pendingUser` rendu immédiatement au clic
  Envoyer (avant `ensureSession`/POST `/chat`), avec pièces jointes ;
  `historySignature` inclut l'état pending ; réconciliation/dédoublonnage au
  rechargement de session (`hasUserMessage`) ; conservation du message en cas
  d'erreur d'envoi et nettoyage sur nouvelle session/suppression/changement de
  session. Test headless dédié `test_nex_agent_chat_optimistic.py`
  (`nex_agent_chat_optimistic_check.mjs`) : bulle visible avant résolution de
  `/chat`, puis remplacée sans doublon par l'historique final.

- La ligne tool éphémère reprend le comportement PRD-019/Code ; aucune carte
  de réponse d'outil n'est affichée dans le fil.
