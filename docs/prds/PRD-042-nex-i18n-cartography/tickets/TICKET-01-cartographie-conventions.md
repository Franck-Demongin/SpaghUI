# TICKET-01 — Valider la cartographie des chaînes et les conventions de clés

- PRD : `PRD-042-nex-i18n-cartography`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-042 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Figer l'inventaire complet des chaînes user-facing des nœuds `nex` par
catégorie et arrêter la convention de clés et le format `.po` futur.

## Périmètre

- Compléter `CARTOGRAPHIE.md` par un relevé reproductible (script stdlib
  temporaire ou documenté) : fichiers JS et Python, catégorie (UI, statut,
  dialogue, erreur API, a11y, placeholder, interne), langue, exemple.
- Trancher format des `msgid` (texte EN vs clés symboliques), namespaces,
  domaines gettext (`nex-ui`, `nex-backend`) et traitement des erreurs
  backend (message EN + code machine additif ou non).
- Documenter la règle « ne pas traduire » (prompts système, logs, codes,
  identifiants d'API).

Hors périmètre : traduction de chaînes (T02), outillage `.po` (T03).

## Critères d'acceptation

- [ ] PRD-042 validé par l'utilisateur (date) avant exécution.
- [ ] Inventaire complet et convention de clés documentés dans le dossier.
- [ ] Décisions reportées dans le PRD (§5).
- [ ] Traces + commit atomique `[PRD-042/TICKET-01]`.
