# TICKET-03 — Migrer les valeurs en dur vers les tokens et purger les styles inline

- PRD : `PRD-039-nex-design-tokens`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-039 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Remplacer les valeurs en dur de `nex-ui.css`/`icons.css`/JS par les tokens
`--nex-*`, et aligner `examples/icons.html` sur la même source de tokens, avec
gates anti-littéraux.

## Périmètre

- `nex-ui.css` : remplacer couleurs, tailles de police, espacements, rayons,
  durées/easings, ombres et z-index par `var(--nex-*)` ; supprimer les
  fallbacks hex `var(--accent, #…)`.
- `assets/icons/icons.css` : vérifier compatibilité tokens (masques
  `currentColor`) ; aucune couleur littérale résiduelle.
- Styles inline JS : remplacer les styles fixes colorés
  (`box.style.cssText` dans `nex_loader/index.js`, exemples de node sandbox
  `nex_agent/examples/*/web/*.js`) par des classes de `nex-ui.css` quand ils
  sont statiques ; conserver les styles dynamiques (largeurs calculées).
- `examples/icons.html` : aligner ses variables sur `tokens.css` (importer la
  feuille en relatif ou dupliquer la structure de clés à l'identique — choix
  à documenter ; la bascule clair/sombre existante reste fonctionnelle).
- Durcir `test_nex_design_tokens.py` :
  - zéro hex/rgb littéral hors `tokens.css` dans le pack (CSS + JS, exceptions
    graphiques éventuelles listées) ;
  - toute `var(--nex-*)` utilisée est définie ;
  - aucune règle CSS pack ne référence une variable hôte non mappée ;
  - `prefers-reduced-motion` couvert là où des animations restent.
- Mettre à jour les tests statiques qui asservissent encore des valeurs
  littérales (remplacer par les tokens attendus, assertion de sens conservée).

Hors périmètre : changer les valeurs sombres (parité), refonte visuelle,
thème runtime (T04), refactoring JS (PRD-040).

## Plan d'attaque

- Contexte / faits observés : 358 hex / 27 rgb dans les blocs extraits ;
  36 refs `var()` seulement ; `icons.html` duplique 25 variables avec un thème
  clair ; styles inline dans 5 emplacements JS.
- Étapes :
  1. Migrer section par section (couleurs d'abord, puis typo/espacement/
     rayons/ombres/motion/z-index) en vérifiant la correspondance exacte avec
     les tokens T01 (ajouter un token manquant dans `tokens.css` si justifié).
  2. Purger les fallbacks et styles inline.
  3. Aligner `examples/icons.html`.
  4. Durcir la gate et corriger les tests statiques.
- Vérification prévue : gate tokens au vert (échoue si un hex est réintroduit
  hors tokens), `custom_packs/tests` complet, contrôle visuel sombre.

## Critères d'acceptation

- [ ] PRD-039 validé par l'utilisateur (date) avant exécution.
- [ ] `nex-ui.css` et `icons.css` ne contiennent plus de couleur littérale
      (hors exceptions documentées) ; plus de fallback hex hôte.
- [ ] `examples/icons.html` consomme la même source de tokens, bascule clair/
      sombre fonctionnelle.
- [ ] Gate anti-littéraux/anti-vars-non-définies au vert ; tests migrés.
- [ ] Traces et commit atomique `[PRD-039/TICKET-03]`.

## Notes / décisions

- Autonome (super autonome) : livré et validé ; commit `475d6c7`.

- <Journal de reprise : tokens ajoutés, exceptions, choix pour icons.html.>
