# TICKET-01 — Configuration, catalogue, secrets et états des fournisseurs d'outils web

- PRD : `PRD-030-nex-agent-web-tools`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-030 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Poser le chargement validé de la section `[web_tools]` de `settings.toml`
(fournisseurs, capacités, `api_key_env`, endpoints, limites), le catalogue et
le payload d'état en lecture seule, sans réseau ni secret exposé.

## Périmètre

- `custom_packs/nex/nex_agent/web_tools/` (ou modules dédiés) : dataclasses
  `WebToolProviderSpec` (`id`, `kind` `ollama|tavily`, `base_url`,
  `api_key_env`, `timeout_s`, `max_results`, capacités `search`/`fetch`),
  `WebToolCatalog` (défauts `default_search`/`default_fetch` + fallback),
  chargement/validation fail-fast de la section `[web_tools]` de
  `data/nex_agent/settings.toml` (même override `NEX_AGENT_SETTINGS`) :
  clés inconnues, types, kind, base_url http(s), capacités booléennes, défauts
  cohérents ; exemple commenté dans `settings.example.toml` ; section absente
  = `unconfigured`, section invalide = erreur isolée sans casser le chat LLM ;
  rechargement quand le mtime de `settings.toml` change (cohérent PRD-028).
- Secrets : résolution via le chargeur d'environnement existant
  (`providers/env.py`) ; seule la présence booléenne (`key_present`) est
  exposée ; jamais la valeur ; aucune sonde réseau au chargement.
- Interface `WebToolAdapter` + factory + registre par `kind` (adapters réels en
  T03/T04, stubs de test offline).
- Statut : fonction `web_tools_payload()` (fournisseurs, capacités,
  `key_present`, état `ready`/`missing_key`/`invalid`/`unavailable`/
  `unconfigured`, erreur) ; route dédiée de lecture seule
  `GET /api/nex_agent/web_tools` ; aucune clé.
- Tests offline : validation config `[web_tools]`, défauts/fallback,
  `key_present`, payload sans secret, adapter registry, section absente/invalide
  (sans casser `[providers]`), rechargement sur mtime.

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

- [x] PRD-030 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Section `[web_tools]` de `settings.toml` validée fail-fast + exemple
      fourni ; config absente gérée explicitement (`unconfigured`), sans crash.
- [x] Catalogue résout default_search/default_fetch + fallback par capacité ;
      adapters enregistrables par kind.
- [x] Payload statut en lecture seule, `key_present` uniquement, aucun secret ;
      aucune sonde réseau au chargement.
- [x] Tests offline ajoutés ; gates au vert.
- [x] Traces mises à jour : `STATUS.md`, PRD/ticket, README si utile.
- [x] Commit atomique référencé `[PRD-030/TICKET-01]`.

## Notes / décisions

- Implémenté : package `web_tools/` (`config.py`, `adapters.py`, `status.py`),
  section `[web_tools]` de `settings.toml`, exemple commenté dans
  `settings.example.toml`, route dédiée `GET /api/nex_agent/web_tools`
  (`AgentRuntime.web_tools_payload`) ; états `unconfigured/invalid/ready/
  missing_key/unavailable`, `key_present` uniquement, validation isolée du
  parseur `[providers]` ; adapters Ollama/Tavily à livrer en T03/T04.

- Décision utilisateur 2027-01-01 : section `[web_tools]` dans `settings.toml`
  et route dédiée `GET /api/nex_agent/web_tools` (point 6 PRD).
