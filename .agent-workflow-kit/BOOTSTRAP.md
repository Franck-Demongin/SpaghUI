# BOOTSTRAP — installer le cadre dans un projet

> Runbook pas à pas. Deux voies : **script** (copie mécanique des templates) ou
> **agent** (adapte selon la stack réelle). Dans les deux cas, l'étape
> d'adaptation manuelle reste obligatoire.

---

## 0. Prérequis et décisions à prendre avant d'écrire

Répondre d'abord à ces questions (5 minutes, à consigner dans `STATUS.md` ou le
premier PRD/étude si le projet a déjà un mode de décision) :

1. **Nom** du projet et **stack** (langage, version, gestionnaire d'environnement).
2. **Commandes de validation** : test, lint, format, typage, smoke/lancement.
   (Si certaines n'existent pas : décider si on en installe ou si le gate est
   pour l'instant `tests` seulement.)
3. **Emplacement des tests** et tests nécessitant des ressources rares
   (GPU, réseau, services).
4. **Langue** des docs de pilotage (français par défaut dans ce kit) et des docs
   produit existantes à conserver.
5. **Périmètre autorisé à l'agent** et **interdits** (secrets, poids, dépôts
   voisins, scripts système).
6. **Dépôt repris / fork** ? Si oui : remote `upstream`, mécanismes
   d'auto-update / manifestes / release à neutraliser ou adapter.
7. **Gates** : hook pré-commit (brain + éventuellement tests) ? CI ? ruff/mypy
   dès le départ ou plus tard ?
8. **Niveau de cérémonie** : solo ou équipe ; faut-il l'arbre `docs/process/`
   dès le départ (outillage/méthode) ou seulement `docs/prds/` ?
9. **Secrets et gros fichiers** : extensions/dossiers à ignorer.
10. **Identité du dépôt** : branche stable, branche de travail, convention de
    commits (Conventional Commits par défaut).

---

## 1. Installation mécanique (script)

Depuis la racine du kit :

```bash
# Simulation sans rien écrire
python3 tools/bootstrap.py --target /chemin/projet --name "Nom" --date 2026-01-31 --dry-run

# Installation
python3 tools/bootstrap.py \
  --target /chemin/projet \
  --name "Nom" \
  --date 2026-01-31 \
  --install-hook
```

- Copie `templates/` dans la cible (miroir exact des chemins).
- Remplace `{{PROJECT_NAME}}` et `{{DATE}}`.
- Copie `PROCESS.md` (ce cadre, générique) dans `docs/PROCESS.md`.
- Crée `brain/raw/`, `brain/notes/`, `docs/prds/`, `docs/process/`,
  `docs/etudes/`.
- Ne remplace **jamais** un fichier existant sans `--force`.
- `--install-hook` exécute `git config core.hooksPath scripts/git-hooks` si le
  dossier cible est un dépôt git.
- Régénère `brain/INDEX.md` via `.agents/skills/documentaliste/scripts/index.py`.

Vérifier ensuite le kit lui-même (auto-test sur une copie temporaire) :

```bash
python3 tools/verify_kit.py
```

---

## 2. Adaptation au projet (obligatoire)

Parcourir les marqueurs `<!-- ADAPTER -->` dans les fichiers créés :

```bash
grep -rn "ADAPTER\|{{" <projet>/AGENTS.md <projet>/CONVENTIONS.md <projet>/GLOSSARY.md \
  <projet>/STATUS.md <projet>/BACKLOG.md <projet>/CHANGELOG.md <projet>/docs
```

À adapter au minimum :

- **`AGENTS.md`** :
  - identité du projet (2–3 lignes, ce que fait le projet, ce qu'il n'est pas) ;
  - stack et commandes (installer, lancer, tester, linter, formater, typer) ;
  - règles de code (style, typage, docstrings, tests, pièges connus) ;
  - politique de versioning et git (branches, commits, tags) ;
  - carte des fichiers ressources (adapter les chemins aux outils réels) ;
  - interdits spécifiques (poids, secrets, dossiers externes, upstream) ;
  - protocole agent : garder le renvoi à `CONVENTIONS.md` et
    `docs/PROCESS.md` plutôt que recopier les règles.
- **`CONVENTIONS.md`** : relire les 8 règles seedées ; supprimer celles qui ne
  s'appliquent pas ; ajouter les incidents/leçons déjà connus du projet (datés,
  avec origine) ; garder 5 à 8 règles maximum au départ.
- **`GLOSSARY.md`** : ajouter les 5 à 15 termes propres au domaine, avec
  variantes à éviter.
- **`STATUS.md`** : remplir l'état courant et la prochaine action.
- **`BACKLOG.md`** : inscrire les idées en attente (anonymes, format imposé).
- **`CHANGELOG.md`** : garder `[Unreleased]` avec éventuellement un
  `Ajouté : initialisation du cadre de travail`.
- **`.gitignore`** : si absent ou incomplet, ajouter les artefacts (venv,
  caches, `.env`, poids, données locales, build).
- **`docs/README.md`** : refléter la réalité du projet (docs existantes
  conservées, docs process ajoutées).
- **Skills** : vérifier que les chemins des scripts dans
  `.agents/skills/documentaliste/SKILL.md` correspondent au dépôt
  (`.agents/skills/documentaliste/scripts/{index,search,lint}.py`).

---

## 3. Première ingestion dans le brain

Objectif : que la connaissance acquise pendant l'analyse ne soit pas perdue, et
que la base soit utilisable immédiatement.

1. Déposer dans `brain/raw/AAAA-MM-JJ-<slug>.md` les sources ou les comptes
   rendus d'analyse (immuables ensuite) : architecture observée, décisions de
   cadrage, pièges rencontrés.
2. Créer 4 à 8 notes dans `brain/notes/` depuis
   `.agents/skills/documentaliste/references/gabarits.md` :
   - `entity` : composants, services, dépôts, catalogue de données ;
   - `concept` : mécanismes importants (format, protocole, algorithme) ;
   - `experience` : leçons de session (bug, contrainte découverte) ;
   - `source` : résumé d'une source brute ;
   - `synthesis` : réponse à une question structurante.
3. Régénérer l'index et lancer le lint :

```bash
python3 <projet>/.agents/skills/documentaliste/scripts/index.py
python3 <projet>/.agents/skills/documentaliste/scripts/lint.py
```

4. Journaliser l'initiation dans `brain/LOG.md` (entrée `init` déjà présente).
5. Relire avec la grille du skill `relecteur` (ou dans une session vierge) et
   corriger les points bloquants ; tracer une entrée `revise` si des notes sont
   modifiées.

Ne pas ingérer de décisions d'initiative dans le brain : elles restent dans le
PRD ou l'étude (voir `PROCESS.md` §0 I3).

---

## 4. Vérifier les gates

- [ ] Hook installé : `git config --get core.hooksPath` → `scripts/git-hooks`.
- [ ] Le hook bloque un commit avec une note brain invalide et laisse passer un
      commit sans `brain/` (tester dans une branche jetable ou sur une copie).
- [ ] `index.py --check` et `lint.py` sortent en code 0.
- [ ] Commandes de validation du projet exécutées au moins une fois (même sur
      l'existant) et notées dans `AGENTS.md`.
- [ ] Aucun secret/ poids suivi : `git status --short` propre après installation,
      `.gitignore` couvre le nécessaire.

---

## 5. Vérification de reprise à froid

Simuler un nouvel agent (ou ouvrir une session vierge) avec le prompt
`prompts/reprise.md`. Critère de réussite : il cite correctement (1) l'état
courant, (2) la prochaine action, (3) la règle de travail applicable au prochain
ticket, (4) où chercher la connaissance pertinente — **sans** poser de question
sur le contexte.

Si ce n'est pas le cas, corriger `STATUS.md` / `AGENTS.md` immédiatement.

---

## 6. Démarrer le premier chantier

1. Vérifier que le `BACKLOG.md` contient 3 à 10 idées classées par nature.
2. Choisir la première action avec l'humain :
   - **Étude** si le sujet est flou, exploratoire ou nécessite des arbitrages
     (créer `docs/etudes/ETUDE-001-<slug>/ETUDE.md` depuis le template ;
     numéro attribué au lancement).
   - **PRD** si le périmètre est assez clair (créer
     `docs/prds/PRD-001-<slug>/` ou `docs/process/…`, retirer/marquer l'entrée du
     backlog, créer les tickets).
   **Gate C-003** : le PRD/l'étude naît `brouillon` (tickets `à faire`). L'agent
   propose le cadrage et **s'arrête** ; aucune branche, aucun code, aucun commit
   de ticket avant validation explicite de l'utilisateur (`validé` + date).
3. Commit d'amorçage séparé du code métier, référencé dans `STATUS.md`.
4. Après validation explicite du PRD : lancer le premier ticket selon la boucle
   d'exécution (`PROCESS.md` §3.2).

---

## 7. Prompts prêts à l'emploi

- `prompts/bootstrap.md` — pour qu'un agent exécute l'amorçage et l'adaptation
  dans un dépôt existant.
- `prompts/reprise.md` — reprise à froid / contrôle de l'état.
- `prompts/audit.md` — audit de conformité du cadre (`PROCESS.md` §11).

---

## 8. Ce qu'il ne faut pas faire

- Copier les templates sans les adapter (stack fantôme, commandes inexistantes).
- Créer 30 conventions ou 50 notes brain le premier jour.
- Mettre des décisions d'initiative dans `brain/` ou des règles dans `STATUS.md`.
- Passer d'un cadrage (PRD/étude) à une branche, du code ou des commits sans
  validation explicite de l'utilisateur.
- Laisser `STATUS.md` raconter l'historique complet des PRD.
- Installer le hook sans tester qu'il bloque réellement.
- Committer secrets, poids ou environnements virtuels.
