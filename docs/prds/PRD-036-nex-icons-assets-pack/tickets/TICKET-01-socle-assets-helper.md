# TICKET-01 — Socle assets, CSS et helper d'icônes partagé

- PRD : `PRD-036-nex-icons-assets-pack`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-036 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Créer le dossier d'icônes SVG dans `web/assets/icons/`, sa feuille CSS et le
helper ES module partagé permettant un rendu inline synchrone en JS et une
utilisation en CSS, sans modification du cœur.

## Périmètre

- `custom_packs/nex/web/assets/icons/` : structure un fichier par icône
  (`name.svg`, `viewBox 24×24`, `id="icon-name"`, `currentColor`), `icons.css`
  (base `.nxi` + classes `.nxi-<name>` via mask/currentColor), README de
  conventions/provenance si utile.
- `custom_packs/nex/web/shared/icons.js` : `iconUrl`, `iconSvg`, `iconEl`
  éventuel, `ensureIconStyles`, validation des noms, injection unique de
  `icons.css` via `<link>`.
- Socle testé avec un jeu minimal d'icônes représentatives (stroke et fill,
  éventuellement une icône déjà utilisée) pour valider le mécanisme avant
  migration massive.
- `custom_packs/tests` : tests Node du helper (URL/validation/markup),
  tests statiques (convention SVG, pas de script/externe) et test headless du
  rendu effectif (`<svg><use>` + `currentColor`, masque CSS, tailles).

Hors périmètre : migration de tous les consommateurs (T02), création des
icônes PRD-035 `Copy`/`Edit`, modification du cœur.

## Plan d'attaque

- Contexte / faits observés : `serve_web_asset` sert déjà `.svg`/`.css` sous
  `web/` via `/nodes/<kind>/web/...` ; les SVG externes same-origin `<use>`
  avec `currentColor` et CSS `mask` fonctionnent dans Firefox/Chromium locaux
  (vérifié en harnais) ; les modules partagés vivent dans `web/shared/`.
- Étapes :
  1. Poser les fichiers d'icônes et `icons.css` avec conventions/README.
  2. Implémenter `web/shared/icons.js` : base URL via `import.meta.url`,
     validation `^[a-z0-9-]+$`, `iconSvg` créant `<svg><use href="…">`,
     `ensureIconStyles` créant un `<link rel="stylesheet">` unique vers
     `icons.css`, `aria-hidden` par défaut.
  3. Écrire les tests Node/statiques/headless (rendu couleur/taille, MIME
     servi) et vérifier la compatibilité harnais existants.
- Vérification prévue : test Node helper, test Python statique + headless
  Playwright, `node --check`.

## Critères d'acceptation

- [x] PRD-036 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] `web/assets/icons/` contient les SVG/`icons.css` conformes et servis par
      le mécanisme existant (test HTTP/MIME).
- [ ] `shared/icons.js` expose l'API convenue, valide les noms, ne contient
      aucun chemin d'icône métier et ne dépend d'aucune ressource externe.
- [ ] Rendu inline JS et CSS mask effectif, `currentColor` respecté,
      `aria-hidden` par défaut, injection CSS unique.
- [ ] Tests ajoutés + gates ciblées au vert ; traces et commit atomique
      `[PRD-036/TICKET-01]`.

## Notes / décisions

- Implémenté et testé : assets `send`/`search`, `icons.css`, `shared/icons.js`, tests Node/headless/statiques ; commit `adbe2eb` ([PRD-036/TICKET-01]).
