# TICKET-04 — Adaptateur Tavily (search/fetch)

- PRD : `PRD-030-nex-agent-web-tools`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-030 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Implémenter l'adaptateur `WebToolAdapter` de kind `tavily` pour `search` et
`fetch`, avec clé requise via `api_key_env`, erreurs explicites et tests
offline mockés.

## Périmètre

- Endpoints Tavily : `base_url` défaut `https://api.tavily.com`, clé requise
  via `api_key_env` (ex. `TAVILY_API_KEY`) ; vérifier la documentation officielle
  au moment du ticket pour les endpoints/paramètres exacts (`search` et
  extraction/fetch) et consigner les références dans le ticket.
- Implémentation adapter : requêtes HTTP bornées (timeout, taille max,
  redirections contrôlées), clé en en-tête/paramètre requis sans jamais la
  logguer, normalisation résultats search/fetch (titre/url/extrait/contenu
  borné), mapping erreurs (`missing_key`, `unauthorized`, `rate_limited`,
  `timeout`, `http_error`, `invalid_response`,
  `unsupported_capability`).
- Tests offline : serveur HTTP local mocké/fetch injecté (aucun réseau réel) :
  recherche et fetch réussis, clé absente/401, 429, 5xx, timeout, JSON
  invalide, capacité désactivée.
- Recette IRL bornée prévue avec la clé utilisateur (hors tests automatisés,
  consignée en T06).

Hors périmètre : Ollama (T03), outils/runtime (T02), UI (T05), secret stocké
en config ou en session.

## Plan d'attaque

- Contexte / faits observés : T01 config, `providers/env.py`, client HTTP pack.
- Étapes : documenter endpoints/paramètres Tavily → implémenter adapter →
  tests offline mockés → préparer smoke IRL borné (clé fournie).
- Vérification prévue : tests qui échouent si la clé fuite, si la clé absente
  n'est pas signalée `missing_key`, ou si les limites/erreurs ne sont pas
  respectées.

## Critères d'acceptation

- [x] PRD-030 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Adapter Tavily `search`/`fetch` configurable/borné, clé uniquement via
      `api_key_env`, erreurs explicites sans secret.
- [x] Tests offline mockés ajoutés ; gates au vert.
- [x] Traces mises à jour ; commit atomique `[PRD-030/TICKET-04]`.

## Notes / décisions

- Implémenté : `web_tools/tavily.py` + configuration exigeant `api_key_env`
  pour `kind = "tavily"` (validation fail-fast) ; endpoints par défaut
  configurables `POST <base_url>/search` (`query`,`max_results`,`search_depth`)
  et `POST <base_url>/extract` (`urls`,`extract_depth`), base
  `https://api.tavily.com`, auth `Authorization: Bearer <clé>` ; gestion
  `failed_results` et réponses invalides ; factory par défaut enregistre
  Ollama + Tavily.

- L'utilisateur fournit la clé Tavily par variable d'environnement ; ne jamais
  demander de la saisir dans la modale ni la stocker dans le dépôt.
- Contrat confirmé IRL le 2027-01-01 : `POST /search` et `POST /extract` sur
  `https://api.tavily.com` avec `Authorization: Bearer TAVILY_API_KEY` ;
  recherche et extraction (`https://example.com`) OK, aucun secret exposé.
