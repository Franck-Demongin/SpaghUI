# PRD-049 — `nexAgent` Chat : recherche des sessions limitée au titre

- Référence : PRD-049
- Nature : `feat` (destination : `docs/prds/`) — correction de PRD-033
- État : en cours — implémentation terminée, validation IRL en attente
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-049/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02, mode
> autonome accordé pour l'exécution des tickets T01→T02. PRD-048 reste de son
> côté en attente de validation finale.

## 1. Contexte et objectif

La recherche des sessions Chat (PRD-033) filtre aujourd'hui sur
`title + provider + model + preview` (`sessions.py::_search_haystack`,
`list_page`) :

- `provider` et `model` n'ont pas de sens pour retrouver une session côté
  utilisateur (décision utilisateur 2027-01-02 : à retirer) ;
- `preview` est un champ interne calculé par
  `context_projection.derive_preview(messages)` : 120 premiers caractères du
  **dernier message assistant**, jamais affiché dans la sidebar ni stocké —
  source de faux positifs incompréhensibles (ex. session « Hi! » remontée sur
  `tu` parce que `tu` est une sous-chaîne de « statut »/« nature » dans la
  réponse assistant tronquée) ;
- le matching est une sous-chaîne sans frontière de mot et le tri est
  uniquement `updated_at` desc.

**Objectif unique** : limiter la recherche des sessions au **titre** de la
session (ce qui est visible dans la sidebar), en retirant `provider`, `model`
et `preview` du champ de recherche, tout en conservant la normalisation
casse/accents, les termes AND, le tri par récence, la pagination, le cache et
l'isolation par atelier.

Une recherche dans le contenu des messages (dernier message ou full-text)
n'est **pas** dans ce PRD : si elle est ajoutée plus tard, ce sera une option
explicite du champ de recherche (case à cocher avec tooltip explicatif),
traitée dans un PRD séparé (backlog §4).

### Mesure du gap

| Aspect | Aujourd'hui (PRD-033) | Cible PRD-049 |
|---|---|---|
| Champs cherchés | `title`, `provider`, `model`, `preview` (120 premiers caractères du dernier message assistant, invisible) | `title` uniquement |
| `preview` | Exposé dans le résumé `/sessions`, calculé mais inutilisé par l'UI | Retiré du résumé et `derive_preview()` supprimé (aucun consommateur) |
| Normalisation / termes / tri | Insensible casse/accents, termes AND, `updated_at` desc, plafond 50 | Inchangés |
| Full-text / messages | Absent | Hors périmètre ; option explicite future (case + tooltip) en backlog |

## 2. Périmètre

### Inclus

1. **Backend et tests (T01)**
   - `sessions.py` : `_search_haystack`/`list_page` filtrent uniquement
     `title` normalisé ; retirer `provider`, `model`, `preview` de la
     recherche ; conserver normalisation NFKD/casefold, découpage en termes
     AND, tri `updated_at` desc, cap 50, pagination et cache de résumés.
   - Retirer `preview` du résumé de session (`_summary_item` / réponse
     `/api/nex_agent/<atelier>/sessions`) et supprimer
     `context_projection.derive_preview` devenu mort (vérifier qu'aucun autre
     appelant n'existe).
   - Tests `test_nex_agent_session_search.py` : recherche titre (casse/accents,
     termes AND), non-correspondance provider/modèle/preview, non-régression
     pagination/cap 50/cache/route/atelier ; mocks headless ajustés sans
     dépendre de `preview` ; check `nex_agent_chat_search_check.mjs` migré
     (requêtes sur titres uniquement + régression « Hi! »/`tu` non matché
     hors titre).
   - Documentation `nex_agent/README.md` (section PRD-033 remplacée/superseded
     par PRD-049) et `CHANGELOG.md`.

2. **Runtime, version, gates complètes et IRL (T02)**
   - Version `nexAgent` **0.6.1** (PATCH : correction de comportement de
     recherche, API locale) ; runtime recopié avec
     `diff -rq -x '__pycache__'` vide.
   - Batterie complète de clôture (`docs/prds/README.md`) et validation IRL
     Chat : recherche par titre uniquement, plus de faux positifs
     provider/modèle/preview, non-régression recherche/pagination/draft/
     sidebar repliée/header ; aucun push.

### Exclus (hors périmètre)

- Recherche dans les messages (dernier message, full-text, index) : backlog
  §4 ; devra être une option explicite (case à cocher + tooltip) si ajoutée.
- Tri par pertinence / frontières de mots / recherche floue : comportement
  titre inchangé (sous-chaîne, termes AND, tri récence).
- Modification UI du champ de recherche PRD-048 (déjà livré, en attente de
  validation finale), modifications de schéma de session ou de stockage.

## 3. Contraintes techniques

- Stdlib uniquement ; conserver le cache de résumés et les contrats
  `{sessions, total, has_more, limit, offset, query}` (sauf retrait du champ
  `preview` du résumé, aucun consommateur UI) ; aucune migration de sessions.
- Tests offline sans réseau ; harnais headless fidèles (CSS hôte réel) ;
  chaque faux positif corrigé garde une assertion de non-régression.
- Stratégie de gates : set ciblé par ticket (commandes exactes dans chaque
  ticket) ; batterie complète au ticket T02 — voir `docs/prds/README.md`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Option « rechercher dans les messages » (dernier message ou full-text) | reporté | Si ajoutée : case à cocher explicite dans le champ de recherche avec tooltip explicatif ; PRD dédié |
| Tri par pertinence (titre exact > préfixe > sous-chaîne) | reporté | Hors correction immédiate |
| Mots entiers au lieu de sous-chaîne pour le titre | reporté | Comportement actuel conservé pour ne pas élargir le périmètre |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Champs recherchés | validé (utilisateur, 2027-01-02) | Titre uniquement ; retirer `provider`, `model`, `preview` du haystack | 2027-01-02 |
| 2 | Champ `preview` | validé (utilisateur, 2027-01-02) | Retirer `preview` du résumé `/sessions` et supprimer `derive_preview()` (aucun consommateur UI) | 2027-01-02 |
| 3 | Matching | validé (utilisateur, 2027-01-02) | Conserver sous-chaîne insensible casse/accents, termes AND, tri `updated_at` desc, cap 50, pagination/cache | 2027-01-02 |
| 4 | Full-text futur | validé (utilisateur, 2027-01-02) | Hors PRD ; plus tard option explicite (case à cocher + tooltip) dans un PRD dédié | 2027-01-02 |
| 5 | Version / gates | validé (utilisateur, 2027-01-02) | `nexAgent` **0.6.1** (PATCH), runtime recopié, batterie complète, aucun push | 2027-01-02 |
| 6 | PRD-048 | validé (utilisateur, 2027-01-02) | Reste en attente de validation finale ; PRD-049 corrige le comportement de recherche découvert pendant son IRL | 2027-01-02 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Limiter la recherche des sessions au titre](tickets/TICKET-01-recherche-titre.md) | — | validé |
| T02 | [Documentation, runtime, version 0.6.1, gates complètes et IRL](tickets/TICKET-02-docs-runtime-gates-irl.md) | T01 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (2027-01-02).
- [ ] Tous les tickets validés (gate ciblée au vert, commit référencé).
- [ ] Batterie complète exécutée au ticket T02 (preuves consignées).
- [ ] Critères observés : recherche uniquement sur titre, provider/modèle/
      preview ne matchent plus (dont « Hi! »/`tu`), pagination/cache/route/
      atelier inchangés, UI/headless non régressés.
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs,
      `docs/prds/README.md`).
- [ ] Accord explicite avant push (aucun push sans accord).

## 7. Validation et clôture

Implémentation exécutée le 2027-01-02 (T01 `4e5157e`, T02 à ce commit) :

- **T01 — titre seul** : `sessions.py::_search_haystack` limité au `title`
  normalisé (casse/accents, termes AND, tri `updated_at` desc, cap 50,
  pagination/cache inchangés) ; `provider`, `model`, `preview` exclus ;
  `preview` retiré des résumés et `context_projection.derive_preview()`
  supprimé ; tests backend/headless migrés (provider/modèle/contenu/`tu` ne
  matchent pas, titre seul) ; README/CHANGELOG à jour.
- **T02 — docs/runtime/gates** : READMEs/CHANGELOG/PRD/`STATUS.md`/
  `docs/prds/README.md` à jour ; `nexAgent` **0.6.1** ; runtime recopié
  (`diff -rq -x '__pycache__'` vide) ; batterie complète ci-dessous.

Preuves gates complètes T02 : `custom_packs/tests` **552/552**, `spaghui_app/tests`
**183/183**, `node --check` pack + `.mjs` OK, `scripts/check_install.py --mode
cuda --require-cuda` OK, lint brain 13 notes / 0 erreur,
`scripts/check_status.py` OK.

Validation IRL utilisateur (recherche titre uniquement, absence de faux
positifs provider/modèle/preview, non-régression recherche/pagination/draft/
header sidebar) : **en attente** avant clôture définitive. Aucun push effectué.
