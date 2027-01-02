# TICKET-03 — Agrandir et hiérarchiser les headers du menu

- PRD : PRD-047-nex-agent-menu-search-ui
- Statut : validé
- Dépend de : TICKET-02
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-047 validé le 2027-01-02 (mode super autonome).

## Objectif (atomique)

Agrandir les headers Providers/Models du menu (texte, padding, icône) pour les
distinguer clairement du contenu, sans casser la recherche ni la géométrie.

## Périmètre

- Styles `.nxa-provider-menu-heading*` dans `nex-ui.css` (tokens uniquement) ;
  tests headless du menu / design tokens.

Hors périmètre : refonte des colonnes/dimensions du menu, changement des
couleurs de thème, comportement de recherche (T02).

## Plan d'attaque

- Contexte / faits observés : `.nxa-provider-menu-heading` actuel =
  `font-size: 10px`, `padding: 6px 8px`, icône 12px ; options modèle 11px ;
  hauteur menu fixe 360px ; header Models porte la loupe T02.
- Étapes :
  1. Passer le header à `font-size: var(--nex-font-size-12)`,
     padding `var(--nex-space-8) var(--nex-space-10)` (ou tokens équivalents),
     icône `14px`, poids semibold conservé ; ajuster gap/alignement si besoin.
  2. Vérifier l'alignement strict des headers Providers/Models, la place de la
     loupe et de la zone de recherche, la hauteur fixe et le rendu étroit/
     thèmes clair-sombre.
  3. Ajouter les assertions headless (font-size header > contenu, padding,
     hauteur/icône, alignement) et vérifier `test_nex_design_tokens.py`.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_selection_bar.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] Header lisible et distinct du contenu (12px proposé > 11px), padding et
      icône agrandis, tokens uniquement, colonnes alignées.
- [x] Recherche T02 et géométrie 560×360 / colonne 214 inchangées ;
      tests headless + design tokens au vert.
- [x] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [x] Commit atomique référencé `[PRD-047/TICKET-03]`.

## Notes / décisions

- Exécuté le 2027-01-02 : `.nxa-provider-menu-heading` passe à
  `font-size: var(--nex-font-size-12)` (contenu 11px), padding
  `var(--nex-space-8) var(--nex-space-10)`, icône 14px, `min-height:39px`
  avec `box-sizing:border-box` pour aligner strictement les deux colonnes
  malgré la loupe 22px ; tokens uniquement, thèmes inchangés. Check headless
  étendu (tailles/padding/icônes/alignement/header > contenu) ; sélection et
  design tokens OK ; `check_status.py` OK.
