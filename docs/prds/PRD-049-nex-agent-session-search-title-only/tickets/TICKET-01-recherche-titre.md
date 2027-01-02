# TICKET-01 — Limiter la recherche des sessions au titre

- PRD : PRD-049-nex-agent-session-search-title-only
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-049 validé le 2027-01-02 (mode autonome).

## Objectif (atomique)

Faire porter la recherche des sessions Chat uniquement sur le titre normalisé
et retirer `provider`, `model` et `preview` du haystack et du résumé.

## Périmètre

- `custom_packs/nex/nex_agent/sessions.py` (`_search_haystack`, `list_page`,
  `_summary_item` retrait `preview`).
- `custom_packs/nex/nex_agent/context_projection.py` suppression
  `derive_preview` si plus utilisé.
- Tests `test_nex_agent_session_search.py` et mocks/checks headless
  (`nex_agent_chat_search_check.mjs`, autres mocks sessions sans dépendance à
  `preview`) ; README `nex_agent` et `CHANGELOG.md`.

Hors périmètre : recherche full-text/messages (backlog), UI PRD-048, version
runtime/gates finales (T02), tri pertinence.

## Plan d'attaque

- Contexte / faits observés : `sessions.py` concatène `title/provider/model/
  preview` ; `preview = derive_preview(messages)` = 120 premiers caractères du
  dernier message assistant, non affiché ; faux positifs de sous-chaîne (ex.
  `tu` dans « statut »).
- Étapes :
  1. Réduire `_search_haystack` à `normalize_search(item.get("title"))` ;
     conserver la normalisation/tri/pagination/cache.
  2. Retirer `preview` de `_summary_item` et supprimer `derive_preview` si
     aucun autre appelant.
  3. Adapter les tests backend (titre seul, provider/modèle/preview exclus,
     casse/accents, AND, pagination/cache/route) et le check headless
     (requêtes sur titres ; régression « Hi! »/`tu`).
  4. Mettre à jour README `nex_agent` (PRD-033 superseded) et `CHANGELOG.md`.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_session_search.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_session_search.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_session_pagination.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat.py'`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] Recherche uniquement sur le titre (casse/accents, termes AND) ; provider,
      modèle et preview ne produisent plus de match.
- [x] `preview` retiré du résumé / `derive_preview` supprimé sans appelant
      restant ; pagination/cap 50/cache/route/atelier inchangés.
- [x] Tests backend + headless migrés/ajoutés (dont régression faux positif)
      au vert ; docs mises à jour.
- [x] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [x] Commit atomique référencé `[PRD-049/TICKET-01]`.

## Notes / décisions

- Exécuté le 2027-01-02 : `sessions.py::_search_haystack` réduit au `title`
  normalisé (casse/accents, termes AND, tri `updated_at` desc, cap 50,
  pagination/cache intacts) ; `provider`, `model`, `preview` exclus ;
  suppression de `preview` dans `_summary_item` et de
  `context_projection.derive_preview()` (aucun consommateur restant) ; test
  backend renommé/étendu (`Éclair Lumineux` matche `eclair lumineux`/`ECLAIR`,
  provider/modèle/contenu/`tu` ne matchent pas, champ `preview` absent du
  résumé) ; mock headless aligné (filtre titre seul, régression provider/
  modèle/preview) ; README `nex_agent` (section PRD-033 mise à jour) et
  `CHANGELOG.md`. Gates ciblées : session search, session UI search,
  pagination, chat, context capacity, sidebar sections OK ; `check_status.py`
  OK.
