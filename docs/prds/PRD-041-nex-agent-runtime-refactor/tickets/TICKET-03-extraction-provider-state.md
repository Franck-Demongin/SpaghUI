# TICKET-03 — Extraire l'état providers/catalogue et les payloads

- PRD : `PRD-041-nex-agent-runtime-refactor`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-041 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Sortir d'`AgentRuntime` la gestion du cache settings/catalogue providers et la
construction des payloads (`providers`, `web_tools`) vers un collaborateur
dédié, sans changer les réponses HTTP.

## Périmètre

- Extraire (relevé `runtime.py`) :
  `__init__` pour la partie état providers (chemins/signatures/cache/
  `_reload_pending`), `settings_path`, `settings_reload_pending`,
  `_signature_for`, `factory`, `_supports_tools`, `web_tools_payload`,
  `providers_payload`, `_web_tool_context`, `_requested_web_capabilities`,
  `_web_tool_statuses` (~250-300 lignes) ;
- Créer un module collaborateur (proposition : `providers/state.py` ou
  `providers/catalog_state.py`) qui compose `load_providers_config`,
  `ProviderFactory`, les settings et le cache TTL/reload différé, sans
  dépendance à `AgentRuntime` (injection de ce qui relève du runtime : atelier
  courant, tours actifs via callback/état partagé).
- `AgentRuntime` garde son état partagé nécessaire (factory, store, tours) et
  expose les mêmes méthodes publiques (`providers_payload`,
  `web_tools_payload`, `factory`, `settings_path`,
  `settings_reload_pending`) par délégation.
- Adapter les tests qui patchent des attributs privés du runtime liés aux
  providers (`_factory`, `_reload_pending`, signatures…) vers le collaborateur
  ou l'API publique, sans perte d'assertion.

Hors périmètre : modifier `providers/adapter.py`, `factory.py`, `config.py`,
`resources.py` au-delà du strict nécessaire ; changer le JSON des payloads,
les règles de cache/inventaire ou de reload différé ; extraction d'autres
responsabilités (T04+).

## Plan d'attaque

- Contexte / faits observés : `providers_payload` (78 lignes), cache de
  signature, reload différé hors tour actif, `web_tools_payload` ; PRD-027/028
  ont déjà des tests dédiés d'inventaire/cache/contrat à préserver.
- Étapes :
  1. Cartographier l'état provider détenu par `AgentRuntime` et les accès
     depuis les autres méthodes (turns, release).
  2. Créer le collaborateur avec son cache/verrou et y déplacer la logique.
  3. Déléguer depuis `AgentRuntime` en conservant les signatures/retours.
  4. Adapter les tests de patchs privés et passer les tests providers/
     inventaire/runtime.
- Vérification prévue : tests providers existants (inventaire, cache,
  contrat, web tools, UI provider state) + suites complètes ; preuve que le
  payload JSON est identique.

## Critères d'acceptation

- [ ] PRD-041 validé par l'utilisateur (date) avant exécution.
- [ ] Cache/payloads providers dans le collaborateur dédié ; `AgentRuntime`
      délègue sans changer les signatures ni le JSON.
- [ ] Tests providers existants au vert (adaptés seulement sur les patchs
      internes) ; aucun cycle d'import.
- [ ] Gates `custom_packs/tests` + `spaghui_app/tests` au vert ; traces et
      commit atomique `[PRD-041/TICKET-03]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `4864032`.

- <Journal de reprise : contrat du collaborateur, accès aux tours actifs.>
