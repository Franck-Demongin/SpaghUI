# TICKET-01 — Extraire la barre de recherche partagée et migrer la sidebar Chat

- PRD : PRD-047-nex-agent-menu-search-ui
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter avant que PRD-047 soit `validé`.

## Objectif (atomique)

Extraire la barre de recherche de la sidebar Chat dans un composant partagé
réutilisable et migrer la recherche de sessions sans changer son comportement.

## Périmètre

- Nouveau module partagé `custom_packs/nex/web/nex_agent/shared/search-bar.js`
  + styles génériques tokens-only dans `nex-ui.css` ; migration de `chat.js`
  (`sessionsSection` / recherche sessions).
- Tests du composant, de la recherche sessions et de la structure web.

Hors périmètre : recherche dans le menu providers/models (T02), header (T03),
modification du comportement de recherche backend des sessions.

## Plan d'attaque

- Contexte / faits observés : `chat.js` lignes ~158–219 construit
  `.nxa-session-search` (icône, input, clear `×`), debounce 200 ms, clear,
  Échap, focus ; CSS `.nxa-session-search*` dans `nex-ui.css` lignes ~479–496 ;
  tests `test_nex_agent_ui_session_search.py`, `nex_agent_chat_search_check.mjs`,
  `nex_agent_chat_sessions_check.mjs`, `nex_agent_chat_pagination_check.mjs`,
  `test_nex_web_structure.py`.
- Étapes :
  1. Créer `createSearchBar({ placeholder, ariaLabel, clearLabel, debounceMs,
     onInput, onClear, onEscapeEmpty })` avec DOM `.nxa-search-bar*`
     (`.nxa-search-bar`, `.nxa-search-bar-icon`, `.nxa-search-bar-input`,
     `.nxa-search-bar-clear`), aria, debounce, `clear()` focus, Échap,
     `dispose()` (timer + listeners), `setValue`/`value`.
  2. Extraire les styles dans des classes génériques tokens-only ; conserver
     `.nxa-session-search` comme crochet contextuel si utile (ou adapter les
     tests) sans littéral couleur/typo.
  3. Migrer `chat.js` pour utiliser le composant (mêmes labels, debounce 200,
     callback refresh/query, état vide inchangé).
  4. Mettre à jour `NEX_AGENT_SHARED` de `test_nex_web_structure.py` et les
     tests search/sessions/pagination/parité ; ajouter un test unitaire Node
     du composant (structure, aria, debounce, clear, Échap, dispose/focus).
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_session_search.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_session_search.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_web_structure.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat_parity.py'`
  `node --check custom_packs/nex/web/nex_agent/shared/search-bar.js`
  `node --check custom_packs/nex/web/nex_agent/ateliers/chat.js`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] La sidebar Chat utilise `createSearchBar` ; placeholder/aria, debounce
      200 ms, clear/Échap/focus/état vide strictement inchangés.
- [ ] Le composant est générique, sans dépendance Chat, et `dispose()` nettoie
      timer/listeners ; CSS tokens-only.
- [ ] Tests statiques/headless migrés et test dédié du composant au vert.
- [ ] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [ ] Commit atomique référencé `[PRD-047/TICKET-01]`.

## Notes / décisions

- À compléter à l'exécution.
