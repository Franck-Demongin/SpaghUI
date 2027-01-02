# BACKLOG — Initiatives anonymes

> Vivier d'initiatives qui pourraient devenir un PRD **ou une étude**.
> **La numérotation `PRD-NNN` est attribuée au lancement, jamais à l'idéation.**
> `STATUS.md` reste le point de reprise unique ; ce fichier n'est pas un état.

## Format d'une entrée

```markdown
### <Titre> — <nature> — <date d'ajout>

2 à 3 lignes : quoi, pourquoi, contexte (décisions déjà tranchées, dépendances).
Suite suggérée : PRD direct | étude préalable.
```

Natures : `feat` | `process` | `tech` | `docs`.

## Procédure de lancement

> **Accord explicite requis (C-003)** : une initiative (PRD ou étude) ne se lance
> qu'avec l'accord explicite de l'utilisateur sur un cadrage proposé. L'agent
> propose le cadrage, puis s'arrête et attend.

1. Nature `process` → `docs/process/PRD-NNN-<slug>/` ; `feat`/`tech`/`docs` →
   `docs/prds/PRD-NNN-<slug>/`. Prochain `PRD-NNN` libre = max des dossiers
   `docs/prds/` et `docs/process/` + 1, jamais réutilisé. Pour une étude :
   `docs/etudes/README.md` (compteur `ETUDE-NNN` propre).
2. Créer le dossier depuis `docs/templates/` (PRD + tickets atomiques).
3. Retirer l'entrée et l'inscrire dans le journal ci-dessous.
4. Mettre `STATUS.md` à jour.

## Journal des lancements

| Date | Réf | Titre | Destination |
|---|---|---|---|
| 2026-12-23 | PRD-001 | Finitions UI minimales (labels de champs, hygiène des contrôles) | `docs/prds/PRD-001-ui-minimal-polish/` (demande directe) |
| 2026-12-23 | PRD-002 | PoC custom node « Hello Image Info » | `docs/prds/PRD-002-hello-image-info/` (demande directe, local fork sans PR amont) |
| 2026-12-27 | direct | Output `nexAgent` FIBO 2.0 / VGL + schéma JSON | `custom_packs/nex/nex_agent/prompts/` (demande directe) |
| 2026-12-28 | ETUDE-002 | Sélecteur visuel des images du workflow (galerie vignettes entrées + previews) | `docs/etudes/ETUDE-002-workflow-image-gallery/` (demande directe) |
| 2026-12-28 | PRD-015 | `nexLoader` : galerie d'images du workflow (modale, entrées + previews) | `docs/prds/PRD-015-nex-loader-image-gallery/` (issu ETUDE-002) |
| 2026-12-28 | ETUDE-003 | Diffusion de nos custom nodes (SpaghUI-Registry, dépôt public, release, compatibilité) | `docs/etudes/ETUDE-003-custom-nodes-distribution/` (demande directe) |
| 2026-12-29 | PRD-017 | `nexAgent` : socle d'ateliers et outillage (v1) | `docs/prds/PRD-017-nex-agent-ateliers/` (demande directe) |
| 2026-12-29 | PRD-018 | `nexAgent` : rendu Markdown incrémental des réponses | `docs/prds/PRD-018-nex-agent-markdown/` (demande directe) |
| 2026-12-29 | PRD-019 | `nexAgent` : affichage compact du Thinking et des tool calls | `docs/prds/PRD-019-nex-agent-chat-compact/` (demande directe) |
| 2026-12-29 | PRD-020 | `nexAgent` : auto-scroll intelligent et badge dernier message | `docs/prds/PRD-020-nex-agent-autoscroll/` (demande directe) |
| 2026-12-29 | PRD-021 | `nexAgent` : segments ordonnés thinking / réponses par étape | `docs/prds/PRD-021-nex-agent-segments/` (demande directe) |
| 2026-12-29 | PRD-022 | `nexAgent` : badge HITL permanent et switch de session | `docs/prds/PRD-022-nex-agent-hitl-badge-switch/` (demande directe) |
| 2026-12-30 | ETUDE-004 | `nexAgent` : gestion du contexte (fenêtre, troncature, mémoire) | `docs/etudes/ETUDE-004-nex-agent-context/` (demande directe) |
| 2026-12-30 | PRD-023 | `nexAgent` : observabilité du contexte (étape 0, lecture seule) | `docs/prds/PRD-023-nex-agent-context-observability/` (issu ETUDE-004) |
| 2026-12-30 | direct | `nexAgent` Prompt : rendu JSON seulement pour une vraie réponse JSON (profils JSON) | `custom_packs/nex/web/shared/markdown.js` (correctif local + tests Node) |
| 2026-12-30 | direct | `nexAgent` : JSON structuré invalide/vide bloquant à la validation (profil VGL non strict) | `custom_packs/nex/nex_agent/prompts.py` (correctif local + tests) |
| 2026-12-30 | PRD-024 | `nexAgent` : compaction du contexte façon PI | `docs/prds/PRD-024-nex-agent-compaction/` (issu ETUDE-004, après PRD-023) |
| 2026-12-30 | PRD-025 | `nexAgent` : récupération des ressources référencées après compaction | `docs/prds/PRD-025-nex-agent-compaction-resources/` (suite PRD-024) |
| 2026-12-30 | PRD-026 | `nexAgent` : propriété des sessions par atelier et configuration unique | `docs/prds/PRD-026-nex-agent-session-ownership/` (correctif de conception, demande directe) |
| 2026-12-31 | ETUDE-005 | `nexAgent` : architecture providers, inventaire et cycle de vie des modèles | `docs/etudes/ETUDE-005-nex-agent-provider-architecture/` (demande directe, audit incident Basalt v0.12) |
| 2026-12-31 | PRD-027 | `nexAgent` : socle providers, inventaire et capacités par modèle | `docs/prds/PRD-027-nex-agent-provider-inventory/` (issu ETUDE-005, lot 1) |
| 2026-12-31 | PRD-028 | `nexAgent` : cycle de vie serveur, ressources et UI providers | `docs/prds/PRD-028-nex-agent-provider-lifecycle/` (issu ETUDE-005, lot 2) |
| 2027-01-01 | ETUDE-006 | `nexAgent` : refonte des ateliers, socle commun et atelier Chat | `docs/etudes/ETUDE-006-nex-agent-ateliers-refonte/` (demande directe) |
| 2027-01-01 | PRD-029 | `nexAgent` : socle d'ateliers partagé et atelier Chat v1 | `docs/prds/PRD-029-nex-agent-ateliers-socle-chat/` (issu ETUDE-006, lot 1) |
| 2027-01-01 | PRD-030 | `nexAgent` : outils web du Chat (Ollama/Tavily) | `docs/prds/PRD-030-nex-agent-web-tools/` (issu ETUDE-006, lot 2) |
| 2027-01-01 | PRD-031 | `nexAgent` Chat : finaliser la section Sessions et l'historique | `docs/prds/PRD-031-nex-agent-chat-sessions-ui/` (demande directe, UI post-PRD-029/030, révisé) |
| 2027-01-01 | PRD-032 | `nexAgent` UI : providers/modèles, réglages et zones d'information | `docs/prds/PRD-032-nex-agent-ui-providers-zones/` (demande directe, UI post-PRD-029/030) |
| 2027-01-01 | PRD-033 | `nexAgent` Chat : recherche et pagination des sessions | `docs/prds/PRD-033-nex-agent-chat-sessions-search/` (issu du BACKLOG, propositions validées, plafond 50 conservé) |
| 2027-01-01 | PRD-034 | `nexAgent` Chat : navigation verticale de message en message | `docs/prds/PRD-034-nex-agent-chat-message-navigation/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-035 | `nexAgent` Chat : actions des messages (copie et édition utilisateur) | `docs/prds/PRD-035-nex-agent-chat-message-actions/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-036 | `nex` : pack d'icônes SVG centralisé dans les assets web | `docs/prds/PRD-036-nex-icons-assets-pack/` (socle icônes génériques, cadrage brouillon) |
| 2027-01-02 | PRD-037 | `nex` : refactorisation de la structure web du pack | `docs/prds/PRD-037-nex-web-structure-refactor/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-038 | `nexAgent` Chat : affichage des pièces jointes dans les messages | `docs/prds/PRD-038-nex-agent-message-attachments-display/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-039 | `nex` : design tokens CSS, fondation de thèmes et extraction des styles | `docs/prds/PRD-039-nex-design-tokens/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-040 | `nexAgent` UI : dégraissage de `index.js` et mutualisation des ateliers | `docs/prds/PRD-040-nex-agent-ui-refactor/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-041 | `nexAgent` runtime : décomposition de `AgentRuntime` et purge du code mort | `docs/prds/PRD-041-nex-agent-runtime-refactor/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-042 | `nex` : cartographie des chaînes, alignement English-first et préparation i18n | `docs/prds/PRD-042-nex-i18n-cartography/` (demande directe, cadrage brouillon) |
| 2027-01-02 | PRD-043 | `nexAgent` Chat : dégagement du rail par décalage de la carte utilisateur | `docs/prds/PRD-043-chat-user-card-rail-offset/` (demande directe, micro-PRD brouillon) |
| 2027-01-02 | PRD-044 | `nexAgent` Chat : composeur de pièces jointes unifié (bouton `+`, sélecteur mixte, carte badges) | `docs/prds/PRD-044-chat-composer-attachments-ui/` (demande directe, PRD brouillon) |
| 2027-01-02 | PRD-045 | `nexAgent` Chat : édition des messages utilisateur avec composeur unifié et pièces jointes éditables | `docs/prds/PRD-045-chat-edit-user-message-composer/` (demande directe, PRD brouillon) |
| 2027-01-02 | PRD-046 | `nexAgent` : métadonnées des modèles dans le sélecteur providers/models | `docs/prds/PRD-046-nex-agent-model-metadata-menu/` (demande directe, PRD brouillon) |
| 2027-01-02 | PRD-047 | `nexAgent` : barre de recherche mutualisée, recherche de modèles et header du menu | `docs/prds/PRD-047-nex-agent-menu-search-ui/` (demande directe, PRD brouillon) |
| 2027-01-02 | PRD-048 | `nexAgent` Chat : recherche des sessions dans le header de la sidebar | `docs/prds/PRD-048-nex-agent-chat-sidebar-search-header/` (demande directe, PRD brouillon) |
| 2027-01-02 | PRD-049 | `nexAgent` Chat : recherche des sessions limitée au titre | `docs/prds/PRD-049-nex-agent-session-search-title-only/` (correction PRD-033, PRD brouillon) |
| 2027-01-02 | PRD-050 | `nexAgent` : composant Toast et hiérarchie des messages d'information | `docs/prds/PRD-050-nex-agent-toasts-info-hierarchy/` (demande directe, PRD brouillon) |

## Entrées

### `nexAgent` : alignement de l'UI sur l'anglais du cœur (English-first) — feat — 2027-01-01

SpaghUI n'a pas de mécanisme multilingue (pas de catalogue ni de sélecteur de
locale, `<html lang="en">`) : le cœur est anglais-first avec quelques résidus
FR, tandis que `nexAgent` mélange FR/EN (labels du nœud en français, modale
moitié EN/FR, messages/erreurs user-facing en français). Objectif : aligner
l'UI `nexAgent` sur la logique du cœur (anglais, sans switch de langue) via un
petit module de libellés pack-local, traduire nœud/modale Prompt+Code/erreurs
user-facing et adapter les tests statiques ; hors périmètre : prompts système
(déjà EN), docs projet (FR), multilingue avec locale. PRD séparé recommandé,
à lancer **avant les tickets UI de PRD-029** (T07–T09) pour figer la convention
et éviter un double travail ou un mélange FR/EN dans la nouvelle modale ; si
lancé avant les outils web, il prend le prochain `PRD-NNN` libre.
Suite suggérée : PRD direct court (quelques tickets), après arbitrage sur le
module de libellés.

### Support NVFP4 pour FIBO 2.0 — feat — 2026-12-23

Le backend FIBO 2.0 n'accepte que BF16 et INT8 ConvRot (`weights.py::linear`,
`layout()` en shapes denses), alors que ComfyUI fournit
`fibo2_dev_nvfp4.safetensors` ; le NVFP4 existe déjà pour Klein/Z-Image/MOSS
(`nodes/image_models/quant.py`) et H3 (`minimax_h3/nvfp4.py`). Objectif : lecture
d'un checkpoint NVFP4 à poids packés, adaptateur de projection (noyau
comfy-kitchen + fallback), budget DynamicVRAM, catalogue à jour, tests sans GPU
+ benchmark borné, puis PR amont propre. Voir
`brain/notes/fibo2-nvfp4-limites.md`.
Suite suggérée : **étude préalable** puis PRD/PR.

### Correctif amont : casse `BiRefNet` dans `scripts/installer_linux.sh` — tech — 2026-12-23

Le script d'installation Linux crée `models/birefnet` (minuscules) alors que le
code attend `models/BiRefNet` sur un FS sensible à la casse. Correctif minuscule
candidat à une PR amont séparée (pas mélangé au support NVFP4). Vérifier aussi
les autres scripts (Windows ?). Suite suggérée : PR directe (ticket unique).

### Outillage PR amont : automatiser la synchronisation et le nettoyage — process — 2026-12-23

`pr_workflow.py` couvre déjà `status|start|check|cleanup` ; reste à décider si
l'on ajoute une commande de synchronisation encadrée (`fetch upstream` + merge
sur `main` local avec contrôle de propreté) et la suppression guidée des
worktrees/branches fusionnées. Suite suggérée : PRD process court ou extension
du skill `upstream-pr`.

### Reconnaissance des modèles ComfyUI hors catalogue — feat — 2026-12-23

Le Model Manager liste les fichiers partagés mais n'associe que les noms du
catalogue ; plusieurs fichiers ComfyUI utiles (fibo2_dev_nvfp4, flux2_ae,
full_encoder_small_decoder, Z-Image ControlNet dans model_patches) ne sont pas
reconnus comme variantes. Étudier les alias/associations sûrs (bytes/sha256)
ou laisser la sélection manuelle. Suite suggérée : étude préalable.

### Libération à la demande de la VRAM et de la RAM — feat — 2026-12-27

SpaghUI n'a aucun moyen global de rendre la VRAM/RAM des modèles et caches sans
redémarrer : la libération est faite nœud par nœud selon la famille/le backend,
et les caches CPU persistent entre les runs (backing DynamicVRAM Krea 2
~12,8 Gio mmap, copie CPU Z-Image ~11,7 Gio anonyme, caches de prompts,
`CACHE` graphe, lru Spandrel/TensorRT). Tests bornés, inventaire des hooks et
limites dans `brain/notes/memoire-vram-ram-workflows.md` ; envisager un bouton
« Libérer la mémoire » (release global + route POST + option fin de job) à la
méthode de ComfyUI (`unload_all_models` + `soft_empty_cache`).
Suite suggérée : **étude préalable** (périmètre des hooks, UX/API, garde run
actif) puis PRD/PR local.

### Tests et CI du fork — process — 2026-12-23

Le fork n'a pas de CI ; les gates locales sont `unittest` (43 tests) et
`check_install.py`. Décider d'un workflow CI minimal (CPU) sans polluer les PR
amont, ou garder uniquement les gates locales + hook. Suite suggérée : PRD
process court.

### Duplication de `secret_bus_set` : nom de bus copié à l'identique — feat — 2026-12-27

Dupliquer/copier un nœud `secret_bus_set` (« Émettre une variable texte »)
conserve son `name` (`message` par défaut) : deux émetteurs portant le même nom
rendent le graphe invalide (`workflow_index.py` : « The “message” bus has more
than one sender »), ce qui fait échouer toute évaluation/résolution en aval
(ex. entrées liées `nexAgent`) sans signal au moment de la duplication.
Envisager un renommage automatique à la duplication (suffixe/nom unique) ou un
avertissement/validation dans l'éditeur au moment du doublon.
Reproduit IRL le 2026-12-27 (onglet `nexAgent-Tests` : deux `secret_bus_set`
« message » copiés, champs liés `source_prompt`/`instructions` non résolus).
Suite suggérée : PR local court (ou PR amont si le comportement appartient au
cœur).
