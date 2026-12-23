# Source — Intégration locale automatique dans `main` (demande utilisateur, 2026-12-23)

> Source brute, immuable.

Demande utilisateur après PRD-001 : « il faut que "merge dans main" devienne une
règle : après un commit sur la branche de dev, merge obligatoire avec main. C'est
le seul moyen de rester synchronisé. »

Contexte : le workspace principal `/home/franck/Dev/SpaghUI` (branche `main`) est
celui depuis lequel tourne le serveur de dev ; le code de la PR est développé
dans le worktree `/home/franck/Dev/SpaghUI-upstream` sur une branche `feat/*`
issue de `upstream/main`. Sans intégration, le serveur du workspace ne voit pas
les modifications et les deux arbres divergent.

Règle retenue : **C-010** — après chaque commit sur une branche de travail du
fork, merge `--no-ff` dans `main` local (sans push), dès gates vertes et `main`
propre, via `pr_workflow.py sync-main` qui exécute d'abord `check` puis le merge ;
conflit → `merge --abort` et demander ; jamais d'amend/rebase d'une branche déjà
intégrée ; push/PR/merge amont restent sur accord explicite ; après merge amont,
`git fetch upstream` + `git merge upstream/main` sur `main` puis cleanup.
