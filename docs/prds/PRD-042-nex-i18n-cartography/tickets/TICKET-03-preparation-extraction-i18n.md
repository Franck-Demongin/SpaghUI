# TICKET-03 — Préparer l'extraction i18n `.po` et les garde-fous

- PRD : `PRD-042-nex-i18n-cartography`
- Statut : à faire
- Dépend de : T02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-042 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Structurer les libellés en vue d'une future extraction gettext `.po` (sans
runtime multilingue) et verrouiller par gate l'absence de nouvelles chaînes FR
user-facing.

## Périmètre

- Catalogues source EN / conventions de clés issues de T01 (modules de
  libellés ou fichiers de catalogue) pour UI et backend, avec accès unique ;
  aucun chargement de locale ni sélecteur de langue.
- Optionnel : script stdlib d'extraction/contrôle (clés uniques, `msgid` non
  vides, format `.po`-compatible) et documentation associée.
- Gate anti-régression : détection des chaînes FR user-facing réintroduites
  dans le périmètre défini, cohérence des clés.
- Tests existants adaptés si l'accès aux libellés change.

Hors périmètre : runtime i18n, traductions dans une autre langue, `.mo`.

## Critères d'acceptation

- [ ] PRD-042 validé par l'utilisateur (date) avant exécution.
- [ ] Catalogues extractibles et conventions en place, sans runtime multilingue.
- [ ] Gate anti-chaînes FR / clés au vert.
- [ ] Traces + commit atomique `[PRD-042/TICKET-03]`.
