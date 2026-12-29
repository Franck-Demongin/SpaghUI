# TICKET-01 — Auto-scroll sticky et badge dernier message

- PRD : `PRD-020-nex-agent-autoscroll`
- Statut : terminé
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : PRD-020 validé le 2026-12-29 ; ticket exécuté en mode autonome.

## Objectif

Rendre l'auto-scroll des messages Prompt/Code collant seulement quand
l'utilisateur est en bas, avec un badge de retour au dernier message.

## Périmètre

- Module/helper partagé d'auto-scroll : calcul distance bas, seuil ~24–32 px,
  état sticky, détection scroll utilisateur vs scroll programmatique, décision
  d'affichage du badge, activation/désactivation.
- Intégration dans `renderMessages`/scroll des ateliers Prompt et Code : suivi
  automatique si sticky, aucun déplacement forcé si l'utilisateur est remonté,
  préservation de la position lors des reconstructions d'historique, réinit par
  session/onglet.
- Badge/button en bas de la zone de messages (`↓ Rejoindre le dernier message`),
  accessible, masqué quand en bas ; clic → bottom + sticky ; scroll manuel
  jusqu'en bas → sticky + masquage.
- Nettoyage listeners/timers au dispose ; tests Node de la logique pure +
  tests statiques UI + `node --check`.

## Critères d'acceptation

- [x] PRD-020 validé (2026-12-29) avant exécution.
- [x] Auto-scroll actif par défaut ; se coupe dès que l'utilisateur remonte.
- [x] Position de lecture préservée pendant le stream et les rebuilds hors sticky.
- [x] Badge visible hors sticky, clic réactive sticky et masque le badge.
- [x] États Prompt/Code indépendants ; tests/gates au vert ; commit
      `[PRD-020/TICKET-01]`.

## Notes / décisions

- Module partagé `web/shared/autoscroll.js` : `DEFAULT_BOTTOM_THRESHOLD = 28`,
  `distanceFromBottom`, `isNearBottom`, `shouldShowBadge`,
  `createAutoScrollController` (scroll, wheel, touch, click badge, capture/
  afterRender, reset, dispose). Le scroll programmatique est neutralisé via une
  cible mémorisée pour ne pas désactiver sticky.
- Intégration Prompt (`index.js`) et Code (`ateliers/code.js`) : wrapper
  `.nxa-msgs-wrap` + bouton `.nxa-jump-bottom` (`↓ Rejoindre le dernier
  message`), un contrôleur indépendant par atelier, `capture`/`afterRender`
  autour de `renderMessages`, reset à l'ouverture/session/ nouveau message,
  préservation du scroll lors des rebuilds hors sticky, `resetScroll` Code appelé
  à l'ouverture.
- Tests Node `nex_agent_autoscroll.test.mjs` + wrapper
  `test_nex_agent_ui_autoscroll.py` ; suite `custom_packs/tests` 221/221 OK,
  `node --check` OK.
