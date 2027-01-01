# TICKET-11 — Parité structurelle et visuelle du gabarit/Chat avec les ateliers legacy

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T08, T09
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-029
> et accord explicite sur le retour IRL.

## Objectif (atomique)

Faire réutiliser au gabarit et à l'atelier Chat la structure et les classes CSS
des panneaux legacy (Prompt/Code) au lieu des styles `.nxa-atelier-*` ad hoc.

## Périmètre

- `atelier-template.js` : racine en grille à deux colonnes alignée sur
  `.nxa-code-layout` (`minmax(190px,250px)`), sidebar avec `.nxa-code-bar` et
  liste/état vide legacy (`.nxa-project-btn`, `.nxa-empty`), toolbar
  `.nxa-pane-toolbar`, messages `.nxa-msgs-wrap`/`.nxa-msgs`, composer
  `.nxa-compose`/`.nxa-compose-main`/textarea `.nxa-input`, zone pièces jointes
  `.nxa-attachments`, statut `.nxa-status` ; suppression des surcharges
  `.nxa-atelier-*` divergentes ; règle `.nxa-pane-chat .nxa-compose`.
- `ateliers/chat.js` : boutons/badges/chips legacy (`.nxa-btn`, `.nxa-project-btn`,
  `.nxa-attachment`, `.nxa-attachment-name`, `.nxa-attachment-remove`,
  `.nxa-add-image`, `.nxa-file-input`), pièces jointes historiques image via
  lien `/api/assets/<asset>/image` + vignette, texte via chip legacy, sidebar
  avec état vide legacy.
- Prompt/Code inchangés ; chaînes Chat restent en anglais (English-first).
- Tests : `test_nex_agent_ui_chat_parity.py`, tests existants adaptés sans
  affaiblissement ; `node --check`.

Hors périmètre : refonte de Prompt/Code, modification du cœur, migration des
legacy vers le gabarit, traduction anglaise des legacy.

## Notes / décisions

- **Amendement 2027-01-01** : la parité de classes ne suffisait pas ; la
  régression `.nxa-pane-host` (T07) cassait la hauteur utile des panneaux
  (zone messages à 0 px). Correctif CSS coquille + gabarit, tests de parité
  renforcés et test de géométrie réelle en headless (`test_nex_agent_ui_layout.py`) ;
  vérification visuelle IRL requise sur les trois onglets après redémarrage.

## Critères d'acceptation

- [x] Retour IRL utilisateur du 2027-01-01 pris en compte (fonctionnel OK, UI
      Chat à aligner sur les ateliers legacy).
- [x] Gabarit aligné sur les classes/estructuration legacy, sans styles
      `.nxa-atelier-*` divergents.
- [x] Chat utilise les chips/boutons/sidebar/messages legacy ; Prompt/Code et
      leur CSS intacts.
- [x] Tests de parité + suites existantes au vert ; `node --check` OK.
- [x] Traces PRD/ticket/STATUS mises à jour ; commit
      `[PRD-029/TICKET-11]`.
