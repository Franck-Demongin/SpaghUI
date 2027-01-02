# TICKET-01 — Migrer la recherche sessions dans le header de la sidebar

- PRD : PRD-048-nex-agent-chat-sidebar-search-header
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-048 validé le 2027-01-02 (mode autonome).

## Objectif (atomique)

Déplacer le déclencheur et le champ de recherche des sessions Chat dans le
header de la section `Sessions`, avant `New session`, avec l'interaction
PRD-047 et sans régression de la recherche serveur PRD-033.

## Périmètre

- `custom_packs/nex/web/nex_agent/ateliers/chat.js` (création du bouton loupe
  dans les actions avant `New session`, champ `createSearchBar` dans
  `sessionsSection.header`, ouverture/fermeture/focus/reset, gestion repli).
- `custom_packs/nex/web/assets/nex-ui.css` (champ compact dans le header,
  masquage icône/label pendant saisie, animation progressive, tokens only).
- Tests/headless session search, pagination, sidebar sections, design tokens,
  parity/chat/structure.

Hors périmètre : Prompt/Code, menu providers/models (PRD-047 clos), recherche
serveur/backend, template générique au-delà du nécessaire, nouvelle donnée.

## Plan d'attaque

- Contexte / faits observés : la barre de recherche Chat est actuellement
  insérée dans `sessionsSection.content` avant `sessionsSection.body` (l. ~165
  de `chat.js`) ; le header `.nxa-sidebar-section-header` contient
  `.nxa-sidebar-section-head` (icône+label), `.nxa-sidebar-section-actions`
  (`New session` via `addAction`) et le chevron ; la sidebar mesure 190–250 px ;
  `createSearchBar` (PRD-047) expose `onIconClick`/`iconLabel`, debounce,
  clear/Échap/focus/`syncClear`/`dispose`.
- Étapes :
  1. Dans `chat.js`, créer d'abord l'action loupe (`search-sessions`,
     `Search sessions`, icône `search`) puis `New session` dans
     `sessionsSection.actions` (ordre loupe → nouvelle session) ; retirer
     l'insertion de la barre dans `sessionsSection.content`.
  2. Insérer le champ `createSearchBar` dans `sessionsSection.header` à gauche
     des actions (conteneur/zone `.nxa-sidebar-section-search`), brancher
     `onInput`/`debounceMs:200` sur `applySearchQuery`, `onClear` et
     `onEscapeEmpty`/`onIconClick` sur fermeture+clear+refresh liste complète,
     focus toggle au header ; gérer `aria-expanded`/`aria-controls`, classe
     `search-open` pour masquer icône/label `Sessions` et afficher le champ.
  3. Empêcher les clics dans le champ de déclencher head/chevron/section ;
     gérer le repli sidebar (fermer/vider la recherche, annuler timer/focus) ;
     conserver session active/brouillon/scroll et le rechargement des sessions.
  4. CSS tokens-only : champ compact dans le header, loupe à gauche, `×` à
     droite, animation progressive 180 ms + reduced-motion, aucun outline
     accent ; `New session`/chevron restent visibles et cliquables.
  5. Migrer/étendre les tests et checks headless (CSS hôte réel) : bouton dans
     le header avant `New session`, champ dans le header sans rangée dans
     `content`, pas de décalage de la liste, animation/focus/loupe/Échap/`×`/
     fermeture+refresh, debounce/query/stale guard/pagination/état vide,
     sidebar repliée.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_session_search.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_session_pagination.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_sidebar_sections.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_search_bar.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_web_structure.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat_parity.py'`
  `node --check custom_packs/nex/web/nex_agent/ateliers/chat.js`
  `node --check custom_packs/nex/web/nex_agent/atelier-template.js`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] Bouton loupe dans `.nxa-sidebar-section-actions` juste avant
      `New session` ; champ dans le header (espace existant), aucune rangée
      dans `.nxa-sidebar-section-content`, liste non décalée.
- [x] Interaction PRD-047 : ouverture progressive, loupe dans le champ à
      gauche, `×`/Échap/loupe vident et ferment, focus restitué au bouton
      header, clic champ ne toggle pas la section, `New session`/chevron
      accessibles.
- [x] Recherche PRD-033 strictement conservée (debounce 200 ms, serveur,
      sequence guard, pagination/scroll, draft/active, `No matching
      sessions.`) ; fermeture recharge la liste complète.
- [x] Sidebar repliée : recherche fermée/vidée, timer annulé, aucun focus
      caché ; non-régression Prompt/Code/menu providers.
- [x] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [x] Commit atomique référencé `[PRD-048/TICKET-01]`.

## Notes / décisions

- Exécuté le 2027-01-02 : `chat.js` crée l'action loupe `search-sessions`
  (`Search sessions`, icône `search`) juste avant `new-session` dans
  `sessionsSection.actions`, insère le champ `createSearchBar` dans
  `sessionsSection.header` (`.nxa-sidebar-section-search`,
  `id=nxa-sidebar-session-search`, caché par défaut) et retire la rangée fixe
  de `sessionsSection.content` ; ouverture progressive (`nxa-model-search-expand`,
  180 ms), loupe à gauche dans le champ (`Close session search`), Échap/`×`/
  loupe vident et referment en restituant le focus au bouton header, clic champ
  sans toggle de section, `New session`/chevron visibles ; recherche
  PRD-033 conservée (debounce 200 ms, serveur, sequence guard, pagination,
  draft/active/scroll, état vide) ; repli sidebar ferme/vide la recherche ;
  CSS tokens-only, header sans décalage (min-height 34 px, input 24 px), focus
  sans outline accent. Tests migrés/étendus (`nex_agent_chat_search_check.mjs`
  sur CSS hôte réel, `nex_agent_chat_sessions_check.mjs`,
  `nex_agent_chat_pagination_check.mjs`, `test_nex_agent_ui_session_search.py`)
  et gates ciblées (session search/pagination, sidebar sections, search bar,
  web structure, design tokens, chat parity) OK ; `check_status.py` OK.
  Ajustement IRL 2027-01-02 : fermeture/vidage au clic sur une session de la
  liste et sur `New session` (action poursuivie), ouverture de la section
  `Sessions` si repliée lors de l'activation de la recherche ; tests headless
  ajoutés (clic session, New session, section repliée puis loupe).
