# Agent Workflow Kit — cadre de travail déterministe pour projets pilotés par un agent de code

> **But** : permettre à un agent (LLM) et à un humain de savoir **où en est le
> projet, ce qui a été décidé, ce qui a été appris, ce qui est prévu et pourquoi**,
> à partir du seul dépôt — sans dépendre de l'historique de conversation.
>
> Ce kit est **agnostique d'un projet** : il ne contient aucun code métier. Il
> fournit la méthode (`PROCESS.md`), un runbook d'initiation (`BOOTSTRAP.md`),
> des modèles de fichiers (`templates/`), des prompts prêts à coller (`prompts/`)
> et un outil de mise en place (`tools/bootstrap.py`).

---

## 1. En une minute

Un projet équipé vit avec six couches bien séparées :

| Couche | Fichiers | Question à laquelle elle répond |
|---|---|---|
| Pilotage | `AGENTS.md`, `STATUS.md`, `BACKLOG.md` | Où en est-on ? Que fait-on ensuite ? Quelles règles pour l'agent ? |
| Règles & vocabulaire | `CONVENTIONS.md`, `GLOSSARY.md` | Comment travaille-t-on ? De quoi parle-t-on ? |
| Décisions & livraisons | `docs/prds/`, `docs/process/`, `docs/etudes/`, `CHANGELOG.md` | Qu'a-t-on décidé, pour quel périmètre, dans quel ordre ? |
| Connaissance | `brain/` (`SCHEMA.md`, `raw/`, `notes/`, `INDEX.md`, `LOG.md`) | Que sait-on déjà (faits, concepts, expériences) ? |
| Outillage | `.agents/skills/`, `scripts/git-hooks/`, scripts | Comment rendre la tenue à jour mécanique et fiable ? |
| Code & tests | code source, tests | Ce qui produit le résultat |

**Invariant central : une information, un seul foyer.** Une connaissance va dans
`brain/`, une décision dans le PRD, une règle dans `CONVENTIONS.md`, un mot dans
`GLOSSARY.md`, un état dans `STATUS.md`, une idée non lancée dans `BACKLOG.md`.

Tout le détail (cycle de vie, protocoles agent, gates, anti-patterns) est dans
[`PROCESS.md`](PROCESS.md).

## 2. Contenu du kit

```text
agent-workflow-kit/
├── README.md                 # ce fichier
├── PROCESS.md                # la méthode complète, agnostique (à lire)
├── BOOTSTRAP.md              # runbook d'installation dans un projet
├── templates/                # miroir exact de l'arborescence à créer dans le projet
│   ├── AGENTS.md
│   ├── CONVENTIONS.md
│   ├── GLOSSARY.md
│   ├── STATUS.md
│   ├── BACKLOG.md
│   ├── CHANGELOG.md
│   ├── brain/                # SCHEMA.md, INDEX.md, LOG.md, raw/, notes/
│   ├── docs/                 # README, prds/, process/, etudes/, templates/
│   ├── .agents/skills/       # documentaliste/ (scripts inclus) + relecteur/
│   └── scripts/git-hooks/    # pre-commit (gate brain/)
├── prompts/                  # prompts prêts à coller dans une session agent
│   ├── bootstrap.md          # initier le cadre dans un dépôt existant
│   ├── reprise.md            # reprise à froid / vérification d'état
│   └── audit.md              # audit de conformité et de santé du cadre
├── tools/
│   ├── bootstrap.py          # installe templates/ dans un projet (déterministe)
│   └── verify_kit.py         # auto-test du kit (bootstrap + brain tools)
```

## 3. Deux façons de l'utiliser

### A. Par un agent qui lit et reproduit

Donner à l'agent le chemin du kit et le prompt [`prompts/bootstrap.md`](prompts/bootstrap.md).
L'agent lit `PROCESS.md`, inspecte le dépôt cible, remplit les marqueurs
`<!-- ADAPTER -->` des templates selon la stack réelle, installe le hook et
vérifie la reprise à froid. Procédure détaillée : [`BOOTSTRAP.md`](BOOTSTRAP.md).

### B. Par le script (mécanique)

Depuis la racine du kit (ou avec un chemin absolu) :

```bash
python3 tools/bootstrap.py \
  --target /chemin/vers/le/projet \
  --name "NomDuProjet" \
  --date 2026-01-31 \
  --install-hook
```

Options : `--dry-run`, `--force` (écrase les fichiers déjà présents — par défaut
un fichier existant n'est **jamais** écrasé), `--no-index` (ne pas régénérer
`brain/INDEX.md`). Le script copie `templates/`, remplace `{{PROJECT_NAME}}` et
`{{DATE}}`, copie `PROCESS.md` dans `docs/PROCESS.md`, crée les dossiers vides et
peut configurer `git config core.hooksPath scripts/git-hooks`.

Ensuite, **toujours** : adapter `AGENTS.md` / `CONVENTIONS.md` (stack, commandes,
interdits) et lancer la vérification :

```bash
python3 tools/verify_kit.py
```

## 4. Après l'installation : les 3 premiers gestes

1. Adapter `AGENTS.md` (stack, commandes de validation, périmètre, interdits) —
   chercher tous les marqueurs `<!-- ADAPTER -->` dans les templates.
2. Vérifier que la reprise à froid fonctionne : un lecteur qui n'ouvre que
   `STATUS.md` + `AGENTS.md` doit savoir quoi faire (prompt `prompts/reprise.md`).
3. Vider le vivier : inscrire les premières idées dans `BACKLOG.md`, choisir la
   première action (étude ou PRD) et lancer le premier ticket.

## 5. Principes de conception (résumé)

- **Déterminisme** : l'état du projet est dans le dépôt, pas dans une conversation.
- **Frontières strictes** : connaissance ≠ décision ≠ règle ≠ vocabulaire ≠ état.
- **Cadrage ≠ implémentation** : un PRD/étude naît `brouillon` (proposition) ;
  l'agent s'arrête après le cadrage et n'écrit code/branche/commit qu'après
  validation explicite de l'utilisateur.
- **Traçabilité** : toute idée a un numéro attribué au lancement ; tout ticket =
  une action atomique = un commit ; toute décision vit dans un PRD ou une étude.
- **Gates avant mémoire** : ce qui est vérifiable est automatisé (script, hook) ;
  ce qui relève du jugement est écrit comme checklist relue à chaque tâche.
- **Cérémonie proportionnée** : peu de règles au départ (5 à 8), enrichies
  uniquement par des incidents réels ; chaque règle violée deux fois devient un
  gate ou une checklist.
- **Documentation vivante** : le brain est alimenté et relu (auteur ≠ relecteur),
  les sources brutes sont immuables, les réponses substantielles sont re-fichées.

Voir [`PROCESS.md`](PROCESS.md) pour les invariants, protocoles et anti-patterns.
