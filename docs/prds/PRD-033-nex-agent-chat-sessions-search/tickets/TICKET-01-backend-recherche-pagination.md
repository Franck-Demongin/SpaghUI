# TICKET-01 — Backend : recherche, pagination et cache de résumés

- PRD : `PRD-033-nex-agent-chat-sessions-search`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-033 validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Exposer une liste de sessions paginée/filtrable côté serveur et mettre en cache
les résumés en mémoire, en conservant le plafond 50 et la compatibilité des
appelants existants.

## Périmètre

- `sessions.py` : `normalize_search` (NFKD/casefold/termes AND),
  `SessionStore.list_page(atelier, query="", limit=None, offset=0)` avec
  validation des bornes/entiers, plafond `MAX_SESSIONS = 50`, tri `updated_at`
  desc, recherche titre/provider/modèle/aperçu, réponse
  `{sessions, total, has_more, limit, offset, query}` ; `list()` inchangé pour
  les appelants existants ; cache mémoire de résumés `(mtime_ns, size, item)`
  invalidé sur `save`/`delete`/`prune` (relecture uniquement si fichier
  modifié/remplacé), aucun nouveau format disque.
- `runtime.py` : `list_sessions_page(...)` (scope atelier normalisé).
- `routes.py` : `GET /api/nex_agent/<atelier>/sessions` lit `q`, `limit`,
  `offset` optionnels, convertit/valide, renvoie la réponse additive ; sans
  params, comportement legacy ≤50 ; 400 sur paramètres invalides.
- Tests offline : recherche titre/provider/modèle/aperçu, casse/accents/termes
  multiples, isolation atelier, pagination/total/has_more/offset/limite,
  erreurs/bornes, plafond 50 conservé, cache (réutilisation puis invalidation
  après save/rename/delete/prune), réponse legacy `sessions` conservée.

Hors périmètre : UI/recherche/pagination frontend (T02/T03), changement du
plafond 50, recherche plein texte messages, format disque/index persistant.

## Plan d'attaque

- Contexte / faits observés : `sessions.py` `_collect`/`_prune`/`list`,
  `runtime.list_sessions`, route scopée `scoped_sessions`, tests routes/ateliers.
- Étapes : helpers recherche + `list_page` + cache résumés → runtime → route
  et validation params → tests.
- Vérification prévue : tests qui échouent si la recherche traverse les
  ateliers, si le cache sert un résumé périmé après save/delete, si `has_more`
  ou `total` est faux, ou si limit>50/offset<0 est accepté.

## Critères d'acceptation

- [x] PRD-033 validé par l'utilisateur avant exécution.
- [x] `list_page` + route `q/limit/offset` + réponse additive + bornes/plafond
      50 + cache résumés invalidé correctement.
- [x] `list_sessions`/réponse `sessions` legacy inchangés pour Prompt/Code.
- [x] Tests ajoutés ; gates au vert ; commit atomique `[PRD-033/TICKET-01]`.

## Notes / décisions

- Plafond 50 conservé (décision utilisateur).

## Notes / décisions (exécution)

- `sessions.py` : `normalize_search` (NFKD/casefold, termes AND) ;
  `SessionStore.list_page(atelier, query="", limit=None, offset=0)` avec
  validation limit/offset, plafond 50 (clamp `limit`), tri `updated_at` desc,
  filtre titre/provider/modèle/aperçu, réponse `{sessions,total,has_more,
  limit,offset,query}` ; `list()` délègue et garde sa forme legacy.
- Cache de résumés en mémoire `(mtime_ns, size, item)` dans `SessionStore` :
  `_summary_item` évite `json.loads` si fichier inchangé ; invalidation sur
  `save`/`delete`/`prune` (aucun fichier disque nouveau).
- `runtime.list_sessions_page` + route scopée `GET /<atelier>/sessions`
  (`q`, `limit`, `offset` optionnels ; conversion/validation ; 400 sur
  paramètres invalides ; réponse additive).
- Tests : `test_nex_agent_session_search.py` (recherche casse/accents/termes,
  pagination/total/has_more, plafond 50, isolation atelier, erreurs, cache
  réutilisé/invalidé, route) + suites ateliers/routes/titres (32 tests OK).
