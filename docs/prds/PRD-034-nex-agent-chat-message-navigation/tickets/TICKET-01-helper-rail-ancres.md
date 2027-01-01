# TICKET-01 — Helper de navigation, rail vertical et ancres DOM

- PRD : `PRD-034-nex-agent-chat-message-navigation`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-034 validé avant exécution.

## Objectif (atomique)

Créer le module partagé `message-nav.js` (ancres/états/scroll) et la structure
+ CSS du rail vertical discret dans le gabarit d'atelier, sans câblage Chat
complet.

## Périmètre

- `web/shared/message-nav.js` : collecte ordonnée des ancres des messages
  utilisateur (`.nxa-user-turn`, y compris le message en attente),
  calcul d'index courant, helpers `navigate(direction)` (first/prev/next/last)
  avec bornes, désactivation, scroll cible (haut + marge ; dernier → bas) ;
  API testable sans DOM/Chat, pure quand possible, dispose listeners.
- `atreir-template.js` / CSS : `.nxa-msg-nav` dans `.nxa-msgs-wrap` à droite,
  4 boutons carrés icônes empilés (`first`/`prev`/`next`/`last`) avec
  `aria-label`/tooltips anglais (`First user message`, `Previous user message`,
  `Next user message`, `Last message`), opacité discrète au repos + renforcée
  hover/focus, `prefers-reduced-motion`, masquage <2 ancres/pas de débordement.
- Tests Node helper (collecte/ordre/bornes/scroll cible/dispose) + headless
  structure/géométrie (rail vertical à droite, non-chevauchement
  messages/composer/status/badge horizontal, responsive) ; `node --check`.

Hors périmètre : câblage Chat/streaming/autoscroll complet (T02), accessibilité
avancée/tests non-régression (T03), docs/runtime/IRL (T04).

## Critères d'acceptation

- [ ] PRD-034 validé par l'utilisateur avant exécution.
- [x] Helper `message-nav.js` + rail UI/CSS discrets, 4 boutons/icônes/tooltips,
      ancres DOM définies, tests Node/headless OK ; commit atomique
      `[PRD-034/TICKET-01]`.

## Notes / décisions (exécution)

- Helper `message-nav.js` + extension `autoscroll.scrollToOffset`, rail/CSS gabarit, tests Node/statiques ; commit `7c60d54`.
