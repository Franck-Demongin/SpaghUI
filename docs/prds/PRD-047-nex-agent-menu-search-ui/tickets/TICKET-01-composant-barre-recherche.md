# TICKET-01 — Extraire la barre de recherche partagée et migrer la sidebar Chat

- PRD : PRD-047-nex-agent-menu-search-ui
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-047 validé le 2027-01-02 (mode super autonome).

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

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] La sidebar Chat utilise `createSearchBar` ; placeholder/aria, debounce
      200 ms, clear/Échap/focus/état vide strictement inchangés.
- [x] Le composant est générique, sans dépendance Chat, et `dispose()` nettoie
      timer/listeners ; CSS tokens-only.
- [x] Tests statiques/headless migrés et test dédié du composant au vert.
- [x] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [x] Commit atomique référencé `[PRD-047/TICKET-01]`.

## Notes / décisions

- Exécuté le 2027-01-02 : nouveau module `shared/search-bar.js`
  (`createSearchBar` avec DOM/aria/debounce/clear/Échap/focus/syncClear/
  dispose et retrait des listeners) ; styles génériques `.nxa-search-bar*`
  tokens-only extraits dans `nex-ui.css` ; Chat migré sur le composant avec
  `.nxa-session-search` conservé comme wrapper et debounce 200 ms ; sélecteurs
  des checks headless mis à jour ; nouveau check dédié
  `nex_agent_search_bar_check.mjs` + `test_nex_agent_search_bar.py` (structure,
  géométrie/CSS hôte, debounce/reset, clear/focus, Échap, mode immédiat,
  lifecycle/dispose) ; `NEX_AGENT_SHARED` mis à jour. Extension IRL
  2027-01-02 : option `onIconClick`/`iconLabel` (icône rendue comme bouton
  loupe actionnable avec listener nettoyé au dispose) et focus sans outline
  accent (bordure discrète). Gates ciblées : search
  bar, session search, web structure, design tokens, chat parity/sessions/
  pagination/sidebar OK ; `check_status.py` OK.
