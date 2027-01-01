# TICKET-02 — Câblage badge : état atelier/provider et label provider/modèle

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : à faire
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

- [ ] PRD-032 révisé validé par l'utilisateur avant exécution.
- [ ] Badge reflète l'état provider/modèle et le couple provider/model actif ;
      barre `.nxa-config` intacte/synchronisée ; tests ajoutés ; commit atomique
      `[PRD-032/TICKET-02]`.
