# TICKET-01 — Socle providers pack-local

- PRD : PRD-007-nex-agent-poc
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le pack `nex` dispose d'un socle providers stdlib autonome (config TOML,
capacités, thinking, adaptateurs `openai-chat`/`ollama-native`/`opencode`/
`polystrata`, fabrique) couvert par des tests sans réseau ni GPU.

## Périmètre

- `custom_packs/nex/agent/providers/` : modules adaptés d'AI_Studio
  (`config`, `thinking`, `http`, `adapters`, `factory`, `ollama_native`,
  `__init__` façade) + notice/licence MIT d'origine.
- Exemple de configuration (`settings.toml` type, sans secrets) et helpers de
  chargement/validation (fail-fast : clé inconnue, type, kind, capacité
  essentielle, défaut inconnu).
- Tests `custom_packs/tests/test_nex_agent_providers.py` (stdlib, sans réseau).

Hors périmètre : ressources locales/VRAM et cycle de vie serveurs (T02), routes
et UI (T03), profils de prompts (T04), dépendances externes.

## Plan d'attaque

- Contexte / faits observés (`ETUDE-001` §2.1) :
  - AI_Studio `core/providers_config.py` : `load_providers_config` (TOML,
    `tomllib`), `ADAPTER_KINDS`, `CapabilitiesSpec`, `ThinkingSpec`,
    `ModelSpec`/`ProviderSpec`, validation des clés (surface + avancées),
    défauts par `kind` via `adapter_defaults`.
  - `core/providers_adapters.py` : registre statique en allowlist ;
    `OpenAIChatAdapter`, `OllamaNativeAdapter`, `PolystrataAdapter`,
    `OpencodeAdapter` ; `StreamEvent`/`ChatSession` dans `contracts`/`client`.
  - `core/providers_thinking.py` : valeurs canoniques, dialectes
    (`think`/`reasoning_effort`/`thinking`), sondes best-effort ; payloads
    stricts.
  - `core/ollama_native.py` : transport `/api/chat` NDJSON (think, tools,
    images, usage).
  - Tout est stdlib (`urllib`, `tomllib`, `dataclasses`) ; licence MIT.
- Étapes :
  1. Porter le sous-ensemble nécessaire dans le pack (pas de copie du dépôt
     entier) : contrats `ChatMessage`/`ChatSession`/`StreamEvent`, config TOML,
     thinking, http, adaptateurs (4 kinds retenus ; `anthropic-messages` en
     backlog), fabrique minimale (`ProviderFactory`: résolution, clés par env,
     capacités essentielles, dégradations, `build_session`, `inventory_models`
     / `describe_model`).
  2. Adapter les chemins/constantes à SpaghUI (pas de XDG AI_Studio imposé ;
     le chemin de config est fourni par l'appelant — défaut décidé en T03/§5).
  3. Conserver l'attribution MIT (en-tête ou fichier `LICENSE-AI_Studio` dans
     le sous-dossier) et documenter la provenance.
  4. Écrire les tests sans réseau : config valide/invalide, défauts par kind,
     fusion capacités modèle, absence capacité essentielle, éligibilité agent,
     payload thinking + erreur valeur non supportée, résolution
     provider/modèle, lecture clé env (jamais exposée), session header
     OpenCode, parsing NDJSON Ollama avec mock `urlopen`, inventaire modèles
     avec `fetch_json` injecté.
- Vérification prévue : `.venv/bin/python -m unittest custom_packs.tests.test_nex_agent_providers -v`
  puis `unittest discover -s custom_packs/tests`. Vérifier qu'un test de
  validation échoue bien avec une config invalide (pas de mock complaisant).

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Les 4 kinds (`openai-chat`, `ollama-native`, `opencode`, `polystrata`)
      se chargent depuis TOML avec leurs défauts et capacités.
- [ ] Secrets lus uniquement par variable d'environnement nommée ; aucune clé
      dans les erreurs/sérialisations.
- [ ] Modèles non éligibles (sans streaming/tools/usage) filtrés/exclus des
      inventaires.
- [ ] Tests sans réseau/GPU ajoutés et verts ; gate pack + cœur au vert.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit atomique
      `[PRD-007/TICKET-01]`.

## Notes / décisions

À remplir à l'exécution.
