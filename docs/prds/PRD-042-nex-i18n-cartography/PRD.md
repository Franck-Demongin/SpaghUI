# PRD-042 — `nex` : cartographie des chaînes, alignement English-first et préparation i18n

- Référence : PRD-042
- Nature : `tech` (destination : `docs/prds/`) — évolution locale du fork
- État : brouillon
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : AAAA-MM-JJ
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `CARTOGRAPHIE.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-042/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

Question posée après les refactorings PRD-039/040/041 : est-ce le bon moment
pour traduire les chaînes FR des nœuds `nex` en anglais, et comment préparer une
future extraction i18n (`.po`/gettext) sans rendre l'application multilingue ?

Faits observés (cadrage `CARTOGRAPHIE.md`, 2027-01-02) :

- SpaghUI est **English-first** (`<html lang="en">`, pas de sélecteur de langue,
  pas de catalogue i18n) ; `nexAgent` mélange FR (Prompt/Code, nœud, messages
  d'erreur backend) et EN (Chat, nouveaux modules partagés de PRD-040).
- Périmètre estimé : **~118 occurrences de chaînes FR** dans 11 fichiers JS du
  pack (surtout `ateliers/code.js` 31, `ateliers/prompt.js` 28,
  `shared/modal-controls.js` 13, `shared/format.js` 12,
  `shared/provider-config.js` 12, `nex_loader/index.js` 10) et **~116
  occurrences** dans 23 fichiers Python (surtout messages d'erreur/validation
  `providers/adapters.py` 32, `providers/config.py` 22,
  `providers/resources.py` 18, `web_tools/config.py` 13) ; les prompts système
  `prompts/*.md` sont déjà en anglais.
- Les refactorings PRD-040 ont créé des points d'ancrage utiles : `shared/http.js`,
  `shared/format.js` (libellés FR/EN par atelier), `shared/session-turn.js`,
  `shared/provider-config.js`, `shared/modal-controls.js`,
  `shared/selection-actions.js`, `shared/message-view.js`.
- Les tests statiques/headless asservissent de nombreuses chaînes FR exactes
  (labels, titres, erreurs) : toute traduction impose de migrer ces assertions.

**Objectif unique** : aligner à terme les chaînes user-facing de nos nœuds sur
l'anglais (langue source) et **préparer maintenant une extraction i18n
gettext-compatible** (clés stables, catalogue `.po` futur, outillage
d'extraction) — **sans implémenter de runtime multilingue, sans sélecteur de
langue, sans traduction de l'hôte SpaghUI**.

## 2. Périmètre

### Inclus

1. **Cartographie et conventions (livrable de cadrage, `CARTOGRAPHIE.md`)** :
   inventaire par fichier/catégorie (UI, aria/tooltips, erreurs API, prompts,
   logs internes), langue actuelle, proposition de clés stables
   (`nex.<domaine>.<clé>`), source anglaise comme `msgid`, format `.po`
   gettext, règles (ne pas traduire prompts système/logs techniques/identifiants
   d'API, conserver les messages d'erreur comme contrat testable).
2. **Alignement English-first des nœuds `custom_packs/nex`** (PRD ultérieur
   exécuté après validation) : traduction FR→EN des libellés UI, `aria-label`,
   `title`, placeholders, confirmations, messages de statut et erreurs
   user-facing côté API ; conservation des messages internes si nécessaire ;
   migration des tests statiques/headless concernés ; pas de changement de
   comportement fonctionnel.
3. **Préparation de l'extraction i18n (sans runtime multilingue)** :
   - conventions de clés et structure de catalogue futur (fichier(s) source
     EN extractibles vers `.po`, sans sélecteur de langue) ;
   - script/méthode d'extraction et de contrôle (gate : aucune nouvelle chaîne
     FR user-facing, clés uniques, `msgid` non vides) ;
   - documentation développeur (comment ajouter une chaîne, comment extraire
     un `.po` plus tard).
4. **Docs, runtime, gates, validation IRL** (comme les PRD précédents).

### Exclus (hors périmètre)

- Runtime multilingue, sélecteur de langue, chargement de `.mo`/`.po` à
  l'exécution, traduction de l'hôte SpaghUI (`spaghui_app/`).
- Changement de comportement, d'API HTTP ou de format de session ; traductions
  des prompts système (déjà EN) et des logs internes.
- Traduction des READMEs de développement (docs fork en français) ; seule
  l'UI/les erreurs user-facing des nœuds sont concernées.

## 3. Contraintes techniques

- JS vanilla sans build, Python stdlib ; aucune dépendance i18n externe.
- Compatibilité ascendante des endpoints : les erreurs JSON doivent rester
  lisibles par les tests et l'UI ; si un code d'erreur est introduit
  (recommandé), il est additif.
- Les tests existants qui asservissent des chaînes FR sont migrés vers les
  nouvelles chaînes EN sans perte d'assertion fonctionnelle.
- Aucune modification du cœur SpaghUI ; runtime recopié en fin de PRD.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Code d'erreur machine (`"code": "..."`) en plus du message EN | différé | Utile si l'UI doit mapper des erreurs ; à arbitrer au T02. |
| Extraction automatique des clés vers `.po` par script stdlib | différé | Inclus dans T03 si validé. |
| Traduction FR des `.po` | différé | Aucune langue cible maintenant. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Moment de la traduction FR→EN | ouvert | **Proposition** : oui, c'est le bon moment après les refactors ; PRD dédié (celui-ci) plutôt que mélangé aux refactors behavior-preserving. Exécution après validation IRL des PRD-039/040/041 si l'utilisateur confirme. | 2027-01-02 |
| 2 | Périmètre | ouvert | **Proposition** : nœuds `custom_packs/nex` uniquement (web JS + messages user-facing Python), hôte hors périmètre. | 2027-01-02 |
| 3 | Format i18n futur | ouvert | **Proposition** : source anglaise = `msgid` gettext, extraction vers `.po` plus tard ; aucun runtime multilingue ni sélecteur de langue maintenant. | 2027-01-02 |
| 4 | Extraction immédiate ou cartographie seule | ouvert | **Proposition** : cartographie + conventions maintenant ; extraction des chaînes dans des catalogues/structure `.po`-prête dans ce PRD, sans changement de comportement. | 2027-01-02 |
| 5 | Erreurs backend | ouvert | **Proposition** : traduire les messages user-facing en EN et ajouter des codes machine additifs si utile ; ne pas casser les contrats testés sans migration explicite. | 2027-01-02 |
| 6 | Exécution | ouvert | **Proposition** : PRD `brouillon` (hors super autonomie des 3 refactors) ; validation explicite puis T01→T04. | 2027-01-02 |

**Points bloquants avant exécution** : validation du PRD et arbitrage 1–3.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Valider la cartographie des chaînes et les conventions de clés](tickets/TICKET-01-cartographie-conventions.md) | — | à faire |
| T02 | [Aligner les chaînes user-facing des nœuds sur l'anglais](tickets/TICKET-02-english-first.md) | T01 | à faire |
| T03 | [Préparer l'extraction i18n `.po` et les garde-fous](tickets/TICKET-03-preparation-extraction-i18n.md) | T02 | à faire |
| T04 | [Docs, runtime, gates complètes et validation IRL](tickets/TICKET-04-docs-runtime-gates-irl.md) | T03 | à faire |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant exécution (date : …).
- [ ] Chaînes user-facing des nœuds en anglais, tests migrés, aucune
      régression fonctionnelle.
- [ ] Cartographie/conventions/extraction `.po`-prête livrées sans runtime
      multilingue.
- [ ] Docs/CHANGELOG/STATUS à jour ; runtime recopié ; gates complètes au vert.

## 7. Validation et clôture

<À remplir après validation et exécution.>
