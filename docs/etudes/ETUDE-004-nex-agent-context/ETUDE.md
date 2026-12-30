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
- État : brouillon
- Date : 2026-12-30
- Demandeur : utilisateur
- Validée par l'utilisateur le : —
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
  précédents, différences Prompt vs Code, rétro-compatibilité des sessions.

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
- **Rétro-compatibilité** : sessions JSON existantes (dont Code avec 158
  messages) doivent se charger sans perte de données ni crash ; tests
  `custom_packs/tests` sans GPU ; hook brain inchangé.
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

## 4. Proposition

Cible recommandée en **deux temps**, sans nouvelle dépendance :

**Temps 1 — Socle mesuré et garde-fou déterministe (cœur du PRD à venir)**
1. **Fenêtre de contexte déclarable** : ajouter une capacité/champ
   `context_window` (par provider et/ou par modèle dans `settings.toml`),
   validée par `providers/config.py`, exposée dans `ModelDescriptor` et les
   payloads catalogue ; prévoir une sonde quand le serveur l'expose
   (`/props`, config Basalt/PolyStrata) et un **défaut prudent** sinon.
2. **Estimateur de tokens local** (stdlib) : texte par caractères/mots selon
   role/outil + coût forfaitaire par image ; marge de sécurité ; jamais
   présenté comme un comptage exact.
3. **Budget de prompt avant chaque appel** (`ChatSession` ou helper dédié) :
   - conserver system prompt + fenêtre récente ;
   - élaguer dans l'ordre : (a) images des messages anciens (garder les plus
     récentes selon une politique à trancher), (b) résultats d'outils les plus
     volumineux/anciens du tour courant (résumé borné possible), (c) messages
     anciens user/assistant par paires, en préservant l'intégrité
     `tool_calls`/`tool` ;
   - les limites en nombre (`MAX_MESSAGES`, `MAX_TOOL_MESSAGES`) restent comme
     garde-fous de persistance ;
   - pour Ollama natif, transmettre `options.num_ctx` quand la fenêtre est
     connue/configurée (évite la troncature silencieuse).
4. **Observabilité** : exposer dans `/poll` et l'UI l'usage estimé/rempli
   (tokens prompt estimés vs fenêtre, ou `prompt_tokens` provider quand
   disponible) et signaler une troncature appliquée ; garder les stats
   existantes.
5. **Cohérence atelier** : documenter/appliquer la même politique de budget en
   Prompt et Code ; le cas Code garde l'historique complet **à l'intérieur d'un
   tour** mais borné par le budget tokens (et non plus seulement par le nombre
   de tours).

**Temps 2 — Confort (optionnel, PRD séparé si retenu)**
- Compaction/résumé des messages évincés (option C) ou archivage/épingle (E) ;
- réinjection optionnelle des tool events (D) ;
- migration/compactage des sessions existantes.

**Défauts proposés** (à confirmer en §5) :
- fenêtre inconnue → défaut prudent **8 192 tokens** (ou valeur configurée
  explicite) avec avertissement UI ;
- images : rejouer uniquement les **N dernières** images (proposition : 2 ou
  la dernière image user) ou les convertir en simple légende ; trancher ;
- tool events : **non rejoués** entre tours (état actuel conservé), bornés
  pendant le tour courant par le budget ;
- messages évincés : restent dans le JSON de session (aucune suppression
  supplémentaire en Temps 1) ; pas de suppression de la partie archivée.

## 5. Décisions

Statut : **aucune décision tranchée** — l'étude est en `brouillon` et attend
validation (§4-§5) avant tout PRD/implémentation.

| # | Sujet | Proposition / défaut | À trancher | Par | Date |
|---|---|---|---|---|---|
| 1 | Périmètre cible | Temps 1 (A+B) d'abord, Temps 2 (C/E/D) plus tard | Oui (bloquant) | — | — |
| 2 | Fenêtre inconnue | Défaut prudent 8 192 tokens + avertissement | Oui (bloquant) | — | — |
| 3 | Images historiques | Ne rejouer que les N dernières (ou supprimer du contexte au-delà) | Oui (bloquant) | — | — |
| 4 | Config fenêtre | Clé `capabilities.context_window` par provider et surcharge par modèle | Non (défaut) | — | — |
| 5 | Tool events passés | Non réinjectés entre tours (comportement actuel conservé) | Arbitrage | — | — |
| 6 | Élagage mémoire tour Code | Budget tokens avant chaque appel, paires tool préservées | Non (défaut) | — | — |
| 7 | Compaction par résumé | Hors v1 ; PRD ultérieur | Oui (si Temps 2) | — | — |
| 8 | UI | Indicateur usage/fenêtre + signal troncature | Non (défaut) | — | — |
| 9 | Sessions existantes | Chargement inchangé, pas de migration en Temps 1 | Non (défaut) | — | — |

## 6. Implémentation et tests

Aucune implémentation (gate C-003 : étude en `brouillon`). Aucun code, aucune
branche, aucun commit de code.

## 7. Suites possibles

- Après validation §4-§5 : lancement d'un **PRD-023** `nexAgent` : gestion du
  contexte (Temps 1), avec tickets atomiques et tests sans GPU (estimateur,
  élagage, intégrité tool_calls, config fenêtre, payload Ollama `num_ctx`,
  UI/stats, non-régression sessions existantes).
- Temps 2 (compaction/résumé, archivage/épingle, réinjection tool events) à
  cadrer séparément selon les retours IRL.
- Éventuelle fiche `brain/` de connaissance sur le pipeline de contexte une
  fois la cible validée (connaissance uniquement, décisions ici).
