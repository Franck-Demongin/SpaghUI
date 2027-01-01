# TICKET-03 — Accessibilité, responsive et tests headless/non-régression

- PRD : `PRD-034-nex-agent-chat-message-navigation`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-034 validé avant exécution.

## Objectif (atomique)

Finaliser clavier/focus/accessibilité, comportement responsive et couverture
headless/non-régression du rail de navigation.

## Périmètre

- Clavier/accessibilité : boutons focusables, ordre logique, `title`/`aria-label`
  explicites, états disabled/`aria-disabled`, focus visible, tooltip discret,
  `prefers-reduced-motion` (scroll instantané), pas de capture molette.
- Responsive : fenêtre/panneau étroit, sidebar ouverte/repliée, rail compact
  sans chevauchement messages/composer/status/badge horizontal, scrollbar ;
  vérifier aussi conversation courte/une seule ancre et overflow.
- Tests statiques + headless Playwright (skippable si absent) : clavier/focus,
  disabled bornes, géométrie/responsive, streaming live, non-régression
  sessions/layout/autoscroll/optimistic/Prompt/Code ; `node --check`.

Hors périmètre : nouvelles fonctionnalités de navigation, docs/runtime/IRL (T04).

## Critères d'acceptation

- [ ] PRD-034 validé par l'utilisateur avant exécution.
- [x] Accessibilité/responsive validés, tests headless/statiques ajoutés,
      non-régression complète ; commit atomique `[PRD-034/TICKET-03]`.

## Notes / décisions (exécution)

- `aria-hidden` rail + couverture accessibilité/états/géométrie/non-régression ; commit `1cdfdc8`.
