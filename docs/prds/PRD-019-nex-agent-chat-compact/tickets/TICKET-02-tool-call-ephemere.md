# TICKET-02 — Tool calls éphémères et suppression des cartes/réponses

- PRD : `PRD-019-nex-agent-chat-compact`
- Statut : terminé
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-019 validé le 2026-12-29 ; ticket validé et exécuté en mode autonome.

## Objectif

Retirer du fil Code les cartes et réponses d'outils et n'y afficher qu'une seule
ligne éphémère `tool_call: <nom_du_tool>`, remplacée à chaque appel suivant.

## Périmètre

- **Historique Code** : ne plus rendre les messages `role == "tool"` dans
  `renderMessages` (les cartes d'outils disparaissent aussi pour les anciennes
  sessions) ; conserver les données dans la session/audit/`tool_events` et le
  rendu des messages user/assistant + Thinking T01.
- **Live Code** :
  - suppression de l'empilement de cartes (`appendToolCard` retiré du rendu ;
    les cartes d'outils ne sont plus construites dans le fil) ;
  - une seule ligne `.nxa-tool-flash` dans la zone live, texte
    `tool_call: <nom_du_tool>` (nom issu de `turn.tool_events` le plus récent ou
    `turn.current_tool`), visible pendant le tour et retirée à la fin/arrêt/
    erreur ;
  - quand le nom change (appel suivant), l'ancien contenu est remplacé et une
    animation CSS rapide fade-out/fade-in est rejouée (classe/keyframe ou
    `animation` réinitialisée) sans bloquer le flux ni créer de timers non
    nettoyés ; si le nom est identique, rester stable/éviter de clignoter ;
  - la ligne ne doit pas interférer avec la bulle assistant ni avec la carte
    d'approbation HITL, qui reste affichée et fonctionnelle (`pending_approval`,
    3/2 options) ;
  - les réponses d'outils restent masquées en v1 (consultables dans
    l'audit/session), mais un **indicateur d'erreur minimal** reste affiché sur
    la ligne éphémère (`— erreur` / `— refusé` + classe visuelle) ; la bottom bar
    continue d'afficher la phase (`Outil : <nom>…` / `Confirmation requise.`).
- **Prompt** : aucun changement de rendu des outils (il n'en a pas) ; conserver
  son fonctionnement actuel.
- Tests : tests statiques UI Code (aucun rendu `role=tool`/`.nxa-tool-card` dans
  le fil, présence de `.nxa-tool-flash`, texte `tool_call:`, animation CSS,
  carte d'approbation conservée), non-régression des tests HITL/backend et
  Prompt ; `node --check`.

Hors périmètre : modification du backend/runtime/sessions/audit, nouvelle vue
détaillée des tools, affichage des réponses/erreurs d'outils, auto-scroll.

## Plan d'attaque

- Faits : `renderMessages` Code parcourt `session.messages` (role tool →
  `appendToolCard`) et `turn.tool_events` (live) ; `_execute_tool_call` alimente
  `turn.current_tool` et `turn.tool_events` ; la carte d'approbation est rendue
  séparément par `renderApproval`.
- Étapes :
  1. Retirer le rendu des cartes d'outils historique/live et nettoyer les
     signatures/méthodes devenues inutiles (`appendToolCard`/`openTools`).
  2. Ajouter dans le wrapper live la ligne éphémère, dont le texte suit le
     dernier appel du tour, avec animation CSS de remplacement.
  3. Adapter les tests statiques UI et vérifier la non-régression HITL/Prompt.
- Vérification prévue : tests statiques ciblés + suite `custom_packs/tests` +
  `node --check` ; audit visuel IRL T03.

## Critères d'acceptation

- [x] PRD-019 et ce ticket validés par l'utilisateur (2026-12-29).
- [x] Plus aucune carte/réponse d'outil dans le fil Code (live et historique).
- [x] Une seule ligne éphémère `tool_call: nom` affichée, remplacée avec fade
      lors des appels suivants et retirée en fin de tour.
- [x] Indicateur d'erreur minimal conservé sur la ligne (`— erreur` /
      `— refusé`) sans afficher les réponses d'outils.
- [x] Approbation HITL et bottom bar opérationnelles ; backend/session/audit
      inchangés.
- [x] Tests/gates au vert ; commit `[PRD-019/TICKET-02]`.

## Plan d'attaque

- Faits : `renderMessages` Code parcourt `session.messages` (role tool →
  `appendToolCard`) et `turn.tool_events` (live) ; `_execute_tool_call` alimente
  `turn.current_tool` et `turn.tool_events` ; la carte d'approbation est rendue
  séparément par `renderApproval`.
- Étapes :
  1. Retirer le rendu des cartes d'outils historique/live et nettoyer les
     signatures/méthodes devenues inutiles (`appendToolCard`/`openTools`).
  2. Ajouter dans le wrapper live la ligne éphémère, dont le texte suit le
     dernier appel du tour, avec animation CSS de remplacement.
  3. Adapter les tests statiques UI et vérifier la non-régression HITL/Prompt.
- Vérification prévue : tests statiques ciblés + suite `custom_packs/tests` +
  `node --check` ; audit visuel IRL T03.

## Critères d'acceptation

- [ ] PRD-019 et ce ticket validés par l'utilisateur (date).
- [ ] Plus aucune carte/réponse d'outil dans le fil Code (live et historique).
- [ ] Une seule ligne éphémère `tool_call: nom` affichée, remplacée avec fade
      lors des appels suivants et retirée en fin de tour.
- [ ] Approbation HITL et bottom bar opérationnelles ; backend/session/audit
      inchangés.
- [ ] Tests/gates au vert ; commit `[PRD-019/TICKET-02]`.

## Notes / décisions

- Implémentation : `ephemeralToolInfo` / `toolFlashText` / `appendToolFlash`
  dans `ateliers/code.js`, suppression de `appendToolCard`/`openTools` et des
  styles `.nxa-tool-msg`/`.nxa-tool-card`/`.nxa-tool-body` ; CSS
  `.nxa-tool-flash` + `@keyframes nxa-tool-flash-in`.
- Les messages `role == "tool"` sont ignorés au rendu historique ; les
  `tool_events`/audit/session et la carte d'approbation HITL restent inchangés.
- Erreur minimale : `status == "error"` → `— erreur` classe `.error` ;
  `rejected` → `— refusé` classe `.rejected` (sans réafficher le résultat).
- Vérification : `test_nex_agent_tool_flash.py` + suite `custom_packs/tests`,
  `node --check` OK.
