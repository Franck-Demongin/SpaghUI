# TICKET-01 — Créer et déclarer le favicon SVG

- PRD : `PRD-016-favicon-svg`
- Statut : mergé
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket (statut `en cours`, branche,
> code, commit) avant que le PRD-016 soit passé à `validé` par accord explicite
> de l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Ajouter `favicon.svg` (monogramme SU), le servir via `/favicon.svg` et le
référencer dans `index.html`, avec son test HTTP.

## Périmètre

- Création de `spaghui_app/web/favicon.svg` (64×64, fond arrondi `#171d27`,
  S blanc `#fff`, U cyan `#69c5da`, tracés exacts de `logonode.svg`).
- Ajout de `<link rel="icon" type="image/svg+xml" href="/favicon.svg">` dans
  `spaghui_app/web/index.html`.
- Route `/favicon.svg` → `("favicon.svg", "image/svg+xml")` dans
  `spaghui_app/web_assets.py`.
- Test dans `spaghui_app/tests/test_http_handler.py` (lien présent dans `/`,
  route `200` en `image/svg+xml`).
- Mise à jour `STATUS.md`, `CHANGELOG.md`, PRD-016 et `docs/prds/README.md`.

Hors périmètre : logo complet, PNG/ICO, Apple touch icon, manifest, modification
de `logonode.svg`, du CSS/JS ou d'autres routes.

## Plan d'attaque

- Contexte / faits observés : `index.html` n'a aucun `<link rel="icon">` ;
  `web_assets.py` sert l'éditeur par allowlist `EDITOR_ROUTES` ; `logonode.svg`
  contient les tracés blancs et cyan du logo.
- Étapes :
  1. Extraire les tracés « S » et « U » de `logonode.svg`, les recomposer en
     monogramme centré dans un carré 64×64 à fond arrondi sombre.
  2. Déclarer la route dans `EDITOR_ROUTES` et le lien dans `index.html`.
  3. Ajouter le test HTTP (lien + type MIME + corps SVG).
  4. Depuis le worktree PR `feat/favicon` : lancer les tests, `pr_workflow.py
     check`, commit upstream-compatible, `sync-main` local (C-010).
  5. Mettre à jour la documentation et faire valider visuellement l'onglet.
- Vérification prévue : test HTTP qui échoue avant l'ajout de la route, puis
  passe ; découverte `unittest` complète ; `check_install.py` ; contrôle visuel
  de l'onglet navigateur.

## Critères d'acceptation

- [x] PRD-016 validé par l'utilisateur (date : 2026-12-29) avant exécution.
- [x] `spaghui_app/web/favicon.svg` existe et affiche le monogramme SU dans les
      couleurs `#fff` / `#69c5da` sur fond `#171d27`.
- [x] `/` contient `<link rel="icon" type="image/svg+xml" href="/favicon.svg">`.
- [x] `/favicon.svg` répond `200` avec `Content-Type: image/svg+xml`.
- [x] Tests `unittest` au vert (22/22 HTTP, 179/179 cœur) ; `pr_workflow.py check`
      sort 0 ; `check_install.py --mode cuda --require-cuda` OK.
- [x] Traces mises à jour : `STATUS.md`, `CHANGELOG.md`, PRD-016,
      `docs/prds/README.md`.
- [x] Commit upstream `e1cd4df` sur `feat/favicon`, puis intégration locale
      `main` via `sync-main` (`b848da0`) et commit de traçabilité local
      `[PRD-016/TICKET-01]`.

## Notes / décisions

- Décision utilisateur 2026-12-29 : monogramme SU retenu.
- Aucun bitmap nécessaire pour les navigateurs modernes ciblés.
- Implémentation : `favicon.svg` 64×64 (fond `#171d27` `rx=14`, tracés S/U de
  `logonode.svg` transformés, S `#fff`, U `#69c5da`) ; route allowlist ; lien
  `/index.html` ; test HTTP.
- Intégration locale `main` : merge `--no-ff` `b848da0` de `feat/favicon`
  (`e1cd4df`). Validation visuelle confirmée le 2026-12-29 ; aucun push ni PR
  amont. Branche et worktree PR nettoyés.
