# nex_agent — nexAgent (pack `nex`)

Nœud custom SpaghUI minimal pour un **chat multi-tour multi-providers**,
l'amélioration de prompts (profils `text` / `ideogram46_json`), l'injection
dans un nœud du workflow actif et des garde-fous de ressources locales (VRAM).

**Ateliers (PRD-017, PRD-029)** : le nœud unique `nex_agent` est la porte
d'entrée de plusieurs ateliers présentés comme onglets complets dans la même
modale (**`Chat` en premier et par défaut**, `Prompt`, `Code` ; `Workflow` plus
tard). Chaque atelier déclare des **capacités explicites** (`capabilities` dans
`/api/nex_agent/providers` : `sessions`, `sidebar`, `attachments.images`,
`attachments.text`, `tools`, `web.search`, `web.fetch`, `prompt_profiles`,
`sandbox`, `hitl`, `validation`, `compaction`, `outputs.finalize`) et l'UI
frontend s'enregistre via un registre (`web/nex_agent/ateliers/registry.js`)
avec des slots (`toolbar`, `sidebar-extra`, `message-extensions`,
`composer-extra`, `actions`) montés par le gabarit commun
(`atelier-template.js`) ; la coquille modale (en-tête, barre provider/modèle/
thinking, onglets dynamiques, overlays) vit dans `shell.js`, Prompt/Code restent
montés en legacy via façade sans changement visuel. Chaque atelier est une
entité indépendante pour ses sessions/historique, son tour en cours
(streaming/polling), son composer et son bouton Envoyer/Arrêter, ses outils, sa
politique HITL, sa blacklist et son audit ; le socle providers/tools/sessions
et les composants UI sont mutualisés. Chaque atelier possède sa liste de
sessions, sa session active et sa configuration d'exécution ; le nœud ne porte
que les données workflow (`source_prompt`, `instructions`, `prompt`). Voir
« Propriété des sessions et configuration » (PRD-026).

> 100 % dans le custom node : aucune modification du cœur. Le socle providers
> est adapté d'AI Studio (MIT, même auteur — voir
> `providers/LICENSE-AI_Studio.txt`), en bibliothèque standard uniquement
> (`urllib`, `tomllib`, `dataclasses`).



## Architecture runtime refactorée (PRD-041, 2027-01-02)

`runtime.py` est une **façade mince** (~140 lignes) : `AgentRuntime` compose des
mixins cohérents sans changer l'API publique (routes, node, tests) :

- `runtime_support.py` : constantes + `serialize_stats`, `context_call_record`,
  `validate_attachments`, `bounded_input` (ré-exportés par `runtime.py`) ;
- `sandbox.py` (`SandboxMixin`) : workspace et navigateur de projets sandbox ;
- `providers/state.py` (`ProviderStateMixin`) : settings/catalogue/factory/
  payloads providers et statut web tools ;
- `tools/runner.py` (`ToolsHitlMixin`) : registre d'outils, exécution des tool
  calls et cycle d'approbation HITL ;
- `session_ops.py` (`SessionOpsMixin`) : CRUD/config/édition des sessions ;
- `turn_runner.py` (`TurnRunnerMixin`) : démarrage/stream/compaction/outils/
  stop/finalisation ; `_run_turn` est un orchestrateur court appuyé sur
  `_prepare_turn_context`, `_maybe_threshold_compact`, `_call_provider_step`,
  `_record_step_and_tools`, `_execute_tool_batch`, `_finalize_turn` (et
  `start_turn` sur `_prepare_start_turn`/`_build_turn`) ;
- `providers/lifecycle.py` (`ProviderLifecycleMixin`) : release/unload/retry
  borné + annulation des tours actifs ;
- `prompt_repair.py` (`PromptRepairMixin`) : `repair_prompt`/`last_assistant`.

Garde-fous : `custom_packs/tests/test_nex_agent_runtime_structure.py` (façade
≤ 700 lignes, mixins présents, pas d'import circulaire vers `runtime.py`,
absence des symboles morts retirés, `_run_turn` découpé ≤ 100 lignes).

## Architecture web refactorée (PRD-040, 2027-01-02)

- **`web/nex_agent/index.js`** (~570 lignes) : orchestrateur mince — cycle de vie
  de la mini-carte du nœud, ouverture/fermeture modale, onglets, glue barre de
  sélection ; aucune logique de conversation ni CSS.
- **Ateliers** (`web/nex_agent/ateliers/`) : `prompt.js` (pane, sessions,
  pièces jointes images, validation/compaction), `chat.js`, `code.js`, montés
  via le registre `ateliers/registry.js`.
- **Socle partagé interne** (`web/nex_agent/shared/`) :
  - `http.js` (`fetchJSON`/`postJSON`), `format.js` (durées/stats/statuts,
    libellés FR Prompt/Code et EN Chat) ;
  - `session-turn.js` (`createSessionApi(atelier)` pour toutes les routes
    `/api/nex_agent/<atelier>/…`, `turnBusy`) ;
  - `message-view.js` (accordéon thinking, marqueur de compaction, signatures
    d'historique), avec `segments.js`, `thinking.js`, `markdown.js`,
    `message-actions.js`, `message-attachments.js`, `composer-attachments.js`,
    `search-bar.js`, `compaction.js`, `context-stats.js`, `autoscroll.js`,
    `session-state.js` ;
  - `provider-config.js` (providers/modèles/config/badges/barre de sélection),
    `modal-controls.js` (statuts/busy/contrôles), `selection-actions.js`
    (changements de config), `atelier-mounts.js` (montage Code/Chat).
- Garde-fous : `custom_packs/tests/test_nex_web_structure.py` (taille de
  `index.js` ≤ 600 lignes, absence de helpers ré-inlinés, liste blanche des
  modules `shared/`, imports résolus, symboles morts retirés) et
  `test_nex_design_tokens.py` pour les styles.

## Version

`nexAgent` possède sa version de travail dans `custom_packs/nex/nex_agent/VERSION`
(actuellement **`0.7.0`**, SemVer), lue/validée par `version.py`. Elle est
indépendante du `VERSION` racine SpaghUI (amont) et ne fait l'objet d'aucun tag
git : le dépôt suit le core + fork, pas les releases du nœud. Le payload
`GET /api/nex_agent/providers` expose `version` (additif) et l'en-tête de la
modale affiche `v0.7.0` à côté de `◉ nexAgent`. Bump : `PATCH` corrections/UI,
`MINOR` fonctionnalité rétrocompatible, `MAJOR` rupture.

## Installation

```bash
cd /home/franck/Dev/SpaghUI
rm -rf data/custom_nodes/nex
cp -r custom_packs/nex data/custom_nodes/nex
```

Le pack `nex` doit être activé dans `data/custom_nodes_manager.json`
(`"enabled": ["nex"]`) ; **redémarrage obligatoire** après copie ou mise à jour
du pack. Vérifier au démarrage : `[Custom Nodes] nex ... [OK]`.

Ajouter le nœud **nexAgent** (`nex_agent`) sur le canevas, puis **Open APP**
pour ouvrir la modale de chat.

## Configuration — `data/nex_agent/settings.toml`

Fichier TOML éditable à la main (runtime ignoré par git). Ordre de résolution :

1. `NEX_AGENT_SETTINGS` (chemin explicite, variable d'environnement du processus) ;
2. `data/nex_agent/settings.toml` (runtime local, copié depuis AI Studio ici) ;
3. `~/.config/ai-studio/settings.toml` (ou `$XDG_CONFIG_HOME/ai-studio/settings.toml`)
   si le fichier local est absent.

On peut donc **réutiliser directement la config AI Studio** (`export
NEX_AGENT_SETTINGS=~/.config/ai-studio/settings.toml`) ou recopier sa section
`[providers]` dans `data/nex_agent/settings.toml` (les autres sections comme
`[sandbox]` sont ignorées). Voir [`settings.example.toml`](settings.example.toml).
La section `[providers]` est obligatoire, validée **fail-fast** (clé inconnue,
type invalide, `kind` hors allowlist, capacité essentielle absente ⇒ erreur
explicite). Les capacités optionnelles `[providers.<id>.capabilities]` incluent
`context_window` (entier ≥ 1, surchargeable par modèle via
`[providers.<id>.models.<nom>.capabilities]`) pour déclarer la fenêtre de
contexte (voir « Contexte — observation en lecture seule »).

```toml
[providers]
default = "ollama"

[providers.ollama]
kind = "ollama-native"          # défauts : external, /api/tags, thinking off/on
default_model = "lfm3-omni:latest"

[providers."opencode-go"]
kind = "opencode"               # remote, catalogue console, x-opencode-session
base_url = "https://opencode.ai/inference/go/openai/v1"
api_key_env = "OPENCODE_API_KEY"
default_model = "deepseek-v4.1-flash-fast"

[providers.polystrata]
kind = "polystrata"             # managed, /health, /props, thinking high
directory = "~/Dev/PolyStrata"
default_model = "qwen4-35b-a3b-ud-iq4_xs"
parallel = 2

[providers."local-openai"]
kind = "openai-chat"            # tout endpoint OpenAI Chat Completions
base_url = "http://127.0.0.1:9000/v1"
default_model = "my-local-model"

# Basalt (serveur local managé : OpenAI Chat Completions + /health + /props)
[providers.basalt]
kind = "basalt"                   # managed par défaut, déchargement /v1/unload
base_url = "http://127.0.0.1:8081/v1"
directory = "~/Dev/Basalt"
config = "configs/qwen4-stq40.json" # chemin relatif à directory (port déduit de base_url)
default_model = "qwen4-stq4"

[providers.basalt.capabilities]
seed = true
temperature = true
vision = true

[providers.basalt.capabilities.thinking]
supported = true
values = ["off", "low", "high", "xhigh"]
default = "high"
request_param = "reasoning_effort"
response_field = "reasoning_content"
```

Avec `kind = "basalt"` (managed par défaut) : si un serveur **identifié**
(réponse `/health` avec `service=basalt`) répond déjà sur `/health`, il est
réutilisé (jamais tué par nexAgent) ; sinon nexAgent le lance à la demande avec
`engine/bin/basalt serve --config <directory>/<config> --port <port base_url>`
(config résolue par modèle, override `command` possible), attend que le
**modèle cible** soit chargé/servi (borne 180 s), redirige les logs vers
`data/nex_agent/basalt.log` et arrête le serveur possédé au rechargement des
settings (hors tour actif) ou à la sortie de SpaghUI (superviseur parent-watch
contre les orphelins). Un serveur externe ne servant pas le modèle demandé est
refusé explicitement (jamais tué) ; un processus possédé servant un autre modèle
est arrêté/relancé avec la config résolue. Le déchargement passe par
`POST /v1/unload {"model": NAME}` par modèle chargé (le serveur reste actif, la
VRAM/RAM du moteur est rendue, la requête suivante recharge) ; un échec de
libération (`busy`, 5xx, 404) n'est plus silencieux et empêche le lancement
d'un provider local concurrent tant que la mémoire n'est pas libérée.

**Inventaire, alias et résolution de config (PRD-027)** :

- nexAgent lit les JSON de config Basalt découverts dans
  `<directory>/configs/*.json` (plus `spec.config`) : seuls les fichiers
  contenant une liste `models[]` sont retenus, les `*.totals.json` et JSON
  invalides sont ignorés. Chaque entrée fournit `alias`, fichier modèle,
  `max-context` et `vision` ; l'inventaire fait l'union avec `/v1/models` du
  serveur actif, sans doublon (provenance, alias et libellé exposés).
- Le lancement managé choisit la config qui déclare le modèle demandé (alias
  ou nom de fichier) ; `spec.config` reste le défaut/fallback (compatibilité
  v0.11) et `command` garde la priorité. Un modèle absent des configs
  découvertes produit une erreur explicite avec les alias disponibles.
- Si le serveur est injoignable, l'inventaire reste **dégradé** mais marqué
  (`source=config`, `state=unverified`, `warning`, `degraded`/`inventory_state`
  dans `/api/nex_agent/providers`) : les modèles déclarés/découverts restent
  sélectionnables pour préparer une session hors ligne ; l'erreur n'est plus
  effacée.
- Basalt v0.12 : les capacités réelles par modèle sont lues dans `/v1/models`
  (`reasoning.supported_efforts/default`, `architecture.input_modalities`,
  `context_length`/`meta.n_ctx`, `status.value/error`) et le contexte/vision
  interrogés via `/props?model=<id>`. Les champs absents (v0.11) retombent sur
  les capacités statiques/config ; `capabilities.context_window` de config
  reste prioritaire sur la sonde (PRD-023).
- La validation de session utilise l'inventaire : un modèle absent d'un
  inventaire en ligne autoritaire est refusé avec la liste des disponibles ; en
  mode hors ligne/erreur d'inventaire, la préparation reste permissive pour ne
  pas casser une session configurée avant démarrage du serveur.
- `check_models` reste accepté dans `settings.toml` pour compatibilité ; la
  validation effective est portée par l'inventaire provider.
- Testé en IRL Basalt v0.12.0 (`Qwen4-35B-A3B STQ`, `Muse-Glimmer-1.5`, alias
  `muse-stq30`) et compatible v0.11 par fallback des champs manquants :
  thinking, vision et tool calls OK.

Clés utilisateur : `kind`, `base_url`, `api_key_env`, `default_model`,
`default_thinking`, `max_concurrent`, `parallel`, `directory`, `config`,
`command`.
Overrides avancés : `lifecycle` (`managed|external|remote`), `probe_url`,
`capacity_url`, `check_models`, `local`, `session_header`, `capabilities`,
`models.<nom>` (`local`, `capabilities`).

Kinds disponibles : `openai-chat`, `ollama-native`, `polystrata`, `opencode`
(couvre `opencode-go`), `basalt`. `anthropic-messages` est en backlog.

### Secrets

**Aucun secret n'est stocké dans le custom node** : `settings.toml` ne contient
que le **nom** de la variable (`api_key_env`, ex. `OPENCODE_API_KEY`). La valeur
est lue au runtime ; ordre de précédence (du plus fort au plus faible) :

1. variables d'environnement du processus ;
2. `NEX_AGENT_ENV_FILE` puis `AI_STUDIO_ENV_FILE` (fichier explicite) ;
3. `.env` à la racine de SpaghUI ;
4. `.env` dans `data/nex_agent/` ;
5. `.env` voisin du fichier `NEX_AGENT_SETTINGS` ;
6. `~/.config/ai-studio/.env` (ou `$XDG_CONFIG_HOME/ai-studio/.env`) — les
   secrets AI Studio existants sont donc réutilisés tels quels.

L'API ne renvoie qu'un booléen `key_present`, jamais la clé ; aucune clé n'est
écrite dans les sessions (`data/nex_agent/sessions/`), les workflows ou les logs.

### Capacités et modèles

Capacités essentielles : `streaming`, `tools`, `usage` (refus au chargement si
absentes). Optionnelles : `seed`, `temperature` (dégradation tracée),
`thinking` (descripteur `values`/`default`/`request_param`/`response_field`),
`vision`, `context_window`. Seuls les modèles éligibles agent
(`streaming & tools & usage`) sont proposés. L'inventaire Ollama filtre sur
`completion` + `tools` et conserve le `context_window` configuré ; OpenCode
filtre sur le catalogue console (`api.chat-completions` + tools).

Chaque modèle exposé par `/api/nex_agent/providers` porte en plus de `id`,
`name`, `source`, `capabilities`, `thinking` : `label`, `alias`, `provenance`
(config/fichier), `state` (`ready/loading/unloaded/failed/unverified`),
`loaded`, `current`, `error`, `warnings`. Les ajouts sont additifs ; les champs
historiques restent présents. Chaque provider expose `inventory_state`
(`ok/degraded/error/empty`), `warning`, `degraded` et le payload global
`settings_reload_pending`.

**Inventaire non bloquant et UI (PRD-028)** : l'inventaire est exécuté hors
boucle événementielle et mis en cache par provider (**TTL 30 s**,
`ProviderFactory.invalidate_inventory`) ; `GET /api/nex_agent/providers?refresh=1`
force un refresh global et `?refresh=1&provider=<id>` un refresh ciblé. La
modale affiche libellé/alias, provenance (`config: fichier`), état, avertissement
et erreur ; un modèle indisponible/en échec est bloqué avec message explicite
(sans bloquer les modèles `unverified`/fallback hors ligne), et un bouton `↻`
par provider permet le refresh ciblé. Propriété de session PRD-026 inchangée.

## Utilisation

- **Éditeur / chat** : la modale ne s'ouvre **jamais** à l'ajout, au
  déplacement, au redraw ou à un changement de paramètre. Elle s'ouvre via
  **Open APP**, ou automatiquement **au lancement d'un run** si `prompt` est
  vide **et** que la sortie `prompt` est reliée en aval (le run échoue alors
  avec `NEX_AGENT_EMPTY_PROMPT` et l'éditeur s'ouvre une seule fois pour ce
  run ; pas d'auto-open si la sortie n'est reliée à rien). Chat multi-tour,
  choix provider/modèle/thinking/profil, badges capacités discrets ; **bouton
  unique Envoyer/Arrêter** à icône (bascule visible selon l'état du tour) ;
  zone de saisie **auto-extensible** : 3 lignes par défaut/min, grandit avec
  le contenu jusqu'à 10 lignes puis devient scrollable. Sessions persistées
  sous `data/nex_agent/sessions/` (voir « Historique » et « Propriété des
  sessions et configuration »). Le chat n'exécute **pas** le workflow global.
- **Entrées `source_prompt` et `instructions`** (bloc repliable, réduit par
  défaut dans la modale ; champs texte persistés dans le nœud + sockets texte
  optionnels câblables) :
  - `source_prompt` (label « Prompt à améliorer ») : prompt de départ transmis
    au modèle comme contexte (`Prompt to improve:` dans le system prompt) ;
  - `instructions` (label « Instructions ») : consignes complémentaires
    ajoutées au system prompt (`Additional instructions:`), en plus des
    instructions du profil (`text` / `ideogram46_json`), utilisées pour le chat
    **et** le reformatage ;
  - si une socket est câblée dans le graphe, sa valeur résolue prime sur le
    champ (affichée en lecture seule avec mention « connecté au graphe ») ;
    vides, elles laissent le system prompt strictement inchangé.
- **Statistiques** : sous chaque réponse LLM (live et persistée) —
  `durée <format adaptatif> · E/S N/M tokens · N.N tok/s` ; durée sans
  composante vide : `<s>.<ms> s` sous la minute, `m:ss.ms` sous l'heure,
  `h:mm:ss.ms` au-delà. Tokens issus du
  `usage` provider (`ollama` : `prompt_eval_count`/`eval_count` ; OpenAI/
  OpenCode/PolyStrata : `usage` SSE) ; si un provider omet les tokens de
  sortie, estimation par chunks marquée `(estimé)` ; `tok/s` calculé sur la
  fenêtre de génération post-TTFT (`total_s - ttft_s`, sinon `total_s`),
  `—` si non mesurable. Stats persistées dans le message assistant de la
  session (champ optionnel rétrocompatible).
- **Sessions historiques (`legacy`, PRD-029)** : les conversations accumulées
  avant le socle PRD-029 ont été déplacées depuis `data/nex_agent/sessions/`
  vers `data/nex_agent/legacy/sessions/` (arborescence par atelier conservée,
  fichiers JSON intacts). Ce dossier est **hors du store actif** : les listes,
  routes et sessions du core `nexAgent` ne le lisent jamais. Il sert de repli
  manuel et de vivier pour une éventuelle réinjection ultérieure : pour
  restaurer une conversation, déplacer son fichier JSON dans
  `data/nex_agent/sessions/<atelier>/` puis rouvrir l'atelier correspondant.
  La migration (`legacy_sessions.py`) est idempotente et n'écrase jamais un
  fichier déjà présent dans `legacy` (collisions signalées, source conservée).
- **Historique** : fichiers JSON dans `data/nex_agent/sessions/` (sous-dossier
  par atelier) ; **50 sessions max** par atelier (purge des plus anciennes par
  mtime), entrées brutes conservées (session v2, compaction PRD-024) ;
  le sélecteur de chaque atelier liste ses sessions (plus récentes d'abord).
  L'atelier Chat utilise la section Sessions dédiée (PRD-031 : titre,
  métadonnées, menu Renommer/Supprimer, brouillon local) ; Prompt/Code legacy
  conservent leur sélecteur et leurs boutons New session / Delete. Aucun
  secret ; le `prompt` validé vit dans le nœud (workflow) et survit à la purge
  de la session.
- **Copier / Utiliser par réponse** : chaque réponse assistant (historique
  rechargé inclus) porte dans son pied, alignés à droite, **Copier** (copie la
  réponse brute du LLM dans le presse-papiers, sans reasoning/stats ni
  traitement) et **Utiliser** (finalise cette réponse précise, écrit `prompt`
  et ferme l'éditeur). Le bouton global Valider a été retiré ; on peut utiliser
  une réponse antérieure même après un message suivant. Boutons désactivés
  pendant le stream et pendant une finalisation. Une **modal de progression**
  (« Préparation du prompt… ») avec spinner, message adapté (Ideogram 4.6 :
  validation JSON + reformatage LLM éventuel) et chrono s'affiche pendant toute
  la préparation, puis se ferme sur succès/erreur.
- **Finalisation déterministe** (`POST /api/nex_agent/finalize`, aucun appel
  LLM de nettoyage ; `/api/nex_agent/validate` conservée) : trim, fins de
  ligne, fences/guillemets englobants, extraction du premier objet JSON pour
  les sorties structurées, puis validation **jsonschema** contre le schéma
  JSON externe de l'output. Les erreurs sont formatées style Pydantic. Un
  output `strict = true` (Ideogram 4.6) bloque l'écriture en cas d'échec et
  conserve le reformatage LLM unique existant ; `strict = false` renvoie des
  avertissements non bloquants et le texte reste utilisable. Aucun Pydantic
  dans le pack.
- **Prompts externalisés** : tous les textes LLM vivent dans
  `custom_packs/nex/nex_agent/prompts/` (`.md`, texte libre, Markdown non
  vérifié) décrits par `manifest.toml` (source de vérité UI des outputs :
  `label`, `description`, `file`, `structured`, `strict`, `format`, `schema`).
  Socle agent par défaut **en anglais** (`system/agent.md`) : réponses directes
  dans la langue de l'utilisateur, prompts générés en anglais sauf règle de
  format contraire, réponse brute sans commentaire/fence/guillemets.
  Hiérarchie fixe : `socle → instructions utilisateur → instructions de sortie
  spécifiques → source_prompt (données)` ; l'historique reste hors system
  prompt ; `tasks/repair.md` est un message d'instruction séparé. Les schémas
  JSON vivent dans `prompts/schemas/` et sont validés au chargement avec
  `jsonschema` (`Draft202012Validator.check_schema`).
- **Outputs livrés** : `text` (prompt libre), `ideogram46_json` (JSON Ideogram
  4.6 strict, `strict = true`), `fibo2_vgl` (JSON VGL FIBO 2.0 permissif,
  schéma `schemas/fibo2_vgl.schema.json`, `strict = false` : clés inconnues
  tolérées, `text_render`, `edit_instruction` + `structured_caption` ; erreurs
  de schéma en avertissements non bloquants ; validable aussi via le skill
  `.agents/skills/fibo2-prompt/scripts/validate.py`).
- **Ajouter la preview** : bouton **« + Ajouter la preview »** adjacent à
  « + Ajouter une image » sous le champ de saisie ; actif dès qu'une preview
  image est affichée dans l'éditeur du workflow actif — dernier rendu d'un run
  ou rendu précédent/image affichée dans la preview via les nœuds du graphe
  (détection et import partagés dans `web/shared/render-source.js` avec
  `nexLoader`) : `activeTab.previews` image du graphe courant, priorité au nœud
  de `activeTab.viewer`, sinon dernière preview, fallback `activeTab.viewer` ;
  désactivé sinon avec titre explicite, rafraîchi par poll léger tant que la
  modale est ouverte. Clic : récupère l'original pleine résolution du cache de
  preview `/api/previews/.../image` pour un nœud en cache (fallback blob), pas la
  vignette plafonnée à 1000 px, l'importe dans `/api/assets` et l'ajoute comme
  pièce jointe (`preview.png` ou `preview-<n>.png`, déduplication par asset,
  limite 4/vision partagées). Réinjecte la preview pour une nouvelle génération ;
  aucun résultat d'un autre onglet, aucun backend supplémentaire, `save_image`
  sans preview non capturé en v1.
- **Images jointes et vision** : bouton **« + Ajouter une image »** + barre de
  vignettes sous le champ de saisie (dialogue fichier navigateur/OS
  `input[type=file]` PNG/JPEG/WebP ou glisser-déposer ; **pas** de sélecteur
  Tkinter `/api/assets/pick`) ; **1 à 4 images par message**, uploadées dans le
  store d'assets SpaghUI (`POST /api/assets`), toutes conservées dans
  l'historique de session (métadonnées `{asset,label,width,height,mime}` ;
  jamais de base64 dans sessions/workflows). Normalisation à l'envoi : EXIF,
  sans contrainte de ratio, côté max **2048 px**, poids encodé max **4 MiB**,
  alpha → PNG sinon JPEG. **Capacité `vision` explicite obligatoire** :
  déclarée dans `settings.toml` (`capabilities.vision = true` provider ou
  modèle), sondée pour PolyStrata (`/props.modalities.vision`, fallback
  `/health.images` ou section `vision` du profil avec `mmproj` présent),
  Ollama (`/api/tags` capabilities) et OpenCode (catalogue console) ; badge
  UI `vision: yes/no`. Un modèle sans vision affiche un avertissement bloquant
  et refuse l'ajout/envoi d'images (et le serveur refuse aussi le tour si le
  message ou l'historique contient des images). Réinjection manuelle d'un
  rendu = nouvelle image jointe au message suivant. PolyStrata : pas de
  `--vision` sur `strata serve` ; activer la section `vision` du run config
  (`setup --vision ...` / `strata launch --vision ...`), le serveur ajoute
  `--vision` à l'engine.
- **Overrides utilisateur** : `data/nex_agent/prompts/` (ou
  `NEX_AGENT_PROMPTS`) ; un `.md` au même chemin relatif remplace le prompt
  défaut sans manifeste ; un `manifest.toml` utilisateur optionnel fusionne
  par id (remplacement/ajout d'output ou de tâche). Fichiers `.md` non
  déclarés ignorés avec diagnostic ; override invalide ⇒ erreur explicite,
  pas de repli silencieux ; rechargement sans redémarrage (mtime).
- **Sortie unique `prompt`** (text) : `process()` renvoie le `prompt` stocké
  dans le nœud — déterministe, aucun appel LLM ni lecture de session au run ;
  un `prompt` vide échoue explicitement (`NEX_AGENT_EMPTY_PROMPT`).
- Aucune injection MCP dans un autre nœud (retirée du PoC).

## Ateliers et outillage (PRD-017, 2026-12-29)

### Onglets et isolation

- **Prompt** : comportement historique conservé à l'identique (profils de
  sortie, finalisation, `source_prompt`/`instructions`, images/vision,
  Copier/Utiliser, migration des sessions existantes vers `prompt`).
- **Code** : espace de travail d'édition de custom nodes, avec viewer sandbox,
  chat et approbations propres. Ses sessions vivent dans
  `data/nex_agent/sessions/code/` (les sessions historiques à la racine
  `sessions/` restent l'espace `prompt`).
- Chaque atelier a ses propres sessions/tours/outils/audit ; les routes
  historiques `/api/nex_agent/*` restent l'atelier Prompt, les routes scopées
  sont `/api/nex_agent/<atelier>/*` (`prompt`, `code`). Impossible de lire ou
  d'arrêter un tour/session d'un autre atelier via le scope.
- Le bouton Envoyer/Arrêter est celui du **tour de chat** de l'onglet actif
  (pas le lancement d'un workflow) ; changer d'onglet ne pilote pas le tour de
  l'autre atelier.

### Guide intégré de l'atelier Code (`read_guide`)

Le prompt système Code est une **constitution courte** (rôle, sandbox, HITL,
interdiction d'installation de dépendances, pas de modification du core,
validation en sous-processus, panneaux vanilla) qui renvoie vers l'outil lecture
seule **`read_guide(topic)`** (sans HITL), enregistré dans l'allowlist Code.
Sujets : `architecture`, `standards`, `node-api`, `web-panel`, `routes`,
`policies`, `examples`, `environment` (`environment` est généré dynamiquement :
racine SpaghUI, racine sandbox, projets, outils autorisés). **`standards` est
obligatoire avant toute création/édition de code** : principes de codage
SpaghUI (réutilisation des helpers/constantes du core comme `utility_fields`,
`local_nodes`, `utility_text.MAX_TEXT`, `raster.size_ok`/`MAX_IMAGE_PIXELS`,
`Image.Resampling`, validation fail-fast, gestion d'erreurs étroite, garde-fous
pixels/ressources avant allocation, accessibilité des panneaux, nettoyage
timers/listeners, pas de fichier mort, checklist pré-code). Les guides sont des
Markdown versionnés dans `nex_agent/guides/` ; ils évitent à l'agent de lire
tout le core pour comprendre l'architecture et rappellent les règles
(dépendances = stdlib + deps core uniquement, `custom_packs/` interdit,
activation/restart = utilisateur). Le validateur renforce ces contrats :
préfixe `sandbox_`, types de champs whitelist, `WEB_MODULES`/fichiers web,
`export function render(panel, context)`, rejet de Lit/`/js/` inexistant.
Les erreurs de validation et d'outils renvoyées au modèle sont actionnables :
`FAILED: <cause>` / `Tool error: <cause>`, puis `Detail`, `Hint`, `Example`
quand pertinent et `Guide: read_guide("<sujet>")` ; elles sont aussi marquées
`status = error` dans l'audit/tool_events/UI. Les dépendances absentes sont
signalées explicitement (stdlib + deps core uniquement, jamais d'installation).

### Rendu Markdown des réponses (PRD-018)

Les réponses assistant des ateliers Prompt et Code sont rendues en HTML sûr à
partir du **Markdown brut** via le module pack-local partagé
`web/nex_agent/shared/markdown.js` (vanilla ES module, aucune dépendance ni build). Les
messages utilisateur, le raisonnement `Thinking` (accordéon texte brut), la
ligne éphémère d'outil et les pièces jointes restent en texte brut ;
**Copier** et **Utiliser** conservent le Markdown brut et la finalisation des
prompts est inchangée.

- **Sous-ensemble v1** : titres `#`–`######`, paragraphes/retours, listes
  ul/ol (imbrication simple), citations `>`, séparateurs, blocs de code
  ```/~~~ (langage optionnel), code inline, gras/italique/barré, liens et
  autolinks, tableaux GFM simples, échappements. HTML brut affiché
  littéralement ; images rendues comme lien ; math/Mermaid/coloration hors v1.
- **Streaming** : le parseur garde un buffer pour les constructions incomplètes
  (balise inline non fermée, ligne de titre/liste en cours, fence non fermée) :
  elles restent en texte échappé jusqu'à fermeture, ou sont flushées en texte
  littéral/code à `final=true`. Pendant le stream, seul le message live est
  re-rendu (`final=false`), l'historique n'est reconstruit qu'au changement de
  session/historique.
- **Sécurité** : rendu DOM par `createElement`/`textContent` uniquement, jamais
  d'`innerHTML` de contenu modèle ; liens limités à `http`/`https`/`mailto` avec
  `target="_blank"` et `rel="noopener noreferrer"` ; aucun script/iframe/image.
- **Réponses JSON** (`ideogram46_json`, `fibo2_vgl`, ou contenu brut commençant
  par `{`/`[` hors fence) : rendues en bloc de code JSON préformaté
  (`renderAssistantMarkdown` / `shouldRenderAsJson`) sans parsing Markdown
  inline, pour préserver indentation et caractères `_`/`*` ; un JSON fencé
  ```json reste rendu par le parseur Markdown standard. Le JSON brut affiché
  n'est jamais réinjecté : Copier/Utiliser et `finalize` travaillent toujours
  sur `message.content` brut ; les messages assistant stockent leur
  `prompt_profile` de session pour un rendu exact à la relecture.
- Le parseur minimal du nœud cœur `Note` (`spaghui_app/web/node-notes.js`) n'est
  pas modifié ni utilisé.

### Outils fichiers v1 et HITL

**Auto-scroll intelligent (PRD-020)** : dans Prompt et Code, le fil reste
automatiquement collé en bas (`DEFAULT_BOTTOM_THRESHOLD = 28 px`) tant que
l'utilisateur est en bas ; un scroll vers le haut (molette, tactile ou scroll)
désactive sticky et préserve la position de lecture pendant le stream et les
reconstructions d'historique. Un badge `↓ Rejoindre le dernier message`
(`.nxa-jump-bottom`) apparaît en bas de la zone des messages ; le clic redescend,
réactive auto-scroll et masque le badge, et un retour manuel en bas fait de même.
Chaque atelier a son propre contrôleur (`web/nex_agent/shared/autoscroll.js`), réinitialisé
à l'ouverture, au changement de session et à l'envoi d'un nouveau message ;
listeners nettoyés au dispose.

**Timeline par segments (PRD-021)** : chaque tour conserve en session une liste
ordonnée optionnelle `segments` (`reasoning`/`content`, fusionnés par étape avec
une frontière après chaque outil) en plus des champs agrégés `content`/
`reasoning` (inchangés pour le modèle, les stats et `Copier`/`Utiliser`). Dans
Prompt et Code, **une seule carte assistant** (`.nxa-msg.assistant`, largeur
fixe 86 %) contient une timeline `.nxa-segments` : un accordéon `Thinking` par
segment `reasoning`, une bulle/sous-bloc Markdown distincte
(`.nxa-content-segment`) par fragment `content`, dans l'ordre ; les anciennes
sessions sans `segments` gardent l'affichage agrégé (un accordéon + une bulle).
En live, la carte est mise à jour au fil du stream, l'état ouvert/fermé est
conservé par segment (`:s<index>`) et la ligne éphémère `tool_call` reste
insérée entre les segments concernés via `tool_event.segment_index`. Les stats
(Prompt/Code) et le pied `Copier`/`Utiliser` (Prompt) sont portés par le dernier
segment `content` seulement.

**Affichage compact (PRD-019)** : dans Prompt et Code, chaque raisonnement
(`Thinking`/CoT) est un accordéon replié par défaut sur une ligne (`<details
class="nxa-cot">`, corps texte brut borné à ~10 lignes/168 px puis scrollable,
état ouvert/fermé conservé par message/tour pendant le stream). Dans l'atelier
Code, les réponses et cartes d'appels d'outils ne sont plus affichées dans le
fil (live et historique) : les données restent dans `tool_events`, les sessions
et l'audit pour le modèle et une future vue détaillée. Pendant un tour, une
seule ligne éphémère `tool_call: <nom>` (`.nxa-tool-flash`) est affichée dans la
zone des messages, remplacée par l'appel suivant avec un fade rapide, puis
retirée en fin de tour/arrêt/erreur ; un indicateur d'erreur minimal
(`— erreur` / `— refusé`) reste lisible sur cette ligne sans réafficher les
réponses d'outils. La carte d'approbation HITL reste affichée à part.

**Historique et budget d'outils** : les messages de conversation
(user/assistant, max 60 par session) sont élagués séparément des cartes d'outils
(max 128) pour qu'un long tour d'outils n'efface plus le début de la
conversation ; pendant un tour Code, l'historique du provider n'est pas tronqué
(`max_history=0`). Chaque réponse d'outil injectée au modèle se termine par
`[tool budget: used X/64 tool rounds, Y remaining]` ; à 0, un avertissement
explicite demande une réponse finale et l'appel suivant est fait sans outils
(`chat.tools=[]`), pour rendre la main proprement au lieu de couper brutalement.

Outils partagés exposés uniquement selon l'allowlist de l'atelier :
`list_directory`, `read_text_file`, `search_files`, `write_text_file`,
`edit_text_file` (+ `validate_sandbox_node` pour Code). Boucle tool-calling
bornée (8 tours Prompt, 64 tours Code) : les `tool_calls` sont exécutés,
renvoyés en messages `tool`, les erreurs reviennent au modèle, l'arrêt et
l'annulation sont respectés.

- **v1 : toute création/édition de fichier passe par HITL** (état
  `awaiting_confirmation`, polling UI, approbation/rejet). Fichier considéré
  comme appartenant à l'agent (sandbox Code ou `owned_paths` de la session) :
  `Accepter ponctuellement` / `Accepter et auto-valider pour la session` /
  `Refuser`. Hors fichier possédé : `Accepter ponctuellement` / `Refuser`
  uniquement, même si l'auto-validation de session est active.
- `auto_approve_owned` et `owned_paths` sont stockés dans la session JSON ;
  le flag d'auto-validation est réinitialisé à chaque nouvelle session. En v1,
  l'auto-validation ne couvre que les écritures dans le sandbox Code.
- **Badge HITL permanent et switch (PRD-022)** : la capacité est déclarée par
  atelier (`Atelier.hitl`, exposée dans `/api/nex_agent/providers` ; `Code` =
  true, `Prompt` = false). L'atelier Code affiche en permanence un badge/switch
  `.nxa-hitl-badge` (`role="switch"`) avec deux états : `HITL : strict`
  (`auto_approve_owned=false`, toute écriture demande confirmation) et
  `HITL : auto-session active` (`true`, modifications sandbox autorisées, hors
  sandbox toujours confirmé) ; en auto-session une croix `.nxa-hitl-reset`
  (`×`) ramène en strict. Le switch et la croix appellent
  `POST /api/nex_agent/code/session/hitl` avec
  `{session_id, auto_approve_owned: bool}` ; sans session le badge est strict
  désactivé. Aucun badge n'est rendu dans un atelier sans capacité HITL
  (Prompt aujourd'hui).
- Le switch met à jour la session persistée et les records des tours actifs
  (effet immédiat, non écrasé au commit) ; l'option d'approbation
  « Accepter et auto-valider pour la session » active toujours `auto-session`.
  Audit dans la session (`audit`) : `tool_call`, `tool_request`, `approval`
  (décision `once`/`session`/`auto`/`reject`), `approval_mode`
  (`strict`/`auto_session`), `tool_result`, `turn` ; aucune valeur secrète.

## Socle d'ateliers et atelier Chat v1 (PRD-029, 2027-01-01)

- **Chat** (`ateliers/chat.py` backend, `web/nex_agent/ateliers/chat.js` UI) :
  premier onglet et défaut des nouveaux nœuds/core (`active_atelier` défaut
  `chat`, options `chat`/`prompt`/`code` ; `normalize_atelier("")` → `chat`).
  Chat v1 = sidebar de sessions (liste, New session, Delete, session active),
  composer Envoyer/Arrêter, rendu Markdown/segments/Thinking/stats/auto-scroll,
  compaction (`/compact`), configuration provider/modèle/thinking possédée par
  la session (PRD-026), notifications/toasts, pièces jointes images + texte,
  ligne éphémère `tool_call: <nom>` et avertissement non bloquant si le modèle
  n'a pas la capacité `tools`. Pas de profil de prompt, validation,
  finalisation, sandbox ni HITL dans Chat.
- **Capacités et slots** : `Atelier.capabilities` (map booléenne explicite)
  exposée dans `/api/nex_agent/providers` en plus des champs historiques ;
  `Atelier` Prompt/Code inchangés fonctionnellement. UI : `shell.js` (coquille
  modale, onglets générés depuis le payload `ateliers`), `ateliers/registry.js`
  (contrat `id/label/order/capabilities/slots/mount`), `atelier-template.js`
  (gabarit piloté par capacités : sidebar escamotable, toolbar, conversation,
  composer + pièces jointes, statut, slots documentés ; helpers purs testés
  en Node). Prompt et Code restent des façades legacy (migration progressive
  ultérieure) ; les nouveaux modules UI sont en anglais (English-first).
  **Parité visuelle (T11/T12)** : le gabarit et Chat réutilisent la structure et
  les classes CSS des panneaux legacy (`.nxa-pane-toolbar`, `.nxa-msgs-wrap`,
  `.nxa-msgs`, `.nxa-compose`, `.nxa-compose-main`, `.nxa-input`,
  `.nxa-attachments`, `.nxa-status`, `.nxa-msg`, `.nxa-content-segment`,
  `.nxa-attachment*`, `.nxa-project-btn`, `.nxa-empty`) et un layout sidebar
  aligné sur `.nxa-code-layout`/`.nxa-code-side` ; les styles `.nxa-atelier-*`
  divergents ont été retirés.
- **Notifications / toasts (PRD-050)** : service pack-level
  (`web/nex_agent/notifications.js`, niveaux `info/success/warning/alert`,
  alias `error`/`danger`→`alert`, TTL 5 s par défaut surchargeable,
  `persistent` explicite) + composant partagé `web/nex_agent/shared/toast.js`
  (pile récente côté ancrage, placement/conteneur configurables défaut
  `top-right`, animations entrée/sortie/reflow, croix, a11y, reduced-motion,
  tokens only) ; plus de repli `window.notice` (barre `#message` du cœur
  réservée au workflow, cœur non modifié). Voir section PRD-050 ci-dessous.
- **Pièces jointes** (`ateliers/attachments.py`) : interface
  `AttachmentAdapter` + factory + registre ; adaptateur texte v1
  (`.txt/.md/.json/.csv/.yaml/.yml/.xml/.log`, ≤ 1 Mo, UTF-8, refus
  binaires/PDF) et adaptateur image existant (métadonnées inchangées) ; upload
  via le cœur `POST /api/files` (`data/files`, clé hashée) ou `/api/assets`
  pour les images ; max 4 pièces jointes/message ; métadonnées additives en
  session + références de ressources/compaction typées `text` ; texte adapté
  injecté dans le contexte du modèle (jamais stocké dans la session).
- **PoC outil** (`tools/poc.py`) : `poc_echo` non mutant, déterministe, sans
  réseau/fichier/secret, autorisé uniquement dans l'allowlist Chat ; boucle
  tool-calling existante ; `tools=false` → chat simple dégradé avec
  `tool_warning` non bloquant.
- **Sessions existantes** : migrées dans `data/nex_agent/legacy/sessions/`
  (hors store actif, voir « Sessions historiques (`legacy`) » ci-dessus) ;
  nouvelles sessions rangées par atelier dans `data/nex_agent/sessions/<atelier>/`.
- Tests : `custom_packs/tests` couvre capacités/ateliers, legacy, active_atelier,
  notifications, pièces jointes, PoC, gabarit/shell/registre et UI Chat
  (statique + tests Node sans DOM).

## Outils web du Chat (PRD-030, 2027-01-01)

- **Configuration** : section optionnelle `[web_tools]` dans
  `data/nex_agent/settings.toml` (même fichier et override
  `NEX_AGENT_SETTINGS` que les providers LLM ; exemple commenté dans
  `settings.example.toml`). Clés provider : `kind` (`ollama`/`tavily`),
  `base_url`, `api_key_env` (obligatoire pour `tavily`), `timeout_s` (1–120,
  défaut 20), `max_results` (1–10, défaut 5), `max_fetch_chars`
  (1000–100000, défaut 12000), `search_path`/`fetch_path` et table
  `[web_tools.<id>.capabilities]` `search`/`fetch` (au moins une vraie).
  Défauts globaux `default_search`/`default_fetch` (fallback premier provider
  compatible). Validation fail-fast **isolée** : une section absente/invalide
  n'empêche pas le chat LLM (`unconfigured`/`invalid`).
- **Secrets** : uniquement le nom de variable (`api_key_env`, ex.
  `OLLAMA_API_KEY`, `TAVILY_API_KEY`) ; valeurs lues via l'environnement/les
  fichiers `.env` existants (`providers/env.py`), jamais dans le TOML, les
  sessions, les logs ou le payload (`key_present` booléen seulement).
- **Outils Chat** : `web_search(query, max_results?)` et `web_fetch(url)`
  (allowlist Chat uniquement ; Prompt/Code restent `web.search`/`web.fetch` =
  false). Les schémas ne sont exposés au modèle que si un fournisseur est prêt
  pour la capacité ; sinon Chat continue sans ces outils avec
  `web_tools`/`web_tool_warning` et notice non bloquante (dégradation
  `tools=false` conservée). La ligne éphémère `tool_call: <nom>` couvre
  `web_search`/`web_fetch` ; pas de carte de résultats en v1.
- **Sécurité/bornes** : `web_fetch` accepte `http`/`https` uniquement, refuse
  identifiants, localhost, adresses privées/loopback/link-local/multicast/
  réservées (résolution DNS contrôlée, redirections refusées côté client),
  timeouts et tailles de réponse bornés, contenu traité comme donnée non
  fiable, `max_results`/`max_fetch_chars` bornés, troncature d'outil
  existante. Erreurs structurées (`missing_key`, `unauthorized`,
  `rate_limited`, `timeout`, `http_error`, `invalid_response`,
  `unsupported_capability`, `unavailable`, `invalid_url`, `blocked_target`)
  sans secret.
- **Statut** : route dédiée `GET /api/nex_agent/web_tools` (lecture seule,
  aucune sonde réseau) → `state` global (`unconfigured`/`invalid`/`ready`/
  `missing_key`/`unavailable`), providers, capacités, `key_present`,
  `search_provider`/`fetch_provider`, erreurs. Chat affiche un état synthétique
  dans le slot `sidebar-extra` + toasts non bloquants ; rafraîchi à
  l'activation de Chat et après `Refresh providers`.
- **Endpoints par défaut** (configurables `base_url` + `search_path`/
  `fetch_path`) : Ollama `POST https://ollama.com/api/web_search` et
  `/api/web_fetch` (auth Bearer si `api_key_env` déclarée, clé optionnelle) ;
  Tavily `POST https://api.tavily.com/search` et `/extract` (clé requise,
  extractions `failed_results` explicites). Contrats réels à confirmer en
  recette IRL avec la config/clés utilisateur ; tests unitaires strictement
  offline (HTTP injecté + serveur local mocké).

## Sessions du Chat : titre, menu et brouillon (PRD-031, 2027-01-01)

- **Titre de session** : champ `title` dans le record de session
  (`data/nex_agent/sessions/<atelier>/<id>.json`) et dans la liste
  `GET /api/nex_agent/<atelier>/sessions` ; normalisation `normalize_title`
  (trim, espaces compactés, borne 120 chars). **Aucun fallback ni
  rétrocompatibilité** pour les anciennes sessions sans titre (décision
  explicite : `title` reste vide si absent).
- **Renommage** : route scopée `POST /api/nex_agent/<atelier>/session/rename`
  (`{session_id, title}`), propriétaire atelier uniquement, titre vide refusé,
  refus pendant un tour actif ; réponse = record décoré. `delete` refuse aussi
  tout tour actif (`running/stopping/awaiting_confirmation`). Création :
  `POST /session/new` accepte `title` optionnel.
- **Section Sessions (sidebar Chat)** : bouton **Nouvelle session** icône `+`
  + tooltip `New session` dans l'en-tête de la section, placé **devant le
  chevron** d'ouverture (chevrons alignés entre sections, titre avec padding
  aéré, zone cliquable carrée 24×24 ; plus de bouton Delete global ; toolbar
  principale masquée) ; liste sobre et aérée à deux lignes
  (titre + méta date/heure relative/absolue, nombre de messages, tooltip
  provider/modèle), trait de séparation discret entre entrées, session active
  `aria-current` ; menu `⋮` (ellipse verticale, zone cliquable carrée 24×24)
  par entrée (`Rename`/`Delete`, clavier flèches/Home/End/Échap) ; **Renommer** via
  modale/champ (validation 1–120), **Supprimer** via modale de confirmation
  (Annuler/Supprimer) ; suppression de l'active → **brouillon vierge** (aucune
  autre session auto-sélectionnée, la liste conserve les autres sessions) ;
  actions désactivées pendant un tour actif.
- **Cycle de vie différé** : clic **Nouvelle session** = brouillon local
  (`state.draft`), chat/composer/pièces jointes vidés, **aucune session
  backend créée**, aucune entrée vide dans la liste, session active locale
  effacée ; le premier message crée la session (`/session/new`) avec la config
  courante et un **titre auto déterministe** (`titleFromMessage` : texte
  normalisé, borne 60 chars + `…`, `New session` si vide — pas d'appel LLM en
  v1), puis envoie le message. Abandon/changement sans envoi = rien persisté ;
  erreur après création = session vide supprimée + retour brouillon + message
  conservé ; `/compact` sans session ne crée rien ; `refreshSessions` ne
  remplace pas un brouillon actif.
- **États/a11y** : chargement, erreur (`role=alert`), indice brouillon sans
  entrée fictive, verrou tour actif ; modales `role=dialog`/`aria-modal`,
  focus trap/clavier/Échap, focus restitué ; sidebar ouverte (~250 px) et
  repliée (39 px, actions de section masquées) sans débordement. Tests :
  `test_nex_agent_session_titles.py`, `test_nex_agent_ui_sessions.py`,
  `test_nex_agent_chat_draft.py`, `test_nex_agent_chat_sessions_a11y.py` +
  checks headless Playwright (`nex_agent_chat_sessions*_check.mjs`,
  `nex_agent_chat_draft_check.mjs`).

## Barre de sélection provider/modèle/Thinking mutualisée (PRD-032, 2027-01-01)

- **Mock sidebar supprimé** : la section `Providers / Models` (champs fictifs)
  a été retirée de Chat ; la sidebar Chat conserve `Sessions`. Le footer ne
  porte plus l'icône placeholder `Provider / model` ; `Settings` reste un
  placeholder inactif.
- **Barre mutualisée** (`web/nex_agent/selection-bar.js`, réutilisable par les
  ateliers) montée à droite des onglets (`.nxa-tabs-bar` / `.nxa-tabs-status`) :
  - **badge provider/modèle** : pastille ronde d'état `data-state`
    (`active` `#7cc9ba`, `waiting` `#f2c879`, `error` `#fca5a5`), label
    `provider / model`, chevron ; état dérivé de `selectionStatus()` (provider/
    modèle absent, clé requise manquante, `inventory_state=error`, modèle
    `failed` → erreur ; `degraded`/`unverified` → accessible/actif pour
    local/managed, erreur réseau pour remote ; modèle `loading` → attente ;
    sinon actif) ; spinner en attente de sélection puis sélection optimiste ;
  - **badge Thinking séparé** : niveau courant visible (`Thinking: high|default`
    ou `n/a` + badge désactivé si le modèle n'expose pas de thinking),
    dynamique selon `model.thinking.values` ; menu des niveaux acceptés
    (`Server default` + valeurs) ;
  - **menu `⋮` mock** en fin de ligne (`aria-disabled`, tooltip « More options
    (coming soon) ») réservé aux options futures (seed, température, contexte…) ;
  - **menu deux colonnes liées** : hauteur fixe 360 px, largeur 560 px
    (providers 214 px fixe, modèles flexibles), en-têtes `Providers`/
    `Modèles` avec icônes, providers à gauche, modèles du provider sélectionné
    à droite (icônes discrètes de capacités tools/vision/thinking/local +
    deuxième ligne meta `ctx`, taille/params/quant si dispo, état/erreur) ; clic provider → colonne modèles mise à jour sans
    fermer ; sélection couple provider/modèle → menu fermé immédiatement,
    sélection optimiste + spinner pendant la mise à jour/chargement, config
    appliquée à la session active (PRD-026, verrou tour actif, restauration en
    cas d'erreur) ; spinner footer Chat visible pendant le chargement avec
    étapes `load_stage` (`starting_server` → « Starting server… »,
    `loading_model` → « Loading model… ») puis masqué dès la génération ; nouvelle discussion Chat conserve la sélection
    (`chatDraftConfig`), chargement d'une session restaure ses réglages ;
    fermeture sur sélection, `Échap` ou clic dehors ; focus restitué au badge ;
    clavier (flèches/Home/End/Entrée/Échap), `role=menu`/`menuitemradio`,
    modèles `failed` désactivés.
- **Copie des messages utilisateur (Chat)** : bouton `Copy` sous chaque bulle
  utilisateur (historique et pending), presse-papiers avec fallback
  `execCommand`, feedback `Copied` puis retour à `Copy`.
- **Portage** : `.nxa-config` est masquée (`hidden` + `.nxa-config[hidden]`)
  pour libérer la hauteur ; les `<select>` legacy restent dans le DOM caché pour
  la synchronisation de compatibilité Prompt/Code/PRD-026. Le mode Thinking et
  la sélection provider/modèle passent par la barre mutualisée ; Prompt/Code
  legacy conservent leur toolbar/profil.
- **Tests** : `test_nex_agent_ui_selection_bar.py` +
  `nex_agent_selection_bar_check.mjs` (structure/géométrie, 10 cas de statut,
  thinking dynamique, menus liés, callbacks pair/thinking, fermetures, clavier,
  mock `⋮`, disabled) + non-régression shell/ateliers/layout/sessions/web tools.

## Navigation verticale des messages du Chat (PRD-034, 2027-01-01)

- **Rail discret à droite** de la zone messages (`.nxa-msg-nav` dans
  `.nxa-msgs-wrap`) : rail vertical **transparent sans bordure ni fond**, discret
  (opacité basse au repos, renforcée au survol/focus-within), composé de 5
  éléments symétriques — chevron haut `First user message`, disque
  `Previous user message`, point central décoratif plus gros (`aria-hidden`,
  sans action, uniquement visuel, accent vert discret), disque
  `Next user message`, chevron bas `Last message` ; survol/focus limité à un
  éclaircissement de l'icône (aucun fond ni bordure, y compris face aux règles
  cœur `button:hover`), 4 zones cliquables 24×24 conservées, masqué avec
  `aria-hidden="true"` si moins de 2 ancres ou pas de débordement ;
  `prefers-reduced-motion` respecté.
- **Ancres** : uniquement les messages utilisateur `.nxa-user-turn`, collectés
  dans l'ordre du DOM par le module partagé `web/nex_agent/shared/message-nav.js`
  (réutilisable par d'autres ateliers) ; les réponses assistant restent
  visibles sous leur question et ne sont pas des arrêts de navigation ; états
  `first/prev/next/last` désactivés aux bornes.
- **Auto-scroll PRD-020 conservé** : `first/prev/next` mettent le sticky en
  pause puis scrollent le message utilisateur ciblé (alignement haut, marge
  8 px) via `autoscroll.scrollToOffset` ; `last` ramène en bas et **réactive
  le sticky** (même chemin que `.nxa-jump-bottom`) ; le scroll manuel vers le
  bas réactive le sticky comme avant ; au retour d'un panneau Chat masqué
  (onglet/atelier/modale), le sticky actif se resynchronise sur le bas et le
  suivi du stream reprend sans décalage.
- **Badge `.nxa-jump-bottom` réservé à la génération active (Chat)** : il reste
  masqué pendant la consultation/navigation de l'historique (le rail assure la
  navigation) et n'apparaît que pendant une réponse en cours lorsque le sticky
  est en pause, pour rejoindre et suivre le stream ; dès que la réponse est
  terminée il se masque. Prompt/Code conservent le badge historique (PRD-020),
  le contrôleur `autoscroll.js` exposant `setBadgeEnabled` (activé par défaut).
- **Tests** : `nex_agent_message_nav.test.mjs` / `test_nex_agent_message_nav.py`
  (helpers/états/scroll cible), `nex_agent_message_nav_check.mjs` +
  `test_nex_agent_message_nav_ui.py` (rail, 4 actions, sticky/réactivation,
  streaming, conversation courte, géométrie) et non-régression
  autoscroll/layout/sessions/Prompt/Code.

## Pack d'icônes partagé (PRD-036, 2027-01-02)

Les icônes SVG de l'interface `nexAgent` ne sont plus des chemins inline dans
les JS : elles vivent dans `custom_packs/nex/web/assets/icons/` (`name.svg`,
`icons.css`) et sont consommées via
`custom_packs/nex/web/shared/icons.js` (`iconSvg`, `iconEl`, `iconUrl`,
`ensureIconStyles`) ou les classes CSS `.nxi-.nxi-<name>`. Le helper retourne un
`<svg><use href="…/assets/icons/name.svg#icon-name">` synchrone qui conserve
les sélecteurs/tailles existants et hérite de `currentColor` ; les assets sont
servis par le mécanisme web du node (`/nodes/<kind>/web/assets/icons/...`),
sans modification du cœur. Cette base est partagée par les ateliers et le
panneau `nex_loader` ; PRD-035 (`Copy`/`Edit`) ajoutera ses icônes au même
pack. Conventions et provenance : `web/assets/icons/README.md`.

## Actions des messages : copie et édition utilisateur (PRD-035, 2027-01-02)

- **Barre d'actions générique** : module interne partagé
  `web/nex_agent/shared/message-actions.js` (réutilisable par tous les ateliers ;
  Chat est le premier câblage) — `.nxa-msg-actions` discret **dans la carte de
  chaque message** (user et assistant), aligné à gauche dans les deux cas pour
  ne pas passer sous le rail de navigation ; bulle user avec largeur minimale
  `160px` (même pour un contenu court type `Hi!`), boutons icônes 24×24 du pack
  PRD-036 (`copy`, `edit`) avec
  tooltips/`aria-label` anglais (`Copy message`, `Edit message`), survol/focus
  limité à la couleur d'icône (aucun fond/bordure), `prefers-reduced-motion`.
- **Copie** : `Copy` sur les messages utilisateur et les réponses assistant
  (historique et live de streaming), copie du `content` brut (Markdown source
  pour l'assistant, hors reasoning/stats/pièces jointes), feedback transitoire
  `Copied` / `Copy failed` (titre/aria + statut live) et notification
  `Could not copy message.` en cas d'échec ; bouton désactivé si contenu vide.
  L'ancien bouton isolé `.nxa-user-copy` est supprimé.
- **Édition utilisateur (Chat v1)** : `Edit` sur les messages utilisateur
  persistés (`entry_id`) uniquement, désactivé pendant une génération/un
  envoi/une compaction/un upload ou quand un autre éditeur est ouvert
  (tooltip explicite) ; éditeur inline (textarea préremplie, mention « les
  messages postérieurs sont supprimés et la réponse régénérée », boutons
  `Save & regenerate` / `Cancel`, `Ctrl/Cmd+Enter` pour sauver, `Échap` pour
  annuler, focus géré, sauvegarde désactivée si vide) ; une seule édition à la
  fois.
- **API backend générique** : `messages` dérivés exposent `entry_id` additif
  pour chaque message utilisateur ; `POST /api/nex_agent/<atelier>/session/edit`
  (`{session_id, entry_id, message}`) tronque canoniquement depuis l'entrée
  cible (elle incluse, compactages/messages suivants supprimés, antérieurs
  conservés), réinsère le message édité avec ses pièces jointes et relance un
  tour ; validation complète avant mutation (session/atelier, cible user,
  message borné, garde tour actif, provider/modèle/vision) ; en cas d'échec de
  validation la session reste intacte, en cas d'échec de génération le message
  édité reste conservé dans l'historique tronqué ; audit `edit_message`
  (`entry_id`, `removed_entries`), titre inchangé, assets non supprimés ;
  réponse `{session, turn}`.
- **UI après sauvegarde** : historique tronqué + message édité affiché,
  nouveau tour suivi via `/poll` (sticky auto-scroll), puis
  `loadSession`/`refreshSessions` ; erreur de validation : éditeur conservé
  avec erreur et historique inchangé ; le rail de navigation PRD-034 et les
  actions se mettent à jour après reconstruction.
- **Tests** : `test_nex_message_actions.py` + `nex_message_actions_check.mjs`
  (barre, copie user/assistant/live, feedback/erreur, édition désactivée,
  icônes/hover), `test_nex_agent_message_edit.py` (entry_id, troncature,
  compactages, validations, rollback/échec génération, route), 
  `test_nex_agent_chat_edit_ui.py` + `nex_agent_chat_edit_check.mjs` (édition
  inline clavier/annulation/erreur/stream/pièces jointes) ; non-régression
  optimiste/rail/autoscroll/sessions.
- **Mise à jour PRD-045 (2027-01-02)** : la décision PRD-035 « pièces jointes
  en lecture seule » est supersédée — l'éditeur utilise désormais le contrôleur
  et la carte partagés du composeur, avec ajout/suppression de pièces jointes
  (voir section PRD-045 ci-dessous).

## Affichage des pièces jointes dans les messages (PRD-038, 2027-01-02)

- **Dégagement du rail** : en dehors de l'édition, tous les messages Chat
  réservent `padding-right:22px` sur leur contenu (calcul : rail 24px + offset
  6px - padding messages 12px + 4px de marge) sans changer la carte
  (fond/bordure/width conservés) ; le mode édition conserve le même dégagement.
- **Remplacement des vignettes inline** : dans Chat, les pièces jointes des
  messages ne sont plus affichées en vignettes/chips sous le texte
  (`.nxa-msg-attachments` supprimé du rendu des messages user/assistant/pending
  et de l'éditeur) ; les chips du composer (avant envoi, refonte PRD-044) et
  Prompt/Code legacy restent inchangés.
- **Icône/badge** : module partagé interne
  `web/nex_agent/shared/message-attachments.js` (`createAttachmentAction`,
  `closeAttachmentPopover`, `normalizeAttachmentItems`, `attachmentCount`) +
  option `attachments` de `createMessageActions` ; bouton icône `paperclip`
  (asset PRD-036) placé **à gauche** de `Copy`/`Edit` dans `.nxa-msg-actions`,
  uniquement si le message a des pièces jointes ; badge circulaire accent
  (`var(--accent,#84efd5)`, texte sombre, 14px) décalé (`top:-3px; right:-4px`)
  pour rester lisible tout en chevauchant légèrement le coin du paperclip ;
  tooltip/aria `Show attachments (N)`.
- **Popover** : portail `document.body` en `position:fixed` ancré au bouton et
  clampé dans le viewport (non rogné par le scroller, ne recouvre pas le rail),
  une seule popover ouverte, fermeture clic extérieur/`Échap`/scroll extérieur,
  focus initial sur le premier élément et focus restitué au bouton ; liste
  `role="list"` : **images** (`asset`) avec vignette
  `/api/assets/<asset>/preview` + label/dimensions (fallback rectangle blanc si
  erreur), **documents** (`store_key`, `kind="text"`) avec **placeholder
  rectangle blanc** + label + type/taille ; aucune ouverture/téléchargement de
  document en v1.
- **Visionneuse images/documents** : clic vignette image ou document →
  visionneuse `role="dialog"` `aria-modal="true"` avec navigation
  **pièce jointe précédente/suivante** (en-tête : nom du fichier à gauche,
  contrôles concentrés à droite `< n/total >` + taille réelle/fit + fermer ;
  boutons icônes `chevron-left`/`chevron-right`, compteur `n / total`, flèches
  clavier ←/→, bornes désactivées), images : `/api/assets/<asset>/image`,
  bouton icône 24×24 `actual-size`/`fit` toujours visible à largeur/position
  fixes (actif pour les images, `disabled` pour les documents ou image
  indisponible, tooltip/aria `Actual size`/`Fit image`) et clic image pour
  basculer ajusté/taille réelle (scroll) ; documents texte : page blanche lisible (contenu lu via
  `GET /api/nex_agent/attachment?store_key=…`, lecture validée UTF-8 limitée
  aux formats texte, jamais de PDF/binaire), `Échap`/clic fond ferment et
  restituent le focus sur la vignette, focus trap Tab/Shift+Tab,
  `prefers-reduced-motion` ; aucun nouvel onglet.
- **Édition** : en mode édition, le bouton pièces jointes (même popover) était
  initialement placé à gauche de `Cancel`/`Save & regenerate` en lecture seule ;
  supersédé par PRD-045 (contrôleur/carte partagés du composeur, pièces
  jointes éditables, badges cliquables + viewer partagé).
- **Tests** : `test_nex_message_attachments.py` +
  `nex_message_attachments_check.mjs` (icône/badge/ordre, popover portail,
  images/documents placeholder, fallback image cassée, zoom toggle/focus
  trap/Échap/backdrop, viewport étroit, une popover max) ; non-régression
  actions/copie/édition/rail/composer.

## Composeur de pièces jointes unifié (PRD-044, 2027-01-02)

- **Bouton unique** : dans Chat, les deux boutons `+ Add image` / `+ Add text
  file` et leurs deux inputs sont remplacés par un seul bouton rond `+`
  (`iconSvg("plus")`, asset `plus.svg`, classe `.nxa-composer-attach`) et un
  unique `input[type=file] multiple` (`.nxa-composer-file-input`) dont
  l'`accept` combine images PNG/JPEG/WebP et textes
  `.txt/.md/.json/.csv/.yaml/.yml/.xml/.log`.
- **Carte composeur et alignement** : `.nxa-compose-main` est la carte (bordure,
  rayon, fond `--nex-color-bg-input`, padding) ; `.nxa-atelier-attachments`
  affiche les badges **au-dessus** du champ (`padding-left:var(--nex-space-40)`
  aligné sur le texte, rangée et badges image/document à hauteur uniforme
  30 px, masquée quand vide) ; le bouton `+` est ancré en haut à gauche de la
  carte et centré verticalement sur la rangée de badges
  (`top:calc(var(--nex-space-8) + var(--nex-space-2))` = padding 8 px +
  (30 px − 26 px) / 2 = 10 px, centre identique = 23 px). Le style hôte
  `button { min-height:32px }` est neutralisé par `min-height:0` sur
  `.nxa-attachment-open` / `.nxa-attachment-remove` pour que les badges restent
  à 30 px ; le textarea conserve `padding-left:var(--nex-space-40)`. Styles
  scopés `.nxa-atelier-composer` via tokens uniquement, Prompt/Code legacy et
  marqueurs CSS partagés inchangés.
- **Tri automatique** : `web/nex_agent/shared/composer-attachments.js` expose
  `MAX_ATTACHMENTS = 4`, les listes d'extensions/types, `ATTACHMENT_ACCEPT` et
  `classifyAttachmentFile(s)` (MIME + extension, ordre conservé) ; une sélection
  mixte est classée image/texte/non supporté avant upload ; images →
  `POST /api/assets`, textes → `POST /api/files` (+ `X-File-Name`), métadonnées
  et `attachmentPayload()` inchangés. Fichiers non supportés (PDF, binaires,
  autres) refusés explicitement sans bloquer les fichiers supportés du lot ;
  limite 4 sur les fichiers supportés ; modèle sans vision : images refusées
  avec le message `does not support vision`, textes du lot mixte acceptés ;
  ordre de sélection conservé ; erreur réseau : arrêt du lot, pièces déjà
  ajoutées conservées.
- **Quota et visualiseur** : bouton `+` et input fichier désactivés dès `4/4`
  (`Maximum 4 attachments reached`), réactivés après retrait/envoi ; badges
  cliquables `.nxa-attachment-open` ouvrant le même visualiseur que les messages
  émis (`openAttachmentViewer`/`closeAttachmentViewer` partagés dans
  `message-attachments.js` : zoom image fit/taille réelle, page document,
  navigation précédente/suivante, flèches clavier, `Échap`, focus restitué).
- **Tests** : `test_nex_agent_composer_attachments.py` +
  `nex_agent_composer_attachments.test.mjs` (classification/accept),
  `test_nex_agent_chat_composer_attachments.py` +
  `nex_agent_chat_composer_attachments_check.mjs` (CSS hôte chargé ;
  structure/carte, centres bouton/badges, badges alignés au-dessus du champ,
  sélection mixte/endpoints/ordre, retrait, limite 4, non supportés, vision off
  mixte, quota, visualiseur image/document/`Échap`/focus, envoi payload +
  vidage, étroit/sidebar repliée), tests statiques Chat/parité/gabarit migrés et
  non-régression messages PRD-038.

## Édition des messages utilisateur avec composeur unifié (PRD-045, 2027-01-02)

- **Mutualisation** : `web/nex_agent/shared/composer-attachments.js` expose
  désormais `createComposerAttachments` (liste, bouton `+`/input unique,
  classification, upload `/api/assets` et `/api/files`, quota 4, vision,
  badges `.nxa-attachment` + compteur `N/4`, viewer partagé, payload,
  disabled/dispose) ; `chat.js` l'utilise pour le composeur et l'édition sans
  duplication. Styles partagés `.nxa-composer-card`,
  `.nxa-composer-attachments`, `.nxa-composer-field`, `.nxa-composer-attach`
  (tokens uniquement, `min-height` hôte neutralisé) ; les classes publiques du
  composeur PRD-044 sont conservées.
- **Éditeur inline** : la fenêtre d'édition d'un message utilisateur Chat
  reprend la même carte et le même contrôle de pièces jointes que le composeur
  (badges au-dessus du textarea, bouton `+` centré sur la rangée, retrait texte
  40 px, compteur/quota désactivés à `4/4`, badges cliquables ouvrant le viewer
  partagé, règles vision/refus identiques) ; elle conserve la largeur 75 %, la
  marge rail, la mention de régénération, l'erreur `role="alert"`, les boutons
  `Save & regenerate`/`Cancel`, `Ctrl/Cmd+Entrée`/`Échap` et le focus. Le
  paperclip lecture seule est retiré ; le rendu des messages envoyés (PRD-038)
  et le composeur restent inchangés.
- **API édition** : `POST /api/nex_agent/<atelier>/session/edit` accepte un
  champ **optionnel** `attachments` : absent = pièces jointes de la cible
  conservées (compatibilité PRD-035) ; fourni (liste, dont `[]`) = remplace la
  liste du message édité. Validation avant toute mutation via
  `attachment_factory().adapt_all` (max 4, descripteurs, formats/PDF, vision),
  métadonnées adaptées persistées, troncature/régénération/audit/rollback/
  échec génération inchangés ; réponse `{session, turn}`.
- **Tests** : `test_nex_agent_message_edit.py` (compatibilité, ajout mixte,
  suppression `[]`, validation fake + vraie factory, vision, rollback, erreur
  génération, route), `test_nex_agent_chat_edit_ui.py` +
  `nex_agent_chat_edit_check.mjs` migré sur le CSS hôte réel
  (`spaghui_app/web/style.css`, suppression du CSS simulé) et étendu (carte
  partagée, géométrie/alignement, ajout mixte, quota, viewer, vision off,
  payload, erreur avec pièces conservées, annulation, étroit/sidebar),
  non-régression composeur/messages/parité/tokens.
- **Version** : `nexAgent` **0.3.0** (MINOR, nouvelle capacité d'édition des
  pièces jointes + champ API additif) ; runtime recopié.

## Métadonnées des modèles dans le sélecteur (PRD-046, 2027-01-02)

- **Contrat descripteur** : `ModelDescriptor.as_dict()` expose en plus
  `size_bytes`, `parameters` et `quantization` (champs optionnels additifs,
  `null` si le provider ne les fournit pas) ; le contexte reste porté par
  `capabilities.context_window` (surcharge config provider/modèle toujours
  prioritaire sur la sonde).
- **Ollama (`ollama-native`)** : `GET /api/tags` fournit `size` (→
  `size_bytes`), `details.parameter_size` (→ `parameters`),
  `details.quantization_level` (→ `quantization`) et
  `details.context_length` (→ contexte) ; si un de ces champs manque, un
  `POST /api/show` borné (timeout 1,5 s, erreur ignorée) complète
  `details`/`model_info.*.context_length`/`parameters` sans bloquer
  l'inventaire ; `/api/tags` complet n'entraîne aucun appel `/api/show`.
- **PolyStrata (`polystrata`)** : inventaire `strata.py models list` →
  `context_tokens` (contexte), profil JSON `source_config` →
  `display_name`/`model_name` (label) et `args --max-context` (repli
  contexte) ; aucune inférence `parameters`/`quantization`/`size_bytes` depuis
  le nom de fichier.
- **OpenCode / `opencode-go` (`opencode`)** : la console est résolue via la
  clé préférée (`opencode-go` puis repli `opencode`), et le parseur
  `_opencode_entry`/fallback `/v1/models` lit `limit.context` (contexte),
  `name`/`label`, `capabilities`/`modalities` (vision/thinking inclus) ;
  `probe_context`/`probe_thinking`/`probe_vision` partagent la même résolution.
- **Affichage menu** : `selection-bar.js` compose tous les champs disponibles —
  `ctx <contexte> · <parameters> · <quantization> · <taille>` — puis l'erreur
  ou l'état (`failed`, `loading`, `unloaded`, `unverified`) ; l'état par défaut
  `unknown` est masqué et les champs absents sont omis sans séparateur
  orphelin. Exemple Ollama :
  `ctx 262k · 39.8B · Q4_K_M · 22.5 GB` ; PolyStrata/OpenCode affichent au
  minimum `ctx <n>` (et le libellé dans le nom).
- **Tests** : `test_nex_agent_model_metadata.py` (descripteur additif, tags/show
  Ollama, priorité config, contexte+label PolyStrata, clé OpenCode/console/
  `/v1/models`), `test_nex_agent_inventory_cache.py` (comptage `/api/tags`),
  `nex_agent_selection_bar_check.mjs` (composition complète/partielle/erreur) ;
  non-régression providers/capacités/contexte/routes.
- **Version** : `nexAgent` **0.4.0** (MINOR, champs API additifs + affichage) ;
  runtime recopié.

## Barre de recherche mutualisée, recherche modèles et header du menu (PRD-047, 2027-01-02)

- **Composant partagé** : `web/nex_agent/shared/search-bar.js` expose
  `createSearchBar({ placeholder, ariaLabel, clearLabel, className, debounceMs,
  onInput, onClear, onEscapeEmpty })` avec DOM `.nxa-search-bar`
  (`.nxa-search-bar-icon` + `svg search`, `.nxa-search-bar-input`,
  `.nxa-search-bar-clear` `×` masqué si vide), aria, debounce configurable
  (0 = immédiat), `clear({focus, emit})`, `setValue`, `syncClear`, `focus`,
  `dispose()` (annule le timer et retire les listeners). Option
  `onIconClick`/`iconLabel` : l'icône devient un bouton (loupe actionnable)
  avec nettoyage du listener. Styles génériques tokens-only extraits de la
  barre Sessions, focus sans outline accent (bordure discrète uniquement) ;
  Chat l'utilise avec
  `className: "nxa-session-search"`, debounce 200 ms et comportement
  clear/Échap/focus inchangé.
- **Recherche modèles** : loupe `.nxa-model-search-toggle` à droite du header
  Models (`iconSvg("search")`, `aria-expanded`, `aria-controls` zone) qui
  ouvre un champ `.nxa-model-search-zone` construit avec `createSearchBar`
  (`Search models…`, debounce 0) **dans le header** ; le champ s'ouvre
  progressivement depuis la droite (`@keyframes nxa-model-search-expand`,
  `--nex-duration-base`, désactivé en `prefers-reduced-motion`) en masquant
  icône/label Models et le bouton loupe, avec la **loupe intégrée au champ à
  gauche** (bouton `onIconClick` « Close model search ») et l'input compact
  22 px sans outline accent ; Échap (avec ou sans requête), clic sur la loupe
  du champ ou sur le `×` de clear vident et referment le champ en rendant le
  focus au bouton du header (le menu reste ouvert) ; filtre local
  insensible à la casse sur `id`/`label`/`name`/`alias` (ordre, sélection,
  capacités et métadonnées conservés), état vide `No models match “…”`, Échap
  en deux temps, changement de provider/fermeture vident la requête,
  ArrowDown depuis l'input va au premier modèle, updates périodiques stables,
  menu 560×360 et colonnes 214/344 inchangés.
- **Header** : `.nxa-provider-menu-heading` passe à 12px (contenu 11px),
  padding 8×10, icône 14px, `min-height:39px`/`box-sizing:border-box` pour
  aligner les deux colonnes malgré la loupe ; tokens uniquement.
- **Tests** : `test_nex_agent_search_bar.py` +
  `nex_agent_search_bar_check.mjs` (composant : structure/CSS hôte, debounce/
  reset, clear/focus, Échap, mode immédiat, dispose), migration des checks
  Chat sessions/search/pagination, `test_nex_agent_ui_selection_bar.py` +
  `nex_agent_selection_bar_check.mjs` étendus (loupe/zone/géométrie, filtre
  casse/alias/vide, Échap/provider, update stable, ArrowDown, styles header/
  alignement), `test_nex_web_structure.py` (`search-bar.js` dans la liste
  blanche).
- **Version** : `nexAgent` **0.5.0** (MINOR, composant partagé + recherche
  modèles) ; runtime recopié.

## Recherche des sessions dans le header de la sidebar (PRD-048, 2027-01-02)

- **Déclencheur dans le header** : l'action loupe `search-sessions`
  (`Search sessions`, icône `search`) est ajoutée dans
  `.nxa-sidebar-section-actions` juste avant `New session` ; la barre fixe
  au-dessus de la liste a été retirée, `.nxa-sidebar-section-content` contient
  uniquement la liste.
- **Champ dans l'espace existant** : le champ partagé `createSearchBar`
  (`.nxa-sidebar-section-search#nxa-sidebar-session-search`, placeholder
  `Search sessions…`, aria `Search sessions`) s'ouvre dans
  `.nxa-sidebar-section-header` à gauche des actions : classe `search-open`,
  icône/label `Sessions` et bouton loupe header masqués, `New session` et
  chevron restent visibles ; ouverture progressive (`nxa-model-search-expand`,
  180 ms, `prefers-reduced-motion` respecté), loupe intégrée au champ à gauche
  (bouton « Close session search »), input compact 24 px sans outline accent,
  header stabilisé à 34 px (pas de décalage de liste).
- **Fermeture et focus** : Échap (avec ou sans requête), clic sur `×`, sur la
  loupe du champ, sur une session de la liste ou sur `New session` vident la
  requête et referment le champ (focus restitué au bouton loupe du header pour
  Échap/`×`/loupe ; clic session/nouvelle session poursuit l'action) ; un clic
  dans le champ ne toggle pas la section ; la fermeture recharge la liste
  complète (`q=""`, offset 0). Activer la recherche sur une section `Sessions`
  repliée déplie d'abord la section (`setExpanded(true)`).
- **Recherche inchangée** : sémantique PRD-033 conservée (debounce 200 ms,
  requête serveur `chatApi.sessions`, sequence guard, pagination/scroll,
  session active/brouillon, `No matching sessions.`) ; sidebar repliée :
  recherche fermée/vidée, timer annulé, aucun focus caché, bouton/actions
  masqués.
- **Tests** : `test_nex_agent_ui_session_search.py` +
  `nex_agent_chat_search_check.mjs` migrés sur le CSS hôte réel (loupe avant
  `New session`, champ header sans rangée content, animation/géométrie/focus,
  loupe/Échap/`×` ferment+refresh, recherche/débat/stale/draft/état vide,
  repli sidebar), `nex_agent_chat_sessions_check.mjs`,
  `nex_agent_chat_pagination_check.mjs`, non-régression sidebar/search
  bar/parité/tokens/structure.
- **Version** : `nexAgent` **0.6.0** (MINOR, nouvelle interaction de recherche
  sessions dans le header) ; runtime recopié.

## Toasts et hiérarchie des messages d'information (PRD-050, 2027-01-02)

- **Trois destinations strictes** :
  1. **Toast** (`shared/toast.js` via `notifications.js`) : informations
     ponctuelles — succès/avertissement/alerte/info d'action ou d'opération
     (sessions, compactage, pièces jointes, copie échouée, outils web, release/
     refresh providers, erreurs d'API/tour, validation workflow…) ; niveaux
     `info/success/warning/alert` (+ alias `error`/`danger`→`alert`), durée
     5 s par défaut surchargeable (`durationMs`/niveau, `persistent` seulement
     explicite), croix de fermeture accessible, pile multi-toasts avec le plus
     récent inséré côté ancrage (haut : pousse les précédents vers le bas ;
     bas : pousse vers le haut), animations entrée/sortie/réordonnancement
     FLIP, `prefers-reduced-motion`, placement/conteneur configurables
     (`TOAST_POSITIONS`) ; **ancrage sous le bord de l'éditeur nexAgent** (conteneur `.nxa-panel`,
     `position:relative`, pas la fenêtre/app SpaghUI ni la zone de chat) ; fond
     saturé par niveau (`--nex-color-bg-toast-*`) et texte limité à **deux
     lignes** avec ellipse.
  2. **Footer flow** (`shared/flow-status.js` branché par
     `atelier-template.js::setFlowStatus`, classe `.nxa-flow-status`) :
     déroulement du tour/atelier uniquement et **jamais** succès/alerte/erreur
     — chargement, `prefill` (phase backend `turn_runner.py` entre chargement
     modèle et premier événement streamé), thinking, tool call, génération,
     compactage, arrêt, reconnexion, confirmation, `Done`/`Stopped` ; style
     neutre + busy spinner ; slot `.nxa-slot-notifications` vide supprimé.
  3. **Inline conservé** : avertissements modèle/vision, validation inline
     (édition, Prompt), busy overlay, approbation HITL, statut de sélection,
     icônes de footer, mini-carte ; micro-feedback bouton copie.
- **Routage Chat + shell/modal** : `chat.js` n'utilise plus le footer pour
  succès/erreurs (doublons `setStatus+notify` supprimés), `composer-attachments`
  met la progression en flux et les succès/refus/erreurs en toasts,
  `message-actions` émet une alerte, `index.js` route refresh/release/gate
  workflow en toasts (Prompt/Code legacy non modifiés, `setModalStatus`
  conservé pour Prompt).
- **Tests** : service/headless Toast (`nex_agent_notifications.test.mjs`,
  `nex_agent_toast_check.mjs`, `test_nex_agent_toasts.py`), composer/édition/
  message actions/loading spinner (`Prefill…`)/routes (`prefill`)/
  chat/shell/template/structure/tokens.
- **Version** : `nexAgent` **0.7.0** (MINOR, composant Toast + contrat footer
  flow + phase prefill) ; runtime recopié.

## Recherche et pagination des sessions du Chat (PRD-033, 2027-01-01 ; recherche titre PRD-049, 2027-01-02)

- **Plafond conservé** : `MAX_SESSIONS = 50` par atelier et prune des plus
  anciennes inchangés (décision utilisateur) ; la pagination borne le payload
  et le DOM sans élargir la rétention.
- **API scopée** : `GET /api/nex_agent/<atelier>/sessions` accepte `q`,
  `limit`, `offset` optionnels ; réponse additive
  `{sessions, total, has_more, limit, offset, query}` (champ `sessions`
  conservé ; sans paramètres = comportement legacy ≤ 50 pour Prompt/Code).
  `limit`/`offset` invalides → 400 ; `limit` borné au plafond 50 ; recherche
  insensible casse/accents, termes multiples AND sur le **titre uniquement**
  (PRD-049 : `provider`, modèle et `preview` retirés du haystack ; le champ
  `preview` calculé et `derive_preview()` sont supprimés), tri `updated_at`
  desc.
- **Cache de résumés** : cache mémoire dans `SessionStore`
  (`path -> (mtime_ns, size, résumé)`) évitant de parser les JSON inchangés à
  chaque recherche/page ; invalidé sur `save`, `delete` et `prune` ; aucun
  format disque nouveau. Champs résumé : `id`, `atelier`, `title`, `provider`,
  `model`, `prompt_profile`, `updated_at`, `message_count`.
- **UI Chat** : champ de recherche dans le header `Sessions` (PRD-048 : loupe
  avant `New session`, ouverture progressive, loupe intégrée à gauche,
  Échap/`×`/loupe/clic session/New session ferment et vident, sidebar repliée
  ferme la recherche), debounce 200 ms, requêtes serveur paginées par 30 avec
  **sequence guard** (réponses obsolètes ignorées), état `No matching
  sessions.` distinct de `No sessions yet.` ; session active et brouillon
  PRD-031 préservés si absents d'une page filtrée.
- **Chargement incrémental** : compteur `Showing X of Y`, bouton
  `Load more`/`Loading…` de repli et sentinelle `IntersectionObserver`
  (root = liste scrollable, marge 60 px) ; déduplication par id, `scrollTop`
  préservé, `q` courant conservé, bouton/sentinelle masqués à la fin ;
  renommage avec recherche active recharge la page filtrée ; suppression
  ajuste `total` (active supprimée → brouillon vierge).
- **Tests** : `test_nex_agent_session_search.py` (backend/cache/route),
  `test_nex_agent_ui_session_search.py` +
  `nex_agent_chat_search_check.mjs`, `test_nex_agent_ui_session_pagination.py`
  + `nex_agent_chat_pagination_check.mjs` (Playwright, 50 sessions) ;
  non-régression sessions/draft/a11y/layout/optimistic.

- **Correction PRD-049 (2027-01-02)** : la recherche des sessions est limitée
  au **titre** (provider/modèle/`preview` exclus) ; le champ calculé `preview`
  et `derive_preview()` sont supprimés ; la recherche dans les messages reste
  au backlog (option explicite case à cocher + tooltip si ajoutée) ; version
  `nexAgent` **0.6.1**.

## Propriété des sessions et configuration (PRD-026, 2026-12-30)

- **Un seul type de session, propriétaire unique : l'atelier.** Le champ
  `atelier` du record JSON identifie son propriétaire (`prompt` ou `code`) ;
  toutes les opérations session/tour sont scopées
  `/api/nex_agent/<atelier>/...` et vérifiées côté serveur. Les sessions d'un
  atelier ne sont ni lisibles ni modifiables via un autre atelier.
- **Nœud = données workflow uniquement** : `prompt` (sortie validée),
  `source_prompt` et `instructions` (deux entrées partagées), plus
  `active_atelier` (onglet actif de l'éditeur, propriété du nœud, persisté avec
  le workflow). Aucun champ `provider`/`model`/`thinking`/`prompt_profile`/
  `session_id` dans la définition du nœud ; les anciens params de workflows sont
  ignorés sans code legacy.
- **Atelier = liste de sessions + session active** : la référence de la session
  active est persistée dans l'état de l'atelier (`web/nex_agent/shared/session-state.js`,
  clé `spaghui.nex-agent.session.<atelier>.<nodeId>`), pas dans les params du
  nœud. L'atelier actif (Prompt/Code) appartient au nœud : il est persisté dans
  le paramètre de workflow `active_atelier` (posé à chaque changement d'onglet
  via `context.setParams`) et restauré à la réouverture ou au rechargement du
  workflow, sans stockage navigateur global. Changer d'atelier ou sélectionner
  une session charge le record et repeint les sélecteurs depuis cette session.
- **Session = conversation + configuration d'exécution** : `provider`, `model`,
  `thinking` (et `prompt_profile` pour Prompt) sont possédés par le record
  backend, source de vérité ; `state.session` n'en est que la copie UI.
- **Sélecteurs = projection** : sans session active, ils affichent les défauts
  de `/api/nex_agent/providers` ; avec une session active, chaque changement
  appelle immédiatement `POST /api/nex_agent/<atelier>/session/config`
  (validation provider/modèle/thinking/profil, sauvegarde atomique, record
  décoré retourné), met à jour `state.session` et repeint ; erreur → retour aux
  valeurs de la session ; sélecteurs désactivés et backend refusant toute
  modification pendant un tour actif. La fermeture de l'éditeur n'écrit rien.
- **Cycle de création/exécution** : `POST /api/nex_agent/<atelier>/session/new`
  valide la config initiale ; `POST /api/nex_agent/<atelier>/chat` ne transporte
  plus de config (`session_id`, `message`, `source_prompt`, `instructions`,
  `attachments`) et `start_turn` lit la config dans la session. Un tour, une
  compaction, une approbation HITL ou un Stop ne réécrivent jamais la config de
  session.

### Blacklist de lecture

Appliquée sur le chemin canonique résolu (symlinks/`..`), avant lecture,
listing ou recherche. `list_directory`/`search_files` ignorent les entrées
bloquées ; une lecture directe renvoie une erreur explicite au modèle.

Défauts : `.env`/`.env.*` (`.env.example` reste lisible), clés/certificats
(`*.key`, `*.pem`, `*.p12`, `*.pfx`, `id_rsa*`, `id_ed25519*`), `.git`,
`.venv`, `node_modules`, `__pycache__`, caches, `.ssh/.aws/.gnupg/.kube`,
`.docker/config.json`, `models/`, poids/binaires (`*.safetensors`, `*.ckpt`,
`*.pth`, `*.pt`, `*.gguf`, `*.bin`, `*.pyc`), `data/nex_agent/sessions/`.
Extension facile via `data/nex_agent/tools.toml` (voir
[`tools.example.toml`](tools.example.toml)) :

```toml
read_deny = ["*.log", "data/private/**"]
```

### Atelier Code et pack sandbox commun

- **Tous les nodes sandbox vivent dans un pack commun**
  `data/custom_nodes/nex_agent_sandbox/`, à activer **une seule fois** dans le
  Custom Nodes Manager (puis redémarrage). Structure :
  - `nex_agent_sandbox/<projet>/__init__.py` : code du projet, exportant
    `NODES` (ids préfixés `sandbox_`, ex. `sandbox_switcher`) et
    éventuellement `WEB_MODULES`/`EDITOR_INPUTS`/`ROUTES` ;
  - `nex_agent_sandbox/web/<projet>/index.js` : panneau vanilla éventuel
    (`export function render(panel, context)`), sans Lit ni build ;
  - `nex_agent_sandbox/__init__.py` : agrégateur qui découvre dynamiquement
    les sous-dossiers projets et fusionne `NODES`/`WEB_MODULES` ; un projet
    cassé est signalé au démarrage sans bloquer les autres ;
  - marqueur racine `.nex_agent_sandbox.json`.
  Ajouter/éditer un projet ne demande plus de réactiver le pack : un simple
  redémarrage recharge le contenu sandbox.
- Les dossiers réels (`data/custom_nodes/nex`, packs installés) restent hors
  sandbox (non marqués, jamais auto-validés). Les anciens projets directs
  `data/custom_nodes/{switcher,hello}` ont été migrés dans le pack commun.
- **Nommage** : type de node `sandbox_<slug>` (préfixe imposé et vérifié par le
  validateur), nom affiché `Sandbox <Nom>`, catégorie `Sandbox`.
- **Sidebar Code** : liste des projets sandbox en haut, explorateur à plat
  dossier par dossier en dessous (flèche retour `←` dans le header, chemin
  courant + `Profondeur N`, liste du contenu immédiat dossiers/fichiers).
  L'aperçu d'un fichier s'ouvre dans un panneau lecture de la zone principale,
  pas dans la sidebar. Voir l'exemple
  [`examples/sandbox-node/`](examples/sandbox-node/) (copier le code dans
  `nex_agent_sandbox/example/` et le panneau dans
  `nex_agent_sandbox/web/example/index.js`).
- **Écriture** : le Code atelier refuse toute écriture directe dans
  `custom_packs/` (source de dev absente en prod) ; les autres chemins restent
  soumis au HITL. L'auto-validation de session ne couvre que les dossiers
  projets sandbox marqués. Pas de shell, suppression ni déplacement en v1.
- **Contrat web** : panneaux en ES module vanilla (`export function
  render(panel, context)`), imports relatifs autorisés dans `web/` du pack,
  pas de Lit ni de dépendance externe. Les types de champs SpaghUI sont `text`,
  `number`, `select`, `boolean`, `color` ; un pack exporte `NODES` (ou `NODE`)
  et `WEB_MODULES` si un panneau est fourni.
- **Validation** : outil `validate_sandbox_node` (ou route
  `POST /api/nex_agent/code/validate`, ex. `path="switcher"`) → compilation
  Python, import borné en sous-processus avec timeout (contrôle `NODES`,
  préfixe `sandbox_`, types de champs whitelist, `Node.describe()`,
  `WEB_MODULES`, `Routes`), `node --input-type=module --check` sur les JS. Le
  code n'est **jamais** chargé dans le processus SpaghUI ; aucune activation ni
  redémarrage automatique.
- Le sandbox n'est pas une sandbox d'exécution OS : la promotion vers un vrai
  custom node et l'activation/restart restent des décisions explicites (v2).

### Routes ajoutées (PRD-017, mises à jour PRD-026)

Routes scopées par atelier, seules exposées pour session/tour :
`GET /api/nex_agent/<atelier>/sessions`,
`GET /api/nex_agent/<atelier>/session?id=…`,
`POST /api/nex_agent/<atelier>/session/new|config|reset|delete|hitl`,
`POST /api/nex_agent/<atelier>/chat`, `GET /api/nex_agent/<atelier>/poll?turn_id=…`,
`POST /api/nex_agent/<atelier>/stop`, `POST /api/nex_agent/<atelier>/approval`
(`turn_id`, `approval_id`, `decision` = `once|session|reject`),
`POST /api/nex_agent/<atelier>/compact`.
`POST /api/nex_agent/<atelier>/session/config` accepte une config partielle
(`session_id` + `provider`/`model`/`thinking`/`prompt_profile`) et retourne le
record complet décoré. Les anciennes routes non scopées
`/api/nex_agent/chat|sessions|session|poll|stop|compact|approval` sont
supprimées (aucun fallback legacy).
Routes Code : `GET /api/nex_agent/code/projects`,
`GET /api/nex_agent/code/projects/tree?project=…&path=…`,
`GET /api/nex_agent/code/projects/file?project=…&path=…`,
`POST /api/nex_agent/code/validate`. `GET /api/nex_agent/providers` expose
`ateliers`.

## Contexte — observation en lecture seule (PRD-023, 2026-12-30)

Étape 0 de la gestion du contexte (ETUDE-004) : **aucune régulation**, on
observe l'évolution du contexte par rapport au maximum autorisé.

- **Valeurs de base centralisées** dans `nex_agent/context.py` : fenêtre par
  défaut `DEFAULT_CONTEXT_WINDOW = 32768` (utilisée quand aucune capacité n'est
  connue, source `default`), forfait image `ESTIMATED_IMAGE_CHARS = 4800`
  (≈ 1 200 tokens), heuristique locale `chars / 4` (arrondi supérieur).
- **Capture par appel provider** : chaque appel d'un tour (y compris chaque
  étape d'outils) enregistre l'usage renvoyé par le provider
  (`prompt_eval_count` Ollama, `usage.prompt_tokens`/`completion_tokens`
  OpenAI-compat — CoT inclus quand le provider le compte) **et** l'estimation
  locale du payload réellement envoyé (`messages` + `tools`, images au forfait).
  Les appels ne s'écrasent plus : `stats.calls` (liste ordonnée, `step`),
  exposé par `/poll` et persisté dans `stats` du message assistant ;
  `last_stats`/`stats.prompt_tokens` restent les valeurs du dernier appel.
- **Capacité déclarée** résolue par provider/modèle (cache court 60 s) :
  - clé `capabilities.context_window` dans `settings.toml` (provider et
    surcharge par modèle ; entier ≥ 1) → source `config` (prioritaire) ;
  - sondes : Ollama `/api/show` (`model_info.*.context_length` architecture +
    `parameters` `num_ctx`, `/api/ps` contexte chargé), Basalt
    `/props`/`/health`/`/v1/models`, PolyStrata `/props`/`/v1/models`,
    OpenAI-compat `/v1/models`, console OpenCode → source `probe` ;
  - repli **32 768** → source `default`, affiché comme tel.
  La sonde ne modifie jamais la requête (`options.num_ctx` n'est pas injecté) ;
  un échec de sonde ne bloque pas le tour. Le descripteur résolu
  (`{window, architecture_context, provider_context, source}`) est exposé dans
  `turn["context"]` et `stats["context"]`.
- **Affichage** (Prompt + Code, live et historique) : la ligne de stats ajoute
  `contexte : 8 102 / 32 768 (25 %)` (dernier appel, provider prioritaire) ou
  `contexte : ≈ 8 240 / 32 768 (25 %) (estimé)`, avec `· max par défaut` quand
  la fenêtre vient du repli. Helper partagé `web/nex_agent/shared/context-stats.js`
  (texte seul, aucun contrôle interactif). Les anciennes sessions ne sont pas
  migrées (aucune rétro-compatibilité requise) ; les nouveaux champs sont
  optionnels à l'affichage.

## Compaction du contexte façon PI (PRD-024, 2026-12-30)

- **Session v2** : stockage canonique `entries` (entrées brutes user/assistant/
  tool + entrées `compaction`), **aucun élagage destructif par count** ; les
  vues UI `messages`/`compactions` sont dérivées. Les paires
  `assistant(tool_calls)`/`tool(tool_call_id)` sont conservées et rejouées dans
  la projection ; le résumé de compaction est injecté comme message de contexte
  dédié, suivi des entrées depuis `first_kept_entry_id`. Aucune
  rétro-compatibilité de session n'est requise (les anciens fichiers
  `messages` restent lisibles au mieux).
- **Déclenchement** : automatique quand `contextTokens > 0.90 × window`
  (mesure hybride : dernier `prompt_tokens` provider + estimation des entrées
  ajoutées, repli estimation locale), vérifié **avant chaque appel provider**
  y compris entre lots d'outils Code ; manuel via la commande **`/compact
  [instructions]`** dans le composer (Prompt + Code, jamais envoyée au modèle)
  ou `POST /api/nex_agent/<atelier>/compact`
  (`{session_id, instructions?}`, refus si un tour est actif).
- **Budget conservé** : `keepRecentTokens` = **20 % de la fenêtre**, constante
  interne au module de compaction (`context.py`), jamais exposée à
  l'utilisateur.
- **Coupe/résumé** : points de coupe user/assistant uniquement (jamais un
  résultat d'outil), split d'un long span user → résumé de préfixe de tour
  fusionné au résumé d'historique ; sérialisation linéaire
  `[User]/[Assistant]/[Assistant tool calls]/[Tool result]` (thinking omis,
  résultats d'outils tronqués à 2 000 chars dans le texte à résumer) ; format
  structuré Goal/Constraints/Progress/Key Decisions/Next Steps/Critical
  Context + blocs déterminés `<read-files>`, `<modified-files>` (cumulés),
  `<image-assets>`, `<steps>` ; résumé itératif (résumé précédent inclus) ;
  modèle/provider courants, **outils désactivés**, sortie bornée, échec dur si
  `error`/`length` ou `toolCall`, `usage` du résumé compté dans la session.
- **Récupération d'overflow** : erreur de contexte provider ou
  `finish_reason=length` précoce → **une** tentative compaction `reason=overflow`
  + retry ; échec propre sinon (aucune perte d'entrée brute).
- **Observabilité/audit** : entrée `compaction` (`summary`,
  `first_kept_entry_id`, `tokens_before`, `tokens_after_est`, `reduction`,
  `usage`, `details`, `reason` manual|threshold|overflow), audit `compaction`
  (succès/échec), `turn["compaction"]` exposé au poll ; l'UI affiche un
  marqueur non-modèle « Contexte compacté : X → Y tokens (≈ −Z %) » à la
  position de la compaction et l'état « Compactage du contexte… ».
- **Sorties d'outils** : troncature à la source avec marqueur explicite
  `[... N chars omitted — full output saved to <chemin> ...]` et **fichier
  complet** sous `data/nex_agent/tool_outputs/` (lisible par
  `read_text_file`, purge 7 jours / 200 fichiers) ; limite inline ≈ 10 % de la
  fenêtre en tokens (≈ 13 104 chars sur 32k, plancher 2 000).
- **Images** : les images restent dans la projection tant que leur message y
  est et sortent du contexte quand il est résumé ; le résumé référence les
  assets (`<image-assets>` asset/label) et les assets restent dans
  `data/assets`. Sur modèle **non-vision**, les images historiques sont
  envoyées comme placeholder `[image — asset <label>]` (+ avertissement UI,
  `turn["image_placeholder_warning"]`) au lieu de bloquer la session ; le
  refus reste pour de nouvelles pièces jointes non-vision ; les images
  réelles reviennent automatiquement sur un modèle vision.

## Ressources référencées après compaction (PRD-025, 2026-12-30)

- **Références typées** : la session expose `resources` dérivées des entrées et
  des détails de compaction (`asset:<id>`, `file:<path>`, `tool_output:<path>`,
  `csv`/`text` extensibles) avec `label`, `active`/`compacted` et
  `compaction_ids`. Aucun état ni contrôle utilisateur (pas de pin/restore UI).
- **Récupération pilotée par le modèle — outil `read_resource(ref)`** :
  disponible dans l'atelier **Prompt** (seul outil, lecture seule, sans HITL)
  et dans l'atelier **Code** (en plus des outils fichiers). Le modèle appelle
  `read_resource` quand il a besoin de consulter une ressource référencée par
  le résumé/la session (id exact, label, chemin ou asset).
  - `file`/`csv`/`text`/`tool_output` : lecture bornée via `FilesystemTools`
    (blacklist, bornes lignes) + troncature/fichier complet du registre
    (`data/nex_agent/tool_outputs/`) ; ref inconnue/ambigüe/manquante →
    erreur d'outil actionnable.
  - `asset` image, modèle **vision** : le runtime injecte l'image demandée
    comme message de contexte `user` synthétique (`Image demandée via
    read_resource : <label> (asset <id>)` + attachment) pour l'appel suivant,
    persisté dans les entrées brutes (donc référencé par les compactions
    futures) ; anti-doublon si l'asset est déjà dans la projection active.
  - `asset` image, modèle **non-vision** : métadonnées/placeholder uniquement,
    aucune image injectée.
  - Pas de résultat d'outil multimodal (`role=tool` reste texte).
- **UI** : aucun bouton utilisateur ; les messages internes `role=tool` sont
  masqués dans l'historique Prompt comme Code, et la phase outil est indiquée
  dans la bottom bar ; le marqueur de compaction PRD-024 reste affiché.

## Ressources locales / VRAM (v0)

- **Un seul couple local distinct actif à la fois** entre tours de chat ; deux
  providers locaux différents en parallèle ⇒ erreur explicite.
- **Rechargement settings** : une modification de `settings.toml` ou d'une
  config Basalt découverte est validée immédiatement mais **différée** tant
  qu'un tour actif utilise l'ancienne factory (jamais de serveur managé tué
  mid-tour ; `settings_reload_pending` exposé) ; au repos le reload est
  immédiat et arrête proprement les processus possédés. Une config invalide
  laisse l'ancienne factory intacte.
- **Libération automatique** (paires locales réellement utilisées par nexAgent) :
  - à la **fermeture de l'éditeur** (Close, clic hors modale, ou après
    **Valider**) : déchargement du modèle Ollama utilisé
    (`/api/generate` vide `keep_alive: 0`) et **déchargement du modèle
    PolyStrata/Basalt** via `POST /api/models/unload` ou `POST /v1/unload` (la
    VRAM/RAM est rendue, le processus serveur reste vivant et recharge le
    modèle paresseusement à la requête suivante) ;
  - quand un **workflow consomme le prompt** (`nex_agent.process()` évalué) :
    même libération avant les nœuds de génération en aval, pour rendre la
    VRAM/RAM au WF. Contrat `busy` : un `409 model_busy` est rapporté dans
    `busy_servers` sans tuer le serveur et la paire locale reste à réessayer ;
    avant le run, les tours nexAgent actifs ciblant le provider sont annulés
    puis l'unload est retenté une fois ; s'il reste `busy`, le nœud échoue
    explicitement (`NEX_AGENT_RELEASE_BUSY`) avant la diffusion ;
  - best-effort sur `pagehide` si l'onglet est fermé avec l'éditeur ouvert.
- **Ollama** : seul le modèle utilisé par nexAgent est déchargé automatiquement
  (pas les modèles d'autres usages) ; au changement de modèle, l'ancien modèle
  est libéré (`keep=target`) même si le provider était déjà prêt ; le bouton
  **Release local models** décharge tous les modèles Ollama chargés et tous les
  modèles des serveurs managés (`all: true`).
- **PolyStrata `managed`** : lancement local via `strata.py serve --profile ...
  --port ... --parallel ...`, sondes `/health` et `/props`. La fermeture de
  l'éditeur ne tue plus le serveur (sauf fallback si `/api/models/unload` est
  indisponible) : le déchargement du modèle suffit. Le processus managé porte
  `STRATA_EXIT_WITH_PARENT=1` (parentwatch PolyStrata) et son moteur est lié
  par `serve/lifeline` : il ne survit pas à l'arrêt/crash de SpaghUI. Un serveur
  déjà lancé (non possédé par cette instance) n'est jamais tué. Une demande de
  modèle différent est refusée explicitement si la bascule n'est pas autorisée
  (le runtime l'autorise pour les tours/compaction/repair et vérifie le modèle
  effectif) ; un échec `busy` de libération bloque le lancement concurrent.
- **Basalt `managed`** : lancement à la demande (`directory` + `config` résolu
  par modèle découvert, port déduit de `base_url`, override `command`),
  réutilisation d'un serveur identifié déjà lancé sans le tuer, attente bornée
  du **modèle cible** chargé/servi, logs `data/nex_agent/basalt.log`,
  superviseur parent-watch (tue le serveur possédé si SpaghUI disparaît) et
  arrêt propre à la sortie/rechargement settings différé hors tour actif.
  Aucun lancement à l'ouverture de la modale ni pour l'inventaire. Les configs
  découvertes et l'inventaire dégradé sont décrits ci-dessus (PRD-027). Le
  release cible chaque modèle chargé (`/v1/models` -> `/v1/unload`), et un crash
  du processus possédé est détecté et relancé à l'usage suivant.
- **Limites connues** : le PoC **n'évince pas** les caches des modèles de
  diffusion de SpaghUI. SpaghUI n'a pas de hook de libération en fin de run :
  les caches VRAM/RAM persistent entre les runs (voir
  `brain/notes/memoire-vram-ram-workflows.md`).

## Routes du pack

- `GET /api/nex_agent/providers` — providers, modèles éligibles, capacités,
  provenance/état/avertissements d'inventaire, `key_present`,
  `settings_reload_pending`, outputs/profils lus depuis le manifeste (aucune
  clé). Paramètres optionnels `refresh=1` et `provider=<id>` pour invalider le
  cache d'inventaire (le payload garde la même forme).
- Routes session/tour **scopées par atelier** (voir « Routes ajoutées ») ;
  `GET /api/nex_agent/<atelier>/sessions` accepte `q`, `limit`, `offset` et
  renvoie `{sessions, total, has_more, limit, offset, query}` :
  `GET|POST /api/nex_agent/<atelier>/sessions|session|session/new|session/config|
  session/rename|session/edit|session/reset|session/delete|session/hitl|chat|poll|stop|
  compact|approval`.
- `POST /api/nex_agent/release` — libère les modèles Ollama et les modèles des
  serveurs managés (PolyStrata/Basalt, serveur conservé) ; renvoie
  `release_ollama`, `unloaded_servers`, `stopped_servers`, `busy_servers`.
- `POST /api/nex_agent/finalize` (et `/validate` compatible) — nettoyage
  déterministe + validation `jsonschema` d'une réponse arbitraire
  (`text`, `prompt_profile`, `source_prompt`, `instructions`, `session_id`) ;
  reformatage LLM unique seulement en échec strict structuré ; aucune écriture
  côté serveur.

## Tests

```bash
.venv/bin/python -m unittest discover -s custom_packs/tests
```

Tests sans GPU ni réseau (sondes/streams/LLM mockés) : socle providers,
garde-fous ressources, routes/sessions/chat, prompt store/manifestes/overrides,
hiérarchie, nettoyage déterministe, validation `jsonschema`/finalisation,
images jointes/vision (normalisation, payloads multimodaux, persistance),
ateliers/sessions isolées, outils fichiers/blacklist, boucle tool-calling/HITL,
sandbox Code et validation en sous-processus (`test_nex_agent_ateliers.py`,
`test_nex_agent_tools.py`, `test_nex_agent_code_atelier.py`,
`test_nex_agent_ui_ateliers.py`, `test_nex_agent_thinking.py`,
`test_nex_agent_tool_flash.py`, `test_nex_agent_ui_segments.py`,
`test_nex_agent_ui_autoscroll.py`, `test_nex_agent_ui_hitl.py`).

## Migration des anciennes sessions

Les sessions navigateur enregistrées avec les anciennes sorties `text` /
`messages_json` de `nex_agent` sont migrées automatiquement au chargement de la
page (les liens sortants de `nex_agent` sont réécrits vers la sortie unique
`prompt` dans `localStorage`/`sessionStorage` avant la restauration du cœur).
Sinon, un lien vers une sortie supprimée faisait échouer la restauration de
toute la session (« Could not restore the preserved session »).

## Dépannage

- `settings absent (...)` : créer `data/nex_agent/settings.toml` (voir exemple).
- `clé API absente` : exporter la variable ou la mettre dans `.env`.
- `validation error for Ideogram46Prompt …` : réponse non conforme ; corrige
  le message ou relance l'assistant puis **Utiliser** sur la bonne réponse.
- Prompt invalide/absent dans `prompts/` ou override : erreur explicite
  (fichier + raison) dans `/api/nex_agent/providers` ou `/api/nex_agent/finalize`.
- `prompts/schemas/*.schema.json` invalide : le manifeste est refusé fail-fast
  (JSON Schema Draft 2020-12 attendu).
- `Modèle local différent déjà actif` : arrêter l'autre tour local ou attendre
  sa fin.
