# Pack d'icônes nex

Icônes SVG centralisées de l'UI des nœuds `nex`, servies par SpaghUI via
`/nodes/<kind>/web/assets/icons/...` (aucune route ni dépendance externe).

## Convention

- Un fichier `name.svg` par icône, `name` en kebab-case anglais
  (`^[a-z0-9]+(?:-[a-z0-9]+)*$`).
- `viewBox="0 0 24 24"`, `id="icon-<name>"`, couleur `currentColor`, pas de
  `width`/`height` fixes dans le SVG ; les tailles sont pilotées par CSS.
- Icônes stroke : `fill="none" stroke="currentColor" stroke-width="1.8|2"
  stroke-linecap="round" stroke-linejoin="round"` (ou attributs portés par
  chaque forme si un mélange est nécessaire).
- Icônes pleines : `fill="currentColor"` sans stroke.
- Aucun script, événement inline, `<image>`, `<foreignObject>` ni URL externe.

## Utilisation

- **JS inline** : `import { iconSvg } from "../../shared/icons.js";`
  `iconSvg("send", { className: "nxa-icon nxa-icon-send" })` retourne un
  `<svg><use href="…/send.svg#icon-send"></use></svg>` synchrone.
- **CSS / span** : `iconEl("search")` ou `<span class="nxi nxi-search">`
  réutilise `icons.css` (mask + `background-color: currentColor`).
- `ensureIconStyles()` injecte `icons.css` une seule fois ; `iconUrl(name)`
  expose l'URL absolue de l'asset.

## Catalogue

La bibliothèque interactive [`../../../examples/icons.html`](../../../examples/icons.html)
présente toutes les icônes du cœur et du pack : grille compacte, recherche et
filtres, détail en overlay (3 tailles 24/48/96, métadonnées, usages, tags, code
SVG copiable) et thèmes sombre/clair persistants.

## Provenance

Icônes locales du fork SpaghUI (géométrie 24×24 simple, créées/adaptées dans le
cadre du pack `nex`, aucune bibliothèque externe). Toute nouvelle icône issue
d'un jeu tiers doit être documentée ici avec sa licence.
