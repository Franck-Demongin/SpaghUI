# TICKET-01 — Titre de session additif et renommage backend

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Ajouter le titre de session (stockage, création, payload liste) et une route
scopée de renommage, sans logique de fallback pour les anciennes sessions.

## Périmètre

- `custom_packs/nex/nex_agent/sessions.py` : champ `title` dans le record,
  validation/normalisation (trim, espaces compactés, borne ~120 chars),
  `new_session(..., title=...)`, persistance ; aucune rétrocompatibilité ni
  fallback pour les anciennes sessions sans titre.
- `custom_packs/nex/nex_agent/runtime.py`/`routes.py` :
  - `new_session` accepte `title` optionnel (ou titre fourni au premier envoi) ;
  - `list_sessions`/record décoré exposent `title` (sans dérivation/fallback) ;
  - route scopée `POST /api/nex_agent/<atelier>/session/rename`
    (`{session_id, title}`), propriétaire atelier uniquement, refus si session
    absente/autre atelier/tour actif, titre vide refusé, réponse record décoré.
- Tests offline : création/titre, normalisation/bornes/refus, renommage route
  (scope/cross-atelier/tour actif/session absente), payload liste avec `title`,
  aucune régression sessions avec titre.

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

- [x] PRD-031 validé par l'utilisateur avant exécution.
- [x] Champ `title` persisté/relu, aucun fallback anciennes sessions ; route
      rename scopée validée (dont tour actif).
- [x] Tests backend ajoutés ; gates au vert ; aucune régression sessions.
- [x] Traces mises à jour ; commit atomique `[PRD-031/TICKET-01]`.

## Notes / décisions

- Décision utilisateur : pas de fallback/rétrocompatibilité pour les sessions
  existantes sans titre.

## Notes / décisions (exécution)

- Implémenté : `normalize_title`/`title_from_message`/`SessionStore.new_session(title=...)`
  + `title` dans le record et la liste (`sessions.py`) ; `AgentRuntime.rename_session`
  + `delete_session` refusant tout tour actif (`runtime.py`) ; route scopée
  `POST /api/nex_agent/<atelier>/session/rename` (`routes.py`).
- Décision utilisateur respectée : aucun fallback/dérivation pour les anciennes
  sessions sans titre ; `title` vaut chaîne vide si absent.
- Tests : `test_nex_agent_session_titles.py` + suites sessions/routes/ateliers
  (33 tests OK).
