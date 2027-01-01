# PRD-030 — `nexAgent` : outils web du Chat (Ollama/Tavily)

- Référence : PRD-030
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-01
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : 2027-01-01
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-030/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-01 ; exécution
> en **mode autonome** accordé explicitement le 2027-01-01 (enchaînement
> T01→T06, un commit par ticket, gates au vert par ticket, arrêt au dernier
> ticket et remise de la main pour tests IRL).

## 1. Contexte et objectif

Deuxième lot issu d'**ETUDE-006** (validée globalement le 2027-01-01,
`docs/etudes/ETUDE-006-nex-agent-ateliers-refonte/ETUDE.md`, §4.2/§5 point 14),
après **PRD-029** (socle d'ateliers + Chat v1, terminé et validé IRL le
2027-01-01). État vérifié :

- Chat v1 fonctionne (sessions, config, pièces jointes, notifications) et la
  boucle tool-calling est prouvée hors ligne par le PoC `poc_echo`
  (`tools/poc.py`, PRD-029 T06), avec dégradation propre `tools=false`.
- Les capacités d'atelier `web.search` et `web.fetch` existent dans le contrat
  déclaratif (`ateliers/base.py`) et l'UI, mais valent `False` partout.
- Aucun fournisseur d'outils web ni adaptateur réseau n'existe dans
  `tools/` ; le registre d'outils (`tools/registry.py`) accepte de nouveaux
  `ToolSpec` avec allowlist par atelier (Chat uniquement pour ces outils).
- Les secrets LLM sont déjà gérés par nom de variable d'environnement
  (`api_key_env` + `providers/env.py`), jamais stockés dans `settings.toml`,
  les sessions ou les logs ; aucun mécanisme équivalent n'existe pour des
  fournisseurs d'outils.

Objectif unique et vérifiable : permettre à l'atelier **Chat** d'utiliser
**`web_search`** et **`web_fetch`** via des fournisseurs configurés de type
Ollama/Tavily (endpoints + `api_key_env`, capacités `search`/`fetch`), avec
états/erreurs explicites, clés uniquement en variables d'environnement,
bornes réseau/taille/sécurité, tests offline mockés et recette IRL bornée —
**sans régression** de Chat/Prompt/Code ni modification du cœur SpaghUI.

## 2. Périmètre

### Inclus

1. **Config, catalogue et secrets des fournisseurs d'outils web (T01)**
   - Section `[web_tools]` dans **`data/nex_agent/settings.toml`** (même fichier
     et même override `NEX_AGENT_SETTINGS` que les providers LLM ; exemple
     commenté dans `settings.example.toml`) ; section distincte de
     `[providers]` et de `data/nex_agent/tools.toml` (blacklist de lecture).
     Le parseur providers ignore les autres sections : une section `[web_tools]`
     absente/invalide n'empêche pas le chat LLM et est signalée dans le statut
     web tools ; rechargement sur changement du fichier cohérent avec
     PRD-028.
   - Schéma : fournisseurs `kind = "ollama" | "tavily"`, `base_url`,
     `api_key_env`, `timeout_s`, `max_results`, capacités explicites
     `[web_tools.<id>.capabilities] search/fetch`, défauts globaux
     `default_search`/`default_fetch` ; validation fail-fast (clés inconnues,
     types, kind, base_url, capacités, défauts incohérents).
   - Secrets : uniquement le **nom** de variable (`api_key_env`) dans le TOML ;
     valeurs lues via le chargeur `.env`/environnement existant
     (`providers/env.py`, précédence inchangée) ; payload/statut n'expose que
     `key_present` (booléen), jamais la clé ; aucune clé dans sessions/logs.
   - Payload de statut en lecture seule via **route dédiée
     `GET /api/nex_agent/web_tools`** (isolée des providers LLM, rafraîchissable
     indépendamment) : fournisseurs, capacités, `key_present`, état
     (`ready`/`missing_key`/`invalid`/`unavailable`/`unconfigured`) et erreur
     éventuelle.
   - Interface `WebToolAdapter` + factory + registre par `kind` (extension
     future sans modifier le cœur) ; adapters réels en T03/T04.
2. **Outils `web_search` et `web_fetch` dans le registre runtime (T02)**
   - Deux `ToolSpec` non mutants (`web_search(query, max_results?)`,
     `web_fetch(url)`), résultats normalisés (titre/url/extrait pour search,
     contenu texte borné pour fetch) et tronqués par la machinerie existante
     (`tools/truncation.py`).
   - Résolution du fournisseur par capacité : `default_search`/`default_fetch`
     puis premier fournisseur déclaré supportant la capacité ; erreur explicite
     si la capacité demandée n'est pas supportée ou si aucun fournisseur n'est
     prêt.
   - Branchement Chat uniquement : les capacités `web.search`/`web.fetch` de
     Chat passent à `True` ; les outils ne sont exposés au modèle que si un
     fournisseur est disponible pour la capacité. Sinon : Chat fonctionne sans
     ces outils avec avertissement/notice non bloquant (même logique que
     `tools=false`). Prompt/Code restent à `False` et ne voient aucun de ces
     outils.
   - Budgets/limites : `max_results` borné (défaut ~5, plafond ~10), texte
     fetch borné (octets et caractères), timeout par requête borné, nombre
     d'appels par tour limité par la boucle existante (`max_tool_rounds`).
   - Sécurité `web_fetch` : schémas `http`/`https` uniquement, refus des
     identifiants dans l'URL, des adresses privées/loopback/link-local/métadonnées
     cloud et des redirections vers ces cibles ; contenu récupéré traité comme
     donnée non fiable (borné, pas d'exécution, pas d'injection dans le prompt
     hors résultat d'outil).
3. **Adaptateur Ollama (T03)**
   - Implémentation `kind = "ollama"` pour `search` et `fetch` avec endpoint(s)
     configurables via `base_url`/chemins ; vérifier en début de ticket le
     contrat réel (endpoint, paramètres, format de réponse, nécessité ou non
     d'une clé `OLLAMA_API_KEY`) et le consigner dans le ticket/README.
   - Gestion explicite : clé manquante/401, 403, 404, 429, 5xx, timeout,
     réponse invalide ; erreurs structurées, messages lisibles, aucun secret
     dans les erreurs/logs.
   - Tests offline avec serveur HTTP mocké/fetch injecté (aucun réseau réel) :
     requêtes formées, réponses normalisées, limites, erreurs, clé absente.
4. **Adaptateur Tavily (T04)**
   - Implémentation `kind = "tavily"` (`base_url` défaut `https://api.tavily.com`,
     clé requise via `api_key_env`, ex. `TAVILY_API_KEY`) : `search` et `fetch`
     (mapping sur les endpoints Tavily adaptés, ex. recherche + extraction) ;
     normalisation et bornes identiques.
   - Tests offline mockés (succès, 401/403, 429, 5xx, timeout, réponse
     invalide, clé absente) ; recette IRL bornée avec la clé fournie par
     l'utilisateur.
5. **UI Chat : disponibilité, états et notifications (T05)**
   - Afficher dans Chat un état synthétique des outils web (disponibles /
     non configurés / clé manquante / erreur) sans exposer de secret, via le
     slot `sidebar-extra` ou une zone discrète de l'atelier + notifications
     (toasts) pour les indisponibilités/erreurs ; statut lu depuis
     `GET /api/nex_agent/web_tools` (chargé en parallèle dans `refreshModal`,
     rafraîchi quand Chat est actif).
   - Pendant un tour : la ligne éphémère `tool_call: <nom>` existante couvre
     `web_search`/`web_fetch` ; pas de nouvelle carte de résultats en v1 (les
     résultats restent dans le contexte/audit).
   - Chat continue de fonctionner si aucun fournisseur n'est configuré
     (avertissement non bloquant) ; Prompt/Code inchangés.
6. **Documentation, tests, runtime et recette IRL (T06)**
   - `settings.example.toml`, README `nex_agent` (config, secrets, endpoints,
     états/erreurs, limites/sécurité, exemples), `CHANGELOG.md`, `STATUS.md`,
     PRD/tickets, `docs/prds/README.md`.
   - Gates complètes (`custom_packs/tests`, `spaghui_app/tests`,
     `node --check`, `check_install.py --mode cuda --require-cuda`, lint brain),
     recopie runtime `custom_packs/nex/` → `data/custom_nodes/nex/`.
   - Recette IRL bornée : serveurs mockés offline + tentative réelle Ollama et
     Tavily uniquement avec les endpoints/clés fournis par l'utilisateur, sans
     benchmark long ; consigner les preuves et limites.

### Exclus (hors périmètre)

- Toute modification du cœur SpaghUI (`spaghui_app/`, `nodes/`, `app.py`) ou des
  providers LLM existants ; nouvelle dépendance (stdlib uniquement).
- Outils web pour Prompt/Code (capacités restent `False`) ; UI d'édition des
  clés/secrets ou des endpoints dans la modale (config TOML/env en v1).
- Navigateur headless/scraping générique, exécution JS, téléchargement de
  médias, moteurs de recherche autres qu'Ollama/Tavily.
- Cartes/panneau de résultats web dans le fil (au-delà de la ligne éphémère
  outil) et citations cliquables enrichies (backlog).
- Stockage/cache persistant de résultats web, proxy sortant avancé, benchmark
  réseau long.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (+ tests `custom_packs/tests`) ; Python
  stdlib-only (`urllib`/client HTTP existant du pack), JS vanilla ; aucune
  dépendance ajoutée.
- **Aucune régression** : PoC `poc_echo`, `web_search`/`web_fetch` absents de
  Prompt/Code, dégradation `tools=false`, sessions/compaction/pièces jointes,
  coquille/gabarit Chat et parité UI legacy restent intacts.
- **Secrets** : jamais dans le TOML/sessions/logs/payload ; seule la présence
  (`key_present`) est exposée ; réutiliser le chargeur d'environnement existant
  (`NEX_AGENT_ENV_FILE`/`.env`/process).
- **Réseau borné** : timeouts, taille de réponse max, redirections contrôlées,
  refus des cibles privées/loopback/link-local, aucune sonde réseau au
  chargement de la config ou à l'ouverture de la modale ; tests unitaires
  strictement offline (fetch/HTTP injecté ou serveur local mocké).
- **Erreurs explicites** : catégories stables (`missing_key`, `unauthorized`,
  `rate_limited`, `timeout`, `http_error`, `invalid_response`,
  `unsupported_capability`, `unavailable`, `invalid_url`, `blocked_target`) et
  messages sans secret ; pas d'échec silencieux.
- **Gates** : commandes de `AGENTS.md` ; tests offline sans GPU ; IRL réseau
  borné et annoncé, uniquement avec config/clés utilisateur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Panneau/cartes de résultats web et citations cliquables | reporté | ligne outil éphémère en v1 |
| Cache persistant des recherches/fetch | reporté | à évaluer après usage |
| Autres fournisseurs (Brave, SearXNG, etc.) | reporté | via nouvel adaptateur `WebToolAdapter` |
| Outils web pour Prompt/Code | écarté | capacités false |
| Configuration UI des endpoints/clés | écarté | TOML + env en v1 |
| Contrôle par modèle ou par tour (toggle utilisateur) | reporté | sélection par capacités/provider en v1 |

## 5. Décisions et points ouverts

Base : ETUDE-006 validée (point 14 : configuration type providers, kinds
Ollama/Tavily, clés via `api_key_env`, PoC outil bidon déjà livré en PRD-029).
Les propositions ci-dessous restent à confirmer à la validation de ce PRD.

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Base de conception | tranché (utilisateur) | ETUDE-006 §4.2/§5 point 14 ; PRD-029 livré (socle Chat + PoC outil). | 2027-01-01 |
| 2 | Fichier de configuration | tranché (utilisateur) | Section `[web_tools]` dans `data/nex_agent/settings.toml` (même override `NEX_AGENT_SETTINGS`), exemple dans `settings.example.toml` ; section distincte de `[providers]` et de `tools.toml`. Validation/erreur isolée du chat LLM. | 2027-01-01 |
| 3 | Contrat fournisseurs/outils | proposition | `WebToolAdapter` + factory + registre par kind (`ollama`, `tavily`) ; capacités `search`/`fetch` explicites ; `base_url`, `api_key_env`, `timeout_s`, `max_results` ; défauts `default_search`/`default_fetch` avec fallback premier fournisseur compatible. | 2027-01-01 |
| 4 | Noms et exposition des outils | proposition | Outils neutres `web_search`/`web_fetch`, réservés à Chat (allowlist + capacités `web.search`/`web.fetch` à `True`) ; exposés au modèle seulement si un fournisseur prêt ; sinon Chat continue avec notice non bloquante ; Prompt/Code inchangés (`False`). | 2027-01-01 |
| 5 | Sécurité et bornes | proposition | `http`/`https` seulement, refus identifiants/privé/loopback/link-local/redirections internes, timeout, tailles max, `max_results` borné, résultat traité comme donnée non fiable, troncature existante. | 2027-01-01 |
| 6 | États et UI | tranché (utilisateur) | Route dédiée **`GET /api/nex_agent/web_tools`** (isolée des providers LLM, rafraîchissable indépendamment) ; état synthétique Chat + toasts d'erreur/indisponibilité ; pas de clé exposée ; pas de nouvelle carte de résultats. | 2027-01-01 |
| 7 | Secrets | tranché (ETUDE-006) | Uniquement `api_key_env` ; lecture via l'environnement/`.env` existant ; aucune clé dans TOML/sessions/logs/payload. | 2027-01-01 |
| 8 | Endpoints/clés Ollama | ouvert (à vérifier en T03) | Contrat exact Ollama web (`web_search`/`web_fetch`, base URL, nécessité d'une clé `OLLAMA_API_KEY`) à confirmer et consigner avant implémentation réelle ; endpoints configurables. | — |
| 9 | Endpoints Tavily | tranché (utilisateur) | `base_url` défaut `https://api.tavily.com`, clé requise via `api_key_env` (ex. `TAVILY_API_KEY`), endpoints search/extract configurables à confirmer au moment de T04. | 2027-01-01 |
| 10 | Validation et séquencement | tranché (utilisateur) | PRD-030 validé le 2027-01-01 (choix A route dédiée + settings.toml + propositions validées) ; exécution en **mode autonome** T01→T06, arrêt au dernier ticket et remise de la main pour tests IRL. | 2027-01-01 |

**Points bloquants avant exécution** : aucun (PRD validé). **Non bloquants** :
valeurs exactes des timeouts/limites, libellé UI de l'état des outils. **Non bloquants** : valeurs exactes des timeouts/limites,
libellé UI de l'état des outils, choix route dédiée vs section additive du
payload providers.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Configuration, catalogue, secrets et états des fournisseurs d'outils web](tickets/TICKET-01-config-catalogue-web-tools.md) | — | validé |
| T02 | [Outils `web_search`/`web_fetch` et exposition Chat sécurisée](tickets/TICKET-02-outils-web-search-fetch.md) | T01 | validé |
| T03 | [Adaptateur Ollama (search/fetch)](tickets/TICKET-03-adaptateur-ollama.md) | T01 | validé |
| T04 | [Adaptateur Tavily (search/fetch)](tickets/TICKET-04-adaptateur-tavily.md) | T01 | validé |
| T05 | [UI Chat : disponibilité, états et notifications des outils web](tickets/TICKET-05-ui-chat-web-tools.md) | T02, T03, T04 | validé |
| T06 | [Docs, tests, runtime et recette IRL bornée](tickets/TICKET-06-docs-tests-irl.md) | T01→T05 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-01).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01 `e042509`,
      T02 `653cad1`, T03 `c631b80`, T04 `aa1ce21`, T05 `ab879a0`, T06 `2c03684`).
- [x] Critères de réussite observés en réseau réel : `web_search`/`web_fetch`
      opérationnels avec Tavily (search ~0,7 s + fetch example.com ~0,3 s) et
      Ollama après clé valide (search ~0,9 s + fetch ~0,7 s ; contrat
      `/api/web_search`/`/api/web_fetch` Bearer confirmé via client officiel) ;
      Chat validé IRL (« fonctionne nickel »), clés uniquement en env,
      erreurs/états explicites, Prompt/Code sans outils web ni régression.
- [x] Non-régression prouvée : `custom_packs/tests` **448/448**,
      `spaghui_app/tests` **183/183**, `node --check` OK,
      `check_install.py --mode cuda --require-cuda` OK, lint brain 13 notes/0
      erreur.
- [x] Documentation mise à jour (`settings.example.toml`, README pack,
      `CHANGELOG.md`, `STATUS.md`, PRD/tickets).
- [x] Runtime recopié (`custom_packs/nex/` → `data/custom_nodes/nex/`) et
      recette bornée offline consignée en §7.
- [x] Tests IRL réseau/UI utilisateur et validation finale le 2027-01-01 ;
      merge amont/push/PR non effectués (accord explicite requis, C-003/C-010).

## 7. Validation et clôture

PRD validé le 2027-01-01 ; **T01→T06 livrés** en mode autonome : section
`[web_tools]` dans `settings.toml` + route dédiée
`GET /api/nex_agent/web_tools`, outils `web_search`/`web_fetch` sécurisés
réservés à Chat, adaptateurs Ollama/Tavily, UI Chat états/notifications,
docs/runtime.

### Gates (2027-01-01)

- `custom_packs/tests` : **448/448** OK.
- `spaghui_app/tests` : **183/183** OK.
- `node --check` : OK (tous les JS `nex_agent`, ateliers, shared).
- `scripts/check_install.py --mode cuda --require-cuda` : OK (CUDA 13.2,
  kernel INT8 ConvRot OK, 370 types).
- Lint brain : 13 notes, 0 erreur.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).

### Recette bornée (offline)

- Config/catalogue/secrets/états et route dédiée testés (y compris section
  absente/invalide isolée des providers LLM, rechargement sur changement de
  fichier, payload sans secret) ; sécurité URL (privé/loopback/link-local/
  identifiants/schémas refusés, DNS injecté) ; outils/registre Chat
  (`web_search`/`web_fetch` exposés seulement si prêt, dégradation non
  bloquante, Prompt/Code exclus) ; adaptateurs Ollama/Tavily avec `http_post`
  mocké ; client HTTP urllib contre serveur local 127.0.0.1 (JSON/auth,
  redirection refusée, 429) ; UI Chat statique (état `sidebar-extra`, toasts,
  `web_tool_warning`).
### Recette IRL (2027-01-01)

- Config locale : `[web_tools]` dans `data/nex_agent/settings.toml` (providers
  `ollama` + `tavily`, défauts `default_search = "tavily"` et
  `default_fetch = "tavily"`), clés dans `data/nex_agent/.env`
  (`OLLAMA_API_KEY`, `TAVILY_API_KEY`) ; noms uniquement exposés.
- **Tavily** : `search` OK (~0,7 s, 1 résultat normalisé) + `fetch`
  `https://example.com` OK (~0,3 s) ; via les outils `web_search`/`web_fetch`
  OK.
- **Ollama** : première clé en 401 (confirmé aussi via le client officiel
  `ollama`), clé mise à jour → `search` OK (~0,9 s, `orion4d/SpaghUI`) +
  `fetch` OK (~0,7 s) ; contrat `/api/web_search`/`/api/web_fetch` Bearer
  confirmé.
- Chat UI validé IRL : icône d'état web tools active/inactive, tooltip
  providers par outil, toasts, ligne `tool_call`, sidebar/sections/footer
  validés, message utilisateur optimiste validé.
- **PRD-030 terminé et validé IRL le 2027-01-01.** Push `origin` non effectué
  (accord explicite requis).
