# TICKET-01 — Structure + CSS : retrait du mock sidebar, badge et menu deux colonnes

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-032 révisé validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Supprimer le PoC sidebar `Providers / Models` et livrer la structure + CSS
statiques du badge provider/modèle et de son menu deux colonnes à droite des
onglets, sans câbler de données et sans toucher à la barre `.nxa-config`.

## Périmètre

- `chat.js` / `atelier-template.js` : supprimer la section sidebar mock
  `Providers / Models` (formulaire fictif, styles `.nxa-sidebar-mock-*`),
  nettoyer tests sidebar/parité/sections existants ; `Sessions` reste la
  section principale.
- `shell.js` / `index.js` : barre `.nxa-tabs-bar` contenant `.nxa-tabs`
  (`role=tablist` inchangé) + `.nxa-tabs-status` à droite ; structure
  `.nxa-provider-badge` (`button`, `aria-haspopup="menu"`, `aria-expanded`) :
  `.nxa-provider-dot` (`data-state="active|waiting|error"`),
  `.nxa-provider-label`, `.nxa-provider-chevron` ; menu
  `.nxa-provider-menu[hidden][role=menu]` avec deux colonnes liées
  (`.nxa-provider-menu-providers`, `.nxa-provider-menu-models`) et états
  vides/placeholder statiques.
- CSS complet : badge compact aligné à droite, pastille ronde 3 états
  (`#7cc9ba`/`#f2c879`/`#fca5a5`), chevron, menu ancré sous le badge, deux
  colonnes scrollables bornées, focus visible, `prefers-reduced-motion`,
  non-régression géométrie modale/onglets/panneaux.
- Ne pas masquer `.nxa-config`, ne brancher aucune donnée providers/session,
  ne modifier aucun comportement d'atelier.
- Tests statiques + headless (`nex_agent_ui_layout_check.mjs`/nouveau check)
  structure, géométrie onglets+badge, menu deux colonnes dans la modale,
  non-régression sessions/layout/Prompt/Code ; `node --check`.

Hors périmètre : câblage données (T02/T03), retrait `.nxa-config` (T04),
Thinking (T04), docs/runtime/IRL (T05).

## Critères d'acceptation

- [x] PRD-032 révisé validé par l'utilisateur avant exécution.
- [x] Section mock sidebar supprimée + tests nettoyés.
- [x] Structure/CSS badge + menu deux colonnes à droite des onglets, sans
      câblage données, `.nxa-config` toujours fonctionnelle.
- [x] Tests statiques/headless ajoutés ; gates au vert ; commit atomique
      `[PRD-032/TICKET-01]`.

## Notes / décisions (exécution)

- Nouveau module mutualisé `web/nex_agent/selection-bar.js` (aucune logique
  session/backend) : badge provider/modèle (pastille ronde `data-state`
  active/waiting/error, label, chevron), badge Thinking, bouton mock `⋮`
  (options futures, `aria-disabled`), menu `.nxa-provider-menu` deux colonnes
  liées + `.nxa-thinking-menu`, ouverture/fermeture clavier/Échap/clic dehors,
  `update({providers, provider, model, thinking, status, disabled})`.
- `shell.js` : `.nxa-tabs-bar` avec `.nxa-tabs` (`role=tablist` inchangé) +
  `.nxa-tabs-status` ; `index.js` monte la barre dans la zone droite avec un
  état placeholder (aucun câblage providers/session) et dispose le module ;
  `.nxa-config` conservée intacte. CSS onglets déplacé sur `.nxa-tabs-bar`.
- Mock sidebar `Providers / Models` supprimé de `chat.js` + styles
  `.nxa-sidebar-mock-*` retirés du gabarit ; tests sidebar/shell mis à jour.
- Tests : `test_nex_agent_ui_selection_bar.py` +
  `nex_agent_selection_bar_check.mjs` (structure, géométrie barre d'onglets,
  ordre badges/options, menu 2 colonnes masqué, pastille ronde 24px, paneHost)
  + non-régression sidebar/shell/ateliers/layout/chat (20 tests OK).
