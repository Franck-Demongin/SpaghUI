# TICKET-01 — CoT en accordéon partagé Prompt/Code

- PRD : `PRD-019-nex-agent-chat-compact`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-019 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Remplacer les encadrés `Thinking` toujours ouverts par un accordéon une ligne,
partagé entre Prompt et Code, pour l'historique et le live.

## Périmètre

- Composant/helper partagé (ou fonction commune pack) rendant un
  `<details>` avec summary `▸ Thinking` (une ligne, ellipsis) et corps texte
  brut borné (~10 lignes) + scroll.
- État ouvert/fermé conservé par message/tour lors des re-rendus (Set d'ids
  comme les anciens outils) ; pas de perte d'état pendant le stream.
- Branchement Prompt et Code (historique + live), suppression de l'ancien
  `.nxa-reason` toujours visible ; `message.reasoning`/`turn.reasoning` et la
  persistance session inchangés.
- Tests statiques + `node --check` ; vérification visuelle IRL.

## Critères d'acceptation

- [ ] PRD-019 validé (date) avant exécution.
- [ ] CoT replié par défaut sur une ligne dans Prompt et Code, lisible au clic.
- [ ] État ouvert conservé au fil du stream ; nettoyage correct.
- [ ] Tests/gates au vert ; commit `[PRD-019/TICKET-01]`.
