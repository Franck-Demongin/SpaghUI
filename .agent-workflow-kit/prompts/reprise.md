# Prompt — reprise à froid / contrôle de l'état

```text
Tu reprends le projet <PROJET> sans aucun historique de conversation.

1. Lis AGENTS.md, STATUS.md, CONVENTIONS.md, GLOSSARY.md (en cas de doute de
   vocabulaire) et BACKLOG.md.
2. Lis git status et git log --oneline -10 (adapte si autre VCS).
3. Si un ticket est en cours ou indiqué comme prochaine étape, lis son fichier
   et sa section « Notes / décisions ».
4. Pour toute question de connaissance, consulte brain/INDEX.md et les notes
   pertinentes avant toute autre source.

Puis réponds, sans coder :
- État courant du projet (3 lignes max).
- Prochaine action proposée et si elle nécessite un feu vert (proposition
  précise, périmètre, fichiers touchés, vérification prévue) ou si un mode
  autonomie explicite a été accordé. Si le PRD/étude est `brouillon` ou sans date
  de validation utilisateur : ne rien implémenter, proposer le cadrage et
  attendre.
- Rappeler le gate C-003 : cadrage ≠ implémentation ; aucune branche, aucun code,
  aucun commit de ticket avant validation explicite du PRD/cadrage.
- Règles de CONVENTIONS.md applicables à cette action.
- Points bloquants éventuels (STATUS périmé, gate rouge, ticket incohérent,
  brain désynchronisé).
- Questions éventuelles uniquement si une information manque dans le dépôt.

Ne commence aucune modification avant validation.
```

## Variante — clôture de session

```text
Avant de terminer cette session, vérifie et propose les mises à jour du dépôt :
- STATUS.md (état courant, prochaine action) est-il à jour ?
- Un ticket/PRD/étude doit-il être mis à jour (décisions, notes de reprise,
  statut) ?
- Une connaissance durable a-t-elle été acquise (à ingérer dans brain/ :
  raw + note + index + log) ?
- CHANGELOG.md / GLOSSARY.md / CONVENTIONS.md sont-ils concernés ?
- Le commit est-il atomique, référencé [PRD-NNN/TICKET-NN], sans secret ni
  poids ?
Applique ce qui est évident et demande confirmation si une décision est
nécessaire.
```
