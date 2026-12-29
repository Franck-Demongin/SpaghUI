# TICKET-02 — Tool calls éphémères et suppression des cartes/réponses

- PRD : `PRD-019-nex-agent-chat-compact`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-019 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Retirer les cartes et réponses d'outils du fil Code et afficher une unique
ligne éphémère `tool_call: <nom>` animée, remplacée à chaque appel suivant.

## Périmètre

- Historique Code : ne plus rendre les messages `role=tool` (données conservées
  dans session/audit).
- Live Code : ne plus empiler les cartes d'outils ; afficher une seule ligne
  `tool_call: <nom>` remplacée par l'appel suivant via animation CSS rapide
  fade-out/fade-in (ou fade-in sur changement de nom), sans bloquer le flux ;
  retirée à la fin du tour/arrêt/erreur.
- Conserver la carte d'approbation HITL et le statut bottom bar ; pas de
  changement backend/routes/sessions/audit.
- Tests statiques (absence de rendu des tool messages/cartes, ligne éphémère,
  animation, approbation toujours rendue) + `node --check`.

## Critères d'acceptation

- [ ] PRD-019 validé (date) avant exécution.
- [ ] Plus aucune carte/réponse d'outil dans le fil Code (live et historique).
- [ ] Une seule ligne éphémère affichée et remplacée proprement à chaque appel.
- [ ] HITL et statut de phase opérationnels ; backend inchangé.
- [ ] Tests/gates au vert ; commit `[PRD-019/TICKET-02]`.
