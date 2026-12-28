# LOG — second cerveau (brain/)

Journal chronologique append-only. Format : `## [AAAA-MM-JJ] <op> | <titre>`,
op ∈ {ingest, query, lint, revise, init}.

## [2026-12-23] init | Création de la base

Base créée : structure `raw/` + `notes/`, `SCHEMA.md`, `INDEX.md` et `LOG.md`.
Skills `documentaliste` (scripts + références) et `relecteur` posés dans
`.agents/skills/`. Hook pré-commit pour le lint brain dans `scripts/git-hooks/`.

## [2026-12-23] ingest | Ingestion initiale — installation, modèles partagés, quantification FIBO 2.0, fork et PR amont

Quatre sources brutes déposées dans `raw/` (comptes rendus d'analyse de session) :
`2026-12-23-installation-linux-dependances.md`,
`2026-12-23-modeles-partages-comfyui.md`, `2026-12-23-fibo2-nvfp4.md`,
`2026-12-23-fork-pr-amont.md`. Sept notes créées : `scripts-installation-linux`,
`modeles-partages-comfyui`, `catalogue-modeles-model-manager`,
`chargement-quantifie-diffusion`, `fibo2-nvfp4-limites`, `procedure-pr-amont`,
`fork-spaghui`. Skill `upstream-pr` et `pr_workflow.py` documentés.

## [2026-12-23] lint | Point de santé après ingestion initiale

`lint.py` : 7 notes, 0 erreur, 0 avertissement ; `index.py` régénéré.
Revue de relecture : périmètre et traçabilité vérifiés (chaque note lie au moins
une source `raw/` et une autre note, aucune décision d'initiative déposée dans le
brain).

## [2026-12-23] revise | Intégration locale automatique dans `main` (C-010)

Demande utilisateur après PRD-001 : intégrer chaque commit de la branche de
travail dans `main` local pour que le serveur du workspace principal reste
synchronisé. Source `raw/2026-12-23-integration-locale-main.md` ; note
`procedure-pr-amont.md` mise à jour (outil `sync-main`, règle C-010).

## [2026-12-26] ingest | Format de prompt JSON VGL de FIBO 2.0

Source brute `raw/2026-12-26-fibo2-prompt-vgl.md` (extraits `README.md` § FIBO
2.0, `conditioning.py`, `runtime.py`, `nodes/fibo2/__init__.py`, workflows
`FIBO2` + deux générations de test via MCP le 2026-12-26) ; note
`fibo2-prompt-vgl.md` créée (type concept) ; lien entrant ajouté dans
`fibo2-nvfp4-limites.md` ; `index.py` régénéré.

## [2026-12-26] revise | Relecture post-ingestion du format de prompt VGL

Relecture grille 7 critères (périmètre, anti-fragmentation, contradictions,
intégration, utilité, summary, traçabilité) : un bloquant de fidélité corrigé
dans la source brute — le nœud `Save Image` est relié à `gen` dans le fichier
d'exemple sur disque, seul l'onglet de travail non sauvegardé l'avait
déconnecté. `index.py` régénéré ; `lint.py` : 8 notes, 0 erreur, 0
avertissement.

## [2026-12-26] ingest | FIBO 2.0 : édition avec référence et pièges workflow/VAE via MCP

Source brute `raw/2026-12-26-fibo2-edit-reference-mcp.md` (session de test du
skill `fibo2-prompt` et du MCP : parcours T2I A4, variantes à seeds fixes,
édition avec référence et `edit_instruction`, piège `asset` non modifiable par
MCP, root `data/model_paths.json` sans `/models`, écart
`fibo2_flux2_vae.safetensors` vs `flux2_ae.safetensors`). Notes
`fibo2-prompt-vgl.md` (procédure d'édition JSON VGL + pièges outillage) et
`modeles-partages-comfyui.md` (rappel root et écart de nom VAE FIBO) mises à
jour ; `index.py` régénéré.

## [2026-12-26] revise | Relecture post-ingestion — édition FIBO 2.0 avec référence et pièges MCP/VAE

Relecture grille 7 critères des notes `fibo2-prompt-vgl.md` et
`modeles-partages-comfyui.md` : périmètre, anti-fragmentation, contradictions,
intégration, utilité, fidélité du summary et traçabilité positifs, aucun
bloquant. `index.py` régénéré ; `lint.py` : 8 notes, 0 erreur, 0 avertissement.

## [2026-12-26] ingest | Pack nex et nexLoader (source d'image modifiable par MCP)

Implémentation PRD-003 et analyse du blocage MCP de `Load Image` cœur
(`editor="asset"` sans champs déclarés, liste blanche `mcpCanSet`, pas d'outil
d'import média). Nouvelle note `nex-loader.md` (pack `nex`, champ `source`
demo/hash d'asset, champ caché `label`, panneau Browse Tkinter via
`/api/assets/pick`, limites) ; liens ajoutés depuis `fibo2-prompt-vgl.md` et
`fork-spaghui.md` ; `index.py` régénéré.

## [2026-12-26] revise | Relecture post-ingestion — pack nex et nexLoader

Relecture grille 7 critères de `nex-loader.md` (+ liens ajoutés dans
`fibo2-prompt-vgl.md` et `fork-spaghui.md`) : périmètre cohérent (un seul pack/
nœud), pas de doublon (le constat MCP dans `fibo2-prompt-vgl` renvoie à la
nouvelle note), aucune contradiction, intégration liée des deux côtés, utilité
actionnable, summary fidèle, traçabilité vers `raw/2026-12-26-nex-loader.md`
avec limites. Aucun bloquant ; `lint.py` 0 erreur.

## [2026-12-26] ingest | nexLoader — ajustements IRL (dimensions, dépôt, masque)

Retours d'usage utilisateur : dimensions lues côté navigateur (`naturalWidth`/
`naturalHeight`), clic sur l'aperçu pour le dialogue Tkinter, zone de
glisser-déposer (`POST /api/assets`) et suppression du bouton Browse, sortie
`out_mask` alignée sur `Load Image` (`alpha_channel` ou blanc opaque). Nouvelle
source brute `raw/2026-12-26-nex-loader-ajustements-irl.md` ; note
`nex-loader.md` mise à jour ; `index.py` régénéré.

## [2026-12-26] ingest | nexLoader — menu contextuel image (parité Load Image)

Étude des deux menus (`openNodeContextMenu` cœur vs `openImageMenu` image) et
implémentation de la parité dans `nexLoader` : clic droit sur l'aperçu →
Copy Image / Open (fonction cœur réutilisée) + Open in MaskPro (ajouté au menu
pour `source.type !== "source"`). Nouvelle source brute
`raw/2026-12-26-nex-loader-menu-contextuel.md` ; note `nex-loader.md` mise à
jour ; `index.py` régénéré.

## [2026-12-26] ingest | nexLoader — preview_provider requis pour MaskPro

Diagnostic du popup MaskPro qui se refermait : `/api/node-editor-inputs/resolve`
exige `preview_provider=True` sur le nœud amont (`graph_evaluation.py:109`) ;
ajouté à `nex_loader` comme sur `Load Image`. Source brute
`raw/2026-12-26-nex-loader-preview-provider.md` ; note `nex-loader.md` mise à
jour ; `index.py` régénéré.

## [2026-12-26] ingest | Krea 2 FP8 scaled — diagnostic et node nex_ksampler

Diagnostic du bruit statique avec `krea2_turbo_fp8_scaled.safetensors`
(`_quantization_metadata` sans `.comfy_quant` → projections sautées par
`load_weights`), implémentation `nex_ksampler` + `krea2_fp8.py`, validation GPU
(45 s, Dynamic VRAM 5079/12534 MiB, aucun OOM). Nouvelle source brute
`raw/2026-12-26-krea2-fp8-scaled-nex-ksampler.md` ; note `krea2-fp8-scaled.md` ;
liens depuis `nex-loader.md` et `fork-spaghui.md` ; `index.py` régénéré.

## [2026-12-26] revise | Relecture post-ingestion — Krea 2 FP8 scaled et nex_ksampler

Grille 7 critères : périmètre cohérent (format + contournement), pas de doublon
(nex-loader renvoie à la note), aucune contradiction, liens entrants croisés,
utilité actionnable (cause, wrapper, limites, métriques), summary fidèle (≤120),
traçabilité vers la source brute avec limites. Aucun bloquant ; `lint.py`
0 erreur.

## [2026-12-26] ingest | Matmul FP8 natif pour nex_ksampler (PRD-006)

Étude `_scaled_mm` (TensorWise retenu, RowWise écarté), implémentation
`Fp8MatmulLinear` avec reshape ND et fallback BF16, validation 1024² seed 42 :
DiT −54 %, total −43 %, PSNR 32,58 dB. Pièges : reshape 3D, deux serveurs/swap,
throttling thermique. Sources `raw/2026-12-26-matmul-fp8-natif-krea2.md` ;
note `krea2-fp8-scaled.md` mise à jour ; `index.py` régénéré.

## [2026-12-26] revise | Relecture post-ingestion — matmul FP8 natif Krea 2

Grille 7 critères : périmètre ciblé, pas de doublon (note unique), pas de
contradiction, liens vers source brute et nex-loader/fork, utilité actionnable
(chiffres, pièges, fallback), summary fidèle, limites explicites. Aucun
bloquant ; `lint.py` 0 erreur.

## [2026-12-27] ingest | Mémoire VRAM/RAM des workflows (tests bornés)

Prospection avant étude : aucun hook de libération en fin de run ; libération
par nœud/phase selon la famille (`release_after` Krea 2, phases scopées
FIBO/Ideogram/ERNIE/LTX/H3/Wan/SDXL) ; `QwenRuntime` réutilise les composants
entre runs et `park_inactive` déplace le transformer Z-Image en copie CPU
anonyme (~11,7 GiB). Mesures Krea 2 / Z-Image Turbo (RSS, VRAM processus,
logs) et inventaire des hooks. Sources `raw/2026-12-27-tests-memoire-workflows.md` ;
note `memoire-vram-ram-workflows.md` ; lien depuis
`chargement-quantifie-diffusion.md` ; `index.py` régénéré.

## [2026-12-27] revise | Relecture post-ingestion — mémoire VRAM/RAM workflows

Grille 7 critères : périmètre cohérent (cycle de vie mémoire, mesures), pas de
doublon (distinct de chargement-quantifie), aucune contradiction, lien entrant
ajouté depuis chargement-quantifie, utilité actionnable (hooks, chiffres,
limites), summary fidèle, traçabilité vers la source brute. Correction
appliquée : précision « Release model » limitée aux nœuds tiled/pixel shift.
Aucun bloquant ; `lint.py` 0 erreur.

## [2026-12-27] ingest | Schéma JSON FIBO 2.0 / VGL pour nexAgent

Ajout du profil `fibo2_vgl` au pack `nex` : prompt externe, schéma JSON Schema
Draft 2020-12 permissif (`additionalProperties` autorisés, `text_render` ≤
128, `edit_instruction`/`structured_caption`, `strict = false`), tests dédiés
et validation croisée avec le skill `fibo2-prompt/scripts/validate.py`. Source
brute `raw/2026-12-27-nex-agent-fibo2-schema.md` ; section ajoutée à
`fibo2-prompt-vgl.md` ; `index.py` régénéré.

## [2026-12-27] revise | Relecture post-ingestion — schéma FIBO 2.0 nexAgent

Grille 7 critères : périmètre complémentaire au format runtime existant, pas de
doublon (section dans la note unique), aucune contradiction (le schéma ne
remplace pas `conditioning.caption`), traçabilité vers la source brute et le
skill, limites de contexte explicitées. Aucun bloquant ; `lint.py` 0 erreur.

## [2026-12-27] ingest | Vision dans PolyStrata

Vérification dans `~/Dev/PolyStrata` (lecture seule) : `serve --profile` n'a
pas de `--vision` ; la vision est dans la section `vision` du run config
(`strata launch --vision`, setup `--vision yes|no|gpu|cpu`), `engine_args`
ajoute `--vision`; exposition `/props` (`modalities.vision`), `/health`
(`images`), `/v1/models` (`input_modalities`) ; profils locaux nemochonk /
qwen4 iq4_xs avec mmproj, q3_k_xl sans mmproj. Source brute
`raw/2026-12-27-polystrata-vision.md` ; note `polystrata-vision.md` ;
`index.py` régénéré.

## [2026-12-27] revise | Relecture post-ingestion — vision PolyStrata

Grille 7 critères : périmètre unique (configuration + API vision PolyStrata),
pas de doublon, aucune contradiction, liens entrants via `fibo2-prompt-vgl` et
`catalogue-modeles-model-manager`, utilité actionnable (sondes et limites),
summary fidèle, traçabilité vers la source brute. Aucun bloquant ; `lint.py`
0 erreur.

## [2026-12-28] revise | nex-loader : sélecteur de fichier natif navigateur/OS

Note `nex-loader.md` mise à jour : le clic sur l'aperçu n'appelle plus `/api/assets/pick`/Tkinter mais un `<input type="file">` caché de l'extension (sélecteur navigateur/OS, upload `POST /api/assets`, reset `value`) comme `nexAgent` ; drag-drop, menu contextuel et MCP `source` inchangés. PRD-013 ; `index.py` régénéré.

## [2026-12-28] revise | nex-loader : bouton dernier rendu du workflow (module partagé)

Note `nex-loader.md` mise à jour : bouton « Dernier rendu » dans le panneau (import du dernier rendu image du workflow actif en asset `data/assets`, `source` = hash, `label = "rendu.png"`, déduplication, poll 700 ms nettoyé). Détection `currentRender(context)` et import blob → `POST /api/assets` partagés avec `nexAgent` dans `web/shared/render-source.js` (PRD-014) ; `index.py` régénéré.

## [2026-12-28] revise | nex-loader : boutons-icones upload et dernier rendu

Note `nex-loader.md` précisée : le panneau utilise deux boutons-icônes SVG du cœur sans label (tooltip/`aria-label`) — « Ouvrir un cluster » pour charger le dernier rendu et « Upload depuis le navigateur » pour le sélecteur natif — le clic sur l'aperçu ouvre toujours le sélecteur ; `index.py` régénéré.

## [2026-12-28] revise | nex-loader : galerie d'images du workflow (PRD-015)

Note `nex-loader.md` actualisée : bouton-icône « Voir la galerie d'images » ouvrant une modale dans `nexLoader` (pas de nouveau nœud) ; inventaire client-only `web/shared/workflow-images.js` — Entrées Load Image/`nex_loader` dédupliquées par hash (`demo` une fois), Rendus previews en cache `editor="preview"` (`thumbnail?index=-1`, batch dernière frame + badge) ; sélection directe ou import asset (`rendu-<nœud>.png`), refresh + poll, nettoyage au dispose. `index.py` régénéré.

## [2026-12-28] ingest | SpaghUI-Registry (registre communautaire des packs)

Dépôt `tritant/SpaghUI-Registry` (MIT) : catalogues `catalog/registry.json` et `catalog/releases.json`, manifestes `packs/<login>/<pack-id>.json` (schéma v1), soumission par formulaire d'issue + release GitHub stable, revue mainteneur ; règles d'installation du Manager SpaghUI 0.1.8 (ZIP source racine `__init__.py`, `NODES`, `min_spaghui_version`, `requirements.txt` optionnel, provenance). Source brute `raw/2026-12-28-spagh-ui-registry.md` ; note `spagh-ui-registry.md` ; `index.py` régénéré.
