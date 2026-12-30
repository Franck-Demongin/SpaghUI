# TICKET-02 — Nœud et UI : un seul propriétaire par atelier, sélecteurs projetés

- PRD : `PRD-026-nex-agent-session-ownership`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite du
> PRD-026.

## Objectif (atomique)

Faire de l'atelier le seul propriétaire de sa session active et de sa config, les sélecteurs n'étant que la projection de `state.session`, avec mise à jour backend immédiate à chaque changement.

## Périmètre

- `custom_packs/nex/nex_agent/__init__.py` : champs du nœud limités à
  `prompt`, `source_prompt`, `instructions` ; suppression de `provider`,
  `model`, `thinking`, `prompt_profile`, `session_id`.
- Persistance de la session active par atelier (`nodeId + atelier`, localStorage
  unifié Prompt/Code), sans passer par `node.params`.
- UI Prompt (`web/nex_agent/index.js`) et Code
  (`web/nex_agent/ateliers/code.js`) : chaque atelier possède liste + session
  active + `state.session` ; sélecteurs = projection de la session active ;
  défauts issues de `/api/nex_agent/providers` sans session ; changement →
  `POST /api/nex_agent/<atelier>/session/config` → remplacement
  `state.session` par le record retourné et repeint ; rollback sur erreur ;
  sélecteurs désactivés pendant un tour actif.
- Chargement/repeint cohérent sur ouverture, changement d'atelier, sélection de
  session, nouvelle session, suppression ; nouvelle session créée avec les
  valeurs courantes des sélecteurs (route `session/new` scopée).
- Suppression de tous les `setParams` de config/session et de toute lecture
  legacy des params du nœud ; le mini aperçu/la validation Prompt lisent la
  config de la session ou les défauts affichés.
- Tests UI statiques/Node et ajustement des tests UI existants.

Hors périmètre : suppression des routes/params legacy backend et contrat
`/chat` (T03), docs/IRL (T04), modifications du runtime de compaction/outils.

## Plan d'attaque

- Contexte / faits observés : `index.js` écrit `provider/model/thinking/
  prompt_profile` via `setParams` ; `loadSession()` écrase les sélecteurs à
  l'ouverture ; `code.js` lit la config via `getConfig()` du header et stocke
  sa session dans une clé localStorage propre ; le nœud déclare encore tous les
  champs de config/session.
- Étapes :
  1. Nettoyer la définition du nœud (sans toucher `process`).
  2. Introduire le stockage/persistance de session active par atelier et
     remplacer `state.params.session_id` + clé Code par ce mécanisme.
  3. Refactorer le contrôleur de session/UI Prompt et Code : sélecteurs peints
     depuis `state.session`, handlers de changement asynchrones vers
     `session/config`, verrou tour actif, défauts providers sans session.
  4. Supprimer les écritures/lectures de config dans `state.params`.
  5. Ajouter/mettre à jour les tests UI et lancer `node --check`.
- Vérification prévue : test(s) statique/Node prouvant absence de `setParams`
  config/session, appel immédiat à `session/config`, repeint sur record,
  défauts sans session, isolation Prompt/Code ; tests existants adaptés.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-30) avant exécution.
- [x] Définition du nœud sans `provider/model/thinking/prompt_profile/session_id`.
- [x] Chaque atelier possède sa session active/liste et persiste sa référence
      hors paramètres du nœud.
- [x] Changement de sélecteur avec session active → requête config immédiate,
      `state.session` et DOM à jour depuis le record ; erreur → rollback.
- [x] Sans session active → défauts providers ; création de session capture les
      valeurs affichées ; fermeture sans écriture.
- [x] Changement d'atelier/session repeint la config de la session ciblée sans
      fuite entre ateliers ; sélecteurs désactivés pendant un tour actif.
- [x] Gate(s) du projet au vert : `custom_packs/tests`, `node --check`.
- [x] Tests ajoutés/mis à jour.
- [x] Traces mises à jour : `STATUS.md`, PRD, `CHANGELOG.md` si notable.
- [x] Commit atomique référencé `[PRD-026/TICKET-02]`.

## Notes / décisions

- Livré : nœud réduit à `prompt`/`source_prompt`/`instructions` ; module partagé
  `web/shared/session-state.js` (`spaghui.nex-agent.session.<atelier>.<nodeId>`)
  pour la session active par atelier ; UI Prompt/Code refactorée en projection
  de `state.session` avec sauvegarde immédiate via `session/config`, défauts
  providers sans session, repeint au changement d'atelier/session, verrouillage
  pendant un tour actif, suppression des `setParams` de config/session.
- Routes UI passées sur les endpoints scopés `/api/nex_agent/prompt/...` et
  `/api/nex_agent/code/...`.
- Tests : `test_nex_agent_ui_session_ownership.py` (5 tests, helper JS Node),
  tests UI existants ajustés ; `custom_packs/tests` 331/331.
