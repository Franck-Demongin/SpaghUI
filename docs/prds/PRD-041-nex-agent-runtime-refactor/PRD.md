# PRD-041 — `nexAgent` runtime : décomposition de `AgentRuntime` et purge du code mort

- Référence : PRD-041
- Nature : `tech` (destination : `docs/prds/`) — évolution locale du fork
- État : auto-validé (super autonome — validation IRL finale en attente)
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (auto-validé en super autonome ; validation définitive après IRL et accord explicite)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-041/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

`custom_packs/nex/nex_agent/runtime.py` est devenu un **god object** :
**2 381 lignes**, 78 méthodes, une seule classe `AgentRuntime` qui porte des
responsabilités hétérogènes, tandis que des modules dédiés existent déjà
(`sessions.py`, `providers/*`, `tools/*`, `compaction.py`, `context*.py`,
`prompts.py`, `routes.py`).

Faits observés le 2027-01-02 :

- **Répartition réelle des responsabilités dans `AgentRuntime`** :
  1. *settings/providers/catalogue/payloads* (~L107-360) :
     `__init__`, signature de settings, cache catalogue, `factory`,
     `_supports_tools`, `providers_payload`, `web_tools_payload`,
     `_web_tool_context/statuses` ;
  2. *sessions/config* (~L307-515) : listing/pagination, new/get/edit/
     rename/reset/delete, `_validate_session_config`, `_find_entry` — délègue
     à `SessionStore` mais porte la validation métier ;
  3. *sandbox workspace* (~L515-660, 771-832) : `sandbox_root`,
     `_is_sandbox_path`, `list_sandbox_projects`, `_project_dir/web_dir`,
     `_tree_entries`, `sandbox_project_tree/read`, `sandbox_listing/read`,
     `validate_sandbox` — logique de fichiers/arborescence ;
  4. *outils + HITL* (~L660-770, 832-891, 1063-1265) : `_tools_for`,
     approbations (`_approval_pending`, `approve_turn`,
     `set_auto_approve_owned`, `_needs_approval`, `_request_approval`,
     `_tool_error_text`, `_execute_tool_call`, `_tool_message_result`,
     `_tool_target_path`) ;
  5. *moteur de tour* (~L892-1062, 1266-1980) : `start_turn` (171 lignes),
     `_run_turn` (**309 lignes** : boucle `for step` + `while True` +
     compaction seuil + overflow + tool loop + commit), `_consume_stream`,
     `_load_chat_history`, `_provider_summary_call`,
     `_make_compaction_caller`, `_run_compaction`, `compact_session`,
     `_overflow_compact`, `_restore_turn_display`, `_commit_turn`,
     `turn_state`, `stop_turn`, `_prune_turns`, `_ensure_ready_staged` ;
  6. *cycle de vie providers/ressources* (~L180-215, 2111-2381) :
     `_release_managed` (107 lignes), `release` (102),
     `cancel_active_turns` (62), `_has_active_turns` — alors que
     `providers/resources.py` porte déjà les primitives
     `unload_basalt_model`, `unload_polystrata_model`,
     `basalt_loaded_models`, etc. ;
  7. *prompts legacy* (~L2034-2110) : `repair_prompt` (69 lignes),
     `last_assistant`.
- **Signaux de spaghetti / conception fragile** :
  - `_run_turn` : 309 lignes, trois blocs quasi identiques de réinitialisation
    après compaction (`_load_chat_history` + reset `user_pending/user_text/
    images/last_provider_tokens/anchor_index`), flux de contrôle par
    `continue`/`break` dans des boucles imbriquées, couplage direct à des
    attributs internes de `chat`/`factory` (`getattr(factory, ...)`,
    `_token_for`) ;
  - dictionnaire `turn` ad hoc de très nombreux champs mutés de partout
    (statut, phases, segmente, contextes, approbation, cancel) sans contrat
    typé ;
  - verrou `threading.Lock` utilisé ponctuellement dans plusieurs méthodes
    (turns, touched_local, sessions) sans invariant central ;
  - `release()` : variable locale `runtime = factory.runtime(provider_id)`
    qui masque le nom du module/objet courant, logique de retry/busy
    imbriquée dans la méthode ;
  - messages/docstrings mêlant français et anglais dans un code par ailleurs
    anglais, chaînes user-facing françaises ;
  - **code mort vérifié** (2027-01-02, `grep` repo + tests) :
    - `runtime.py::_record_step` (15 lignes) : aucune référence ;
    - `runtime.py::_approval_pending` (4 lignes) : aucune référence ;
    - `routes.py::_request_atelier` : aucune référence ;
    - `images.py::asset_digest` : aucune référence ;
    - `providers/contracts.py::extract_message` : aucune référence ;
    - à revoir au T01 : `validate_attachments` (testé en unité seulement),
      `sessions.title_from_message` (testé), etc. — ne supprimer que si
      réellement sans usage ni contrat testé.
- **Fragilité des tests** : 3 fichiers de tests appellent des méthodes privées
  de `AgentRuntime` (`_run_turn`, `_consume_stream`, `_execute_tool_call`,
  `_release_managed`, `_tools_for`, `_request_approval`, `_run_compaction`…) ;
  `test_nex_agent_version.py` lit le texte source de `runtime.py`. Toute
  extraction doit les adapter (référence au nouveau module ou au contrat
  public) sans perdre leur intention.

**Objectif unique** : décomposer `AgentRuntime` en **collaborateurs cohérents**
(sandbox, état providers, outils/HITL, moteur de tour, cycle de vie providers,
prompts) tout en gardant `AgentRuntime` comme **façade publique stable** pour
`routes.py`, `process.py` et les tests, et supprimer le code mort — **sans
changement de comportement**.

## 2. Périmètre

### Inclus

1. **Purge du code mort vérifié (T01)** :
   - supprimer `_record_step`, `_approval_pending`, `_request_atelier`,
     `asset_digest`, `extract_message` et tout autre symbole confirmé sans
     usage (code + imports) ;
   - vérifier au préalable chaque candidat par `grep` repo + tests + accès
     dynamiques ;
   - consigner la liste des suppressions et des candidats conservés
     (contrat testé) dans le ticket.

2. **Extraction sandbox** : module `nex_agent/sandbox.py` (ou dans
   `tools/filesystem.py` si le couplage est plus naturel — à trancher au
   ticket) portant l'accès au workspace sandbox et au navigateur de projets
   (racines, listing, arborescence, lecture, validation) ; `AgentRuntime`
   délègue via façade (`self.sandbox`) ; `routes.py` inchangé.

3. **Extraction état/payloads providers** : module dédié
   (`providers/state.py` ou `providers/catalog_state.py`, proposition)
   portant le cache de settings/catalogue, la signature de rechargement, la
   construction de `providers_payload`/`web_tools_payload`, la résolution
   `_supports_tools`/contexte web tools ; le factory reste construit par
   `ProviderFactory` (`providers/factory.py`).

4. **Extraction outils & HITL** : module `tools/runner.py` (ou
   `tools/approvals.py` + runner) portant `_tools_for`, l'exécution des
   tool calls, les approbations (`approve_turn`,
   `set_auto_approve_owned`, `_request_approval`, `_needs_approval`,
   `_tool_error_text`, messages de résultat, ciblage de chemins) ; le moteur
   de tour appelle ce collaborateur via une petite interface.

5. **Extraction du moteur de tour** : module `turn_runner.py` (et
   `turn_state.py` si utile pour l'état/sérialisation/cycle des tours en
   mémoire) portant `start_turn`, `_run_turn` découpé en étapes nommées
   (préparation/contexte, compaction seuil, appel provider/stream,
   gestion overflow, boucle outils, commit/finalisation), `stop_turn`,
   `compact_session`, `_provider_summary_call`, `_load_chat_history`,
   `_overflow_compact`, `_commit_turn`, `turn_state`, `_prune_turns` ;
   objectif : plus aucune méthode > ~80-100 lignes, suppression des blocs de
   reset dupliqués par un helper commun.

6. **Extraction cycle de vie providers + prompts legacy** :
   - `providers/lifecycle.py` (proposition) portant `_release_managed`,
     le cœur de `release`, `cancel_active_turns` (les primitives d'I/O restent
     dans `providers/resources.py` ; `AgentRuntime.release()` devient une
     façade fine) ;
   - `repair_prompt` et `last_assistant` déplacés vers un module prompts
     (`prompt_repair.py` ou `prompts.py`/`prompt_store.py` selon
     dépendances) ; façade conservée si `routes.py` appelle
     `runtime.repair_prompt`.

7. **Façade + garde-fous + docs** :
   - `AgentRuntime` reste l'objet public utilisé par `routes.py`,
     `process.py` et `default_runtime()` ; ses méthodes publiques et leurs
     signatures/JSON de retour sont inchangés ;
   - dépendances injectées/composées explicitement (store, sandbox,
     collaborateurs) sans cycles d'import ;
   - cible **`runtime.py` ≤ ~700 lignes** (proposition) : état partagé,
     composition, façade ;
   - tests d'architecture/garde-fous : taille de `runtime.py`, interdiction
     d'imports circulaires (au moins vérification ciblée), absence de
     symboles morts listés ;
   - adapter les tests qui lisent `runtime.py` ou appellent des méthodes
     privées (3 fichiers + test version) vers le nouveau module ou la façade,
     sans perdre l'assertion ;
   - docs (README backend/nexAgent), `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, runtime recopié, gates complètes, validation IRL.

### Exclus (hors périmètre)

- Tout changement de comportement, de protocole HTTP, de format de session/
  fichier, de texte d'erreur user-facing ou de politique HITL/sandbox.
- Unification anglaise des messages/docstrings (backlog séparé).
- Refactoring des providers eux-mêmes (`adapters.py`, `factory.py`,
  `resources.py`) au-delà des déplacements nécessaires.
- Frontend/JS (`PRD-040`), design tokens (`PRD-039`).

## 3. Contraintes techniques

- Python 3.13, stdlib + dépendances existantes uniquement ; pas de nouvelle
  dépendance ; typage léger existant (`from __future__ import annotations`,
  `Any`) conservé sans exiger mypy.
- **API publique stable** : `AgentRuntime` et ses méthodes publiques
  (`start_turn`, `providers_payload`, `release`, `edit_user_message`,
  `compact_session`, `approve_turn`, sandbox, etc.) gardent noms, signatures
  et retours JSON ; `routes.py`/`process.py` ne doivent pas changer côté
  contrat.
- Extraction **incrémentale** : à chaque ticket, déplacer un bloc avec ses
  tests, garder la façade, puis supprimer le code déplacé du runtime ; ne pas
  laisser deux implémentations.
- Pas de cycle d'import entre `runtime.py` et les nouveaux modules :
  collaborateurs sans dépendance à `AgentRuntime` (recevoir les données ou un
  callback étroit) ; `runtime.py` les compose.
- Les tests actuels ne doivent pas être affaiblis ; ceux qui inspectent des
  méthodes privées/sources sont redirigés vers le module propriétaire, et la
  façade publique reste couverte par les tests existants.
- Gates de référence : `custom_packs/tests` **513/513** (avant PRD),
  `spaghui_app/tests` **183/183**, `node --check`, `scripts/check_install.py
  --mode cuda --require-cuda`, lint brain 13 notes / 0 erreur ; runtime
  recopié en fin de PRD.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Contrat TypedDict/dataclass pour `turn` (remplacer le dict ad hoc) | différé | Utile après décomposition ; risque de changement de forme JSON à évaluer séparément. |
| Refactoring interne de `providers/adapters.py` (1 456 lignes) | différé | Candidat PRD suivant si besoin, hors périmètre ici. |
| Unification English-first des messages/docstrings backend | différé | Déjà au BACKLOG (UI). |
| Supprimer la façade `AgentRuntime` et appeler directement les services | différé | La façade protège routes/tests et l'API de custom node ; non nécessaire. |
| Découper `providers/resources.py` (582 lignes) | différé | Les primitives y restent ; le cycle de vie orchestration part dans `lifecycle.py`. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | API publique | ouvert | **Proposition** : conserver `AgentRuntime` comme façade stable (routes/process/tests inchangés contractuellement), collaborateurs internes composés. | 2027-01-02 |
| 2 | Cible de taille `runtime.py` | ouvert | **Proposition** : ≤ ~700 lignes (état, composition, façade) contre 2 381 aujourd'hui ; seuil verrouillé par test. | 2027-01-02 |
| 3 | Découpage cible | ouvert | **Proposition** : `sandbox.py` ; `providers/state.py` ; `tools/runner.py` (outils+HITL) ; `turn_runner.py` (+ état tour) ; `providers/lifecycle.py` ; `prompt_repair.py` (ou `prompts.py`). Noms exacts à ajuster au T02-T06. | 2027-01-02 |
| 4 | `_run_turn` | ouvert | **Proposition** : le découper en étapes nommées (préparation, compaction seuil, appel/stream, overflow, outils, finalisation) et mutualiser les blocs de reset post-compaction ; objectif aucune méthode > ~80-100 lignes. | 2027-01-02 |
| 5 | Code mort | ouvert | **Proposition** : supprimer au T01 `_record_step`, `_approval_pending`, `routes._request_atelier`, `images.asset_digest`, `providers/contracts.extract_message` ; chaque autre candidat n'est supprimé qu'après vérification d'absence d'usage (repo + tests + dynamique). | 2027-01-02 |
| 6 | Tests source/privés | ouvert | **Proposition** : rediriger les tests des méthodes privées vers le module propriétaire (ou tester via la façade) ; mettre à jour le test lisant `runtime.py` (version) vers `version.py`/façade. | 2027-01-02 |
| 7 | Langue des chaînes | ouvert | **Proposition** : ne rien traduire dans ce PRD (parité des messages d'erreur/suivi) ; backlog séparé. | 2027-01-02 |
| 8 | Exécution | ouvert | **Proposition** : validation explicite puis T01→T06 (mode autonome si accordé), arrêt au dernier ticket et validation IRL. | 2027-01-02 |

**Points bloquants avant exécution** : validation du PRD et arbitrage des points
1 à 7 (propositions fournies).
**Non bloquants** : noms des modules, seuil exact de taille.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Purger le code mort vérifié du runtime et des modules voisins](tickets/TICKET-01-purge-code-mort.md) | — | validé (37cf85b) |
| T02 | [Extraire le workspace sandbox](tickets/TICKET-02-extraction-sandbox.md) | T01 | validé (aa31ea7) |
| T03 | [Extraire l'état providers/catalogue et les payloads](tickets/TICKET-03-extraction-provider-state.md) | T02 | validé (4864032) |
| T04 | [Extraire les outils et la gestion HITL](tickets/TICKET-04-extraction-outils-hitl.md) | T03 | validé (6a2588f) |
| T05 | [Extraire le moteur de tour et découper `_run_turn`](tickets/TICKET-05-extraction-moteur-tour.md) | T04 | validé (8b76ee6) |
| T06 | [Extraire le cycle de vie providers et prompts, finaliser la façade, docs/runtime/gates/IRL](tickets/TICKET-06-cycle-vie-facade-docs-irl.md) | T05 | validé (IRL finale en attente) |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères de réussite observés : `runtime.py` ≤ ~700 lignes façade,
      collaborateurs dédiés sans cycle d'import, `_run_turn` découpé, code
      mort supprimé, API publique inchangée, tests complets au vert, recette
      IRL non-régression.
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, README backend,
      `docs/prds/README.md`) ; runtime recopié.
- [ ] Merge vers la branche stable **après accord explicite** (main local
      uniquement, pas de push sans accord).

## 7. Validation et clôture

Implémentation livrée le 2027-01-02 en **super autonome** (T01→T06), PRD
**auto-validé** : `runtime.py` 2 381 → ~140 lignes (façade + 7 mixins),
`_run_turn` découpé en étapes (≤ 100 lignes) et `start_turn` en préparation/
construction, code mort supprimé, garde-fou
`test_nex_agent_runtime_structure.py`, tests adaptés sans perte de couverture,
docs/README/CHANGELOG/STATUS à jour, runtime recopié, gates complètes au vert.

**Validation IRL finale en attente** (passage en `validé définitif` après IRL
et accord explicite) : providers/inventaire/reload, release/switch
Basalt/Ollama, Chat/Code/Prompt, compaction, HITL, reprise de session et
mini-carte.

### Retour IRL (2027-01-02)

Tests utilisateur :
- **Chat** : toutes les fonctionnalités sauf compaction auto — **VERT** ;
- **Code** : usage intensif des tools (lecture/écriture/édition) — **VERT** ;
- **Prompt** : test minimaliste ; erreur isolée à l'ajout d'une image, acceptée
  (atelier à reconstruire) ;
- changement provider/modèle, sessions, sidebar : aucune régression constatée.

Reste : compaction auto (Chat) et accord explicite pour le passage en
`validé définitif`.
