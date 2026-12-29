# PRD-016 — Favicon SVG de l'éditeur (monogramme SU)

- Référence : PRD-016
- Nature : `feat` (destination : `docs/prds/`) — correction minime du cœur
- État : en cours
- Date d'ouverture : 2026-12-29
- Validé par l'utilisateur le : 2026-12-29
- Branche : `feat/favicon` (worktree `/home/franck/Dev/SpaghUI-upstream`, base
  `upstream/main`) — intégration locale `main` après commit (C-010)
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-016/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est validé par l'utilisateur le 2026-12-29.
> Le ticket passe `en cours` à l'ouverture de la branche `feat/favicon`.

## 1. Contexte et objectif

L'éditeur web n'utilise aucun favicon : `spaghui_app/web/index.html` ne déclare
pas de `<link rel="icon">` et `spaghui_app/web_assets.py` n'expose pas de route
dédiée. Les onglets du navigateur affichent donc l'icône générique.

Faits observés :

- `spaghui_app/web/logonode.svg` est le logo « SpaghUI » : lettres « Spagh »
  en blanc `#fff`, lettres « UI » en cyan `#69c5da`, fond transparent.
- L'application utilise un thème sombre (`--toolbar: #242d3b`, fond
  `#171d27` dans `spaghui_app/web/style.css`).
- `spaghui_app/web/index.html` charge `/logonode.svg` dans la barre d'outils et
  liste les assets dans `<head>` ; aucun favicon n'y figure.
- `spaghui_app/web_assets.py` sert les assets de l'éditeur via une allowlist
  `EDITOR_ROUTES` (mapping route → fichier + type MIME).
- `spaghui_app/tests/test_http_handler.py` couvre déjà la page `/` et les assets
  statiques servis par cette allowlist.

Objectif unique et vérifiable : les onglets du navigateur affichent une icône
SpaghUI (monogramme **SU**, lettres vectorielles du logo, S blanc et U cyan sur
fond sombre arrondi) servie par `/favicon.svg` et référencée par la page
`index.html`.

## 2. Périmètre

### Inclus

1. **Icône `spaghui_app/web/favicon.svg`** :
   - `viewBox="0 0 64 64"`, fond arrondi sombre `#171d27` (lisible sur onglets
     clairs et sombres) ;
   - monogramme **SU** construit à partir des tracés vectoriels exacts de
     `logonode.svg` : « S » blanc `#fff`, « U » cyan `#69c5da` ;
   - aucun `<text>` ni dépendance à une police système.
2. **Déclaration dans la page** (`spaghui_app/web/index.html`) : ajout dans
   `<head>` de `<link rel="icon" type="image/svg+xml" href="/favicon.svg">`.
3. **Service de l'asset** (`spaghui_app/web_assets.py`) : route `/favicon.svg`
   dans `EDITOR_ROUTES`, type `image/svg+xml`.
4. **Test HTTP** (`spaghui_app/tests/test_http_handler.py`) : la page `/`
   référence `/favicon.svg` ; `/favicon.svg` répond `200` en
   `image/svg+xml` avec un contenu SVG non vide.
5. **Traçabilité et clôture** : PRD/tickets, `docs/prds/README.md`, `STATUS.md`,
   `CHANGELOG.md` ; validation visuelle de l'onglet par l'utilisateur.

### Exclus (hors périmètre)

- Logo complet « SpaghUI » en favicon (illisible à 16–32 px) ; variante
  monogramme différente de SU.
- PNG/ICO de repli, `apple-touch-icon`, `manifest.webmanifest` ou PWA.
- Modification de `logonode.svg`, du CSS, du JS ou du serveur hors allowlist
  d'assets.
- Dépendance nouvelle, police ou ressource externe.
- Refonte de la barre d'outils ou de l'identité visuelle.

## 3. Contraintes techniques

- Modifications minimales et upstream-compatibles dans `spaghui_app/web/` et
  `spaghui_app/web_assets.py`, style local du fichier, aucun reformatage.
- SVG autonome, offline, sans script ni police externe.
- Tests `unittest` sans GPU ; gates : découverte
  `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `check_install.py --mode cuda --require-cuda` (ou `--mode cpu`),
  `pr_workflow.py check` depuis le worktree PR.
- PR amont propre : aucun fichier d'organisation/config locale dans la branche
  (C-008/C-009) ; commit factuel style amont ; push/PR seulement après accord
  explicite de l'utilisateur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Ajouter un PNG/ICO de repli et `apple-touch-icon` | écarté v1 | inutile pour les navigateurs modernes ciblés ; à ajouter si besoin Safari/Apple |
| Ajouter un `site.webmanifest` | écarté v1 | hors besoin d'un éditeur local |
| Utiliser le logo complet comme favicon | écarté | illisible en petite taille |

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Visuel | tranché (utilisateur) | Monogramme **SU** reprenant la typo vectorielle et les couleurs de `logonode.svg` (S `#fff`, U `#69c5da`). | 2026-12-29 |
| 2 | Fond | tranché (cadrage) | Carré arrondi sombre `#171d27` pour rester lisible sur onglets clairs et sombres. | 2026-12-29 |
| 3 | Format | tranché (cadrage) | SVG seul, pas de bitmap de repli en v1. | 2026-12-29 |
| 4 | Cible | tranché (cadrage) | Correction cœur upstream-compatible : branche `feat/favicon` dans le worktree PR, puis intégration locale `main` (C-010). | 2026-12-29 |
| 5 | PR amont | tranché (cadrage) | Préparer la PR et ne pousser qu'après feu vert explicite. | 2026-12-29 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Créer et déclarer le favicon SVG](tickets/TICKET-01-favicon-svg.md) | — | validé (`e1cd4df`, merge local `b848da0`) |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-29).
- [x] T01 validé (gate au vert, commit référencé).
- [x] Critères de réussite observés : `/favicon.svg` servi en `image/svg+xml`,
      référencé dans `/`, tests HTTP au vert, rendu SVG contrôlé (monogramme SU).
- [ ] Validation visuelle de l'onglet du navigateur par l'utilisateur (après
      redémarrage du serveur SpaghUI pour charger la nouvelle route).
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`,
      `docs/prds/README.md`).
- [x] Intégration locale dans `main` faite ; push/PR amont après accord explicite.
- [ ] Décision utilisateur sur la PR amont (`feat/favicon` prête, `check` OK).

## 7. Validation et clôture

- **Livré** : `favicon.svg` + route `/favicon.svg` + lien `index.html` + test
  HTTP ; commit upstream-compatible `e1cd4df` sur `feat/favicon`, intégré dans
  `main` via `b848da0` (C-010, sans push).
- **Tests** : `spaghui_app.tests.test_http_handler` 22/22 OK ; découverte cœur
  179/179 OK ; `check_install.py --mode cuda --require-cuda` OK ;
  `pr_workflow.py check` OK ; rendu SVG 256 px contrôlé.
- **Réserves** : validation visuelle de l'onglet navigateur à confirmer par
  l'utilisateur après redémarrage du serveur ; PR amont non poussée (en attente
  de feu vert explicite).
