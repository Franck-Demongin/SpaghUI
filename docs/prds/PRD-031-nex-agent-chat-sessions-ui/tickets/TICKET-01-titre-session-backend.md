# TICKET-01 — Titre de session additif et renommage backend

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Ajouter un titre de session additif (stockage, création, payload liste) et une
route scopée de renommage, sans casser les sessions existantes.

## Périmètre

- `custom_packs/nex/nex_agent/sessions.py` : champ `title` additif dans le
  record (défaut vide), validation/normalisation (trim, espaces compactés,
  borne ~120 chars), `new_session(..., title="")`, persistance v2 sans
  migration destructive ; sessions sans `title` lisibles.
- `custom_packs/nex/nex_agent/runtime.py`/`routes.py` :
  - `new_session` accepte `title` optionnel (ou titre fourni au premier envoi) ;
  - `list_sessions`/record décoré exposent `title` avec fallback pour anciennes
    sessions (premier message/preview ou provider/model) ;
  - route scopée `POST /api/nex_agent/<atelier>/session/rename`
    (`{session_id, title}`), propriétaire atelier uniquement, refus si session
    absente/autre atelier/tour actif, titre vide refusé, réponse record décoré.
- Tests offline : création/titre, normalisation/bornes/refus, renommage route
  (scope/cross-atelier/tour actif/session absente), fallback sessions legacy,
  payload liste inchangé + champ additif, aucune régression sessions.

Hors périmètre : UI/menu/modal (T02), brouillon/cycle de vie (T03), génération
LLM de titre, autres ateliers si non concernés (route générique scopée).

## Plan d'attaque

- Contexte / faits observés : `sessions.py` schéma v2/`_decorate`/`save`,
  `routes.py` `_register_atelier_routes` (session new/config/reset/delete),
  `runtime.new_session/list_sessions/get_session`, tests ateliers/sessions.
- Étapes : champ/modèle + normalisation → routes/runtime rename → fallback
  liste → tests.
- Vérification prévue : tests qui échouent si un titre est perdu/non validé,
  si le renommage traverse les ateliers, ou si une session sans titre casse la
  liste.

## Critères d'acceptation

- [ ] PRD-031 validé par l'utilisateur avant exécution.
- [ ] Champ `title` additif persisté/relu, sessions legacy tolérées, fallback
      d'affichage ; route rename scopée validée (dont tour actif).
- [ ] Tests backend ajoutés ; gates au vert ; aucune régression sessions.
- [ ] Traces mises à jour ; commit atomique `[PRD-031/TICKET-01]`.

## Notes / décisions

- Nom de route et format exact du fallback à confirmer avec le PRD (§5).
