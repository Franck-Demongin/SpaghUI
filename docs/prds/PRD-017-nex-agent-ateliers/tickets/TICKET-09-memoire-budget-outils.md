# TICKET-09 — Mémoire conversationnelle et budget d'outils

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-29

## Objectif

Préserver le début de la conversation lors des longs tours d'outils et informer
le modèle du budget d'appels restant avant la coupure.

## Livré

- `SessionStore` : élagage séparé conversation (user/assistant, 60 défaut) et
  cartes d'outils (`max_tool_messages=128`) ; les outils n'évinc plus les
  messages de conversation.
- Runtime Code : `max_history=0` pour le tour d'outils (plus de perte du contexte
  initial en cours de boucle).
- Budget injecté dans chaque résultat d'outil :
  `[tool budget: used X/64 tool rounds, Y remaining]` ; à 0, avertissement
  « tool budget exhausted » + appel final avec `chat.tools = []` pour obtenir
  la réponse finale (fallback `NEX_AGENT_TOOL_LIMIT` si le modèle insiste).
- Constitution Code mise à jour (consigne de répondre à 0 tour restant).
- Tests : mémoire conservée avec nombreux outils, budget 2 tours + réponse finale
  sans outils, `max_history=0` ; 202/202 OK.
- Les sessions déjà tronquées avant ce correctif ne peuvent pas être restaurées
  (leurs anciens messages ne sont plus dans le JSON).

## Critères d'acceptation

- [x] Conversation préservée malgré les cartes d'outils.
- [x] Budget injecté et réponse finale possible à 0 tour restant.
- [x] Tests/gates au vert ; commit `[PRD-017/TICKET-09]`.
