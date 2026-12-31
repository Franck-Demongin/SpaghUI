# TICKET-03 — Capacités par modèle : Basalt v0.12, contexte, thinking, vision

- PRD : `PRD-027-nex-agent-provider-inventory`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-31

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-027 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Remplir les capacités/thinking/vision/contexte réels par modèle à partir des
métadonnées Basalt v0.12 (et fallback v0.11/config), et corriger la perte du
`context_window` Ollama.

## Périmètre

- `providers/adapters.py` :
  - Basalt : parser `/v1/models` v0.12 (`reasoning.supported_efforts/default`,
    `architecture.input_modalities`, `context_length`, `meta.n_ctx`,
    `status.value/error`, `kv`) ; implémenter `probe_thinking`,
    `probe_vision`, `probe_context` (requête `/props?model=<id>` quand
    pertinent) ; remplir `ModelDescriptor.capabilities`/`thinking` par modèle ;
    fallback statique/config si champs absents (v0.11).
  - Ollama : reporter `context_window` dans les capabilities de l'inventaire
    (`adapters.py:387-391`).
  - OpenAI/OpenCode : préserver les comportements existants ; ne pas inventer
    de capacité inconnue (fallback déclaré/unknown documenté).
- `providers/config.py`/`thinking.py`/`context_window.py` : priorité et
  combinaison config/probe explicites ; `capabilities.context_window` de config
  reste prioritaire (PRD-023) ; cache court par provider/modèle et invalidation
  compatible PRD-028.
- Tests : payloads v0.12 (reasoning/modalités/contexte/status failed), multi-
  modèles, fallback v0.11/champs absents, `/props?model=`, thinking/vision,
  contexte config prioritaire, Ollama context_window, non-régression OpenCode/
  Polystrata.
- Documentation : README (capacités par modèle, fallback, limites v0.11).

Hors périmètre : affichage UI détaillé (PRD-028), validation de session (T04),
découverte config (T02).

## Plan d'attaque

- Contexte / faits observés : ETUDE-005 F-04 ; `adapters.py:244-275,448-539` ;
  `/v1/models` v0.12 `service_core.py:208-233` ; `/props?model=` handler
  Basalt `handler_pages.py:87-105` ; `context_window.py` ; PRD-023 pour la
  priorité config.
- Étapes : fixtures v0.12/v0.11 → parseur modèle central → sondes Basalt
  thinking/vision/contexte → branchement descriptors → correction Ollama →
  tests non-régression providers.
- Vérification prévue : tests unitaires qui échouent sans parsing des nouveaux
  champs ; tests de priorité config/probe ; tests v0.11 sans crash ; gates.

## Critères d'acceptation

- [x] PRD-027 validé par l'utilisateur le 2026-12-31 avant exécution.
- [x] Les capacités/thinking/vision/contexte Basalt sont résolus par modèle
      (v0.12) et retombent proprement sur config/statique si absents.
- [x] `/props?model=` utilisé pour le contexte modèle ; cache borné ; priorité
      `context_window` config documentée et testée.
- [x] `status.value = "failed"` (et erreur associée) est porté au descriptor
      sans faire planter l'inventaire.
- [x] `context_window` Ollama préservé dans l'inventaire.
- [x] Aucune régression OpenCode/Polystrata/OpenAI/Ollama ; tests + gates.
- [x] Documentation/traces mises à jour ; commit atomique
      `[PRD-027/TICKET-03]`.

## Notes / décisions

- Livré : `thinking_from_basalt_entry/payload` (reasoning v0.12), parsing
  `architecture.input_modalities`, `context_length`/`meta.n_ctx`, `status/error`
  dans `BasaltAdapter.list_models` ; `probe_thinking` Basalt (modèles puis
  `chat_template_caps` via `/props?model=`) ; `probe_vision`/`describe_vision`
  (probe prioritaire, fallback config) ; `probe_context` Basalt
  `/props?model=` -> `/v1/models` -> `/health` ; `context_window` Ollama
  préservé dans l'inventaire.
- Précédence retenue : probe v0.12 prioritaire pour vision/thinking quand
  présent, config en fallback ; `capabilities.context_window` config reste
  prioritaire sur la sonde (PRD-023).
- Tests : `custom_packs/tests/test_nex_agent_provider_capabilities.py` (7 tests) ;
  test contexte Basalt mis à jour pour vérifier `?model=qwen4-stq4` ; Basalt 24,
  providers 30, context_capacity 14, inventaire 6 OK.
