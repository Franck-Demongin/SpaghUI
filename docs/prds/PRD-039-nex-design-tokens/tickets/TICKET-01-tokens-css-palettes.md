# TICKET-01 — Créer `tokens.css` (catégories, palettes dark/light) et la gate de parité

- PRD : `PRD-039-nex-design-tokens`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-039 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Créer `custom_packs/nex/web/assets/tokens.css`, source unique de variables par
catégories avec palettes sombre (défaut) et claire complètes et paritaires,
verrouillée par un test statique.

## Périmètre

- `custom_packs/nex/web/assets/tokens.css` :
  - sections commentées : `color` (palette primitive + rôles sémantiques),
    `typography`, `spacing`, `layout`, `radius`, `border`, `elevation`,
    `motion`, `z-index` ;
  - `:root` = valeurs sombres **égales au rendu actuel** (relevé des 64 hex /
    27 rgb du CSS pack) ;
  - `:root[data-theme="light"]` = palette claire complète (miroir des clés
    couleur ; s'inspirer de la palette claire déjà validée de
    `examples/icons.html`) ;
  - clés non couleur identiques dans les deux modes.
- `custom_packs/tests/test_nex_design_tokens.py` (première version) :
  - parse `tokens.css` : catégories présentes, clés `--nex-*` bien formées ;
  - parité stricte des clés couleur entre `:root` et
    `:root[data-theme="light"]` ;
  - aucune couleur littérale hors de `tokens.css` dans les fichiers CSS pack
    existants (`nex-ui.css` n'existe pas encore : vérifier
    `assets/icons/icons.css` et le futur périmètre) ;
  - liste des tokens exposés accessible pour les tickets suivants.

Hors périmètre : extraction du CSS des modules JS (T02), migration des règles
(T03), bascule UI (T04).

## Plan d'attaque

- Contexte / faits observés : aucun `:root` côté pack ; 5 variables hôte
  utilisées avec fallbacks hex ; `examples/icons.html` fournit déjà une
  palette claire cohérente ; aucune baseline de tests couvrant les tokens.
- Étapes :
  1. Inventorier les valeurs réelles (couleurs, tailles, espacements, rayons,
     ombres, durées, z-index) dans les 7 blocs CSS embarqués et
     `examples/icons.html`.
  2. Définir l'arborescence de tokens (primitives → rôles sémantiques) et
     écrire `tokens.css` avec les deux modes.
  3. Écrire le test de structure/parité et vérifier qu'il échoue si une clé
     claire manque (test qui peut échouer).
- Vérification prévue : `python -m unittest
  custom_packs.tests.test_nex_design_tokens` (ou découverte standard) ;
  relecture des valeurs sombres vs CSS actuel.

## Critères d'acceptation

- [ ] PRD-039 validé par l'utilisateur (date) avant exécution.
- [ ] `tokens.css` présent, catégories documentées, palettes dark/light
      complètes et paritaires.
- [ ] Valeurs sombres identiques au rendu actuel (justification par
      correspondance token → valeur d'origine).
- [ ] Test de parité/structure ajouté et au vert.
- [ ] Gate : `custom_packs/tests` au vert ; `node --check` non concerné ;
      traces (`STATUS.md`, ticket) et commit atomique `[PRD-039/TICKET-01]`.

## Notes / décisions

- Autonome (super autonome) : livré et validé ; commit `dbacf78`.

- <Journal de reprise : décisions de nommage, mapping des valeurs.>
