# TICKET-04 — Validation provider/modèle et cohérence des défauts

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : à faire
- Dépend de : T02, T03
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-027 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Rendre effective la validation du couple provider/modèle et aligner la règle de
modèle par défaut entre backend, inventaire et UI.

## Périmètre

- `providers/factory.py` : brancher `check_models`/validation d'inventaire
  (avec cache/TTL ou collecte bornée) ; distinguer inventaire autoritaire en
  ligne et mode hors ligne/dégradé (permissif sur les modèles
  déclarés/`default_model`/configs) ; aligner `resolve()` et
  `default_model_for()` sur la même priorité.
- `runtime.py` : `_validate_session_config`/`new_session`/`update_session_config`
  vérifient le modèle (existence, éligibilité agent, capacités essentielles)
  quand l'inventaire est en ligne autoritaire ; erreur actionnable (provider,
  modèle, disponibles ou raison dégradée) ; `start_turn` refuse explicitement un
  modèle disparu avant l'appel provider ; sessions legacy restent lisibles.
- Alias/résolution : accepter l'alias servi et le nom de fichier si le provider
  le sert ; exposer le libellé/provenance pour éviter la confusion
  `muse-stq30`/`muse-glimmer-1.5`.
- UI minimale (sans refonte PRD-028) : `defaultsForProvider()` applique la même
  règle que le backend pour `default_model` absent de l'inventaire ; ne casse
  pas le verrouillage de session PRD-026.
- Tests : modèle valide/inconnu en ligne, hors ligne permissif, alias/fichier,
  session legacy, thinking/capacités, défauts backend vs UI, non-régression
  Prompt/Code.

Hors périmètre : machine d'état/bascule (PRD-028), refonte UI
provenance/erreurs (PRD-028), modification des pensées/compétences métier.

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-06/F-12 ; `factory.py:554-576`
  (défini, jamais appelé), `runtime.py:271-305`, `index.js:910-923` ;
  `adapters.py:457,574` (`check_models=False`).
- Étapes : définir la politique de validation (en ligne/hors ligne) et
  l'exposer dans le PRD/notes → implémenter côté factory → brancher runtime
  session/tour → aligner UI défauts → tests.
- Vérification prévue : tests unitaires de validation et de défauts ; test qui
  échoue si un modèle inconnu en ligne est accepté ou si un modèle déclaré hors
  ligne est refusé à tort ; gates + recette IRL T06.

## Critères d'acceptation

- [ ] PRD-027 validé par l'utilisateur (date) avant exécution.
- [ ] Un modèle absent d'un inventaire en ligne autoritaire est refusé avec un
      message explicite à la création/modification de session et au tour.
- [ ] Hors ligne/dégradé : les modèles déclarés/configs restent acceptés (pas
      de régression de préparation hors ligne).
- [ ] Sessions legacy lisibles ; aucune migration destructive.
- [ ] `resolve()`/`default_model_for()`/UI appliquent la même règle de défaut ;
      alias/nom de fichier gérés explicitement.
- [ ] Tests ajoutés/mis à jour ; gates projet au vert.
- [ ] Documentation/traces mises à jour ; commit atomique
      `[PRD-027/TICKET-04]`.

## Notes / décisions

- Politique exacte de validation hors ligne à consigner dans les notes du
  ticket et le README (pas de refus d'une session configurable serveur éteint).
- Vérifier l'impact sur les tests existants `test_nex_agent_providers.py`,
  `test_nex_agent_basalt.py`, `test_nex_agent_routes.py`,
  `test_nex_agent_session_config.py`.
