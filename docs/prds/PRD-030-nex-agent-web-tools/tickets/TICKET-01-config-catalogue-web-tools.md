# TICKET-01 — Configuration, catalogue, secrets et états des fournisseurs d'outils web

- PRD : `PRD-030-nex-agent-web-tools`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-030 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Poser le chargement validé de `web_tools.toml` (fournisseurs, capacités,
`api_key_env`, endpoints, limites), le catalogue et le payload d'état en
lecture seule, sans réseau ni secret exposé.

## Périmètre

- `custom_packs/nex/nex_agent/web_tools/` (ou modules dédiés) : dataclasses
  `WebToolProviderSpec` (`id`, `kind` `ollama|tavily`, `base_url`,
  `api_key_env`, `timeout_s`, `max_results`, capacités `search`/`fetch`),
  `WebToolCatalog` (défauts `default_search`/`default_fetch` + fallback),
  chargement TOML fail-fast (clés inconnues, types, kind, base_url http(s),
  capacités booléennes, défauts cohérents) ; override de chemin par variable
  d'environnement (ex. `NEX_AGENT_WEB_TOOLS`) et exemple
  `custom_packs/nex/nex_agent/web_tools.example.toml`.
- Secrets : résolution via le chargeur d'environnement existant
  (`providers/env.py`) ; seule la présence booléenne (`key_present`) est
  exposée ; jamais la valeur ; aucune sonde réseau au chargement.
- Interface `WebToolAdapter` + factory + registre par `kind` (adapters réels en
  T03/T04, stubs de test offline).
- Statut : fonction `web_tools_payload()` (fournisseurs, capacités,
  `key_present`, état `ready`/`missing_key`/`invalid`/`unavailable`/
  `unconfigured`, erreur) ; route de lecture seule `/api/nex_agent/web_tools`
  (ou section additive providers à trancher en début de ticket) ; aucune clé.
- Tests offline : validation config, défauts/fallback, `key_present`, payload
  sans secret, adapter registry, config absente/invalide.

Hors périmètre : appels HTTP réels (T03/T04), enregistrement des outils dans le
registre/runtime (T02), UI (T05).

## Plan d'attaque

- Contexte / faits observés : `providers/config.py` (validation TOML, env
  `NEX_AGENT_SETTINGS`), `providers/env.py` (secrets `.env`), `tools.toml`
  réservé à `read_deny`, `ateliers/base.py` capacités `web.search`/`web.fetch`,
  PRD-029 PoC `poc_echo`.
- Étapes : schéma TOML + exemple → validation/catalogue → états/secrets →
  payload/route → tests.
- Vérification prévue : tests qui échouent si une clé secrète apparaît dans le
  payload, si une config invalide passe, si une capacité absente est annoncée
  `ready`, ou si le chargement déclenche un accès réseau.

## Critères d'acceptation

- [ ] PRD-030 validé par l'utilisateur avant exécution.
- [ ] `web_tools.toml` validé fail-fast + exemple fourni ; config absente gérée
      explicitement (`unconfigured`), sans crash.
- [ ] Catalogue résout default_search/default_fetch + fallback par capacité ;
      adapters enregistrables par kind.
- [ ] Payload statut en lecture seule, `key_present` uniquement, aucun secret ;
      aucune sonde réseau au chargement.
- [ ] Tests offline ajoutés ; gates au vert.
- [ ] Traces mises à jour : `STATUS.md`, PRD/ticket, README si utile.
- [ ] Commit atomique référencé `[PRD-030/TICKET-01]`.

## Notes / décisions

- Point à confirmer à la validation : fichier dédié `web_tools.toml` (proposé)
  vs section dans `settings.toml` ; route dédiée vs section additive providers.
