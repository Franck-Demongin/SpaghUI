# TICKET-04 — États, accessibilité, responsive et tests headless

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : à faire
- Dépend de : T02, T03
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Finaliser états, accessibilité clavier/modales, comportement responsive de la
section Sessions et couvrir le parcours par des tests headless.

## Périmètre

- États : vide (`No sessions yet.`), brouillon actif (hint/état distinct sans
  entrée fictive), chargement, erreur liste/suppression/renommage, tour actif
  désactivé ; feedback statut/toasts sans doublon.
- Accessibilité : menu `⋯` (`aria-haspopup`/`aria-expanded`, rôles
  menu/menuitem, flèches/Entrée/Échap, focus restitué), modales Renommer/
  Supprimer (`role=dialog`, `aria-modal`, labels, focus trap, Échap, focus
  restitué), `aria-current` session active, labels boutons/icônes, ordre de
  tabulation, `prefers-reduced-motion`.
- Responsive : sidebar ouverte (~250 px) et repliée (39 px) : titre/meta
  tronqués proprement, menu/modal non coupés, footer/icône web tools alignés,
  icône Nouvelle session + tooltip accessibles ; pas de débordement.
- Tests statiques + headless Playwright (skippable si absent) : menu clavier,
  modal abandon/confirmation, focus, sidebar repliée, brouillon, non-régression
  géométrie/animations/icônes et Prompt/Code.

Hors périmètre : nouvelles fonctionnalités (T01–T03), providers/modèles
(PRD-032), Prompt/Code legacy.

## Plan d'attaque

- Contexte / faits observés : tests headless existants (`layout_check`,
  `chat_optimistic_check`), modales/notifications PRD-029, styles sidebar.
- Étapes : ajouter états/a11y → ajuster CSS responsive → étendre tests
  headless → vérifier non-régression.
- Vérification prévue : tests headless qui échouent si le menu/modal n'est pas
  clavier-accessible, si le focus est perdu, ou si la liste déborde en sidebar
  repliée.

## Critères d'acceptation

- [ ] PRD-031 validé par l'utilisateur avant exécution.
- [ ] États + accessibilité clavier/modales + responsive validés ; style sobre
      et aéré conservé.
- [ ] Tests headless/statiques ajoutés ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-031/TICKET-04]`.

## Notes / décisions

- Réutiliser les helpers/harnais headless du pack sans dépendance projet.
