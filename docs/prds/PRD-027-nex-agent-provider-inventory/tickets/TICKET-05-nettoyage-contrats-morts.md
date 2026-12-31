# TICKET-05 — Nettoyage des contrats morts sans changement de comportement

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : à faire
- Dépend de : T01, T03
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-027 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Éliminer ou brancher les contrats/symboles morts du socle providers identifiés
par ETUDE-005, sans modifier de comportement fonctionnel non documenté.

## Périmètre

- Inventaire en début de ticket des symboles sans appelant ou incohérents :
  `can_hot_switch`, `current_model_supported`, `shared_defaults_supported`,
  `with_base_url`, paramètre `env` ignoré de `load_providers_config`,
  `probe_ready`, `describe_model`, `apply_thinking`, `check_models` (si non
  branché en T04), champs `loaded/current/error` (si non utilisés après T01).
- Pour chaque symbole : **brancher avec test** ou **supprimer** (et retirer les
  imports/mocks/tests obsolètes). Toute suppression d'API utilisée par du code
  externe/test doit être justifiée et mise à jour.
- Ne pas toucher aux champs/contrats nécessaires à PRD-028 (machine d'état,
  UI) : les conserver ou les marquer explicitement dans les notes.
- Tests : suite provider complète après nettoyage ; aucun test affaibli.

Hors périmètre : refonte fonctionnelle PRD-028, suppression de compatibilité
v0.11, nettoyage hors périmètre providers (autres modules).

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-13 ; inventaire initial dans
  `adapters.py:159-161,191-199,566-568`, `config.py:476-478,525-534`,
  `factory.py:306-338,554-576`.
- Étapes : `grep` des appelants (code/tests) → tableau symbole/action →
  suppression/branchement au cas par cas → mise à jour tests/docs → gates.
- Vérification prévue : tests providers + `custom_packs/tests` complets ;
  `python -m compileall`/import pack ; vérifier qu'aucun comportement public ne
  change hors corrections déjà couvertes par T01–T04.

## Critères d'acceptation

- [ ] PRD-027 validé par l'utilisateur (date) avant exécution.
- [ ] Tableau des symboles traités (brancher/supprimer/conserver pour PRD-028)
      consigné dans les notes du ticket.
- [ ] Aucun code mort restant hors éléments explicitement réservés à PRD-028.
- [ ] Aucune régression : tests providers et gates complets au vert.
- [ ] Documentation/traces mises à jour si comportement/contrat d'API touché.
- [ ] Commit atomique référencé `[PRD-027/TICKET-05]`.

## Notes / décisions

- En cas de doute sur un symbole utilisé par un autre module du pack ou par un
  test, ne pas supprimer : documenter et conserver.
- Toute suppression doit être justifiée dans le message de commit/notes.
