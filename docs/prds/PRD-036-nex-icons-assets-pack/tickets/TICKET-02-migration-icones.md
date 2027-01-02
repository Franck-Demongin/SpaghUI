# TICKET-02 — Migrer les icônes inline de nexAgent vers le pack

- PRD : `PRD-036-nex-icons-assets-pack`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-036 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Extraire toutes les icônes SVG inline actuelles de `nexAgent` dans
`web/assets/icons/` et faire consommer le pack par les modules JS/CSS sans
changement visuel ni fonctionnel.

## Périmètre

- Assets : ajouter les fichiers SVG de toutes les icônes existantes (send,
  stop, chevrons sidebar/nav messages, Sessions/New session/search, globe web
  tools, settings, en-têtes/capacités sélection provider/modèle, Prompt/Code
  legacy si SVG inline).
- Consommateurs : `atelier-template.js`, `selection-bar.js`,
  `ateliers/chat.js`, `index.js`, `ateliers/code.js` (et tout autre module
  `custom_packs/nex/web` concerné) remplacent les `<path>`/`createElementNS`/
  `makeSvg` par `iconSvg()` ou les classes `.nxi-*`, en conservant wrappers,
  classes, tailles, `aria-hidden`, `hidden`, animations et sélecteurs.
- `custom_packs/nex/examples/icons.html` : catalogue mis à jour référencant
  les assets (aperçu/nom/fichier/convention) ; retirer les snippets inline
  devenus obsolètes.
- Tests : adapter les tests statiques/headless qui inspectent les SVG/classes
  (`nex_agent_ui_layout_check`, `nex_agent_selection_bar_check`,
  `nex_agent_message_nav_check`, `test_nex_agent_*`) et ajouter un garde-fou
  statique empêchant la réapparition de paths SVG inline dans les
  consommateurs (hors helper/icônes Unicode/disques CSS).

Hors périmètre : nouvelle icône Copy/Edit (PRD-035), icônes cœur, glyphes
Unicode, disques CSS du rail.

## Plan d'attaque

- Contexte / faits observés : icônes inline dispersées dans template (send/
  stop/chevrons), selection-bar (`makeSvg`, capacités, en-têtes), Chat
  (globe, recherche, settings, historique, plus), legacy index (send/stop),
  code (send/stop) ; tests headless vérifient SVG/rectangles/couleurs.
- Étapes :
  1. Extraire fidèlement chaque géométrie dans un fichier `name.svg` avec id
     `icon-name` et conventions T01.
  2. Remplacer les constructions JS par le helper/classes en veillant à
     conserver type d'élément, classes et attributs (notamment `hidden` pour
     send/stop et `currentColor`/hover).
  3. Mettre à jour le catalogue et les tests ; ajouter le garde-fou anti-inline.
  4. Vérifier rendu headless/computed styles et absence de régression.
- Vérification prévue : `custom_packs/tests` complets, `node --check`, tests
  headless (layout/sélection/navigation/optimistic/sessions), contrôle
  statique des assets.

## Critères d'acceptation

- [x] PRD-036 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] Toutes les icônes SVG inline existantes sont dans `web/assets/icons/` et
      consommées via le helper/CSS ; aucun chemin SVG inline résiduel dans les
      consommateurs.
- [ ] Aucun changement visuel/fonctionnel/accessibilité (tailles, couleurs,
      hover, `aria-hidden`, `hidden`, animations) ; tests headless au vert.
- [ ] Catalogue `examples/icons.html` à jour et testé ; garde-fou statique
      ajouté.
- [ ] Gates ciblées/complètes au vert ; traces et commit atomique
      `[PRD-036/TICKET-02]`.

## Notes / décisions

- Migration complète des icônes inline `nexAgent`/`nex_loader` vers 19 fichiers SVG dans `web/assets/icons/`, helper/CSS consommés, catalogue `examples/icons.html` actualisé, tests adaptés et garde-fou anti-inline ; commit `230bf35` ([PRD-036/TICKET-02]).
- Vérification : `custom_packs/tests` 487/487, `node --check` OK.
