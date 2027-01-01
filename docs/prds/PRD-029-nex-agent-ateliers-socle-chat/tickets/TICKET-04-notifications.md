# TICKET-04 — Notifications pack-level : service, toasts et statut atelier

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Fournir un service de notifications pack-level testable sans DOM, son adaptateur
DOM en toasts globaux et un hook de statut par atelier, sans modifier le cœur.

## Périmètre

- `custom_packs/nex/web/nex_agent/notifications.js` (nouveau) :
  - service pur : niveaux `info`, `success`, `warning`, `error`/`alert`,
    émission, abonnement/désabonnement, identifiants, cycle de vie
    (création/expiration/fermeture), historique borné, testable sans DOM ;
  - adaptateur DOM : conteneur de toasts global ajouté au `body`, pile,
    auto-dismiss configurable, fermeture manuelle, `role="status"`/`alert` et
    `aria-live`, styles pack-local ;
  - wrapper `window.notice` (si présent) en fallback/complément sans modifier
    `spaghui_app/web/app.js` ;
  - hook de statut atelier (remplace à terme `nxa-status`/`toolFlash` côté
    Chat).
- Tests : `custom_packs/tests/nex_agent_notifications.test.mjs` (Node, service
  sans DOM) + test statique Python pour les marqueurs d'accessibilité et
  l'absence de modification du cœur ; `node --check`.

Hors périmètre : intégration visuelle dans les ateliers (T08/T09), suppression
de `nxa-status` pour Prompt/Code (migration ultérieure), modification de
`spaghui_app/web/app.js`.

## Plan d'attaque

- Contexte / faits observés : `index.js:196` styles `.nxa-status`,
  `setModalStatus`, `toolFlash` locaux ; `spaghui_app/web/app.js:74`
  `function notice(text, error = false)` global ; aucun module partagé.
- Étapes : concevoir l'API (niveaux, bus, adaptateur injectable) → implémenter
  service + adaptateur DOM → tests Node sans DOM et tests statiques.
- Vérification prévue : test qui échoue si `error` n'a pas de sémantique
  `alert`, si l'abonnement ne reçoit pas l'événement ou ne se désabonne pas,
  si le toast n'a pas `aria-live`, ou si `spaghui_app/web/app.js` est modifié.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Service notifications : 4 niveaux, émission/abonnement/désabonnement,
      expiration/fermeture, zéro dépendance, importable en Node sans DOM.
- [x] Adaptateur DOM : toasts globaux accessibles, styles scopés, aucune erreur
      si `window.notice` absent ou présent.
- [x] Aucune modification du cœur (`spaghui_app/web/app.js` inchangé).
- [x] Tests Node + tests statiques ajoutés ; gates au vert ; `node --check` OK.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket.
- [x] Commit atomique référencé `[PRD-029/TICKET-04]`.

## Notes / décisions

- L'adaptateur DOM et l'émission pure sont séparés pour permettre les tests
  Node sans DOM et l'injection d'un rendu atelier (statut local) plus tard.
