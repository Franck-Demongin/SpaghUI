# PRD-046 — `nexAgent` : métadonnées des modèles dans le sélecteur providers/models

- Référence : PRD-046
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — implémentation terminée, validation IRL en attente
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-046/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02
> (propositions validées, mode « super autonome » accordé pour l'exécution
> des tickets).

## 1. Contexte et objectif

Le menu deux colonnes providers/models (`web/nex_agent/selection-bar.js`) et
l'inventaire `/api/nex_agent/providers` existent depuis PRD-027/PRD-028/PRD-032,
mais les modèles Ollama, PolyStrata et OpenCode/`opencode-go` n'affichent
**aucune métadonnée** sous leur nom :

- `selection-bar.js::modelMetaText()` n'affiche que `ctx <context>` (issu de
  `capabilities.context_window ?? model.context_window`), puis **un seul** champ
  via `formatSize()` qui choisit par priorité `size_bytes/size`, sinon
  `parameters/parameter_count`, sinon `quantization/quant` ; les champs
  disponibles ne sont donc jamais composés ensemble.
- `ModelDescriptor.as_dict()` (`providers/adapters.py`) n'expose ni
  `size_bytes`, ni `parameters`, ni `quantization` ; aucun adaptateur ne les
  remplit.
- **Ollama** : `/api/tags` renvoie déjà `size`, `details.parameter_size`,
  `details.quantization_level`, `details.context_length` et `capabilities`
  (observé localement sur `flint-1.1:latest`), et `/api/show` expose
  `details`, `model_info.*.context_length` et `parameters` ; `list_models()`
  ne lit que `capabilities` et ignore ces champs (le `context_window` configuré
  reste prioritaire, cf. PRD-023).
- **PolyStrata** : `strata.py models list --installed --output json` expose
  `context_tokens`, `source_config`, `name`/`id` ; le profil JSON pointé par
  `source_config` expose `display_name`, `model_name`, `args` (`--model`,
  `--max-context`) et `vision`. `list_models()` ignore `context_tokens` et le
  profil (hors sonde vision), donc ni contexte ni libellé.
- **OpenCode/`opencode-go`** : la console (`OPENCODE_CONSOLE_MODELS_URL`)
  renvoie aujourd'hui `opencode.models` avec `limit.context` (ex. 200000,
  1048576) et `capabilities` ; `_opencode_console_key()` cherche
  `opencode-go` dès que `base_url` contient `/go/`, ne trouve rien et retombe
  sur `/v1/models`. Les entrées de l'endpoint d'inférence Go contiennent aussi
  `limit.context`, `capabilities` et `modalities`, mais le parseur de fallback
  simple (`simple_id` + `resolve_capabilities`) les ignore ; le `label`/`name`
  et le contexte ne remontent pas.

**Objectif unique** : enrichir le contrat de descripteur et les adaptateurs
Ollama/PolyStrata/OpenCode pour exposer les métadonnées réellement fournies par
ces providers, puis les afficher ensemble et lisiblement dans chaque ligne de
modèle du menu providers/models, sans régression des capacités, de l'inventaire
ou du menu.

### Mesure du gap

| Provider | Source réelle | Ce qui remonte aujourd'hui | Cible PRD-046 |
|---|---|---|---|
| Ollama | `/api/tags` (`size`, `details.*`, `details.context_length`) + `/api/show` en repli | `id`, capabilities/thinking/vision, label=id ; contexte config seul | `context_window` sondé (config prioritaire), `size_bytes`, `parameters`, `quantization` ; `ctx`, params, quant, taille affichés |
| PolyStrata | `strata models list --output json` (`context_tokens`, `source_config`) + profil JSON (`display_name`, `model_name`, `args`) | `id`, capabilities/vision/thinking ; aucun label/contexte | `context_window` (`context_tokens`, config prioritaire), `label` (`display_name`/`model_name`) ; métadonnées structurées uniquement |
| OpenCode / `opencode-go` | Console `opencode.models` (`limit.context`, `capabilities`, `modalities`, `name`) et éventuel `/v1/models` de repli (`limit.context`, `capabilities`, `modalities`, `name`) | `id`, `name` (fallback simple uniquement), caps génériques ; pas de contexte | clé console `opencode-go`→`opencode` + parseur unifié console/fallback : `label`/`name`, `context_window` (`limit.context`), capabilities/vision/thinking, config prioritaire |

## 2. Périmètre

### Inclus

1. **Contrat de descripteur et adaptateurs (T01)**
   - Étendre `ModelDescriptor` avec des champs optionnels additifs
     `size_bytes`, `parameters`, `quantization` (et exposer dans `as_dict()`
     sans retirer ni renommer les champs existants ; `capabilities.context_window`
     reste le porteur du contexte).
   - **Ollama** : dans `list_models()`, lire les métadonnées de `/api/tags`
     (`size` → `size_bytes`, `details.parameter_size` → `parameters`,
     `details.quantization_level` → `quantization`, `details.context_length`
     → `context_window` si la config ne le fixe pas) ; en repli borné et
     uniquement si des champs manquent, interroger `/api/show` (même budget
     que les sondes existantes, pas de N+1 systématique) pour
     `model_info.*.context_length`, `details.parameter_size`/quantization ;
     ne jamais casser l'inventaire si une sonde échoue.
   - **PolyStrata** : dans `list_models()` avec `spec.directory`, lire
     `context_tokens` → `context_window` (config prioritaire), résoudre le
     `source_config` (lecture best-effort, déjà utilisée pour la vision) pour
     `display_name`/`model_name` → `label` et `args --max-context` en repli du
     contexte ; ne pas inventer `parameters`/`quantization`/`size_bytes` à
     partir du nom de fichier (données non structurées → absentes).
   - **OpenCode/`opencode-go`** : résoudre la clé console
     `opencode-go` → `opencode` si la première est absente ; parser
     `limit.context` dans `_opencode_entry()` et dans le chemin
     `/v1/models` (caps, vision, thinking, `name`/`label`, contexte) ; garder
     `probe_context()`/`probe_thinking()`/`probe_vision()` cohérents
     (`limit.context` déjà géré par `parse_models_entry_context`).
   - Priorité de configuration conservée : `capabilities.context_window`
     explicite (provider ou modèle) gagne toujours sur la sonde ; aucune
     régression des filtres d'éligibilité (`completion`+`tools` pour Ollama,
     tools/température/vision/thinking pour OpenCode, `component_status` pour
     PolyStrata).
   - Tests backend ciblés : fixtures `/api/tags` Ollama (taille/params/quant/
     contexte + config prioritaire + échec `/api/show`), fixture PolyStrata
     (`context_tokens`, profil avec `display_name`/`--max-context`, profil
     absent), fixtures OpenCode console (`opencode` fallback, `limit.context`,
     `capabilities`) et `/v1/models` Go, `as_dict()` additif, payload
     `/api/nex_agent/providers` ; non-régression providers/capacités/contexte/
     routes/cache.

2. **Affichage des métadonnées dans le menu (T02)**
   - Dans `selection-bar.js`, remplacer `formatSize()` (choix exclusif) par une
     composition déterministe de **tous** les champs disponibles :
     `ctx <contexte>`, puis `parameters` (s'il existe), `quantization`, puis
     taille (`size_bytes` formaté GB/MB) ; ordre proposé à valider (voir §5),
     séparateur ` · `, champs absents omis sans laisser de séparateur.
   - Les noms restent `id — label` (label déjà géré) ; erreurs/état
     (`failed/loading/...`) restent en fin de ligne comme aujourd'hui ; titres
     accessibles inchangés ; support des deux noms de champs historiques
     (`size_bytes`/`size`, `parameters`/`parameter_count`,
     `quantization`/`quant`) conservé pour compatibilité des payloads.
   - Tests headless du menu (`nex_agent_selection_bar_check.mjs`) : modèle
     complet affiche `ctx 262k`, paramètres, quantification et taille ; modèle
     partiel (PolyStrata/OpenCode) affiche `ctx` et omet proprement le reste ;
     modèle sans métadonnées n'affiche pas de ligne vide ; géométrie/colonnes/
     clic/capacités inchangés.

3. **Documentation, runtime, version, gates complètes et IRL (T03)**
   - Docs : README `nex_agent`/pack (contrat descripteur + sources par
     provider + affichage), `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`,
     PRD/tickets ; note de version pack-local.
   - Version `nexAgent` **0.4.0** (MINOR proposé : champs API additifs et
     métadonnées exploitables) ; runtime recopié
     `custom_packs/nex/` → `data/custom_nodes/nex/` (`diff -rq -x '__pycache__'`
     vide).
   - **Batterie complète de clôture** (`docs/prds/README.md`), recette IRL menu
     providers/models sur Ollama, PolyStrata et OpenCode Go (métadonnées,
     contexte, libellé, absence de régression de sélection/thinking) ; aucun
     push.

### Exclus (hors périmètre)

- **PRD-047** : barre de recherche mutualisée, loupe/recherche dans la colonne
  Modeles, agrandissement des headers du menu (traités séparément pour garder
  ce PRD centré sur les données/adaptateurs et l'affichage des métadonnées).
- Refonte de l'inventaire Basalt/OpenAI-compatible au-delà de la
  non-régression ; nouveaux endpoints/probes réseau lourds, téléchargement de
  poids, chargement de modèles, benchmark.
- Invention de `parameters`/`quantization`/`size_bytes` par parsing heuristique
  des noms de fichiers lorsqu'aucun champ structuré n'existe (PolyStrata,
  OpenCode).
- Changement du schéma de session, du contrat `/poll`/`/chat`, de la logique
  thinking/vision/éligibilité ou de la sélection provider/model.

## 3. Contraintes techniques

- Python 3.13 / stdlib uniquement côté providers (`urllib`, `json`,
  `pathlib`) ; aucune nouvelle dépendance ; sondes réseau bornées et
  best-effort (timeouts courts, cache inventaire TTL 30 s existant).
- Frontend JS vanilla sans build ; `nex-ui.css` + `tokens.css` uniquement
  (`--nex-*`), aucun littéral couleur ; `selection-bar.js` reste sans
  connaissance de session ni secrets.
- Contrat API additif : les champs historiques de `/api/nex_agent/providers`
  restent présents ; `capabilities.context_window` config prioritaire ;
  aucune régression Prompt/Code/Chat ni des ateliers.
- Stratégie de gates : set ciblé par ticket (commandes exactes dans chaque
  ticket) ; batterie complète au ticket T03 et sur changement de contrat
  partagé — voir `docs/prds/README.md`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Afficher la famille/architecture (`family`/`arch`), le format GGUF ou la licence | reporté | Champs non nécessaires pour le besoin immédiat ; à ajouter plus tard si le menu gagne de la place |
| Taille PolyStrata calculée en sommant les fichiers GGUF du profil | reporté | Coût I/O et ambiguïté multi-shards/quant ; hors périmètre métadonnées structurées |
| Métadonnées pour `openai-chat`/Basalt au-delà de l'existant | reporté | Basalt a déjà contexte/alias/provenance ; à traiter si un fournisseur expose des champs utiles |
| Recherche/filtre des modèles et header plus large | PRD-047 | Décomposition demandée : ergonomie UI séparée |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Décomposition | validé (utilisateur, 2027-01-02) | Deux PRD : PRD-046 données/métadonnées (adaptateurs + affichage) et PRD-047 ergonomie du menu (header + recherche mutualisée) | 2027-01-02 |
| 2 | Champs du descripteur | validé (utilisateur, 2027-01-02) | Ajouter `size_bytes`, `parameters`, `quantization` optionnels à `ModelDescriptor.as_dict()` (additif) ; le contexte reste dans `capabilities.context_window` | 2027-01-02 |
| 3 | Ordre d'affichage | validé (utilisateur, 2027-01-02) | `ctx <n> · <parameters> · <quantization> · <taille>` (champs absents omis), erreur/état en fin ; `parameters` vient de `details.parameter_size` Ollama (chaîne telle quelle, ex. `39.8B`) | 2027-01-02 |
| 4 | Sources Ollama | validé (utilisateur, 2027-01-02) | `/api/tags` d'abord (size/details/context_length) ; `/api/show` en repli uniquement si champ manquant, timeout court, erreur ignorée | 2027-01-02 |
| 5 | Sources PolyStrata | validé (utilisateur, 2027-01-02) | `context_tokens` + `source_config` JSON (`display_name`/`model_name`, `--max-context` repli) ; pas d'inférence params/quant/taille depuis le nom | 2027-01-02 |
| 6 | Sources OpenCode | validé (utilisateur, 2027-01-02) | Console `opencode-go`→`opencode` + parseur unifié console/`/v1/models` (`limit.context`, `name`, caps/modalities) ; `limit.context` → contexte (config prioritaire) | 2027-01-02 |
| 7 | Version / ordre | validé (utilisateur, 2027-01-02) | PRD-046 livré avant PRD-047 ; `nexAgent` **0.4.0** (MINOR) à la clôture de PRD-046 ; aucun push | 2027-01-02 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Adaptateurs : exposer les métadonnées Ollama/PolyStrata/OpenCode](tickets/TICKET-01-adaptateurs-metadonnees.md) | — | validé |
| T02 | [Menu : composer et afficher toutes les métadonnées disponibles](tickets/TICKET-02-affichage-metadonnees-menu.md) | T01 | validé |
| T03 | [Documentation, runtime, version 0.4.0, gates complètes et IRL](tickets/TICKET-03-docs-runtime-gates-irl.md) | T01, T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (2027-01-02).
- [ ] Tous les tickets validés (gate ciblée au vert, commit référencé).
- [ ] Batterie complète exécutée au ticket de finalisation (preuves consignées).
- [ ] Critères de réussite observés : métadonnées Ollama/PolyStrata/OpenCode
      visibles dans le menu (IRL), aucun champ vide/séparateur orphelin,
      non-régression sélection/capacités/contexte.
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs,
      `docs/prds/README.md`).
- [ ] Merge vers la branche stable après accord explicite (si applicable).

## 7. Validation et clôture

Implémentation exécutée le 2027-01-02 (T01 `2702dc8`, T02 `2b8fcf8`, T03 à ce
commit) :

- **T01 — adaptateurs** : `ModelDescriptor` enrichi (`size_bytes`,
  `parameters`, `quantization`, additifs dans `as_dict`) ; Ollama tags/show,
  PolyStrata `context_tokens`+profil, OpenCode console/fallback `limit.context`
  et clé `opencode-go`→`opencode` ; priorité config contexte et filtres
  d'éligibilité conservés ; `test_nex_agent_model_metadata.py` +
  `test_nex_agent_inventory_cache.py` ajusté.
- **T02 — menu** : `selection-bar.js` compose
  `ctx · parameters · quantization · taille` puis erreur/état, champs absents
  omis ; check headless étendu (complet/partiel/échec) ; tests sélection et
  design tokens au vert.
- **T03 — docs/runtime/gates** : READMEs/CHANGELOG/PRD/`STATUS.md` à jour ;
  `nexAgent` **0.4.0** ; runtime recopié (`diff -rq -x '__pycache__'` vide) ;
  batterie complète exécutée ci-dessous.

Preuves gates complètes T03 : `custom_packs/tests` **549/549**, `spaghui_app/tests`
**183/183**, `node --check` pack + `.mjs` OK, `scripts/check_install.py --mode
cuda --require-cuda` OK, lint brain 13 notes / 0 erreur,
`scripts/check_status.py` OK.

Ajustement IRL 2027-01-02 (avant clôture) : l'état par défaut `unknown`
n'apparaît plus dans la ligne de métadonnées (`ctx · params · quant · taille`
uniquement, puis erreurs/états significatifs) ; assertion headless ajoutée.

Validation IRL utilisateur du menu (Ollama/PolyStrata/OpenCode Go) :
**en attente** avant clôture définitive. Aucun push effectué.
