# TICKET-02 — Recherche de modèles dans le menu providers/models

- PRD : PRD-047-nex-agent-menu-search-ui
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-047 validé le 2027-01-02 (mode super autonome).

## Objectif (atomique)

Ajouter la loupe et la zone de recherche dans la colonne Models du menu, avec
filtrage local accessible et testé, en réutilisant le composant partagé.

## Périmètre

- `custom_packs/nex/web/nex_agent/selection-bar.js` (header Models, zone de
  recherche, filtrage, clavier/focus, reset provider/fermeture, signature).
- CSS `nex-ui.css` associé (classes header/loupe/recherche, tokens-only) ;
  `nex_agent_selection_bar_check.mjs` et tests statiques sélection.

Hors périmètre : barre Chat (T01), header plus large (T03), modification des
métadonnées/adaptateurs (PRD-046), filtre des providers ou par capacité.

## Plan d'attaque

- Contexte / faits observés : `selection-bar.js` construit le menu avec
  `.nxa-provider-menu-heading` (Provider et Models) et `.nxa-provider-menu-list` ;
  `handleMenuKeydown` gère ArrowUp/Down/Home/End globalement sur le menu et
  intercepte les flèches ; `providerMenuSignature()` compare providers/models
  pour éviter les reconstructions périodiques ; le check headless vérifie
  hauteur 360/largeur 560/colonne 214 et la stabilité DOM lors d'un update.
- Étapes :
  1. Ajouter le bouton loupe `.nxa-model-search-toggle` à droite du header
     Models avec aria-expanded/controls et icône `search` ; réserver la zone
     de recherche sous le header (masquée par défaut).
  2. Instancier `createSearchBar` (T01, `debounceMs: 0`, placeholder/label
     `Search models…`/`Search models`) ; état `searchOpen` + `searchQuery`
     dans le menu ; filtrer les modèles par sous-chaîne insensible à la casse
     sur `id`, `label`/`name`, `alias` ; état vide explicite.
  3. Gérer clavier/focus : focus input à l'ouverture ; Échap efface puis
     ferme la zone et rend le focus à la loupe ; ArrowDown depuis l'input va
     au premier modèle visible ; ne pas intercepter les frappes ; garder
     navigation provider/model existante.
  4. Vider requête/zone à la fermeture du menu et au changement de provider ;
     inclure l'état recherche dans la signature ou mettre à jour la liste
     sans reconstruire l'input pendant la saisie ; préserver la stabilité DOM
     des updates périodiques.
  5. Mettre à jour le check headless (charger le CSS hôte réel) et les
     contrats statiques.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_selection_bar.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat.py'`
  `node --check custom_packs/nex/web/nex_agent/selection-bar.js`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] Loupe à droite du header Models : ouverture/fermeture, focus, zone
      construite via `createSearchBar`, placeholder/aria clairs.
- [x] Filtrage id/label/name/alias insensible à la casse ; ordre/sélection/
      capacités/métadonnées conservés ; état vide explicite ; clear et Échap
      conformes ; changement de provider et fermeture vident la recherche.
- [x] Clavier : saisie libre, ArrowDown vers premier modèle, navigation
      existante non régressive ; mises à jour périodiques ne reconstruisent
      pas l'input.
- [x] Géométrie du menu (560×360, providers 214) et non-régression
      sélection/thinking vérifiées ; tests headless + statiques au vert.
- [x] Gate ciblée du ticket au vert : commandes exactes ci-dessus.
- [x] Commit atomique référencé `[PRD-047/TICKET-02]`.

## Notes / décisions

- Exécuté le 2027-01-02 : `selection-bar.js` importe `createSearchBar` ; bouton
  loupe `.nxa-model-search-toggle` à droite du header Models (aria-label/title,
  `aria-expanded`, `aria-controls="nxa-model-search-zone"`, icône search,
  `min-height:0`) ; champ `.nxa-model-search-zone` **intégré au header** et se
  dépliant à gauche de la loupe (label/icône Models masqués, input compact
  22 px, focus sans outline accent) via le composant partagé (`debounceMs: 0`,
  placeholder/aria `Search models…`/`Search models`) ;
  filtre local insensible à la casse sur `id`/`label`/`name`/`alias` ; état vide
  `No models match “…”` ; fermeture/changement provider vident la requête ;
  Échap dans l'input efface puis ferme la zone (capture document et propagation
  gérées) avec focus restitué à la loupe ; ArrowDown depuis l'input va au
  premier modèle ; signature et rendu préservent l'input/focus lors des mises à
  jour ; CSS tokens-only et menu 560×360/colonne 214 conservés. Check headless
  étendu (toggle/zone/géométrie, filtre casse/alias, vide, clear/Échap, provider,
  update stable, ArrowDown) ; tests sélection/design tokens/chat/search bar/
  session search/parité et `check_status.py` OK. Ajustement IRL 2027-01-02 :
  champ déplacé dans le header (expansion gauche depuis la loupe), outline
  accent retiré au focus (bordure discrète), assertions headless ajoutées
  (`withinHeader`, expansion à gauche de la loupe, hauteur 22 px, outline
  none, alignement des headers). Second ajustement IRL 2027-01-02 : ouverture
  progressive (`@keyframes nxa-model-search-expand`, 180 ms, reduced-motion
  respecté), loupe intégrée au champ à gauche via l'option
  `onIconClick`/`iconLabel` du composant (bouton de fermeture, focus restitué
  au toggle du header), icône/label/toggle header masqués pendant la saisie ;
  assertions headless ajoutées (animation, loupe bouton dans le champ à
  gauche, fermeture par loupe + focus). Dernier ajustement IRL 2027-01-02 :
  Échap (avec ou sans requête) et clic sur le `×` vident et referment le champ
  (focus restitué au bouton du header, menu ouvert) ; test headless ajouté pour
  Échap requête/empty et clic croix.
