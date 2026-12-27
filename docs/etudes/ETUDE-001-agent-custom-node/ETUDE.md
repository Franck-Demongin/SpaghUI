# ETUDE-001 — Système agentique encapsulé dans un custom node SpaghUI

> Mécanisme « Étude » : demandes exploratoires ou sujets flous/vaste, plus
> légers qu'un PRD. Pas de tickets ; le livrable est le document ci-dessous +
> l'implémentation si validée. Numérotation `ETUDE-NNN` attribuée au lancement
> (compteur propre, distinct de `PRD-NNN`). Conduite du mécanisme et frontière
> étude-vs-PRD : `docs/etudes/README.md`.
>
> **Gate (C-003)** : une étude à l'état `brouillon` est une **proposition**.
> Aucune implémentation (§6), aucune branche et aucun code/commit avant validation
> explicite de l'étude par l'utilisateur (accord sur §4-§5).

- Référence : ETUDE-001
- État : brouillon
- Date : 2026-12-27
- Demandeur : utilisateur
- Validée par l'utilisateur le : —
- Branche (si implémentation) : —

## 1. Demande

Contexte : après un check des nœuds officiels utilisant des LLMs (packs
`ollama_models`, `orion4d_metaprompt`, `ideogram46_magic_prompt`), l'utilisateur
propose de réfléchir à un **système agentique directement dans SpaghUI** :
assistant conversationnel capable d'améliorer des prompts et de piloter
l'éditeur/workflows, avec des outils agentiques.

Fonctionnalités demandées (en vrac, à hiérarchiser et compléter) :

1. **Multi-providers** : Ollama, OpenAI-compatible, `opencode-go`, `polystrata`,
   etc. — configurable et extensible, avec prise en compte des spécificités et
   lissage des différences quand c'est possible.
2. **Chat** : conversation multi-tour **sans lancer le workflow global**.
3. **Amélioration de prompts** : adaptée à plusieurs modèles de génération
   (enrichissement, mise en forme JSON — FIBO, Ideogram 4.6…) et **injection
   dans le workflow**.
4. **Capacités agentiques — custom nodes** : lecture/écriture/édition dans
   `data/custom_nodes/` pour créer des custom nodes directement depuis SpaghUI,
   en **préservant les nodes existants**, avec **redémarrage obligatoire**.
5. **Capacités agentiques — workflows** : utilisation du MCP (ou d'autres
   solutions) pour générer et driver des workflows.

Contraintes structurantes (décidées par l'utilisateur le 2026-12-27) :

- **Solution complètement encapsulée dans un custom node, pas de modification
  du core.** On touche au core uniquement pour corriger un bug ou ajouter une
  fonctionnalité non couverte par les custom nodes (décision séparée).
- **Providers** : ne pas partir de zéro ; s'inspirer du projet **AI_Studio**
  (`~/Dev/python/AI_Studio`, même auteur, licence MIT) qui implémente une
  factory multi-providers avec les spécificités et un lissage des différences,
  données dans un `settings.toml` simple à éditer, modèles triés par provider
  selon leurs capacités (ex. tool calling).
- L'étude sert à **conserver une trace structurée** de la discussion puis à
  engager des recherches point par point, en incluant les solutions d'AI_Studio.

Questions à trancher (distinguer bloquantes / non bloquantes / arbitrages) :

- **Bloquantes** : aucune pour ouvrir l'étude. À lever avant implémentation :
  voir §5 (points ouverts).
- **Non bloquantes** (défauts proposés documentés en §5) : nom/slug du pack,
  stockage des secrets, format de persistance des sessions, transport du
  streaming (SSE/chunked vs polling), cible d'écriture (source `custom_packs/`
  vs runtime `data/custom_nodes/`).
- **Arbitrages** : niveau d'autonomie de l'agent sur les workflows (proposer vs
  exécuter), politique d'approbation des outils (lecture/modif/destructif),
  portage AI_Studio (adaptation vs dépendance vs réécriture), place de l'UI
  (modale attachée au nœud vs autre).

Hors périmètre de l'étude : toute modification du core ; toute implémentation
avant validation de l'étude ; gros téléchargements de modèles ou benchmarks
longs.

## 2. Recherches

Méthode : brain d'abord (`brain/INDEX.md` → `notes/` → `raw/`), puis code des
deux dépôts, puis web si besoin (toute recherche web est ingérée dans `brain/`
via le skill `documentaliste` avant citation). Les décisions vont en §5, pas
dans `brain/`.

Axes à dérouler (statut : à faire sauf mention) :

- **R1 — Socle providers AI_Studio** (fait 2026-12-27, synthèse §2.1) : `src/ai_studio/core/providers*.py`
  (`providers.py`, `providers_config.py`, `providers_adapters.py`,
  `providers_http.py`, `providers_thinking.py`, `providers_upstream.py`,
  `ollama_native.py`), `settings.py`, `contracts.py` ; `docs/CONFIG.md`,
  `docs/ARCHITECTURE.md`, `docs/exemples/settings.toml`. Relever : kinds de
  providers (`ollama-native`, `polystrata`, `opencode`, OpenAI/Anthropic
  compatible), champs de config (`default_model`, `max_concurrent`,
  `default_thinking`, `api_key_env`…), déclaration/détection des capacités
  (tool calling, vision, thinking), tri des modèles, formats des messages/tool
  calls, streaming, gestion d'erreurs.
- **R2 — Réutilisation AI_Studio** : inventorier les modules autoportants
  (`contracts`, `providers*`, `tools`, `sessions`, `confirm`, fichiers/sandbox)
  et leurs dépendances ; comparer portage/adaptation dans le pack, dépendance
  externe, ou réécriture minimale. AI_Studio est MIT (même auteur) — vérifier
  notices/licence en cas de reprise de code.
- **R3 — Briques AI_Studio pour le chat et l'agentique** : `katia/` (chat,
  streaming, sessions, images, outils filesystem sandboxés, confirmations) et
  `thering/runtime/` (`agent_loop.py`, `orchestrator.py`, `budget.py`, SSE de la
  Console) — repérer les idées réutilisables sans embarquer tout le cadre.
- **R4 — Capacités réelles d'un custom node SpaghUI** : `node_extensions.py`
  (`Routes`, `web`, `adapt_node`, éditeurs, snapshots), `WEB_MODULES`,
  précédent UI modale du pack `orion4d_metaprompt` (« Open APP »), limites
  (pas de panneau docké global sans core), cycle de vie du
  `CustomNodesManager` (`data/custom_nodes/<pack>/`, config
  `data/custom_nodes_manager.json`, chargement au démarrage uniquement, code
  in-process non sandboxé), restart (`restart_application` / endpoint updates),
  conventions `custom_packs/` (source) vs `data/custom_nodes/` (runtime).
- **R5 — Pilotage des workflows depuis un pack** : API HTTP internes vs client
  MCP (`app.py --mcp`, `spaghui_app/mcp_server.py`) vs bridge éditeur
  (`spaghui_app/mcp_editor.py` + `web/mcp-live.js`). Vérifier qu'une route
  serveur d'un pack peut appeler `/api/mcp/editor/command` comme le client
  stdio (sans `Origin`, avec `X-SpaghUI-Editor`) ; prérequis « MCP Live »
  activé + éditeur ouvert ; alternative headless (WF sauvegardés + file de
  runs). Lister les outils disponibles : `list_nodes`, `describe_node`,
  `inspect_tab`, `edit_tab` (+ `revision`, `undo_edit`), `run_tab`,
  `run_workflow`, `get_run_status`, `get_run_result`, `stop_run`.
- **R6 — Chat, UI et transport dans le pack** : session multi-tour, historique,
  persistance, annulation/stop, pièces jointes ; options de streaming sur le
  serveur stdlib (`ThreadingHTTPServer` : chunked/SSE manuel vs jobs +
  polling) ; intégration UI dans un nœud (DOM widget / éditeur / modale).
- **R7 — Profils de prompts et injection** : formats cibles (FIBO VGL, Ideogram
  4.6 JSON déjà dans `spaghui_app/diffusion/ideogram46/magic_prompt.py`,
  `.agents/skills/fibo2-prompt` + `brain/notes/fibo2-prompt-vgl.md`, texte
  libre) ; validation avant écriture ; mapping cible → node/paramètre ;
  application via `edit_tab` + undo ou proposition avec diff.
- **R8 — Création de custom nodes par l'agent** : confinement des chemins,
  préservation de l'existant (nouveau pack/type par défaut, backup +
  confirmation pour modifier), validation en sous-processus (compile, import
  avec timeout, schéma `NODES`/`Routes`, tests sans GPU), restart sans casser
  un job en cours, reprise de session après restart, divergence source
  `custom_packs/` vs runtime `data/custom_nodes/`, rollback en cas d'échec.
- **R9 — Sécurité, secrets, approbations** : `settings.toml`/env hors
  workflows, politique lecture/modif/destructif alignée sur les annotations
  d'outils MCP existantes, prompt injection via contenus/outils, audit des
  appels d'outils, absence de shell par défaut, app local-only (contrôles
  Host/Origin existants).

Faits déjà relevés lors de la discussion initiale (à approfondir, pas encore
vérifiés en profondeur) :

- SpaghUI dispose déjà d'un serveur MCP stdio (`app.py --mcp`) pilotant
  l'instance locale par HTTP, avec édition live des onglets via bridge éditeur
  (révisions + undo) et exécution/résultats/arrêt de runs ; MCP et Ollama sont
  déjà dans les dépendances (`mcp==2.3.0`, `ollama==0.6.3`), `httpx` présent.
- Serveur SpaghUI : `ThreadingHTTPServer` + `http_handler.py` (pas de framework
  async, pas de SSE natif).
- Custom nodes : chargés depuis `data/custom_nodes/<pack>/`, config lue au
  démarrage, code exécuté dans le process sans sandbox ; source du fork dans
  `custom_packs/nex/`.
- AI_Studio : `core/` contient providers/config/adaptateurs/thinking, client,
  sessions, tools, sandbox fichiers, confirmations ; KatIA (chat) et TheRing
  (boucle agentique, console SSE) ; `settings.toml` avec sections
  `[providers]`, `[providers.<nom>]` (`kind`, `base_url`, `api_key_env`,
  `default_model`, `max_concurrent`, `default_thinking`…), `[sandbox] root`.

### 2.1 R1 — Socle providers AI_Studio (fait, 2026-12-27)

Sources lues (lecture seule, `~/Dev/python/AI_Studio`) :
`src/ai_studio/core/providers.py`, `providers_config.py`,
`providers_adapters.py`, `providers_thinking.py`, `providers_http.py`,
`providers_upstream.py`, `ollama_native.py`, `contracts.py`, `settings.py`,
`client.py`, `tools.py`, `thering/console/api/providers_api.py` ;
`docs/CONFIG.md`, `docs/ARCHITECTURE.md`, `README.md` (§ providers) ;
`docs/exemples/settings.toml` ; tests `tests/core/test_providers.py` (3507 l.)
+ `test_ollama_native.py` (353 l.) + 15 autres fichiers `tests/core/`.

**Constat structurant** : le cluster providers est **stdlib uniquement**
(`urllib`, `tomllib`, `dataclasses`), licence MIT (même auteur), sans framework.
Il est donc portable dans un custom node SpaghUI sans dépendance nouvelle.

Faits clés :

- **Config `settings.toml`** (TOML, `tomllib`) : `[providers] default = ...` +
  `[providers.<id>]` ; clés utilisateur `kind`, `base_url`, `api_key_env`,
  `default_model`, `default_thinking`, `max_concurrent`, `parallel`,
  `directory`, `command` ; overrides avancés `lifecycle`, `probe_url`,
  `capacity_url`, `check_models`, `local`, `session_header`, `capabilities`,
  `models.<nom>` (`local`, `capabilities`). Validation **fail-fast** : clé
  inconnue, type invalide, `kind` hors allowlist, capacité essentielle absente
  ou `default` inconnu ⇒ erreur explicite. Écriture atomique des défauts
  (`update_default_inference`).
- **Secrets** : jamais dans `settings.toml` ; la déclaration référence un
  **nom de variable** (`api_key_env`). `.env` chargé par ordre de précédence
  (env processus > `AI_STUDIO_ENV_FILE` > `.env` du cwd > `.env` config
  utilisateur), jamais dans le venv/paquet ; une `key_present` booléenne est
  exposée, jamais la clé.
- **Kinds / adaptateurs** (allowlist statique, registre interne sans import
  dynamique) : `openai-chat`, `ollama-native`, `polystrata`, `opencode`,
  `anthropic-messages`. Chaque adaptateur porte les défauts du kind
  (`base_url`, `lifecycle` `managed|external|remote`, sondes, `check_models`,
  `local`, `session_header`, capacités, descripteur thinking) et implémente
  transport/stream, inventaire modèles, sondes, disponibilité, libération des
  ressources concurrentes.
- **Capacités** : `CapabilitiesSpec(streaming, tools, usage, seed, temperature,
  thinking)` ; les trois premières sont **essentielles** (refus au chargement si
  absentes), `seed`/`temperature` optionnelles (dégradation tracée par
  provider/modèle/agent), `thinking` décrit par `ThinkingSpec(supported,
  values, default, request_param, response_field, source)`. Surcharges par
  modèle via `[providers.<id>.models.<nom>]`. Un modèle est **éligible agent**
  si `streaming & tools & usage` ; les inventaires filtrent les non-éligibles
  (ex. Ollama exige `completion` + `tools`, OpenCode exige `api.chat-completions`
  + tools) et exposent `ModelDescriptor(id, name, capabilities, thinking,
  local, source, loaded, current, eligible_agent, error)`.
- **Thinking** : valeurs canoniques `off/on/minimal/low/medium/high/xhigh/max` ;
  dialectes de payload `think` (Ollama booléen/niveau), `reasoning_effort`
  (Polystrata/OpenCode/Anthropic), `thinking` (objet
  `{type: disabled|enabled}` OpenCode). Sondes best-effort par kind :
  Ollama `/api/show`, Polystrata `/props` (`reasoning_effort`), catalogue console
  OpenCode (source des capacités/thinking des modèles). Valeur explicitement
  non supportée ⇒ erreur (pas de repli silencieux) ; `default_thinking`
  incompatible ⇒ dégradation tracée. Cache borné (`CachedThinkingResolver`).
- **Transport normalisé** : `ChatSession` + `StreamEvent(phase: reasoning |
  content | tool_call)` ; SSE OpenAI parsé avec assemblage des fragments
  `tool_calls` en appels complets ; historique sérialisé avec `tool_calls` /
  `tool_call_id` (fenêtre glissante qui ne coupe pas un groupe tool) ;
  `ollama_native.py` traduit la même session vers `/api/chat` NDJSON (think,
  tools, images, options, usage) ; `anthropic-messages` mappe messages/outils
  OpenAI-like ↔ SSE Anthropic avec budgets de thinking ; `opencode` injecte
  l'en-tête de session `x-opencode-session` (UUID par session).
- **Fabrique** (`ProviderFactory`) : résolution `(provider, modèle)` (agent →
  override run → `default_model` provider → défaut run) ; clé lue par variable
  d'environnement ; capacités essentielles vérifiées ; dégradations tracées ;
  plafond de concurrence = `max_concurrent` sinon sonde capacité sinon 1 ;
  **garde-fou d'exclusivité locale** (au plus un couple provider/modèle local
  distinct par run) ; `ensure_ready` par kind.
- **Ressources locales / VRAM** (directement pertinent pour SpaghUI) :
  `release_ollama_models` décharge les modèles Ollama chargés (`/api/ps` puis
  `/api/generate` vide avec `keep_alive: 0`) ; avant de lancer un serveur local
  `managed` (Polystrata), les ressources locales concurrentes sont libérées ;
  Polystrata `managed` lance `strata.py serve --profile ... --port ...
  --parallel N`, sonde `/health` et `/props` (`total_slots`, capacités
  `reasoning_effort`), permet la bascule à chaud `/api/models/load` ;
  `lifecycle = external` sonde un serveur déjà lancé ; `remote` exige une clé.
- **Adéquation au pack SpaghUI** : le socle est portable (stdlib, MIT, même
  auteur → notice d'attribution à ajouter) ; les tests sont sans réseau/GPU
  grâce aux sondes/fetch injectables ; points d'adaptation : chemin du
  `settings.toml` (pack-local vs XDG AI_Studio), coordination VRAM avec les
  caches persistants de SpaghUI (pas de hook fin de workflow, cf.
  `brain/notes/memoire-vram-ram-workflows.md`), transport du chat via les
  routes pack (serveur stdlib sans SSE natif → polling ou chunked manuel),
  et UI du pack (modale type MetaPrompt).
- **Limites / écarts** : pensé pour KatIA/TheRing (console FastAPI/SSE non
  portable), pas de hooks VRAM SpaghUI, `anthropic-messages` non demandé pour
  le PoC, inventaire OpenCode dépend d'un catalogue réseau (à mocker en tests),
  la « sélection par capacités » est un **filtrage d'éligibilité + capacités
  exposées par modèle**, pas un classement global.

## 3. Analyse de faisabilité

Évaluation préliminaire (à consolider avec les recherches R1–R9) :

| Point | Faisabilité | Risque | Commentaire |
|---|---|---|---|
| Multi-providers | Élevée | Faible/moyen | Factory + `settings.toml` à reprendre d'AI_Studio ; OpenAI-compatible couvre une large part ; adaptateurs natifs pour `opencode-go` / `polystrata` à calquer sur AI_Studio ; attention secrets, timeouts, capacités hétérogènes. |
| Chat multi-tour | Élevée | Faible | Indépendant du moteur de graphe ; reste le transport (streaming/polling) et la persistance des sessions. |
| Amélioration + injection de prompts | Élevée | Faible/moyen | Profils de sortie (texte, VGL FIBO, JSON Ideogram) + validation ; injection via les primitives d'édition live existantes ou diff/apply ; point sensible : mapping cible → node/paramètre. |
| Custom node authoring | Moyenne | Élevé | Simple en surface (fichiers + validation + restart) mais code in-process non sandboxé, restart disruptif, divergence source/runtime, préservation de l'existant à garantir. |
| Pilotage workflows (MCP/API) | Élevée | Moyen | Primitives déjà présentes à ~70–80 % ; la partie live dépend d'un éditeur ouvert + MCP Live ; alternative headless à préciser. |
| Encapsulation 100 % custom node | Élevée | Moyen | Précédent UI modale (MetaPrompt) ; pas de panneau docké global sans core ; dépendre des endpoints publics/bridge plutôt que d'imports internes du core ; cycle restart pour faire évoluer le pack lui-même. |

Points d'attention transverses :

- **Sécurité** : l'agent cumule écriture de code exécuté in-process, appels
  réseau et pilotage de runs ; prévoir confinement des chemins, approbations,
  validation en sous-processus, journal d'audit.
- **Restart** : ne jamais redémarrer avec un job actif sans accord ; persister
  l'état de la conversation et des propositions avant restart.
- **Prompt injection** : les contenus lus (fichiers, résultats d'outils, MCP
  externe) ne doivent pas élargir les permissions.
- **Portabilité** : éviter les chemins absolus machine et les secrets dans les
  workflows.

## 4. Proposition

Orientation pressentie (à consolider après R1–R9) :

- **Un pack custom node dédié** (nom/slug à arbitrer, ex. `agent`), structuré
  selon les conventions `custom_packs/<pack>/` (source) → `data/custom_nodes/`
  (runtime), avec panneau/modale attaché au nœud.
- **Découpage en lots** :
  1. socle providers (factory + `settings.toml` + capacités) et chat multi-tour ;
  2. profils de prompts (texte, FIBO VGL, Ideogram JSON) + validation +
     injection ;
  3. registre d'outils + boucle agentique (inspect/edit/run/status/result)
     alignée sur les primitives MCP ;
  4. client MCP externe (outils tiers) ;
  5. création/édition de custom nodes avec validation, backup, restart et
     préservation de l'existant.
- **Principes** : réutiliser/Adapter AI_Studio (MIT) plutôt que réinventer ;
  passer par les API HTTP/bridge publics du core ; garder chaque lot utile
  indépendamment ; ne rien implémenter avant validation de l'étude.

## 5. Décisions

| # | Décision | Par | Date |
|---|---|---|---|
| 1 | Solution **entièrement encapsulée dans un custom node** ; pas de modification du core, sauf bug avéré ou fonctionnalité non couverte par les custom nodes (décision séparée). | utilisateur | 2026-12-27 |
| 2 | Providers : partir de l'approche **AI_Studio** (factory multi-providers, spécificités/lissage, `settings.toml`, modèles triés par capacités dont tool calling) plutôt que de zéro. | utilisateur | 2026-12-27 |
| 3 | Ouvrir une **étude** pour conserver la trace structurée et engager les recherches point par point, en incluant les solutions AI_Studio. | utilisateur | 2026-12-27 |
| 4 | Numérotation : l'étude agent prend **ETUDE-001** ; l'étude NVFP4 FIBO 2.0 initialement annoncée devient **ETUDE-002**. | utilisateur | 2026-12-27 |
| 5 | R1 (socle providers AI_Studio) jugé suffisant pour ouvrir un **PRD-007 brouillon** : PoC `nexAgent` minimal (providers, chat, garde-fous VRAM, prompts/injection) ; la suite de l'étude reste à dérouler (R2–R9) pour la version finale. | utilisateur | 2026-12-27 |

Points ouverts (à trancher dans §5 au fil des recherches) :

- Nom/slug du pack et nom du nœud ; portée de l'UI (modale, panneau, éditeur).
- Cible d'écriture des custom nodes générés (source `custom_packs/` vs runtime
  `data/custom_nodes/` vs les deux avec sync).
- Niveau d'autonomie (proposer vs exécuter) et politique d'approbation par
  classe d'outil.
- Transport du chat (SSE/chunked vs polling de job) et format de persistance
  des sessions.
- Emplacement des secrets (env vs fichier local ignoré) et du `settings.toml`
  du pack.
- Périmètre de la reprise de code AI_Studio (portage adapté, dépendance,
  réécriture).

## 6. Implémentation et tests

Aucune implémentation : étude en `brouillon`. Toute implémentation est
conditionnée à la validation explicite de l'étude (§4–§5).

## 7. Suites possibles

- Poursuivre les recherches R1–R9 puis valider §4–§5.
- **R1 a suffi pour ouvrir un premier PRD de PoC** : `PRD-007-nex-agent-poc`
  **terminé et validé IRL le 2026-12-27** — nœud `nex_agent` minimal (providers,
  chat, garde-fous VRAM/ressources locales, profils de prompts validés ;
  injection MCP retirée du PoC et renvoyée au backlog agentique). Les axes
  R2–R9 restent à dérouler pour la version finale (outils agentiques, MCP,
  custom nodes).
- À l'issue de l'étude : PRD (ou PRD par lots) pour l'implémentation du pack,
  avec gates `unittest` sans GPU pour providers/prompts/outils et tests bornés
  pour le pilotage de workflows.
- PoC éventuel hors produit (selon la règle « étude de capacité ») avant PRD.
- Report éventuel au `BACKLOG.md` des idées hors périmètre (ex. support NVFP4
  couvert par ETUDE-002).
