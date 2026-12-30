# ETUDE-004 — `nexAgent` : gestion du contexte (fenêtre, troncature, mémoire)

> Mécanisme « Étude » : demandes exploratoires ou sujets flous/vaste, plus
> légers qu'un PRD. Pas de tickets ; le livrable est le document ci-dessous +
> l'implémentation si validée. Numérotation `ETUDE-NNN` attribuée au lancement
> (compteur propre, distinct de `PRD-NNN`). Conduite du mécanisme et frontière
> étude-vs-PRD : `docs/etudes/README.md`.
>
> **Gate (C-003)** : une étude à l'état `brouillon` est une **proposition**.
> Aucune implémentation (§6), aucune branche et aucun code/commit avant validation
> explicite de l'étude par l'utilisateur (accord sur §4-§5).

- Référence : ETUDE-004
- État : validé
- Date : 2026-12-30
- Demandeur : utilisateur
- Validée par l'utilisateur le : 2026-12-30
- Branche (si implémentation) : —

## 1. Demande

L'utilisateur a demandé de se pencher sur la **gestion du contexte dans
`nexAgent`** (`custom_packs/nex/nex_agent/`). Après un premier état des lieux
montrant que la gestion actuelle est un budget en **nombre de messages** sans
conscience des tokens ni de la fenêtre du modèle, il a validé une **étude
précise** (sujet jugé complexe) avant tout PRD.

Objectif de l'étude : établir l'état réel du pipeline de contexte, ses limites
et risques, comparer les stratégies possibles, puis proposer une cible et les
arbitrages à trancher.

Points à trancher (§5) :

- **Bloquants** (nécessaires avant tout PRD) : périmètre de la cible (mesure
  seule vs budget déterministe vs compaction par résumé), comportement quand la
  fenêtre du modèle est inconnue, politique images historiques.
- **Non bloquants** (défauts documentés possibles) : emplacement de la config
  de fenêtre, forme du compteur UI, conservation des messages évincés.
- **Arbitrages** : réinjection (ou non) des tool calls/résultats des tours
  précédents, différences Prompt vs Code, rétro-compatibilité des sessions
  (tranché le 2026-12-30 : **aucune rétro-compatibilité requise**, feuille
  blanche).

## 2. Recherches

Sources : recherche `brain/` via `documentaliste` (`search.py` « contexte
conversation historique tokens nexAgent ») → aucune note dédiée ; seules
mentions indirectes (`notes/fibo2-prompt-vgl.md`, `notes/nex-loader.md`).
La base factuelle vient donc du code, des PRD et des données locales :

- Code : `custom_packs/nex/nex_agent/runtime.py`, `sessions.py`,
  `providers/contracts.py`, `providers/client.py`,
  `providers/ollama_native.py`, `providers/config.py`,
  `providers/factory.py`, `providers/adapters.py`, `ateliers/*.py`,
  `prompts.py`, `tools/registry.py`, `tools/filesystem.py`, `images.py`.
- Docs : `docs/prds/PRD-017-nex-agent-ateliers/tickets/TICKET-09-memoire-budget-outils.md`,
  `docs/prds/PRD-010-nex-agent-image-input/PRD.md`.
- Tests : `custom_packs/tests/test_nex_agent_tools.py`,
  `test_nex_agent_chat_images.py`, `test_nex_agent_providers.py`,
  `test_nex_agent_ateliers.py`.
- Données locales (agrégats uniquement, sans contenu) :
  `data/nex_agent/sessions/**/*.json` ; config runtime
  `data/nex_agent/settings.toml` ; `~/Dev/Basalt/configs/qwen4-stq40.json`
  (lecture seule).

### 2.1 Pipeline de contexte actuel (faits)

1. **Construction par tour** (`runtime.py:start_turn`, ~l.559-640) :
   - le system prompt est **recomposé à chaque tour** depuis le prompt de
     l'atelier + `instructions` + `source_prompt` courants
     (`ateliers/prompt.py`, `ateliers/code.py`, `prompts.compose_system_prompt`) ;
     il n'est pas historisé ;
   - l'historique en mémoire est reconstruit depuis la session persistée en ne
     gardant que `role in {user, assistant}` avec `content` texte
     (`runtime.py:622-630`) : les messages `tool` persistés, les `tool_calls`
     d'assistant, le `reasoning` et les `segments` ne sont **jamais réinjectés**
     au tour suivant ; seuls les échanges user/assistant sont rejoués ;
   - les images des messages user historiques sont rechargées en `data_uri`
     **à chaque tour** (`runtime.py:571-579, 622-632`), et la session entière
     est refusée si le modèle n'est pas vision (`history_has_images`).
2. **Boucle d'outils en mémoire** (`runtime.py:_run_turn`) : jusqu'à
   `max_tool_rounds` (8 par défaut, **64 en Code**, `ateliers/code.py`) ; chaque
   résultat d'outil est ajouté à `chat.history` (`ChatMessage("tool", …)`),
   avec le texte du budget d'outils. Aucun plafond runtime sur le résultat :
   `tools/registry.py:execute` tronque à **24 000 caractères** par résultat ;
   les outils fichiers bornent aussi (500 entrées, 500 lignes, 200 résultats,
   2000 fichiers). Guides : 1,3–5,8 ko chacun (18,5 ko au total).
3. **Troncature de session** (`ChatSession`, `providers/contracts.py:223-291`) :
   - `max_history` par défaut 20 ; en Prompt, `max_history =
   SessionStore.max_messages` (60) ; en Code `max_history = 0` (aucune
     troncature mémoire pendant la boucle d'outils, choix PRD-017/T09) ;
   - `trim_history()` / `trimmed_history()` coupent par **nombre de messages**
     et reculent si la coupe tombe sur un `role=tool` (mais ne vérifient pas
     qu'un résultat d'outil reste accouplé à l'appel assistant correspondant,
     ni les appels multiples d'un même assistant) ;
   - **aucun comptage de tokens** : `stats.prompt_tokens` remonté par le
     provider est stocké et affiché (UI `statsLine`), jamais utilisé pour
     décider.
4. **Persistance** (`sessions.py:28-30, 151-168, 260-325`) :
   - constantes en dur : `MAX_SESSIONS=50`, `MAX_MESSAGES=60`
     (conversation user/assistant), `MAX_TOOL_MESSAGES=128`, `MAX_AUDIT=200` ;
   - élagage séparé conversation/outils dans `_trim_messages`, coupe par count
     et non par tokens ; messages évincés **définitivement perdus** (déjà noté
     PRD-017/T09) ; messages `tool` persistés avec `tool_name`/`tool_call_id` ;
   - `append_message` stocke `reasoning`, `segments`, `stats` (dont
     `prompt_tokens`), `attachments` (métadonnées seulement), `arguments`.
5. **Fenêtre du modèle** :
   - `ModelDescriptor` (`providers/adapters.py:69-99`) et
     `CapabilitiesSpec`/`ModelSpec` (`providers/config.py`) n'ont **aucun
     champ fenêtre de contexte** ; `PROVIDER_KEYS`/`MODEL_KEYS` rejettent toute
     clé inconnue (`_reject_unknown`) → pas de config possible aujourd'hui ;
   - `ollama_native.build_native_payload` (`providers/ollama_native.py:114-140`)
     n'envoie que `temperature`, `seed`, `num_predict` : **pas de `num_ctx`**
     → Ollama applique la valeur du Modelfile (souvent 4 096 par défaut), et
     tronque silencieusement le haut du prompt si dépassement ;
   - OpenAI-compat (`providers/client.py`) n'a pas non plus de champ fenêtre ;
   - `probe_capacity` ne concerne que la concurrence (`max_concurrent`), pas le
     contexte ; les sondes `/props`/`/health` ne lisent que thinking/vision ;
   - config locale actuelle (`data/nex_agent/settings.toml`) : Ollama cloud
     `nemotron-3-ultra:cloud`, Polystrata `nemochonk-nano-95b…`, Basalt
     `qwen4-stq4` (`max-context` 262 144 dans son JSON de config), OpenCode
     `deepseek-v4.1-flash`.
6. **Images** (`images.py:1-27`) : normalisation Pillow (max côté 2048 px,
   ≤ 4 Mio encodé, PNG/JPEG, 4 images max/message), sessions = métadonnées,
   data URIs reconstruites à la volée. Coût contexte non mesuré/borné.
7. **Limites d'entrée** : message user 32 768 caractères
   (`MAX_MESSAGE_CHARS`), `source_prompt`/`instructions` 65 536
   (`MAX_INPUT_CHARS`) ; le system prompt (base + instructions + profil +
   source) n'a pas de plafond dédié.

### 2.2 Ordres de grandeur observés (sessions réelles, agrégats)

52 sessions sur disque (2,6 Mo) : 38 Prompt, 14 Code.

- **Prompt** : max 14 messages, max ~17,7 k caractères de conversation
  (médiane ~2,2 k), `prompt_tokens` max observé 9 052 ; 13/38 sessions avec
  images.
- **Code** : max 158 messages persistés (dont jusqu'à 128 `tool`), max
  ~59,3 k caractères de conversation et **~236 k caractères de résultats
  d'outils** ; `prompt_tokens` max observé **71 785** ; aucune image.
- Extrapolation pire cas non mesurée : 64 tours × 24 k caractères de résultat
  ≈ 1,5 M caractères (~400 k tokens), sans troncature mémoire en Code.

### 2.3 Disponibilité provider par provider du contexte et de la capacité (sondée le 2026-12-30)

Constat de l'utilisateur : avant toute décision de régulation, il faut savoir
**quelle taille de contexte part à chaque tour, par provider** (renvoyée par le
provider ou à calculer) et **quelle capacité est déclarée** : maximum
d'architecture du modèle et maximum réellement autorisé par les réglages du
provider.

**Taille du contexte envoyée** :

- Ce n'est jamais un cumul à additionner : chaque appel provider envoie
  `system prompt + historique filtré/tronqué + message courant + tools`
  (`ChatSession.messages_payload()`). Chaque appel a donc son propre compteur,
  comparable directement à la capacité ; en revanche un tour d'outils = plusieurs
  appels et il faut le **par appel** (voir limite ci-dessous).
- **Renvoyée par le provider** (déjà parsée, mais partiellement perdue) :
  - Ollama natif : `prompt_eval_count` dans le chunk final → `stats.prompt_tokens`
    (`providers/ollama_native.py`, ~l.229-247) ;
  - OpenAI-compat (Basalt, PolyStrata, OpenCode, openai-chat) :
    `usage.prompt_tokens` via `stream_options.include_usage` →
    `contracts.extract_usage` ;
  - si le provider n'émet pas `usage` → `None` aujourd'hui (aucune estimation
    de repli).
- **Limite actuelle** : `runtime.py:_run_turn` n'enregistre que
  `chat.last_stats` du **dernier** appel dans `turn["stats"]` ; les stats des
  appels intermédiaires (étapes d'outils) sont écrasées et perdues — seul le
  dernier appel est persisté/affiché.
- **À calculer localement** : l'estimation du payload exact construit par
  nexAgent (messages + tools) avant envoi (chars/mots + forfait image), ce qui
  donne le « envoyé par nous » à comparer au « évalué par le provider » ;
  l'écart révèle le template/la troncature côté provider. Endpoints de comptage
  disponibles : Basalt et PolyStrata `/v1/messages/count_tokens` (Basalt lit
  aussi les images), `/tokenize` ; Ollama n'a pas d'équivalent.

**Capacité déclarée du modèle qui tourne** :

| Provider | Capacité architecture | Capacité autorisée par le provider / réglages |
|---|---|---|
| Ollama | `/api/show` → `model_info.<arch>.context_length` (et `details.context_length` dans `/api/tags`) ; sondé : cloud `nemotron-3-ultra:cloud` → `.context_length = 262144` ; local `eriktonon/inkling-2-mini-uncensored:26b-a3b` → `details.context_length = 1048576` | `/api/show` → `parameters` (Modelfile) ; sondé local : `num_ctx 32768` ; nos requêtes n'envoient pas `options.num_ctx`, donc ce réglage (ou le défaut Ollama) s'applique ; `/api/ps` à vérifier modèle chargé (peut exposer le contexte effectif) ; cloud : pas de `parameters` → limite provider inconnue |
| Basalt | — | `/health` → `max_context`, `/props` → `default_generation_settings.n_ctx`, `/v1/models` → `context_length` ; config `max-context` (ex. 262144 dans `configs/qwen4-stq40.json`) |
| PolyStrata | — | `/props` → `default_generation_settings.n_ctx` (`reported_ctx()`), `/v1/models` → `context_length` / `max_model_len` ; `--max-context` du run config |
| OpenAI-compat / OpenCode | éventuellement `/v1/models` (`context_length`, `max_model_len`) ou entrée catalogue console | sinon **inconnu** → repli 32 768 (source `default`, voir §4) |

Tout cela est absent aujourd'hui de `ModelDescriptor`/`CapabilitiesSpec`
(`providers/config.py` rejette même toute clé inconnue) et de l'UI (seul
`prompt_tokens` du dernier appel est affiché).

### 2.4 Cas concret — gestion du contexte long dans le harness PI (v1.12.0)

Source : paquet npm installé `@earendil-works/pi-coding-agent` v1.12.0
(`docs/compaction.md`, `docs/sessions.md`, `docs/how-pi-works.md`,
`docs/message-types.md`, `docs/settings.md`, `docs/models-configuration.md`,
`docs/skills.md`, `docs/mcp.md`, `dist/core/compaction/*.js`,
`dist/core/agent-session.js`, `dist/core/tools/truncate.js`) — lecture seule.
Les `.js.map` embarquent le **TypeScript source original** (`sourcesContent`),
et les prompts exacts sont dans `dist/core/compaction/compaction.js`
(`SUMMARIZATION_SYSTEM_PROMPT` dans `utils.js`, `SUMMARIZATION_PROMPT`,
`UPDATE_SUMMARIZATION_INSTRUCTIONS`/`PROMPT`,
`TURN_PREFIX_SUMMARIZATION_PROMPT`) — accès complet aux instructions et au code
déterministe.
L'utilisateur le trouve très efficace à l'usage ; le cas sert de référence
concrète pour les choix à venir.

1. **Modèle de session : arbre + projection, rien n'est supprimé**
   - Session JSONL en arbre d'entrées (`parentId`) ; la branche active fournit
     l'historique. La compaction **ajoute une entrée**
     `CompactionEntry` (`summary`, `firstKeptEntryId`, `tokensBefore`, `usage`,
     `details {readFiles, modifiedFiles}`) ; les entrées résumées restent dans
     le fichier (export/historique/coût).
   - La projection pour le modèle = system + `compactionSummary` + entrées à
     partir de `firstKeptEntryId` (ou après l'entrée de compaction si
     retain-none). Compaction répétée : on re-résume depuis la frontière
     précédente, pas depuis l'entrée de compaction ; `tokensBefore` recalculé
     sur la projection réelle.
   - Navigation `/tree` : possible résumé de branche abandonnée
     (`BranchSummaryEntry`, fichiers suivis cumulativement) injecté dans la
     nouvelle branche.
2. **Mesure du contexte : hybride usage provider + estimation locale**
   - `calculateContextTokens(usage) = usage.totalTokens || input + output + cacheRead + cacheWrite` ;
     l'usage est stocké sur chaque message assistant (les messages aborted/
     error/à zéro sont ignorés).
   - `estimateContextTokens(messages)` = usage de la **dernière réponse
     assistant** + estimation `chars/4` (`Math.ceil`, volontairement
     conservatrice) des messages **ajoutés après** (images comptées forfait
     4 800 chars ≈ 1 200 tokens ; thinking, arguments d'outils, système,
     résumés comptés).
   - `estimateProjectedContextTokens(projection, branch)` : si une compaction
     ou un `context_edit` est survenu après le message d'usage, l'ancrage
     usage est invalidé et tout est ré-estimé localement.
   - Affichage : footer = tokens / `contextWindow` en % ; `/session` = fichier,
     ID, nombre de messages, usage tokens et coût.
3. **Capacité : déclarée dans le catalogue modèle**
   - `contextWindow` par modèle de chat dans la config/catalogue (défaut
     `128000` pour un provider personnalisé, requis dans plusieurs formats),
     `maxTokens` pour la sortie, overrides `modelOverrides` et
     `compaction.modelOverrides` par clé exacte `provider/modelId`. Pas de
     sonde provider générique pour la fenêtre.
4. **Déclenchement de la compaction**
   - `contextTokens > contextWindow - reserveTokens` ; défauts :
     `reserveTokens = 16384`, `keepRecentTokens = 20000`, `enabled = true`
     (réglables global/projet et par modèle).
   - Vérifié avant un nouveau prompt, entre deux tours après exécution des
     outils (`prepareNextTurn`) et en **récupération d'overflow** : erreur de
     contexte du provider ou `stopReason: "length"` précoce → **une** tentative
     compaction + retry ; si la compaction échoue/est annulée, pas de retry et
     les omissions restent.
   - Manuel : `/compact [instructions]`.
5. **Mécanique de coupe et résumé**
   - Points de coupe valides : `user`, `assistant`, `bashExecution`, `custom`,
     `branchSummary`, `compactionSummary` ; **jamais `toolResult`** (il doit
     rester avec son appel). Si un même span user dépasse `keepRecentTokens`,
     coupe dans le span à un message assistant → deux résumés fusionnés
     (history + turn prefix).
   - Format structuré : Goal, Constraints & Preferences, Progress (Done / In
     Progress / Blocked), Key Decisions, Next Steps, Critical Context + listes
     `<read-files>` / `<modified-files>` cumulées d'une compaction à l'autre.
   - Sérialisation linéaire `[User]/[Assistant]/[Assistant tool calls]/[Tool result]`
     pour éviter que le modèle continue la conversation ; **thinking omis** ;
     résultats d'outils **tronqués à 2 000 chars** dans le texte à résumer ;
     résumé précédent passé en contexte (itératif) ; requête de résumé avec
     sortie bornée pour tenir dans la fenêtre et sans écriture de cache ;
     `usage` du résumé compté dans la session.
6. **Sorties d'outils bornées à la source**
   - `read`/`bash` : 2 000 lignes ou 50 Ko (tête pour `read`, queue pour
     `bash`), retour avec marqueur de troncature + **fichier complet sauvegardé**
     et chemin fourni ; `grep` : lignes limitées à 500 chars ; MCP : résultats
     > 20 Ko tronqués au milieu autour d'un marqueur + fichier temporaire;
     les résultats de scripts `codemode` reçoivent le texte complet et décident
     quoi en renvoyer.
7. **Économie de contexte à la construction du prompt**
   - Skills : nom + description + chemin dans le system prompt ; instructions
     complètes chargées à la demande (`read` de `SKILL.md`).
   - `codemode.inlineBudget` : budget estimé (`chars/4`) des déclarations
     d'outils insérées dans le prompt ; les outils hors budget sont seulement
     nommés puis résolus via `api()`.
   - Stabilité du préfixe : nouvelle section MCP appendée comme message plutôt
     que modification des déclarations d'outils pour préserver le cache de
     prompt ; cache warming borné (coût évité > 0,05 $) ; écritures de cache
     désactivées pour les résumés ponctuels.
8. **Retour d'usage utilisateur (2026-12-30)** — jugé très efficace en usage
   réel : à la reprise après compaction on n'est pas perdu, le résumé contient
   les infos essentielles pour reconstituer la suite et les différentes étapes
   (références vers les images ou les fichiers consultés, p. ex.) ; le
   déclenchement se fait à la demande (`/compact`) ou automatiquement vers le
   seuil des ~90 % ; la réduction du contexte après compaction est souvent
   **supérieure à 70–80 %**.
   Nuance factuelle sur le seuil : PI n'utilise pas un pourcentage mais
   `contextTokens > contextWindow - reserveTokens` (`reserveTokens` = 16 384
   par défaut, fixe) — soit ~87 % pour une fenêtre de 128k, ~92 % pour 200k
   mais **50 %** pour 32k (32 768 − 16 384 = 16 384). Pour viser 90 % quelle que soit la fenêtre, il faudra
   exprimer la réserve en ratio (10 %) ou la rendre proportionnelle.
9. **Garde-fous déterministes autour du résumé** (`compaction.js`) :
   - prompt système `SUMMARIZATION_SYSTEM_PROMPT` (ne pas continuer la
     conversation, ne produire que le résumé structuré) + message user
     contenant `<conversation>…</conversation>`, puis
     `<previous-summary>…</previous-summary>` si itératif, puis le prompt
     (initial ou update) et, si fourni, `Additional focus: <instructions>` ;
   - deux prompts distincts : création initiale et **mise à jour** d'un résumé
     existant (conserver les infos, déplacer Done/In Progress, préserver chemins
     exacts/fonctions/messages d'erreur) ; prompt dédié au **préfixe de tour
     splitté** (Original Request / Progress So Far / Context Needed to Continue,
     sans reconstruire les messages ultérieurs) ; fusion
     `history\n\n---\n\n**Turn Context (split turn):**…` ;
   - échec dur si `stopReason === "error"` ou `"length"` (un résumé tronqué
     n'est jamais persisté) ; **rejet si la réponse contient un `toolCall`**
     (le résumé ne doit pas appeler d'outil) ; retry générique
     (`retryAssistantCall`) pour les coupures de flux transitoires ;
     `cacheRetention: "none"` pour les résumés ponctuels ;
   - listes `<read-files>` / `<modified-files>` ajoutées **après** le texte
     généré par une passe déterministe (`formatFileOperations`), et recopiées
     dans `details` de l'entrée de compaction.

### 2.5 Cas concret PI — images et réponses d'outils (détail vérifié dans le code)

**Réponses d'outils** :

1. **Tronquées à la source, avec trace** : `read`/`bash` = 2 000 lignes ou
   50 Ko (tête pour `read`, queue pour `bash` ; accumulateur avec marqueur
   `[… N bytes omitted …]`) ; la sortie complète est écrite dans un fichier
   temporaire dont le chemin est renvoyé (`full_output_path`), et le résultat
   porte `truncated` / `truncatedBy` ; `grep` = 500 chars par ligne ; MCP et
   outils générant des images : résultats > 20 Ko tronqués au milieu autour
   d'un marqueur + fichier complet. Si le fichier tampon ne peut être écrit,
   l'erreur est signalée (`fullOutputError`).
2. **Dans le contexte actif** : un résultat d'outil reste un message
   `toolResult` accouplé à l'appel assistant ; **jamais de point de coupe**
   dessus lors d'une compaction. Pas de purge par ancienneté des résultats
   dans le contexte actif.
3. **Mécanisme d'édition du contexte (`context_edit`)** : entrée de session
   `targetId` + `replacement` (`null` = omettre, sinon remplacer le contenu en
   gardant le rôle) ; la projection l'applique sans modifier les entrées
   brutes. Utilisée par la récupération d'overflow (omission de la tentative
   assistant échouée) et ouverte aux extensions (boundary hooks).
4. **À la compaction** : la sérialisation devient
   `[Assistant tool calls]: name(arg=…); …` puis
   `[Tool result]: …` avec **troncature à 2 000 chars** dans le texte à
   résumer ; les opérations de fichiers extraites des appels `read`/`write`/
   `edit` (y compris appels imbriqués `codemode`) sont **cumulées** dans
   `<read-files>` / `<modified-files>` du résumé ; `thinking` omis.

**Images** :

1. **Entrée** : blocs `ImageContent` (`data` base64 + `mimeType`) dans les
   messages user (coller/glisser, `@fichier`) et dans les résultats d'outils
   (`read` image, extensions, MCP, captures). Normalisation **une fois à
   l'entrée** : conversion de format (PNG/JPEG/GIF/WebP via conversion PNG),
   redimensionnement auto max 2 000×2 000, `maxBytes` 4,5 Mio base64,
   qualité JPEG 80 avec paliers (85/70/55/40), note de dimensions ajoutée ;
   le `read` d'image renvoie une note texte nommant le fichier + le bloc
   image (et signale `imageUnsupportedByModel` si le modèle n'a pas la vision).
   Commentaire du code : une image trop grosse fait rejeter toute la
   conversation, donc on normalise dès l'entrée en historique.
2. **Stockage** : les images restent des blocs base64 dans les entrées de
   session (JSONL) — pas de magasin d'assets à références.
3. **Dans le contexte actif** : les images restent telles quelles tant que
   leur message est dans la projection ; **pas de politique « garder N
   dernières images »**. Option globale `images.blockImages` (défaut false) :
   au moment de convertir pour le provider, chaque bloc image est remplacé
   par le texte « Image reading is disabled. » (les blocs restent en session).
   Limites par modèle : `inputLimits.images.resize`, `maxPerMessage`,
   `maxPerRequest`, `maxRequestBytes`, `images.autoResize`.
4. **À la compaction** : la sérialisation texte n'inclut pas les images
   (`contentText` ne prend que le texte) → les images des messages résumés
   **disparaissent du contexte modèle** (elles restent dans les entrées
   brutes) ; le résumé ne contient pas de liste d'images dédiée, mais les
   chemins des images lues via `read` se retrouvent dans `<read-files>` ; les
   images des messages conservés (après `firstKeptEntryId`) restent des blocs
   image dans le contexte.

**Conséquence pour nexAgent** : suivre PI = pas de purge séparée des images ;
elles restent tant que leur message est dans la projection active et sortent
du contexte quand le message est résumé (les assets restent dans
`data/assets`, donc on peut référencer explicitement `asset`/label/étape dans
le résumé — mieux que PI). Le refus actuel d'une session avec images sur un
modèle non-vision **devient un placeholder** (façon `blockImages`) avec
avertissement UI (décision §5 n° 17), au lieu d'un blocage.

## 3. Analyse de faisabilité

### 3.1 Contraintes

- **Hétérogénéité des providers** : fenêtre réelle variable et souvent non
  exposée (Ollama local Modelfile, cloud opaque, Polystrata/Basalt via config
  ou `/props`), changement de modèle possible en cours de session (la session
  garde `provider`/`model` mis à jour).
- **Pas de tokenizer embarqué** : `nex_agent` est stdlib-only (providers
  adaptés AI Studio ; aucune dépendance tokenizer). Un comptage exact par
  modèle est impossible sans dépendance ou endpoint dédié → il faut un
  **estimateur** (caractères/mots + coût forfaitaire image) avec marge.
- **Contrainte de format** : les paires `assistant(tool_calls)` →
  `tool(tool_call_id)` doivent rester valides (API OpenAI et Ollama native
  attendent la correspondance) ; la troncature actuelle par count ne le
  garantit pas complètement.
- **Streaming/temps réel** : toute décision de coupe doit se faire avant
  l'appel provider (pas pendant le stream) ; la compaction par un appel LLM
  ajouterait latence, coût et dépendance à un provider disponible (et un
  risque de résumé non déterministe).
- **Rétro-compatibilité : non requise** (décision utilisateur 2026-12-30) :
  les conversations existantes n'ont servi que de tests, sans valeur ajoutée ;
  on peut repartir d'une feuille blanche pour le format d'historique/session.
  Tests `custom_packs/tests` sans GPU ; hook brain inchangé.
- **Confidentialité** : pas de contenu de session dans les logs/erreurs ; les
  images ne doivent pas être dupliquées inutilement.

### 3.2 Risques principaux

1. **Troncature silencieuse côté provider** (Ollama sans `num_ctx`, fenêtres
   inconnues) : le modèle perd le début de la conversation ou le system prompt
   sans que l'agent puisse le savoir ; en Code, le prompt peut dépasser la
   fenêtre avant même la fin des tours d'outils.
2. **Coût/explosion des images** : jusqu'à 4 images × 4 Mio (base64 ≈ +33 %)
   réinjectées à chaque tour, dans chaque requête, pour toutes les images
   historiques.
3. **Perte définitive du début de conversation** (count 60) sans résumé ni
   archive ; et inversement 20 messages peuvent déjà saturer une petite
   fenêtre.
4. **Incohérence Prompt/Code** (`max_history=0` en Code, 60 en Prompt ;
   résultats d'outils non rejoués d'un tour à l'autre) et **system prompt
   mutable** non historisé (les tours passés restent dans le JSON mais plus
   dans le cadre qui les a produits).
5. **Coupe qui casse les paires tool_calls/tool** ou orpheline un résultat.
6. **Effet de bord modèle non-vision** : une session avec images devient
   inutilisable sur un modèle sans vision (comportement volontaire PRD-010,
   mais amplifié par le rejeu de tout l'historique).

### 3.3 Alternatives / pistes

| Option | Principe | Coût | Risques / limites |
|---|---|---|---|
| A — Observabilité seule | Compter/estimer les tokens du prompt, exposer fenêtre configurée, avertir l'UI ; garder les coupes par count | Faible | N'empêche ni la troncature provider ni la perte de contexte |
| B — Budget déterministe | Estimateur tokens + fenêtre configurée par provider/modèle + élagage hiérarchique avant requête (images → résultats d'outils → messages anciens), paires tool préservées, garde-fous count conservés | Moyen | Estimation imparfaite ; nécessite une config fenêtre et des politiques par atelier |
| C — Compaction par résumé LLM | Résumer les messages évincés via un appel modèle | Élevé | Latence/coût, non déterministe, provider requis, tests difficiles ; utile surtout pour sessions très longues |
| D — Rejeu complet des tool events passés | Réinjecter `assistant(tool_calls)` + `tool` des tours précédents | Faible à coder | Consomme beaucoup de contexte, expose d'anciens résultats volumineux ; bénéfice incertain (Code se base sur les messages user/assistant et relit les fichiers) |
| E — Archivage/épingle | Épingler system + premiers échanges et archiver le reste (hors contexte) au lieu de perdre | Faible-moyen | Demande une UI/stockage ; n'améliore pas la fenêtre seule |

Constat : les options ne sont pas exclusives ; **A est le socle de B**, **C**
peut venir plus tard en option, **D** n'est pas recommandé par défaut.
Le harness PI (§2.4) valide concrètement une variante de **C** : compaction par
résumé LLM structuré avec coupe aux frontières de tours, jamais sur un
`toolResult`, conservation de toutes les entrées brutes, ancrage de la mesure
sur l'usage provider + estimation `chars/4` du suffixe, et fenêtre déclarée par
modèle. Il valide aussi la troncature des sorties d'outils à la source avec
fichier complet sauvegardé.

### 3.4 Enseignements du cas PI pour nexAgent

- **Mesure (étape 0)** : le schéma hybride de PI est directement transposable
  et répond à la question « renvoyé ou calculé » : l'usage provider sert
  d'ancrage exact pour le dernier appel, l'estimation locale (`chars/4` +
  forfait image) couvre le suffixe (outils/messages suivants) et tout le
  contexte si l'ancrage est invalide (après édition/compaction). Pour nexAgent,
  un tour d'outils = plusieurs appels : conserver l'usage de chaque appel et
  l'estimation du payload de chaque appel.
- **Capacité** : PI ne sonde pas, il déclare `contextWindow` par modèle dans
  son catalogue (défaut 128k pour custom, overrides par `provider/modelId`).
  Pour nexAgent : cumuler sonde provider (`/api/show`, `/props`, `/v1/models`)
  et déclaration configurable, avec `source` et `unknown` explicite.
- **Rétention** : PI ne perd rien (arbre + entrées brutes, compaction = entrée
  ajoutée) ; nexAgent perd définitivement les messages évincés par
  `MAX_MESSAGES=60` → argument pour conserver/archiver plutôt que supprimer.
- **Compaction** : la compaction PI a des garde-fous précis (points de coupe,
  paires tool préservées, résumé itératif, format structuré, suivi des
  fichiers, sortie bornée, overflow retry unique). C'est le modèle de
  référence si l'option C est retenue, notamment pour le Code où le contexte
  outils est massif ; coût/latence/provider restent les limites.
- **Sorties d'outils** : troncature à la source plus stricte et **traçable**
  chez PI (limites + marqueur + fichier complet) ; nexAgent tronque à 24 k
  chars dans `registry.execute` sans fichier tampon ni marqueur dédié.
- **Économie native** : guides/skills à la demande déjà présents chez
  nexAgent (`read_guide`), déclarations d'outils budgétées et stabilité du
  préfixe pour le cache sont des pistes complémentaires.
- **Récupération d'overflow** : compaction + retry après erreur de contexte
  ou `length` précoce — hors étape 0, à considérer dans le PRD de compaction
  (PRD-024).

### 3.5 Avis argumenté sur la pertinence (proposition de l'agent, 2026-12-30)

Verdict : **la solution PI est pertinente et robuste pour nexAgent**, à
condition d'adapter deux réglages à notre fenêtre par défaut de 32k et de tirer
parti de notre magasin d'assets. Détail par brique :

| Brique PI | Pertinence nexAgent | Avis / adaptation |
|---|---|---|
| Rétention intégrale (entrées brutes + entrée compaction + projection) | **Forte** — corrige la perte définitive actuelle (`MAX_MESSAGES=60`) | Adopter tel quel ; schéma neuf possible (**aucune rétro-compat requise**) |
| Mesure hybride (usage provider + `chars/4`) | **Forte** | Déjà actée à l'étape 0 ; forfait image ~1 200 tokens |
| Seuil 90 % réel + `keepRecentTokens` | **Forte**, mais **défauts PI inadaptés à 32k** | Sur 32k : 90 % = 28,8k ; garder 20k comme PI ne réduirait que ~25 %. **Tranché : `keepRecentTokens` = 20 % de la fenêtre** (≈ 6,5k sur 32k) → réduction attendue ~65–75 % ; **paramètre interne au module de compaction, jamais exposé à l'utilisateur** ; constante ajustable dans le module unique de valeurs de base (voir §4) |
| Déclenchement aussi **entre tours/après chaque lot d'outils** | **Forte, surtout Code** | Code = 64 tours d'outils (`max_history=0`) ; sans contrôle en cours de tour, un modèle 32k explose avant la fin. Vérifier avant chaque appel après les outils (comme PI dans `prepareNextTurn`) ; coupe à une frontière `assistant` (ses résultats d'outils restent accouplés) |
| Résumé structuré + fichiers cumulés + résumé itératif | **Forte** | Adopter le format ; adapter l'extraction aux outils nexAgent (`read_text_file`/`write_text_file`/`edit_text_file`, `validate_sandbox_node`) |
| Références images dans le résumé | **Forte** (mieux que PI) | PI ne référence pas les images ; nexAgent a `data/assets` → ajouter `asset`/label/étape au résumé |
| Images : pas de purge séparée, sortie au résumé | **Pertinente** | Les images restent tant que leur message est dans la projection ; le seuil 90 % (avec coût image ~1 200 tokens) déclenche la compaction qui les sort |
| Images hors-vision : placeholder plutôt que refus | **Pertinente** | Permet de basculer sur un modèle texte sans perdre la session ; garder le refus pour les **nouvelles** pièces jointes non-vision ; placeholder explicite `[image — asset <label>]` + avertissement UI ; retour automatique des images si on rebascule vision |
| Stockage images en base64 (PI) | **Non pertinente pour nous** | Garder les assets adressés par contenu (`data/assets`), déjà supérieur (partage, dédup, métadonnées) |
| Sorties d'outils tronquées à la source + fichier complet | **Forte** | Adopter le principe (marqueur + chemin) ; **adapter les limites à 32k** : 50 Ko ≈ 12,5k tokens = ~40 % de la fenêtre, trop gros ; viser ≤ 10–15 % de la fenêtre en inline (≈ 8–12k chars sur 32k) + fichier complet dans un dossier autorisé (hors blacklist) |
| Sérialisation résumé : résultats d'outils à 2 000 chars | **Forte** | Peu coûteux, évite que la requête de résumé déborde ; adopter |
| Paires `tool_calls`/`tool` jamais coupées | **Forte** | Indispensable ; la troncature actuelle par count ne le garantit pas |
| `context_edit` (omit/replace) | **Faible pour v1** | Utile surtout à la récupération d'overflow/extensions ; reporter |
| Résumé de branche (`/tree`) | **Sans objet** | nexAgent n'a pas d'arbre de branches |

Points de vigilance :

- **La requête de résumé doit tenir dans la fenêtre** : modèle courant, outils
  désactivés, sérialisation tronquée (2 000 chars/résultat), sortie bornée
  (~1–2k tokens ou ≤ 10–15 % de la fenêtre), résumé précédent inclus ; sinon
  risque d'overflow pendant la compaction → prévoir la tentative unique
  compaction+retry de PI.
- **Coût/latence** : la compaction est un appel LLM supplémentaire ; sur un
  modèle local 32k (Ollama/Basalt), prévoir un délai visible et un échec propre
  (pas de retry infini), la session restant utilisable sans compaction si elle
  échoue.
- **Code** : en plus de la compaction, le filet de sécurité déterministe
  (élagage/placeholder des vieux résultats d'outils) reste souhaitable en
  dernier recours si la compaction échoue ou si le provider est indisponible.
- **Prompt** : sessions courtes et sans outils ; bénéfice surtout pour les
  longs fils avec images et cohérence d'ensemble avec Code.
- **Fichiers tampons des sorties complètes** : à placer dans un dossier
  autorisé du sandbox/`data/nex_agent` et hors blacklist de lecture, avec
  nettoyage borné (taille/âge) et chemin relatif fourni au modèle.

## 4. Proposition

Orientation actée par l'utilisateur le 2026-12-30 : décomposer le sujet et
**commencer par l'observation seule**, sans aucune régulation automatique
(pas de coupe, pas de `num_ctx` forcé, pas de réglage du budget) : obtenir
provider par provider la taille du contexte envoyée à chaque tour et la
capacité déclarée du modèle qui tourne (architecture + limite autorisée par le
provider). Les décisions de régulation viendront après ces mesures.

**Étape 0 — Observabilité en lecture seule (premier pas acté)**
1. **Capturer par appel** (et non plus seulement le dernier) :
   - **estimation à posteriori** ancrée sur les résultats renvoyés par le
     provider **après la réponse complète** (`usage` / `prompt_eval_count`,
     prompt + completion, **CoT inclus**) ;
   - collecter/recalculer **chaque fois que c'est possible** : chaque étape
     d'un tour, chaque retour d'outil, chaque bloc de CoT, chaque appel
     provider ;
   - `estimated_prompt_tokens` en complément/ repli quand le provider ne
     fournit pas de chiffre (estimation locale `chars/4` + forfait image) ;
   - conserver chaque étape d'un tour puis persister en session et exposer
     dans `/poll` (évolution du contexte par rapport au maximum autorisé).
2. **Résoudre la capacité au démarrage du tour** (provider/modèle) :
   `architecture_context` quand sondable (`/api/show` Ollama, `/v1/models`),
   `provider_context` effectif (`num_ctx` Ollama via `parameters`, `n_ctx`/
   `max_context` Basalt/PolyStrata, `context_length` générique), avec la
   `source` (`probe`/`config`/`default`) ; **fenêtre inconnue → limite
   arbitraire fixée à 32 768 tokens** (toujours la même, source `default`,
   affichée comme telle : utilisateurs SpaghUI = matériel dimensionné pour la
   génération d'images et compétences informatiques de base ; 32k raisonnable
   en mémoire et utilisable pour coder même si c'est serré) ; **cette limite
   sera surchargeable depuis l'UI** quand l'utilisateur pourra la fixer
   lui-même, avec des propositions et plages de valeurs sensées **calculées à
   la volée** à partir des réglages du provider et des capacités du modèle
   (architecture max, `num_ctx` Ollama, `max-context`/`n_ctx` Basalt/
   PolyStrata, `context_length` générique).
3. **Affichage en lecture seule** : évolution du contexte par rapport au
   maximum autorisé (ex. « contexte : évalué 8 102 / 32 768 · estimé 8 240 »)
   et données disponibles dans la session pour analyse ; **on observe
   seulement, on ne décide de rien** (aucune coupe, aucun `num_ctx` forcé,
   aucun déclenchement).
4. **Tests sans GPU** : fixtures provider (usage présent/absent,
   `/api/show`, `/props`, `/v1/models`), multi-appels dans un même tour,
   **aucune compatibilité avec les sessions existantes requise** (repartir de
   zéro : les anciennes sessions peuvent être ignorées/supprimées).

Fichiers pressentis : `providers/contracts.py`, `providers/ollama_native.py`,
`providers/client.py`, `providers/adapters.py`, `providers/factory.py`,
`runtime.py`, `sessions.py`, UI `web/nex_agent/` (+ atelier code), tests
`custom_packs/tests/`.

**Cible retenue (orientation utilisateur 2026-12-30) : compaction façon PI**

L'approche du harness PI (§2.4) est retenue comme cible robuste : à la reprise
on conserve les informations essentielles (étapes, références images/fichiers,
décisions, prochaines étapes) et la réduction du contexte dépasse souvent
70–80 %. La régulation déterministe simple (élagage B) n'est plus le cœur de
cible ; elle peut rester un filet de sécurité résiduel.

1. **Déclenchement** :
   - **manuel** : commande UI dédiée type `/compact [instructions]` (consigne
     optionnelle pour orienter le résumé) ;
   - **automatique** : **seuil réel de 90 % de la fenêtre**
     (`contextTokens > 0.9 × contextWindow`), vérifié **avant chaque appel
     provider** (après chaque lot d'outils, pas seulement entre tours) ; le
     seuil fixe de PI (`reserveTokens = 16 384`) est écarté : il ne fait pas
     sens dans notre cas (il produit **50 %** sur une fenêtre 32k) ; fenêtre
     inconnue → base arbitraire 32 768 ;
   - **récupération d'overflow** : erreur de contexte provider ou `length`
     précoce → une tentative compaction + retry (sans retry si la compaction
     échoue/est annulée).
2. **Modèle de données et rétention** : conserver **toutes les entrées
   brutes** (aucune suppression comme `MAX_MESSAGES=60` aujourd'hui) ; la
   compaction **ajoute une entrée** `{summary, firstKeptEntryId, tokensBefore,
   usage, details {fichiers/images/étapes référencés}}` ; la projection envoyée
   au modèle = system + résumé + messages depuis `firstKeptEntryId`
   (**y compris les appels et résultats d'outils conservés**, comme chez PI ;
   décision §5 n° 5) ; compactions répétées repartent de la frontière
   précédente ; `tokensBefore` recalculé sur la projection réelle. **Aucune
   rétro-compatibilité requise** avec l'ancien format de session : schéma
   repensé proprement, anciennes conversations jetables (ignorées ou
   supprimées).
3. **Coupe** : uniquement aux frontières valides (`user`, `assistant`,
   messages custom) ; **jamais sur un résultat d'outil** (paires
   `tool_calls`/`tool` préservées) ; si un même tour/span user dépasse le
   budget conservé (`keepRecentTokens`), coupe à un message assistant → deux
   résumés fusionnés (history + préfixe du tour).
4. **Résumé structuré** : format PI (Goal, Constraints & Preferences,
   Progress Done/In Progress/Blocked, Key Decisions, Next Steps, Critical
   Context) + listes `<read-files>` / `<modified-files>` **cumulées** de
   compaction en compaction + références images/assets et étapes ;
   sérialisation linéaire `[User]/[Assistant]/[Assistant tool calls]/[Tool
   result]` ; `thinking` omis ; résultats d'outils tronqués à 2 000 chars dans
   le texte à résumer ; résumé précédent passé en contexte (itératif) ; sortie
   bornée pour tenir dans la fenêtre ; `usage` du résumé compté dans la session.
5. **Sorties d'outils à la source** (complément) : troncature avec marqueur
   explicite + **fichier complet sauvegardé** et chemin fourni, au lieu du
   24 k chars muet actuel ; limites adaptées à notre fenêtre (décision §5
   n° 14 : inline ≤ 10–15 % de la fenêtre, ≈ 8–12k chars sur 32k, pas les
   50 Ko de PI) ; les images référencées dans le résumé restent accessibles
   via `data/assets`.
6. **Observabilité** : s'appuie sur l'étape 0 (usage + estimation) et ajoute
   `tokensBefore` / `estimateTokensAfter` / réduction (%) pour mesurer l'effet
   des compactions ; fenêtre déclarable ou sondée comme prévu §2.3/2.4.
7. **Valeurs de base centralisées** : un **endroit unique** (module de
   constantes/paramètres de contexte partagé par le runtime, les providers,
   la compaction et l'UI via les payloads) porte les défauts ajustables pendant
   le dev : fenêtre inconnue 32 768, seuil 90 %, `keepRecentTokens` = 20 % de
   la fenêtre, forfait image, troncature des sorties d'outils (ratio fenêtre),
   troncature de sérialisation 2 000 chars, borne de sortie du résumé, etc.
   `keepRecentTokens` reste **interne au module de compaction, jamais exposé à
   l'utilisateur** ; les autres valeurs peuvent avoir des surcharges par
   provider/modèle ou utilisateur (UI) par-dessus ces défauts ; aucune valeur
   magique dispersée dans le code.
8. **Défauts laissés à l'implémentation (non bloquants)** : format détaillé
   des références images dans le résumé, accès éventuel à l'historique complet
   dans l'UI (hors périmètre v1 ; entrées brutes conservées côté stockage).

## 5. Décisions

Statut : **étude validée le 2026-12-30** (étape 0 = observabilité lecture
seule d'abord, sans rien décider ; cible retenue = compaction façon PI §2.4,
option C avec ses garde-fous ; aucune rétro-compatibilité de session requise).
Implémentation non commencée : elle fera l'objet d'un PRD (tickets atomiques)
avant tout code (gate C-003).

| # | Sujet | Proposition / défaut | À trancher | Par | Date |
|---|---|---|---|---|---|
| 0 | Séquencement | Étape 0 = observabilité lecture seule (taille contexte par appel + capacité) ; régulation ensuite | non — acté | utilisateur | 2026-12-30 |
| 0a | Capture par appel | Enregistrer les tokens provider + estimation pour chaque appel/étape d'un tour (pas seulement le dernier) | non — défaut | — | — |
| 0b | Capacité | `architecture_context` (si sondable) + `provider_context` effectif + `source` (`probe`/`config`/`default`) par provider/modèle | non — défaut | — | — |
| 0c | Estimation à posteriori | **Acté** : ancrée sur les résultats renvoyés par le provider après la réponse complète (prompt + completion, CoT inclus), collectée/recalculée à chaque fois que possible (retours d'outils, étapes de CoT) ; estimation locale `chars/4` en repli si absent | non — acté | utilisateur | 2026-12-30 |
| 0d | Affichage étape 0 | Évolution contexte / max autorisé en lecture seule ; **aucune décision, aucune coupe, aucun déclenchement** | non — acté | utilisateur | 2026-12-30 |
| 0e | Forfait image (repli local) | ~4 800 chars ≈ 1 200 tokens (réf. PI) | Non (défaut) | — | — |
| 1 | Périmètre cible (après étape 0) | **Compaction façon PI retenue** (§2.4) : entrées brutes conservées, résumé structuré, coupe aux tours, jamais toolResult | non — acté | utilisateur | 2026-12-30 |
| 2 | Fenêtre inconnue | **Acté : 32 768 tokens** (limite arbitraire unique, source `default` affichée) — 8 192 écarté (trop peu ; utilisateurs SpaghUI = matériel et compétences de base, 32k raisonnable en mémoire et exploitable pour coder) ; **surchargeable depuis l'UI** plus tard, avec propositions et plages sensées calculées à la volée (réglages provider + capacités modèle) | non — acté | utilisateur | 2026-12-30 |
| 3 | Images historiques | **Acté : suivre PI (§2.5)** : pas de purge séparée, l'image reste tant que son message est dans la projection active, sort du contexte au résumé (asset conservé dans `data/assets`, référence asset/label/étape ajoutée au résumé) ; hors-vision : placeholder + avertissement UI (voir n° 17) | non — acté | utilisateur | 2026-12-30 |
| 4 | Config fenêtre | Clé `capabilities.context_window` par provider et surcharge par modèle ; surcharge utilisateur depuis l'UI (propositions + plages de valeurs sensées calculées à la volée selon réglages provider et capacités modèle) | Non (défaut) | — | — |
| 5 | Tool events passés | **Défaut révisé (cohérence PI)** : dans la projection, les tool calls/résultats des messages **conservés** (depuis `firstKeptEntryId`) sont rejoués au modèle comme chez PI, paires préservées ; les plus anciens sont résumés (plus de « non réinjectés » systématique) | Non (défaut) | — | — |
| 6 | Élagage mémoire tour Code | Filet de sécurité résiduel seulement ; le cœur = compaction | Non (défaut) | — | — |
| 7 | Compaction par résumé | **Retenue comme cible** (n'est plus « hors v1 ») ; référence PI §2.4 | non | utilisateur | 2026-12-30 |
| 8 | UI (régulation) | Commande manuelle `/compact [instructions]` + indicateur usage/fenêtre + résultat de compaction (tokens avant/après, % gagné) + édition de la fenêtre de contexte (propositions/plages calculées à la volée) | Non (défaut) | — | — |
| 9 | Sessions existantes | **Acté : aucune rétro-compatibilité requise** — feuille blanche pour le format de session/historique ; anciennes conversations ignorées/supprimées | non — acté | utilisateur | 2026-12-30 |
| 10 | Seuil auto | **Acté : 90 % réel** (`0.9 × fenêtre`), pas de réserve fixe façon PI (16 384 écarté) ; fenêtre inconnue → base 32 768 | non — acté | utilisateur | 2026-12-30 |
| 11 | Format du résumé | Format PI (Goal/Constraints/Progress/Key Decisions/Next Steps/Critical Context + read/modified files) + références images/étapes | Non (défaut) | — | — |
| 12 | Rétention | Toutes les entrées brutes conservées ; compaction = entrée ajoutée + projection (`firstKeptEntryId`) | Non (défaut) | — | — |
| 13 | Récupération overflow | Une tentative compaction + retry après erreur de contexte ou `length` précoce | Non (défaut) | — | — |
| 14 | Sorties d'outils | Troncature à la source avec marqueur + fichier complet sauvegardé ; limite inline adaptée à 32k (≈ 8–12k chars, ≤ 10–15 % fenêtre) plutôt que 50 Ko de PI | Non (défaut) | — | — |
| 15 | Budget conservé (`keepRecentTokens`) | **Acté : 20 % de la fenêtre** (≈ 6,5k sur 32k) → réduction attendue ~65–75 % ; **interne au module de compaction, jamais exposé à l'utilisateur** ; constante ajustable dans le module unique de valeurs de base | non — acté | utilisateur | 2026-12-30 |
| 16 | Déclenchement en cours de tour | Vérifier avant chaque appel provider (après chaque lot d'outils), pas seulement entre tours ; coupe à une frontière `assistant` | Non (défaut) | — | — |
| 17 | Images hors-vision | **Acté : placeholder explicite `[image — asset <label>]` + avertissement UI** (pas de refus de session) ; refus conservé pour nouvelles pièces jointes non-vision ; retour automatique des images si on rebascule vision | non — acté | utilisateur | 2026-12-30 |
| 18 | Historique complet UI | Entrées brutes conservées côté stockage ; pas de vue détaillée en v1 (défaut) | Non (défaut) | — | — |

## 6. Implémentation et tests

Aucune implémentation : étude validée le 2026-12-30, aucun code, aucune branche,
aucun commit de code. L'implémentation débutera après cadrage et validation
d'un PRD (étape 0 puis compaction).

## 7. Suites possibles

- **Étape 0 (proposée en premier)** : PRD-023 court ou implémentation directe
  ciblée sur l'observabilité lecture seule (capture par appel, résolution
  capacité, évolution contexte/max, tests sans GPU) ; les mesures obtenues
  valideront les défauts numériques (forfait image, ratios, fenêtre 32 768) et
  guideront le réglage du PRD-024.
- **Puis PRD-024 — compaction façon PI** (cible retenue) : modèle de données
  (entrées brutes + entrée compaction + projection), déclenchement manuel
  (`/compact [instructions]`) et auto (seuil réel 90 %, `keepRecentTokens` =
  20 %), coupe aux frontières sans casser les paires tool, résumé structuré
  avec références fichiers/images/étapes, sorties d'outils tronquées avec
  fichier complet, récupération overflow, observabilité tokens avant/après et
  % de réduction, tests sans GPU.
- Anciennes sessions : jetables (aucune migration ; suppression/nettoyage à la
  bascule du nouveau format).
- Éventuelle fiche `brain/` de connaissance sur le pipeline de contexte une
  fois la cible validée (connaissance uniquement, décisions ici).
