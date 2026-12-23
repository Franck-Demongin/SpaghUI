# Prompt — initier le cadre de travail dans un dépôt

Copier-coller le texte ci-dessous à un agent, en adaptant `<KIT>` (chemin du kit
`agent-workflow-kit`) et `<PROJET>` (dépôt cible). L'agent ne doit pas modifier
le code métier pendant cette phase.

```text
Tu vas initialiser un cadre de travail déterministe dans le dépôt <PROJET>.
Le kit de référence est dans <KIT> (lis d'abord <KIT>/README.md puis
<KIT>/PROCESS.md en entier, et <KIT>/BOOTSTRAP.md).

Objectif : à la fin, un agent sans historique de conversation doit pouvoir
reprendre le projet en lisant le dépôt (STATUS.md, AGENTS.md, CONVENTIONS.md,
BACKLOG.md, docs/, brain/).

Phase 1 — Inspection (lecture seule)
1. Inventorie <PROJET> : arborescence, README, fichiers de dépendances,
   commandes de test/lint/format/type, tests existants, docs existantes,
   branche git courante, remotes, .gitignore, secrets/poids éventuels.
2. Identifie les marqueurs spécifiques : fork/upstream, mécanismes
   d'auto-update, manifestes, release, contraintes de langue.
3. Présente un résumé de 10 lignes max et la liste des décisions d'adaptation
   à confirmer (stack, commandes de validation, tests, langue, fork, gates,
   interdits).

Phase 2 — Installation (après mon accord explicite)
4. Exécute <KIT>/tools/bootstrap.py (options : --target, --name, --date,
   --install-hook, --dry-run d'abord) ou copie <KIT>/templates/ à la main en
   respectant le miroir des chemins (ne remplace aucun fichier existant sans
   me demander).
5. Copie <KIT>/PROCESS.md dans <PROJET>/docs/PROCESS.md.

Phase 3 — Adaptation
6. Renseigne AGENTS.md : projet, stack, commandes réelles (copiées de la
   config du dépôt, vérifiées), règles de code, versioning/git, carte des
   ressources, interdits, protocole agent.
7. Relis CONVENTIONS.md : garde 5 à 8 règles max, supprime celles qui ne
   s'appliquent pas, ajoute les leçons déjà connues du projet (datées, avec
   origine). Ne duplique pas les règles dans AGENTS.md.
8. Remplis GLOSSARY.md avec 5 à 15 termes du domaine et les variantes à éviter.
9. Remplis STATUS.md (état courant, prochaine action, tableau des chantiers,
   comment reprendre — ≤ 150 lignes) et BACKLOG.md (3 à 10 idées anonymes au
   format imposé ; retire/marque celles qui doivent l'être).
10. Adapte docs/README.md et vérifie que les chemins des scripts dans
    .agents/skills/documentaliste/SKILL.md sont exacts.

Phase 4 — Connaissance
11. Dépose dans brain/raw/ les comptes rendus d'analyse utiles (datés, sans
    décision d'initiative), puis crée 4 à 8 notes ciblées dans brain/notes/
    (entity/concept/experience/source/synthesis) avec le frontmatter complet.
    N'écris AUCUNE décision d'initiative dans brain/ : elles vont dans le PRD
    ou l'étude, ou en résumé dans l'entrée du BACKLOG.md si le chantier n'est
    pas lancé.

Phase 5 — Vérification
12. Lance index.py puis lint.py sur brain/ (0 erreur attendue), installe le
    hook (git config core.hooksPath scripts/git-hooks) et vérifie qu'il bloque
    un commit avec une note invalide.
13. Exécute au moins une fois les commandes de validation du projet et note le
    résultat dans STATUS.md.
14. Fais une vérification de reprise à froid : résume ce que lirait un agent
    neuf (état, prochaine action, règle applicable, où chercher la
    connaissance). Corrige les fichiers si ce n'est pas évident.
15. Propose un ou deux commits distincts (cadre d'abord, code métier ensuite si
    nécessaire) avec un message Conventional Commits. N'effectue AUCUN merge
    vers la branche stable sans accord explicite.

Contraintes : ne modifie pas le code métier pendant l'initiation ; ne crée
ni PRD/étude/tickets ni branche/implémentation (propose le cadrage et attends un
accord explicite) ; ne commit jamais de secrets ni de poids ; signale tout
fichier existant que tu devrais écraser ; respecte la langue des docs existantes
(docs de pilotage en français par défaut).
```

---

## Prompt — audit du kit / du cadre

```text
Lis <KIT>/PROCESS.md §11 (Vérification de conformité) et <PROJET>/AGENTS.md,
CONVENTIONS.md, STATUS.md, BACKLOG.md, CHANGELOG.md, le brain/ et les dossiers
docs/prds, docs/process, docs/etudes.

Exécute un audit en lecture seule :
1. Vérifie chaque point de la checklist §11 ; pour chaque échec, donne le
   fichier, la ligne et une correction concrète.
2. Lance index.py --check et lint.py sur brain/ et rapporte le résultat exact.
3. Vérifie l'alignement des chemins cités (skills, docs, scripts).
4. Classe les constats : bloquant / à corriger / suggestion ; ne réécris rien
   sans mon accord.
```
