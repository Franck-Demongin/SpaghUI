# TICKET-03 — Adaptateur Ollama (search/fetch)

- PRD : `PRD-030-nex-agent-web-tools`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-030 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Implémenter l'adaptateur `WebToolAdapter` de kind `ollama` pour `search` et
`fetch`, avec gestion explicite des clés/erreurs et tests offline mockés.

## Périmètre

- Vérifier d'abord le contrat réel Ollama web (endpoint(s) `web_search`/
  `web_fetch`, base URL, paramètres, format de réponse, nécessité d'une clé
  `OLLAMA_API_KEY`) et le consigner dans le ticket/README ; endpoints
  configurables via `base_url`/chemins.
- Implémentation adapter : requêtes HTTP bornées (timeout, taille max,
  redirections contrôlées), clé en en-tête si `api_key_env` configurée,
  normalisation résultats search/fetch, mapping erreurs (`missing_key`,
  `unauthorized`, `rate_limited`, `timeout`, `http_error`, `invalid_response`,
  `unsupported_capability`, `unavailable`) sans exposer la clé.
- Tests offline : serveur HTTP local mocké/fetch injecté (aucun réseau réel) :
  recherche et fetch réussis, clé absente/401, 429, 5xx, timeout, JSON
  invalide, capacité désactivée dans la config.

Hors périmètre : Tavily (T04), outils/runtime (T02), UI (T05), réseau réel dans
les tests.

## Plan d'attaque

- Contexte / faits observés : `providers/http.py`/clients existants, config
  T01, `providers/env.py`.
- Étapes : confirmer contrat Ollama → implémenter adapter → tests offline
  mockés → documenter limites/clé.
- Vérification prévue : tests qui échouent si une clé fuite dans une erreur, si
  un timeout n'est pas borné, ou si une réponse invalide n'est pas rejetée.

## Critères d'acceptation

- [ ] PRD-030 validé par l'utilisateur avant exécution.
- [ ] Contrat Ollama réel vérifié/consigné ; adapter `search`/`fetch`
      configurable et borné.
- [ ] Erreurs explicites et sans secret ; clé uniquement via `api_key_env`.
- [ ] Tests offline mockés ajoutés ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-030/TICKET-03]`.

## Notes / décisions

- La nécessité d'une clé pour Ollama web et l'URL exacte sont à confirmer au
  début du ticket (point 8 du PRD) ; si l'endpoint est public sans clé, le
  champ `api_key_env` reste optionnel.
