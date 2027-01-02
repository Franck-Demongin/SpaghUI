# `web/assets/` — design tokens et styles du pack `nex`

Source unique de la présentation du pack (PRD-039). Aucune feuille de styles
n'est embarquée dans les modules JS : le CSS vit dans deux feuilles chargées
une fois par `web/shared/styles.js` (`ensurePackStyles()`).

## Fichiers

- `tokens.css` — **variables uniquement** (`--nex-*`), organisées par
  catégories commentées :
  - `color` : surfaces, bordures, textes, accents/statuts, scrims et teintes ;
  - `typography` : familles, échelle de tailles, graisses, interlignages ;
  - `spacing` : échelle en pixels (`--nex-space-<n>`), valeurs exactes ;
  - `layout` : métriques de gabarit (hauteurs/largeurs, y compris la largeur
    de carte galerie pilotée par JS) ;
  - `radius`, `border`, `elevation` (ombres), `motion` (durées/easings),
    `z-index`.
- `nex-ui.css` — styles des composants (sections par module propriétaire :
  node card/shell/panes legacy, template d'atelier, sélection, pièces jointes,
  actions de message, notifications, galerie loader). Consomme uniquement les
  tokens ; aucune couleur/typographie littérale.
- `icons/icons.css` + `icons/*.svg` — pack d'icônes (PRD-036), voir
  [`icons/README.md`](icons/README.md).

## Thèmes et modes

- **Sombre par défaut** (`:root`), aligné sur l'hôte SpaghUI actuel.
- **Clair** via `:root[data-theme="light"]` ; `:root[data-theme="dark"]` force
  le sombre quand l'hôte expose un thème.
- Les deux palettes déclarent exactement les mêmes clés `--nex-color-*`
  (vérifié par `test_nex_design_tokens.py`) ; les autres catégories ne
  changent pas entre les modes.
- Helpers dans `web/shared/styles.js` : `readPackTheme()`,
  `setPackTheme("dark" | "light")`, `normalizePackTheme()`,
  `PACK_THEME_STORAGE_KEY = "spaghui.nex.theme"`. Aucune bascule UI n'est
  imposée dans la modale `nexAgent` ; l'hôte peut poser
  `<html data-theme="light">` (ou un usage futur appellera `setPackTheme`).
- `examples/icons.html` charge `tokens.css` via un chemin relatif et conserve
  sa propre bascule (`spaghui.icons.theme`) qui pose `data-theme` sur `<html>`.

## Ajouter ou modifier un token

1. Ajouter la clé dans `:root` (mode sombre) **et** dans
   `:root[data-theme="light"]` si c'est une couleur.
2. Utiliser la variable dans `nex-ui.css` (`var(--nex-...)`).
3. Lancer `.venv/bin/python -m unittest custom_packs.tests.test_nex_design_tokens`
   et la suite `custom_packs/tests`.

## Garde-fous (`custom_packs/tests/test_nex_design_tokens.py`)

- catégories présentes dans `tokens.css` ;
- parité stricte des clés couleur sombre/clair ;
- toute référence `var(--nex-*)` résout vers un token défini ;
- aucune couleur littérale (`#hex`, `rgb()`, `rgba()`) hors `tokens.css`
  (CSS et JS du pack), aucune taille de police/graisse littérale dans
  `nex-ui.css` ;
- aucun bloc `<style>`/`style.textContent` dans les modules JS du pack ;
- `prefers-reduced-motion` présent dans `nex-ui.css`.
