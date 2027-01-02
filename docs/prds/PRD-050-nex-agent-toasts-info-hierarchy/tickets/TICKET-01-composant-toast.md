# TICKET-01 — Composant Toast nexAgent (pile, TTL, fermeture, animations, placement)

- PRD : PRD-050-nex-agent-toasts-info-hierarchy
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter avant que PRD-050 soit `validé`.

## Objectif (atomique)

Fournir un composant Toast pack-level `nexAgent` remplaçant le rendu DOM
actuel de `notifications.js`, avec niveaux, TTL programmable, fermeture
manuelle, pile récente d'abord, animations fluides et placement configurable.

## Périmètre

- `custom_packs/nex/web/nex_agent/notifications.js` (service pur conservé,
  rendu délégué au composant, suppression fallback `window.notice` navigateur)
  et nouveau module partagé `web/nex_agent/shared/toast.js` (ou nom équivalent
  validé au ticket) + styles `nex-ui.css`/tokens.
- Tests service Node (`nex_agent_notifications.test.mjs`), nouveau test
  headless Toast + Python associé, non-régression `test_nex_agent_ui_notifications.py`.

Hors périmètre : migration des call-sites/statuts (T02), footer flow,
Prompt/Code legacy, cœur SpaghUI.

## Plan d'attaque

- Contexte / faits observés : `notifications.js` expose `createNotificationService`
  (niveaux info/success/warning/error, TTL 4000/4000/6000/0, error persistant,
  historique), `createToastRenderer` (`.nxa-toast-stack` fixed bottom-right
  body, append fin de colonne, pas d'animation), fallback `window.notice`
  seulement sans DOM ; CSS `.nxa-toast*` dans `nex-ui.css`.
- Étapes :
  1. Définir l'API composant (`createToastStack({ container, position, ... })`
     / service emit/dismiss) : niveaux `info|success|warning|alert` (+ alias
     `error`/`danger`), `durationMs` défaut 5000 surchargeable, `persistent`
     explicite, clé/ancre, `destroy()`.
  2. Rendu accessible (role/aria-live, textContent, croix focusable), pile
     avec insertion côté ancrage (récent en haut pour ancrage haut / récent en
     bas pour ancrage bas), transitions entrée/sortie + réordonnancement FLIP,
     tokens CSS, reduced-motion, thèmes clair/sombre.
  3. Placement souple : conteneur/position configurables (défaut proposé
     `top-right` dans l'éditeur/panneau nexAgent) sans couplage Chat ;
     documenter comment basculer rapidement pour tests IRL.
  4. Retirer l'appel `windowRef.notice` du notifier navigateur (cœur réservé
     workflow) et conserver service testable sans DOM.
  5. Tests : niveaux/alias, TTL/override/dismiss/history, pile/ordre/animations
     (headless CSS hôte réel), close ×/focus/aria, placement, destroy.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_notifications.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  `node --check custom_packs/nex/web/nex_agent/notifications.js`
  `node --check custom_packs/nex/web/nex_agent/shared/toast.js`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Niveaux info/success/warning/alert (+ alias) rendus avec styles tokens
      distincts, `textContent` uniquement, accessibles (`role`/`aria-live`,
      croix focusable).
- [ ] TTL 5 s par défaut surchargeable, fermeture manuelle anticipée, minuterie
      annulée au dismiss/destroy, `persistent` explicite seulement.
- [ ] Pile multi-toasts : le plus récent est inséré côté ancrage et pousse les
      précédents (haut→bas / bas→haut) avec animations d'entrée/sortie/
      réordonnancement fluides et reduced-motion respecté.
- [ ] Placement/conteneur configurables (défaut top-right éditeur/panneau),
      aucun fallback `window.notice` navigateur, cœur non modifié.
- [ ] Gate ciblée du ticket au vert + tests ajoutés/mis à jour.
- [ ] Commit atomique référencé `[PRD-050/TICKET-01]`.

## Notes / décisions

- À compléter à l'exécution.
