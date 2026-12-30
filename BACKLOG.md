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

## Entrées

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

### `nexAgent` — récupération des ressources référencées après compaction (images, fichiers, artefacts) — feat — 2026-12-30

Les images sorties du contexte par la compaction restent dans `data/assets`,
visibles dans l'historique et référencées dans le résumé (`<image-assets>`
asset/label), mais l'agent ne peut plus les exploiter (pas de réinjection dans
la projection). Idée : mécanisme de récupération des ressources référencées,
générique et extensible (images, CSV/texte, sorties d'outils sauvegardées,
autres sources) :
- références typées stables dans `details`/résumé (`asset`, `file`,
  `tool_output`, …) avec label/étape ;
- réinjection à la demande côté UI (action « réinjecter » sur une référence /
  une image compactée, ou épingle/lock d'une ressource conservée par la
  compaction) — adapté à l'atelier Prompt qui n'a pas d'outils, indépendant du
  provider ;
- option outil `read_resource(ref)` pour l'atelier Code (texte/CSV/fichiers/
  artefacts déjà lisibles par chemin ; images = résultat d'outil multimodal à
  supporter côté transports/provider selon capacité vision, sinon
  métadonnées/placeholder) ;
- à étudier avant implémentation : support multimodal des messages `tool`
  (OpenAI-compat vs Ollama native), limites/taille, sécurité/blacklist,
  interaction avec les compactions répétées (ne pas re-compacter une ressource
  épinglée sans avertir).
Repéré le 2026-12-30 après recette PRD-024. Suite suggérée : **étude courte**
(options UI vs outil, multimodal provider) puis PRD local.
