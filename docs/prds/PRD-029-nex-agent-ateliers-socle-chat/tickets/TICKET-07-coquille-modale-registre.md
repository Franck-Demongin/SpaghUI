# TICKET-07 — Coquille modale commune et registre d'ateliers frontend

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T01, T03
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Extraire de `index.js` la coquille modale commune et un registre d'ateliers
frontend piloté par capacités, avec Prompt/Code montés en legacy via façade et
un comportement/apparence inchangés.

## Périmètre

- `custom_packs/nex/web/nex_agent/shell.js` (nouveau) : coquille globale de la
  modale (backdrop/panneau/classes `nxa-*`, en-tête titre/Refresh providers/
  Release local models/Close, barre provider/modèle/thinking, barre d'onglets,
  overlays globaux dont busy backdrop, cycle de vie ouverture/fermeture/dispose).
- `custom_packs/nex/web/nex_agent/ateliers/registry.js` (nouveau) : contrat
  frontend d'atelier (id, label, ordre, capacités, `mount`, slots) et
  enregistrement des modules ; les onglets sont générés depuis
  `state.providers.ateliers` (ordre backend, Chat inclus), plus de liste
  `["prompt","code"]` codée en dur dans la nouvelle coquille.
- `index.js` : devient l'orchestrateur (état partagé, providers, chargement des
  modules) et monte Prompt/Code via leur **façade legacy** existante ; DOM,
  classes et flux Prompt/Code inchangés (pas de migration visuelle).
- `ateliers/code.js` : montage inchangé via la façade (aucun changement de DOM
  ni de flux).
- Tests : préserver/adapter les 16 fichiers de tests statiques qui lisent
  `index.js`/`code.js` (déplacer les assertions vers les nouveaux modules ou
  garder les marqueurs légitimes, **sans affaiblir**) ; nouveaux tests statiques
  ordre d'onglets/capacités/absence de `if atelier === "code"` dans la nouvelle
  coquille ; `node --check`.

Hors périmètre : gabarit d'atelier/sidebar (T08), UI Chat (T09), changement
visuel de Prompt/Code, modification du cœur (`node-extensions.js`).

## Plan d'attaque

- Contexte / faits observés : `index.js` (~2 263 lignes) contient `createModal`,
  HTML de la modale (lignes ~1970-2070), onglets codés en dur
  (`data-atelier="prompt"`/`"code"`), `setAtelierTab` limité à prompt/code,
  `mountCodeAtelier` ; 16 fichiers de tests lisent son source (ex.
  `test_nex_agent_ui_ateliers.py` vérifie la présence de chaînes Prompt/Code).
- Étapes : définir le contrat registre/slots → extraire la coquille et brancher
  les onglets dynamiques → adapter les façades Prompt/Code → migrer/ajuster
  les tests statiques → `node --check` + tests.
- Vérification prévue : test qui échoue si les onglets ne suivent pas l'ordre
  du payload, si un atelier inconnu casse la modale, si Prompt/Code perd un
  marqueur fonctionnel (composer, sessions, streaming, HITL) ou si la nouvelle
  coquille contient une branche spécifique `code`.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Coquille modale isolée dans `shell.js` ; registre d'ateliers avec
      capacités/slots ; onglets générés depuis `/api/nex_agent/providers`.
- [x] Prompt et Code montés en legacy via façade : apparence, DOM/classes,
      flux et comportement strictement inchangés.
- [x] Aucune régression des tests statiques UI (adaptés sans affaiblissement) ;
      nouveaux tests de la coquille/registre ; `node --check` OK.
- [x] Gates `custom_packs/tests` et `spaghui_app/tests` au vert.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket.
- [x] Commit atomique référencé `[PRD-029/TICKET-07]`.

## Notes / décisions

- **Amendement 2027-01-01 (retour IRL capture d'écran)** : l'extraction de la
  coquille a introduit `.nxa-pane-host` sans règle CSS de dimensionnement
  (`display:flex; flex-direction:column; flex:1; min-height:0`). Les panneaux
  n'étaient plus des enfants flex directs de `.nxa-panel` : `.nxa-msgs-wrap`
  s'écrasait à 0 px, composer/statut remontaient en haut et un grand vide
  occupait le bas de la modale (Chat, et Prompt/Code virtuellement concernés).
  Correctif : règles `.nxa-pane-host`/`.nxa-pane` (height/overflow) +
  `grid-template-rows:minmax(0,1fr)` sur le gabarit + tests de régression
  statiques (`test_nex_agent_ui_shell.py`, `test_nex_agent_ui_chat_parity.py`)
  + test de géométrie DOM réelle en navigateur headless
  (`test_nex_agent_ui_layout.py`, `nex_agent_ui_layout_check.mjs`) ;
  leçon : toute nouvelle enveloppe DOM doit préserver la chaîne de hauteur
  flex/min-height:0 et être vérifiée par un test de rendu (pas seulement par
  des chaînes statiques).

- Les slots sont déclarés/définis ici ; leur rendu effectif est porté par le
  gabarit d'atelier (T08).
