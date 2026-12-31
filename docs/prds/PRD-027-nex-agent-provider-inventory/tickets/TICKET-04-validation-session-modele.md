# TICKET-04 — Validation provider/modèle et cohérence des défauts

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : validé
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

- [x] PRD-027 validé par l'utilisateur le 2026-12-31 avant exécution.
- [x] Un modèle absent d'un inventaire en ligne autoritaire est refusé avec un
      message explicite à la création/modification de session et au tour.
- [x] Hors ligne/dégradé : les modèles déclarés/configs restent acceptés (pas
      de régression de préparation hors ligne).
- [x] Sessions legacy lisibles ; aucune migration destructive.
- [x] `resolve()`/`default_model_for()`/UI appliquent la même règle de défaut ;
      alias/nom de fichier gérés explicitement.
- [x] Tests ajoutés/mis à jour ; gates projet au vert.
- [x] Documentation/traces mises à jour ; commit atomique
      `[PRD-027/TICKET-04]`.

## Notes / décisions

- Livré : `ProviderFactory.validate_model(provider_id, model_id)` (inventaire
  en ligne autoritaire -> accepte/canonicalise id/alias/label ou refuse avec
  liste des disponibles ; erreur d'inventaire -> permissif hors ligne ;
  non-éligible agent refusé ; dégradé Basalt avec modèles découverts reste
  contrôlé). `default_model_for()` aligné sur `resolve()` (override puis
  `spec.default_model` puis défaut global). Runtime : validation à
  `new_session`, `update_session_config` et `start_turn` (échec explicite avant
  envoi) ; sessions legacy inchangées/lisibles.
- Politique hors ligne : si l'inventaire est en erreur (`unavailable`,
  `auth`, etc.), aucune nouvelle contrainte n'est ajoutée (préparation de
  session possible serveur éteint) ; si l'inventaire est en ligne ou dégradé
  avec modèles découverts, un modèle inconnu est refusé.
- UI : `defaultsForProvider` choisissait déjà le premier modèle disponible si
  `default_model` est absent de l'inventaire ; aucun changement JS nécessaire,
  le backend refuse désormais explicitement un défaut obsolète omis.
- Tests ajoutés : `custom_packs/tests/test_nex_agent_model_validation.py`
  (7 tests : en ligne, hors ligne, dégradé Basalt, alias/label -> alias,
  précédence override, update, stale start_turn). Isolation du test
  `test_nex_agent_session_config.py` vis-à-vis d'un Ollama local réel
  (fetch_json mocké) — `custom_packs/tests` complet 358/358 OK.
