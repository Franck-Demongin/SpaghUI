# TICKET-02 — UI badge permanent, croix et switch

- PRD : `PRD-022-nex-agent-hitl-badge-switch`
- Statut : terminé
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-022 validé le 2026-12-29 ; ticket exécuté en mode autonome.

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

- [x] PRD-022 et ce ticket validés par l'utilisateur (2026-12-29).
- [x] Badge permanent en Code (strict/auto), croix × et switch fonctionnels via
      l'endpoint ; état correct sans session et en cas d'erreur.
- [x] Aucun badge en Prompt ; HITL existant intact.
- [x] Tests/gates au vert ; commit `[PRD-022/TICKET-02]`.

## Notes / décisions

- Barre Code : `.nxa-hitl-control` contient un bouton switch
  `.nxa-hitl-badge` (`role="switch"`, `aria-checked`) avec libellé
  `HITL : strict` / `HITL : auto-session active` + piste visuelle, et un bouton
  séparé `.nxa-hitl-reset` (`×`) visible en auto-session uniquement.
- `renderHitlIndicator` lit la capacité via `getConfig().hitl` (fallback
  absent = vrai pour Code ; payload atelier Code=true/Prompt=false), masque le
  contrôle si capacité absente, désactive le switch sans session ou pendant
  `hitlBusy`, met à jour title/aria et le libellé.
- `setHitlMode(enabled)` appelle `POST /api/nex_agent/code/session/hitl`, ne
  remplace que `auto_approve_owned` dans `state.session` (préserve les messages
  optimistes/tour en cours), gère erreurs et statut ; les deux entrées (switch
  et croix) utilisent le même chemin.
- Capability côté Prompt : `atelierSupportsHitl(state, "code")` passé dans
  `getConfig`, `refreshHitl()` rappelé après chargement des providers ; aucun
  markup de badge dans l'atelier Prompt.
- Tests `test_nex_agent_ui_hitl.py` + non-régression ; suite 227/227 OK.
