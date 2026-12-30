# TICKET-07 — Robustesse UI : polling, arrêt, erreurs obsolètes et bouton Release

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : validé
- Dépend de : T06
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : PRD-023 validé le 2026-12-30 ; incident IRL §8.

## Objectif

Rendre l'UI Prompt (et l'arrêt Code) résiliente aux erreurs de polling/arrêt et
purger les états d'erreur obsolètes après release ou changement de
provider/modèle.

## Périmètre

- `web/nex_agent/index.js` (Prompt) :
  - `pollTurn` : compteur `pollErrors` ; sur échec réseau, retenter 2 fois
    (500 ms, statut « Reconnexion… ») puis remettre `state.turn = null`,
    arrêter le polling, effacer le live, resynchroniser contrôles et afficher
    l'erreur (ne plus jamais laisser un tour `running`/`stopping` figé) ;
  - `stopTurn` : exploiter la réponse `/stop` (statut terminal ou actif),
    relancer le polling s'il est mort et que le tour reste actif, sinon
    nettoyer `state.turn`/rafraîchir la session ; en cas d'erreur, restaurer
    l'état et garantir la reprise du polling ;
  - fin de tour terminale : capturer statut/erreur puis remettre `state.turn`
    à `null` (plus d'état d'erreur obsolète), relire la session ;
  - `releaseLocal` : garde en vol (`state.releasing`, bouton Release désactivé),
    après succès effacer un éventuel état d'erreur/tour terminal obsolète et
    afficher le résultat ; message d'erreur remplacé proprement ;
  - au changement de provider/modèle : effacer un message d'erreur résiduel
    quand aucun tour n'est actif ;
  - `syncControls` : prendre en compte `releasing` pour le bouton Release.
- `web/nex_agent/ateliers/code.js` : aligner `stopTurn` (reprise du polling
  garantie, nettoyage `stopping` en échec) sans changer le reste.
- Tests : script Node ou tests statiques UI (présence retry/reset tour,
  relance polling dans stopTurn, garde `releasing`, effacement erreur au
  changement provider/modèle et après release, arrêt Code robuste) ;
  `node --check` ; non-régression des tests UI existants.

Hors périmètre : backend release/bascule (T06), refonte visuelle, nouveaux
boutons.

## Plan d'attaque

- Contexte / faits : §8.1 (causes 2–4) ; `index.js` polling sans retry,
  `stopTurn` sans reprise, `releaseLocal` sans garde ni reset ; `code.js`
  polling déjà retenté mais `stopTurn` en échec laisse `stopping`.
- Étapes : helpers d'état/statut → pollTurn/stopTurn Prompt → releaseLocal +
  changement provider/modèle → stopTurn Code → tests.

## Critères d'acceptation

- [x] PRD-023 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] Un échec de polling ne fige plus le bouton Stop ; `stopTurn` a un effet
      visible et resynchronise l'UI (succès, échec ou tour déjà terminé).
- [x] Après release ou changement de provider/modèle, aucune erreur obsolète
      ne subsiste ; le bouton Release ne se déclenche pas deux fois en vol.
- [x] Arrêt Code robuste (plus de `stopping` bloqué sans polling).
- [x] Tests ajoutés (`test_nex_agent_ui_robustness.py`, 6 tests) ; gates
      `custom_packs/tests` 273/273, `spaghui_app/tests` 179/179, `node --check`
      OK.
- [x] Traces mises à jour (`STATUS.md`, PRD, CHANGELOG).
- [x] Commit atomique `[PRD-023/TICKET-07]`.

## Notes / décisions

- Livré (Prompt `index.js`) : `pollErrors` (2 retries 500 ms « Reconnexion… » puis
  `state.turn = null`, live nettoyé, contrôles resynchronisés) ; `pollTurn`
  terminal efface `state.turn` avant rechargement de session ; `stopTurn`
  exploite la réponse `/stop`, relance le polling si le tour reste actif,
  nettoie l'état sinon, et en erreur restaure l'état + relance le polling ;
  `releaseLocal` avec garde `state.releasing` (bouton désactivé/busy), efface
  l'état terminal obsolète et relance le polling si un tour actif a été annulé ;
  `clearStaleError()` appelé au changement de provider/modèle ; bouton Release
  désactivé pendant release/starting/validating/uploading.
- Livré (Code `code.js`) : `stopTurn` mémorise l'état précédent, exploite la
  réponse, vide `state.turn` en terminal et relance le polling en échec.
- Tests statiques + `node --check` : `test_nex_agent_ui_robustness.py` (6).
- Libellés génériques (retour IRL) : tooltip du bouton Release « Unload all
  local models (servers stay up) » et message de bottombar « Local models
  unloaded: … · managed models unloaded: … · stopped: … · busy: … » (plus de
  référence Ollama-specific alors que Basalt/PolyStrata sont aussi concernés).
