# TICKET-01 — Migrer la recherche sessions dans le header de la sidebar

- PRD : PRD-048-nex-agent-chat-sidebar-search-header
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter avant que PRD-048 soit `validé`.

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

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Bouton loupe dans `.nxa-sidebar-section-actions` juste avant
      `New session` ; champ dans le header (espace existant), aucune rangée
      dans `.nxa-sidebar-section-content`, liste non décalée.
- [ ] Interaction PRD-047 : ouverture progressive, loupe dans le champ à
      gauche, `×`/Échap/loupe vident et ferment, focus restitué au bouton
      header, clic champ ne toggle pas la section, `New session`/chevron
      accessibles.
- [ ] Recherche PRD-033 strictement conservée (debounce 200 ms, serveur,
      sequence guard, pagination/scroll, draft/active, `No matching
      sessions.`) ; fermeture recharge la liste complète.
- [ ] Sidebar repliée : recherche fermée/vidée, timer annulé, aucun focus
      caché ; non-régression Prompt/Code/menu providers.
- [ ] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [ ] Commit atomique référencé `[PRD-048/TICKET-01]`.

## Notes / décisions

- À compléter à l'exécution.
