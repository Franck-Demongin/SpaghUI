# TICKET-01 — Purger le code mort vérifié du runtime et des modules voisins

- PRD : `PRD-041-nex-agent-runtime-refactor`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-041 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Supprimer le code mort confirmé par audit (runtime et modules voisins) et
ajouter un garde-fou simple contre sa réintroduction dans le périmètre listé.

## Périmètre

- Candidats **vérifiés** le 2027-01-02 (aucune référence repo/tests) :
  - `custom_packs/nex/nex_agent/runtime.py::_record_step` ;
  - `custom_packs/nex/nex_agent/runtime.py::_approval_pending` ;
  - `custom_packs/nex/nex_agent/routes.py::_request_atelier` ;
  - `custom_packs/nex/nex_agent/images.py::asset_digest` (+ import
    `hashlib` s'il devient inutilisé) ;
  - `custom_packs/nex/nex_agent/providers/contracts.py::extract_message`.
- Re-vérification systématique avant suppression (`grep` repo + tests +
  appels dynamiques `getattr`/chaînes) ; tout candidat finalement référencé
  est conservé et justifié dans les notes.
- Recensement d'autres candidats (ex. `validate_attachments` testé en unité,
  `sessions.title_from_message` testé) : ne rien supprimer si c'est un
  contrat testé/exporté ; les consigner comme « conservé » ou ouvrir une
  décision.
- Nettoyage des imports/constantes devenus inutiles dans les fichiers touchés.
- Garde-fou : test simple vérifiant l'absence des symboles supprimés dans
  `nex_agent/` (liste explicite), ou script d'inventaire réutilisable au T06.

Hors périmètre : toute extraction de module (T02→T06), changement de
comportement, tests de méthode privée encore utilisés.

## Plan d'attaque

- Contexte / faits observés : audit `grep` + comptage d'occurrences le
  2027-01-02 (5 symboles sans aucun appelant ni test) ; 3 fichiers de tests
  appellent des méthodes privées encore vivantes du runtime (hors périmètre
  de ce ticket).
- Étapes :
  1. Re-lancer l'audit des références (y compris `getattr`/noms en chaînes)
     et figer la liste.
  2. Supprimer les symboles et nettoyer imports.
  3. Ajouter le test/garde-fou d'absence et vérifier qu'il échoue si un
     symbole supprimé est réintroduit.
- Vérification prévue : `custom_packs/tests` complet + `spaghui_app/tests`
  (les tests touchant ces modules), `python -m compileall` implicite via
  suite, `node --check` non concerné.

## Critères d'acceptation

- [ ] PRD-041 validé par l'utilisateur (date) avant exécution.
- [ ] Symboles morts confirmés supprimés, imports nettoyés, liste consignée.
- [ ] Aucun test existant affaibli/perdu ; garde-fou ajouté et au vert.
- [ ] Gates `custom_packs/tests` + `spaghui_app/tests` au vert ; traces et
      commit atomique `[PRD-041/TICKET-01]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `37cf85b`.

- <Journal de reprise : tableau candidat → décision (supprimé/conservé +
  raison).>
