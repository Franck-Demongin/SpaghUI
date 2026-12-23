# GLOSSARY — Vocabulaire du projet SpaghUI (fork)

> **Source unique du vocabulaire.** Ce fichier normatif définit *le sens des mots*
> du projet, rangés par catégorie d'usage. Pour chaque terme : le terme canonique,
> sa définition, et les **variantes à éviter**. En cas de doute, ce fichier fait foi.
>
> **Frontières** : `GLOSSARY.md` = sens des mots ; `CONVENTIONS.md` = règles ;
> `brain/` = connaissance ; PRD/études = décisions ; `STATUS.md` = état.

Dernière mise à jour : 2026-12-23.

---

## 1. Pilotage du projet

**Jalon** — Étape notable (ticket validé, PRD mergé, release, décision codifiée,
étude close) qui impose la mise à jour de `STATUS.md`.

**PRD** — Spécification d'une initiative : contexte, périmètre inclus/exclus,
contraintes, décisions, plan d'attaque (tickets), validation.

**Ticket** — Action atomique d'un PRD, un commit, avec critères d'acceptation et
section « Notes / décisions ».

**Étude** — Document d'exploration/arbitrage (sans tickets), en amont ou pour un
sujet process/flou (`docs/etudes/ETUDE-NNN-<slug>/`).

**Backlog** — Vivier d'idées anonymes (`BACKLOG.md`). À ne pas confondre avec le
« Backlog » d'un PRD (propositions écartées dans son cadre).

**Feu vert** — Accord explicite portant sur une proposition précise ; son
périmètre est exactement celui consenti. Un impératif orphelin (« ok »,
« vas-y », « continue » sans proposition préalable) n'est pas un feu vert :
proposer en décrivant le périmètre et attendre.

**Cadrage** — Proposition de périmètre/plan (étude, PRD `brouillon`,
tickets `à faire`). Action distincte de l'implémentation : l'agent
s'arrête après le cadrage et attend l'accord explicite de l'utilisateur.

**Gate PRD** — Point d'arrêt obligatoire entre `brouillon` et l'exécution :
le PRD doit passer à `validé` (date de validation utilisateur) avant toute
branche, tout code et tout commit de ticket.

**Mode autonomie** — Enchaînement des tickets d'un PRD sans point d'étape,
déclenché uniquement par une consigne explicite le nommant.

**Gate** — Vérification mécanique bloquante (tests, script, hook, CI).
**Checklist** — Critère de revue ajouté aux tickets concernés.
**Jugement** — Règle de conscience relue à chaque tâche de code.

## 2. Connaissance (brain)

**Brain / second cerveau** — Base de connaissances versionnée dans `brain/` :
sources brutes immuables, notes wiki, index généré, log.

**Ingest / query / lint / revise** — Opérations du brain : dépôt/résumé d'une
source ; réponse sourcée et re-fichage ; contrôle de santé ; correction tracée.

**Reprise à froid** — Reprendre le travail à partir du seul dépôt, sans
historique de conversation.

**Relecteur** — Skill de jugement qui relit les notes modifiées sans les réécrire
(séparation auteur/juge).

## 3. Fork, Git et PR amont

**Amont / upstream** — Dépôt de l'auteur (`orion4d/SpaghUI`), remote en lecture
seule ; base des PR (`upstream/main`).

**Fork / origin** — Dépôt personnel inscriptible (`Franck-Demongin/SpaghUI`) où
vivent `main` (organisation + config locale + code du fork) et les branches
`feat/*` poussées pour les PR.

**Worktree PR** — Arbre de travail séparé `/home/franck/Dev/SpaghUI-upstream`,
créé depuis `upstream/main`, dédié aux branches `feat/*` amont ; n'y vivent ni
l'organisation ni la config locale.

**PR propre** — Pull request vers `upstream/main` ne contenant que du
code/tests/docs upstream-compatibles, sans fichier d'organisation, sans config
locale du fork, sans référence `[PRD/TICKET]` dans les commits, vérifiée par
`pr_workflow.py check`.

**Branche d'organisation** — La branche locale `main` du fork : elle porte
`AGENTS.md`, `brain/`, `docs/process/`, etc. Elle ne sert **jamais** de base à
une PR amont. Elle intègre aussi automatiquement chaque commit de la branche de
travail (C-010).

**Intégration locale** — Merge `--no-ff` d'une branche de travail `feat/*`/`fix/*`
dans `main` local après chaque commit (sans push), pour que le serveur de dev du
workspace principal serve le code courant ; automatique via
`pr_workflow.py sync-main` (C-010).

**Synchronisation amont** — `git fetch upstream` puis intégration de
`upstream/main` dans la branche locale `main` ; les branches `feat/*` sont
recréées depuis `upstream/main` (jamais depuis `main` local).

## 4. Domaine SpaghUI

**Nœud** — Composant d'un workflow (entrée/sortie, paramètres, exécution) ; les
nœuds natifs vivent dans `nodes/`, le moteur de diffusion dans
`spaghui_app/diffusion/`.

**Workflow** — Graphe de nœuds sauvegardé en JSON (`workflow/` contient des
exemples, dont des références de fichiers de modèles).

**Loader** — Nœud de chargement (`Load Diffusion Model`, `Load Text Encoder`,
`Load VAE`) qui produit une référence de checkpoint (`QwenCheckpoint`) résolue
par le `Model Manager` et `model_paths.py`.

**Catalogue / Model Manager** — Catalogue statique versionné
(`spaghui_app/model_catalog/*.json`) d'assets (fichiers de modèles) et de bundles
par famille ; le Model Manager liste, télécharge, vérifie et associe ces assets
aux workflows. Toute nouvelle architecture/quantification/format doit mettre à
jour le catalogue.

**Racine partagée (shared root)** — Dossier de bibliothèque externe (ex.
`~/Applications/ComfyUI/models`) configuré dans **Settings > Model directories**
(`data/model_paths.json`) ; les poids ne sont pas copiés.

**Override** — Dossier dédié pour une catégorie (ex. `BiRefNet` →
`background_removal`), prioritaire sur la racine partagée pour cette catégorie.

**Modèle local** — Fichier sous `models/` du projet, prioritaire à chemin relatif
égal sur la racine partagée.

**Famille / backend** — Implémentation native d'une architecture de modèle (ex.
`fibo2`, `krea2`, `zimage`, `qwen21`, `minimax_h3`) dans
`spaghui_app/diffusion/`.

**Format quantifié** — Représentation des poids d'un checkpoint :
- **BF16** — poids denses demi-précision (référence) ;
- **INT8 ConvRot** — poids INT8 avec échelle par ligne et rotation
  (`ConvRotLinear`, noyau comfy-kitchen, optimisation SwiGLU pour FIBO) ;
- **NVFP4** — poids 4 bits packés uint8 + échelles de blocs swizzlées + échelle
  globale ; supporté par `nodes/image_models/quant.py` et l'adaptateur H3, pas
  par FIBO 2.0 en l'état ;
- **W4A8 / FP8** — formats mixtes/8 bits selon les backends.
- À éviter : « quantification » seul sans préciser le format.

**Dynamic VRAM** — Chargement/déchargement des blocs de poids pendant
l'exécution pour tenir dans la VRAM ; réservation par phase (`weights.phase`,
`DynamicVRAM`).

**Asset / bundle** — Un asset = un fichier de modèle référencé par le catalogue
(nom, URL, taille, SHA-256) ; un bundle = ensemble compatible d'assets pour une
famille.
