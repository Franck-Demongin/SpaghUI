# TICKET-03 — Résolution de la capacité de contexte provider/modèle

- PRD : `PRD-023-nex-agent-context-observability`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-023.

## Objectif

Résoudre, pour le provider/modèle actif d'un tour, la capacité de contexte
déclarée (architecture, limite provider, source) avec repli 32 768, sans
modifier les requêtes.

## Périmètre

- Config (`providers/config.py`) : ajouter `context_window` aux capacités
  (`CapabilitiesSpec`, clé sous `[providers.<id>.capabilities]` et surcharge par
  modèle `[providers.<id>.models.<model>.capabilities]`), validation stricte
  (entier ≥ 1, sinon erreur de config), exposé dans `ModelDescriptor.as_dict()`
  et le payload catalogue ; pas de clé inconnue acceptée en plus.
- Sondes par adaptateur (`providers/adapters.py` + `thinking.py`/helpers si
  utile), bornées (timeout court) et en cache court par provider/modèle :
  - **Ollama** : `/api/show` → `model_info.*.context_length` (architecture,
    clé suffixe `.context_length`) et `parameters` → `num_ctx` (contexte
    autorisé/réglage Modelfile) ; `/api/ps` si le modèle est chargé (contexte
    effectif) ;
  - **Basalt** : `/health` `max_context`, `/props`
    `default_generation_settings.n_ctx`, `/v1/models` `context_length` ;
  - **PolyStrata** : `/props` `default_generation_settings.n_ctx`,
    `/v1/models` `context_length`/`max_model_len` ;
  - **OpenAI-compat / OpenCode** : `/v1/models` `context_length` /
    `max_model_len` si présent (sinon inconnu) ;
  - priorité : `context_window` configuré explicitement (surcharge), sinon
    `provider_context` effectif, sinon `architecture_context` sondé, sinon
    **32 768** (`source = default`).
- Runtime (`factory.py`/`runtime.py`) : résoudre ce descripteur au démarrage du
  tour (`{window, architecture_context, provider_context, source}`) et le
  stocker dans le tour (exposé dans `/poll`, persisté en session comme métadonnée
  du message/tour) ; échec de sonde → jamais d'échec du tour, repli config/
  default.
- Tests sans GPU : fixtures pour chaque provider (Ollama show local/cloud,
  Basalt health/props, PolyStrata props, `/v1/models` générique), config
  provider + modèle, valeurs invalides rejetées, sonde en échec → repli,
  fenêtre inconnue → 32 768 source `default`, jamais de `num_ctx` ajouté au
  payload.

Hors périmètre : surcharge UI/propositions de plages, modification des
requêtes, compaction, changement de modèle.

## Plan d'attaque

- Contexte / faits : `CapabilitiesSpec`/`ModelSpec` n'ont pas de champ fenêtre
  et `_reject_unknown` refuse les clés inconnues ; `ollama_native.py` n'envoie
  pas `options.num_ctx` ; les sondes `/props`/`/health` existantes ne lisent que
  thinking/vision ; constats vérifiés dans ETUDE-004 §2.3 (Ollama show :
  `.context_length`, `parameters num_ctx` ; Basalt `/props`
  `default_generation_settings.n_ctx` ; PolyStrata `reported_ctx()`).
- Étapes :
  1. Étendre config + `CapabilitiesSpec` + `ModelDescriptor`.
  2. Implémenter les sondes par adaptateur (helpers purs testables + fetch
     injectable) et la résolution priorisée avec source.
  3. Brancher la résolution au démarrage du tour + payload `/poll`/session.
  4. Tests fixtures + config + repli.

## Critères d'acceptation

- [x] PRD-023 validé par l'utilisateur le 2026-12-30 avant exécution.
- [x] `context_window` configurable par provider/modèle et validé (entier ≥ 1).
- [x] Capacité résolue pour Ollama, Basalt, PolyStrata, OpenAI-compat/OpenCode
      avec `source` correcte ; inconnue → 32 768 `default`.
- [x] Aucune modification des payloads/options envoyés (`num_ctx` non injecté).
- [x] Tests ajoutés (`test_nex_agent_context_capacity.py`, 14 tests) ; gates
      `custom_packs/tests` 254/254, `spaghui_app/tests` 179/179.
- [x] Traces mises à jour (`STATUS.md`, PRD §6).
- [x] Commit atomique `[PRD-023/TICKET-03]`.

## Notes / décisions

- Décision ETUDE-004 : sonde provider + déclaration configurable + repli
  32 768 (source `default`) ; surcharge UI et plages calculées = plus tard.
- Livré : `providers/context_window.py` (parsing pur + `build_context_capacity`),
  `CapabilitiesSpec.context_window` (clé `capabilities.context_window`,
  surcharge par modèle), `ModelDescriptor.as_dict()` expose `context_window`,
  `probe_context()` par adaptateur (Ollama `/api/show` + `/api/ps`,
  Basalt `/props`→`/health`→`/v1/models`, PolyStrata `/props`→`/v1/models`,
  OpenAI-compat `/v1/models`, OpenCode console + repli `/v1/models`),
  `ProviderFactory.resolve_context_capacity()` (cache TTL 60 s, repli
  `default`, échec sonde non bloquant), résolution dans `_run_turn` après
  `ensure_ready` et exposition `turn["context"]` + `stats["context"]`.
- Priorité retenue : config explicite (`config`) > provider (`probe`) >
  architecture (`probe`) > 32 768 (`default`) — une surcharge explicite
  utilisateur/UI l'emporte sur la sonde ; valeurs sondées conservées dans
  `architecture_context`/`provider_context` pour affichage/analyse.
