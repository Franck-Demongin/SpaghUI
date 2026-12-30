# TICKET-02 — UI badge permanent, croix et switch

- PRD : `PRD-022-nex-agent-hitl-badge-switch`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-022 soit
> passé à `validé` et que ce ticket soit validé par l'utilisateur.

## Objectif

Afficher en permanence le statut HITL dans l'atelier qui possède la capacité
HITL, avec croix `×` et switch mécanique strict ↔ auto-session.

## Périmètre

- UI Code (`web/nex_agent/ateliers/code.js`) :
  - badge permanent dans la barre de l'atelier ;
  - mode strict : `HITL : strict`, style neutre, tooltip rappelant que chaque
    écriture demande confirmation ;
  - mode auto-session : `HITL : auto-session active`, style ambre actuel +
    petite croix `×` accessible (`aria-label` / title « Revenir au mode
    strict ») ;
  - switch accessible (`role="switch"`, `aria-checked`, clavier) entre les deux
    états ou contrôle équivalent : un clic applique l'autre état via
    `POST /api/nex_agent/code/session/hitl` ; pas de confirmation
    supplémentaire ;
  - sans session : `HITL : strict` désactivé (pas de switch) ;
  - pendant la requête : contrôle désactivé ; en erreur : état inchangé et
    message de statut ; au succès : mise à jour de `state.session` et du badge ;
  - resynchronisation avec la session chargée/rafraîchie (reload/changement/
    nouvelle session → strict) et avec l'activation par l'option d'approbation
    `session` existante.
- Aucun badge dans l'atelier Prompt (capacité HITL absente) ; aucun changement
  du header global.
- CSS dans `index.js` : styles `.nxa-hitl-badge` strict/auto, bouton croix,
  focus visible, disabled, `[hidden]`.
- Tests statiques UI Code/Prompt (badge, libellés, croix, switch, route,
  désactivation sans session/requête, absence Prompt) + `node --check`.

Hors périmètre : backend (T01), docs/IRL (T03), refonte des options HITL.

## Plan d'attaque

- Faits : `.nxa-hitl-badge` actuel est masqué sauf auto-session ; aucun appel
  backend de désactivation ; `state.session.auto_approve_owned` est optimiste
  après approbation `session`.
- Étapes :
  1. Remplacer le `<span hidden>` par un contrôle permanent (badge + croix +
     switch accessible) dans la barre Code.
  2. Ajouter `renderHitlIndicator()` à deux états, gestion requête/erreur,
     handler de switch avec `state.hitlBusy`.
  3. Ajouter styles CSS et tests statiques.
  4. Vérifier `node --check` et la suite `custom_packs/tests`.

## Critères d'acceptation

- [ ] PRD-022 et ce ticket validés par l'utilisateur (date).
- [ ] Badge permanent en Code (strict/auto), croix × et switch fonctionnels via
      l'endpoint ; état correct sans session et en cas d'erreur.
- [ ] Aucun badge en Prompt ; HITL existant intact.
- [ ] Tests/gates au vert ; commit `[PRD-022/TICKET-02]`.
