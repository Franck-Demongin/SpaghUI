# TICKET-02 — Câblage badge : état atelier/provider et label provider/modèle

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-032 révisé validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Brancher le badge sur l'atelier/session actif : pastille d'état
active/waiting/error et label provider/modèle, en conservant la barre
`.nxa-config` synchronisée pendant le portage.

## Périmètre

- Dériver l'état depuis `/api/nex_agent/providers` + session/tour actif :
  - `error`/kapout : erreur provider/modèle, `inventory_state=error/empty` avec
    erreur, modèle `failed`, config invalide/absente, réseau config ;
  - `waiting` : démarrage/chargement modèle, `state=loading`, inventaire en
    cours, `unverified`/`degraded` à préciser ;
  - `active` : provider/modèle prêt/utilisable (état prioritaire
    erreur > attente > actif) ; couleurs `#7cc9ba`/`#f2c879`/`#fca5a5`,
    `aria-label`/tooltip explicite sans secret.
- Label `provider/model` projeté sur la session active de l'atelier actif
  (défauts payload sans session) ; mise à jour au changement d'onglet, de
  session ou de config.
- Badge Thinking : label du niveau courant (`default`/`off`/valeur), dynamique
  selon `model.thinking` (supported/values/default), état indisponible si hors
  liste ou modèle sans thinking (badge désactivé/`n/a`) ; mise à jour au
  changement provider/modèle/session.
- Barre `.nxa-config` conservée et synchronisée ; aucun retrait de zone.
- Tests statiques/headless : états actif/attente/erreur, changement
  d'onglet/session, provider absent/config invalide, tour actif, non-régression
  legacy ; `node --check`.

Hors périmètre : menu deux colonnes/sélection couple (T03), retrait barre
config (T04), Thinking (T04), docs/runtime/IRL (T05).

## Critères d'acceptation

- [x] PRD-032 révisé validé par l'utilisateur avant exécution.
- [x] Badge reflète l'état provider/modèle et le couple provider/model actif ;
      barre `.nxa-config` intacte/synchronisée ; tests ajoutés ; commit atomique
      `[PRD-032/TICKET-02]`.

## Notes / décisions (exécution)

- `selection-bar.js` exporte `selectionStatus(providersPayload, config)` (fonction
  pure mutualisée) : `error` pour payload/provider/modèle absent, clé requise
  manquante, `inventory_state=error`, modèle `failed`/erreur ; `waiting` pour
  `inventory_state=degraded`, modèle `loading`/`unverified` ; `active` sinon.
- `index.js` importe `selectionStatus` et met à jour la barre via
  `updateSelectionBar(state, config)` appelé dans `paintConfig` (donc au
  changement d'onglet/session/config via `paintConfigFromActive`) et dans
  `syncControls` (`state.selectionBarDisabled` désactive les badges pendant
  tour actif/config busy/upload/compaction). Label `provider / model`, pastille
  `data-state`, badge Thinking dynamique (`Thinking: high|default|n/a` +
  désactivation) dérivé de `model.thinking` du payload.
- Barre `.nxa-config` conservée intacte et synchronisée pendant le portage.
- Tests : `nex_agent_selection_bar_check.mjs` étendu (10 cas
  active/waiting/error, thinking dynamique, disabled) + contrats statiques
  index/shell ; suites shell/layout OK (9 tests).
