# PRD-007 — `nexAgent` minimal : PoC de système agentique en custom node

- Référence : PRD-007
- Nature : `feat` (destination : `docs/prds/`) — fonctionnalité locale du fork
- État : en cours
- Date d'ouverture : 2026-12-27
- Validé par l'utilisateur le : 2026-12-27 (PRD + mode autonomie pour les tickets)
- Branche : aucune PR — implémentation locale directe sur `main` (décision #12
  validée, précédent PRD-003/PRD-004/PRD-006)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-007/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est à l'état `brouillon` — c'est une
> **proposition**. Aucune branche, aucun code et aucun commit de ticket avant
> passage à `validé` par accord explicite de l'utilisateur.

## 1. Contexte et objectif

Suite de l'étude `ETUDE-001-agent-custom-node` (§2.1, R1 fait le 2026-12-27) :
le socle providers d'AI_Studio est stdlib-only, sous licence MIT (même auteur)
et portable dans un custom node SpaghUI sans dépendance nouvelle. L'étude retient
une encapsulation **100 % custom node, sans modification du core**, et un
démarrage par un PoC minimal pour obtenir des retours IRL (dont la gestion de la
VRAM) avant la version finale.

**Objectif unique** : livrer un PoC utilisable `nexAgent` (nœud `nex_agent` du
pack `nex`) offrant un chat multi-tour multi-providers (Ollama, OpenAI-compatible,
OpenCode Go, PolyStrata), des garde-fous de ressources locales/VRAM, et
l'amélioration/injection de prompts dans un nœud du workflow — sans toucher au
core.

Faits observés :

- `ETUDE-001` §2.1 : `ProviderFactory`/`ProviderCatalog`/adaptateurs AI_Studio
  (kinds `openai-chat`, `ollama-native`, `polystrata`, `opencode`,
  `anthropic-messages`), `settings.toml` validé fail-fast, capacités
  essentielles (`streaming`, `tools`, `usage`) et optionnelles
  (`seed`, `temperature`, `thinking`), éligibilité agent filtrée par capacités,
  dégradations tracées, garde-fou d'exclusivité locale, libération Ollama
  (`keep_alive: 0`), cycle de vie PolyStrata `managed` (`/health`, `/props`,
  `--parallel`, bascule à chaud) — tout en stdlib (`urllib`, `tomllib`).
- Pack `nex` : source `custom_packs/nex/` (un sous-dossier par nœud + README),
  runtime copié dans `data/custom_nodes/nex/` (ignoré), activateur
  `data/custom_nodes_manager.json` ; précédent UI modale : pack
  `orion4d_metaprompt` (« Open APP »).
- `brain/notes/memoire-vram-ram-workflows.md` : SpaghUI n'a pas de hook de
  libération en fin de run ; les caches VRAM/RAM persistent entre runs (backing
  CPU 12+ GiB, VRAM résiduelle ~4,4 GiB après Z-Image notamment).
- Bridge éditeur cœur (`spaghui_app/mcp_editor.py` + `web/mcp-live.js`) :
  actions `inspect_tab` / `edit_tab` avec `revision` et `undo_edit`, appelables
  par une route serveur du pack comme par `mcp_server.py` (requête locale sans
  `Origin`, en-tête `X-SpaghUI-Editor: 1`), sous réserve que « MCP Live » soit
  activé et un éditeur ouvert.
- `spaghui_app/diffusion/ideogram46/magic_prompt.py` : schémas de prompts
  Ideogram 4.6 déjà documentés dans le code (brief + caption JSON).
- Le serveur SpaghUI est un `ThreadingHTTPServer` sans SSE natif ; les routes
  `Routes`/`web` d'un pack renvoient une réponse complète (pas de streaming
  intégré).

## 2. Périmètre

### Inclus (PoC v0)

1. **Couche providers pack-local** (`custom_packs/nex/nex_agent/providers/`),
   adaptée/portée d'AI_Studio avec attribution MIT :
   - fichier de configuration `settings.toml` (voir §5 pour le chemin) :
     `[providers] default`, `[providers.<id>]` (kind, base_url, api_key_env,
     default_model, default_thinking, max_concurrent, parallel, directory,
     command, overrides avancés) ; validation fail-fast et messages explicites ;
   - kinds : `openai-chat` (défaut), `ollama-native`, `opencode`
     (couvre `opencode-go`), `polystrata` ;
   - capacités essentielles/optionnelles, descripteur thinking, dégradations
     tracées, inventaire des modèles par provider avec éligibilité agent
     (`streaming & tools & usage`) et capacités exposées ;
   - secrets uniquement par variable d'environnement (`api_key_env`), jamais
     dans `settings.toml`, les workflows, les logs ou une réponse HTTP.
2. **Garde-fous ressources locales / VRAM v0** :
   - exclusivité locale : un seul couple (provider, modèle) local distinct
     actif à la fois (garde-fou + erreur explicite) ;
   - déchargement des modèles Ollama locaux utilisés (`/api/ps` +
     `/api/generate` avec `keep_alive: 0`) à la demande et avant libération ;
   - cycle de vie PolyStrata `managed` : lancement/arrêt du serveur local,
     `parallel`, sonde `/props`, bascule de modèle ; `external`/`remote`
     supportés ;
   - aucune éviction des modèles de diffusion SpaghUI en v0 ; les limites
     (caches persistants, pas de hook fin de run) sont documentées dans le
     README du nœud.
3. **Nœud `nex_agent`** (nom affiché `nexAgent`) dans le pack `nex` :
   - champs minimaux : `session_id`, `provider`, `model`, `thinking`,
     `prompt_profile` (les secrets ne sont jamais des champs du nœud) ;
   - sorties : `text` (dernier message assistant), `messages_json`
     (historique borné, sans secrets) ;
   - routes pack `/api/nex_agent/*` : configuration/catalogue (providers +
     modèles éligibles, sans clés), envoi d'un message (tour lancé en tâche de
     fond + polling d'état/évènements), arrêt, reset, sessions ;
   - UI modale « Open APP » : chat multi-tour, choix provider/modèle,
     affichage des capacités (tool calling, streaming, thinking) et du modèle
     local/cloud, envoi/arrêt, statut et erreurs explicites ;
   - sessions persistées sous `data/nex_agent/sessions/` (JSON borné, sans
     secrets), reprise au rechargement ; le chat n'exécute **pas** le workflow
     global.
4. **Profils de prompts + injection** :
   - profils v0 : `text` (libre) et `ideogram46_json` (structure JSON Ideogram
     4.6, validée avant usage) ;
   - route/action « Apply to node » : écrit le prompt validé dans un champ
     texte d'un nœud de l'onglet actif via le bridge éditeur existant
     (`edit_tab`, révision + undo), avec repli copie dans le presse-papiers
     quand le bridge est indisponible (MCP Live désactivé ou aucun éditeur).
5. **Documentation et tests** : README du pack/nœud (installation, settings,
   kinds, limites VRAM), tests `unittest` stdlib sans GPU/réseau sous
   `custom_packs/tests/`, gate du pack + `unittest` cœur.

### Exclus (hors PoC, → backlog / lots suivants)

- Outils agentiques fichiers (`data/custom_nodes/` écriture/édition/validation/
  restart, préservation des nodes existants) et boucle tool-calling autonome.
- Outils de pilotage complets des workflows (run/inspect/status/result) et
  client MCP externe : le PoC ne fait que l'injection dans un nœud.
- Modification du core (interdite par décision utilisateur ; si un besoin non
  couvert apparaît, s'arrêter et demander une décision séparée).
- Adaptateur natif `anthropic-messages`, profil FIBO VGL (format à préciser),
  pièces jointes image/vision, multi-utilisateur/accès distant, recherche web.
- Éviction/coordination fine avec les caches des modèles de diffusion
  (DynamicVRAM, QwenRuntime, etc.) : hors v0, seulement documenté.
- Shell, écriture de fichiers hors `data/nex_agent/`.

## 3. Contraintes techniques

- **Périmètre code** : pack `custom_packs/nex/` uniquement (source) + copie
  runtime `data/custom_nodes/nex/` (ignorée) ; aucune modification de
  `spaghui_app/`, `nodes/`, `web/` cœur. Python 3.13, stdlib uniquement pour le
  socle providers (`urllib`, `tomllib`, `dataclasses`, `threading`) ; pas de
  nouvelle dépendance.
- **Attribution** : code adapté d'AI_Studio (MIT, même auteur) — conserver
  l'en-tête/licence et mentionner la provenance dans le README du nœud.
- **Config et secrets** : `settings.toml` hors workflow, éditable à la main ;
  écriture atomique si l'UI modifie les défauts ; secrets par variables
  d'environnement / `.env` (déjà ignoré par git), jamais journalisés ni
  renvoyés par une route (seulement `key_present`).
- **VRAM / ressources** : pas de téléchargement de modèle dans les tests ; pas
  de benchmark long ; les opérations locales (déchargement Ollama, lancement
  Polystrata) restent bornées et relâchent leurs processus à l'arrêt du nœud/
  serveur ; pas de modification des caches de diffusion.
- **Transport UI** : serveur stdlib sans SSE natif → tours de chat en tâche de
  fond + polling court depuis la modale (pas de blocage de la requête HTTP) ;
  arrêt coopératif entre chunks.
- **UI** : modale/panneau attaché au nœud (précédent MetaPrompt), JS vanilla,
  pas de build Node, pas de panneau docké global.
- **Tests** : `unittest` stdlib sans GPU ni réseau (`custom_packs/tests/
  test_nex_agent*.py`), sondes/fetch/urlopen injectables ou mockés ; les runs
  IRL (Ollama local + un provider cloud si clé disponible) sont bornés et
  annoncés. Gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`
  et `.venv/bin/python -m unittest discover -s spaghui_app/tests`.
- **Fork** : aucun fichier d'organisation dans une PR amont (pas de PR amont
  ici) ; workflows amont intacts ; tests des workflows perso dans
  `workflow/Local/` si besoin.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Adaptateur `anthropic-messages` | hors v0 | Kind déjà présent dans AI_Studio ; à porter si besoin. |
| Profil FIBO VGL structuré | hors v0 | Format à préciser (cf. `brain/notes/fibo2-prompt-vgl.md`, skill `fibo2-prompt`). |
| Outils agentiques MCP / workflow (run, inspect, status) | lot suivant | Réutiliser le registre/outils MCP existants (R4/R5). |
| Création/édition de custom nodes par l'agent | lot suivant | R8 ; garde-fous validation sous-processus + restart. |
| Client MCP externe (outils tiers) | lot suivant | R9. |
| Éviction des caches de diffusion à la demande | lot suivant | Cf. `brain/notes/memoire-vram-ram-workflows.md` (hooks existants). |
| Pièces jointes image / vision | lot suivant | Dépend des capacités vision par provider. |
| Streaming token par token | à évaluer | Polling v0 ; chunked/SSE manuel possible ensuite. |
| Sessions : export/recherche | lot suivant | — |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Encapsulation | tranché (utilisateur) | 100 % custom node, aucune modification du core ; core uniquement si bug/non couvert, sur décision séparée. | 2026-12-27 |
| 2 | Socle providers | tranché (utilisateur) | Partir de la factory AI_Studio (`settings.toml`, capacités, thinking, lissage des différences). | 2026-12-27 |
| 3 | Démarche | tranché (utilisateur) | PoC minimal `nexAgent` d'abord, itérations par retours IRL (dont VRAM). | 2026-12-27 |
| 4 | Pack / type / nom | proposé | Pack `nex`, type `nex_agent`, nom affiché `nexAgent` (préfixe `nex_` obligatoire). | 2026-12-27 |
| 5 | Chemin `settings.toml` | proposé | `data/nex_agent/settings.toml` (runtime, ignoré) + exemple fourni dans le README/paquet ; option de réutiliser `~/.config/ai-studio/settings.toml` à trancher. | 2026-12-27 |
| 6 | Secrets | proposé | Variables d'environnement uniquement (`api_key_env`), `.env` racine déjà ignoré ; jamais dans le JSON du workflow. | 2026-12-27 |
| 7 | Transport chat v0 | proposé | Tour en tâche de fond + polling JSON (pas de SSE), arrêt coopératif. | 2026-12-27 |
| 8 | Persistance sessions | proposé | `data/nex_agent/sessions/<id>.json`, historique borné (fenêtre 20 messages, max 50 sessions). | 2026-12-27 |
| 9 | Injection v0 | proposé | « Apply to node » via bridge éditeur (`edit_tab` + undo) quand MCP Live + éditeur ouvert ; repli copie presse-papiers. | 2026-12-27 |
| 10 | Portage AI_Studio | proposé | Porter/Adapter le sous-ensemble providers dans le pack avec attribution MIT, pas de dépendance externe. | 2026-12-27 |
| 11 | Cible de vérification IRL | proposé | Ollama local (obligatoire) + un provider OpenAI-compatible/OpenCode si clé disponible ; Polystrata si installation locale prête. | 2026-12-27 |
| 12 | Branche | proposé | Implémentation locale directe sur `main`, commits `[PRD-007/TICKET-NN]` (précédent pack `nex`). | 2026-12-27 |

Points à confirmer à la validation : #4–#12 (défauts proposés sauf objection).
Aucun point bloquant restant pour ouvrir les tickets après validation.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Socle providers pack-local](tickets/TICKET-01-socle-providers.md) | — | validé |
| T02 | [Garde-fous ressources locales / VRAM](tickets/TICKET-02-ressources-vram.md) | T01 | validé |
| T03 | [Nœud `nex_agent`, routes et chat multi-tour](tickets/TICKET-03-noeud-chat.md) | T01, T02 | validé |
| T04 | [Profils de prompts et injection dans un nœud](tickets/TICKET-04-prompts-injection.md) | T03 | validé |
| T05 | [Intégration pack `nex`, docs et validation IRL](tickets/TICKET-05-integration-irl.md) | T01–T04 | en cours |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [x] T01–T04 validés (gates au vert, commits référencés) ; T05 technique OK.
- [ ] Critères de réussite observés : tests pack (84/84) + cœur (168/168) au
      vert ; IRL borné fait sans redémarrage (Ollama réel `lfm3-omni:latest` →
      `OK`, libération Ollama vérifiée, bridge lecture seule OK) ; reste IRL
      live avec l'utilisateur (redémarrage, modale, chat UI, injection + undo,
      repli copie, second provider si clé) ; aucune modification hors
      `custom_packs/nex/`, `custom_packs/tests/`, docs et runtime `data/`.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs du pack et
      du nœud, PRD, exemple `settings.example.toml`).
- [ ] Merge vers la branche stable après accord explicite (ici `main` locale,
      selon décision #12).

## 7. Validation et clôture

Exécution en mode autonomie lancée le 2026-12-27 après validation du PRD.

État au 2026-12-27 : T01–T04 validés ; T05 technique et documentation terminés
(copie runtime, exemple `data/nex_agent/settings.toml`, import pack runtime
vérifié, IRL borné Ollama + libération + bridge lecture seule). **En attente de
validation IRL live avec l'utilisateur** : redémarrage de SpaghUI, test de la
modale et du chat depuis l'UI, injection `Apply to node` + undo, repli copie,
second provider si clé disponible. PRD non cloturé avant ce retour.
