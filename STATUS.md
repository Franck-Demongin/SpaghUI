# STATUS — SpaghUI (fork local)

> Point de reprise unique (C-005) : **état courant + prochaine action uniquement**
> (pas d'historique → `git log`, `CHANGELOG.md`, dossiers PRD/études).
> Dernière mise à jour : 2027-01-02.
> Règles : `AGENTS.md`, `CONVENTIONS.md`, `docs/PROCESS.md`.
> Index des chantiers : `docs/prds/README.md`, `docs/etudes/README.md`.

## État courant

- **Dépôt** : `origin` = `Franck-Demongin/SpaghUI` (inscriptible), `upstream` =
  `orion4d/SpaghUI` (lecture seule), `main` = intégration locale, worktree PR
  amont `/home/franck/Dev/SpaghUI-upstream`. Hook pré-commit actif
  (`core.hooksPath = scripts/git-hooks` : lint brain + gate `STATUS.md`).
- **Git** : `main` locale a des commits locaux non poussés depuis `origin/main`
  (dernier push `b9a73a2` ; commits depuis `0bfc16b`) — push en attente
  d'accord explicite. Base amont
  SpaghUI **`0.1.9`** synchronisée (`VERSION` = `0.1.9`, tag de repli
  `pre-upstream-0.1.9`).
- **Pack custom `nex`** : actif dans `data/custom_nodes/nex/` (source
  `custom_packs/nex/`, runtime recopié) — nœuds `nex_loader`, `nex_ksampler`,
  `nex_agent` ; **`nexAgent` 0.3.0** (`nex_agent/VERSION`, sans tag git).
- **Environnement** : modèles partagés via `data/model_paths.json` →
  `/home/franck/Applications/ComfyUI/models` ; Basalt externe v0.12.0
  (`~/Dev/Basalt/`, port 8081, configs `qwen4-stq40` / `muse-stq30`) ;
  workflows perso dans `workflow/Local/`.
- **Gates** : cœur **183/183**, `custom_packs/tests` **552/552**,
  `check_install.py --mode cuda --require-cuda` OK (CUDA 13.2, INT8 ConvRot),
  lint brain 13 notes / 0 erreur, `node --check` OK ; `tesseract` absent du PATH
  (OCR indisponible, non bloquant).
- **PRD-045** : terminé — validé définitif (IRL 2027-01-02, ajustement outline
  focus textarea inclus) ; `nexAgent` 0.3.0, édition des messages utilisateur
  avec composeur unifié et pièces jointes éditables.
- **PRD-046** : terminé — validé définitif (IRL 2027-01-02, `unknown` masqué) ;
  métadonnées Ollama/PolyStrata/OpenCode dans le sélecteur.
- **PRD-047** : terminé — validé définitif (IRL 2027-01-02, ajustements inclus) ;
  barre de recherche mutualisée, recherche modèles dans le header, headers
  agrandis.
- **PRD-048** : terminé — validé définitif (IRL 2027-01-02, ajustements inclus) ;
  recherche sessions dans le header de la sidebar (`nexAgent` 0.6.0).
- **PRD-049** : terminé — validé définitif (IRL 2027-01-02) ; recherche
  sessions limitée au titre (`nexAgent` 0.6.1, provider/modèle/preview
  retirés).
- **Points bloquants** : aucun.

## Prochaine action

- **PRD-050 (brouillon) en attente de validation** : composant Toast nexAgent
  + hiérarchie des messages (toasts ponctuels / footer flow partagé / zones
  inline) ; réponses intégrées : prefill (phase digestive à exposer), placement
  `top-right` validé, `Done`/`Stopped` en footer, Prompt/Code legacy non
  modifié ; validation du PRD en attente.
- Sur accord explicite : push `origin/main` (commits locaux depuis `b9a73a2`) ;
  PRD-042 i18n validé mais exécution différée.

## Comment reprendre

1. Lire ce fichier, `AGENTS.md`, `CONVENTIONS.md`, puis la section
   « Notes / décisions » du ticket en cours s'il existe.
2. `git log --oneline -10` et `git status` (+ `git worktree list`).
3. Connaissance : `brain/INDEX.md` (skill `documentaliste`) ; PR amont :
   `brain/notes/procedure-pr-amont.md` et skill `upstream-pr`.
