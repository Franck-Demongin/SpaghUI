# TICKET-01 — Auto-scroll sticky et badge dernier message

- PRD : `PRD-020-nex-agent-autoscroll`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-020 soit
> passé à `validé` par accord explicite de l'utilisateur.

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

- [ ] PRD-020 validé (date) avant exécution.
- [ ] Auto-scroll actif par défaut ; se coupe dès que l'utilisateur remonte.
- [ ] Position de lecture préservée pendant le stream et les rebuilds hors sticky.
- [ ] Badge visible hors sticky, clic réactive sticky et masque le badge.
- [ ] États Prompt/Code indépendants ; tests/gates au vert ; commit
      `[PRD-020/TICKET-01]`.
