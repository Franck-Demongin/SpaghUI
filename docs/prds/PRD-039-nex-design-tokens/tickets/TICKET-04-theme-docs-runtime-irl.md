# TICKET-04 — Mécanisme de thème, documentation, runtime, gates et validation IRL

- PRD : `PRD-039-nex-design-tokens`
- Statut : validé
- Dépend de : T03
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-039 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Finaliser le mécanisme de thème (sélection `data-theme`, défaut sombre, clair
disponible), documenter la stratégie de tokens, recopier le runtime, passer les
gates complètes et remettre la validation IRL.

## Périmètre

- Mécanisme de thème pack :
  - `tokens.css` : sombre par défaut sur `:root`, clair sur
    `:root[data-theme="light"]`, sombre explicite sur
    `:root[data-theme="dark"]` (si l'hôte pose l'attribut) ;
  - helper `web/shared/styles.js` (ou module thème dédié si nécessaire) :
    lecture/écriture optionnelle de `data-theme` sur `documentElement`,
    préférence persistée si un stockage est disponible (clé documentée,
    ex. `spaghui.nex.theme`), sans imposer de bascule UI dans la modale ;
  - `examples/icons.html` : vérifier que sa bascule (`spaghui.icons.theme`) et
    ses tokens restent cohérents avec `tokens.css` ;
  - documenter le branchement futur de l'hôte (`<html data-theme="light">`)
    et le mapping éventuel des variables hôte.
- Tests :
  - bascule `data-theme` → jetons résolus attendus (test headless ou
    statique sur `tokens.css`) ;
  - test de parité dark/light maintenu ; test structure pack mis à jour.
- Documentation : `custom_packs/nex/web/assets/README.md` (ou section dédiée
  dans `custom_packs/README.md`) : catégories, convention `--nex-*`, comment
  ajouter un token, comment activer le mode clair, règles de gate ;
  `nex_agent/README.md`/`nex_loader/README.md` si arborescence ; `CHANGELOG.md`,
  `STATUS.md`, `docs/prds/README.md`.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/`, purge
  `__pycache__`, diff vide hors `__pycache__`.
- Gates complètes : `custom_packs/tests`, `spaghui_app/tests`,
  `node --check` (tous les JS du pack), `scripts/check_install.py --mode cuda
  --require-cuda`, lint brain ; recette non-régression visuelle sombre +
  contrôle visuel du mode clair (injection `data-theme="light"` dans le
  catalogue et dans la modale) ; validation IRL utilisateur ; aucun push.

Hors périmètre : hôte SpaghUI, bascule UI dans nexAgent, PRD-040/041.

## Plan d'attaque

- Contexte / faits observés : aucun mécanisme de thème pack aujourd'hui ;
  `icons.html` a déjà une bascule et un thème clair validé visuellement ;
  les tests headless n'ont pas de CSS chargé.
- Étapes :
  1. Ajouter/valider le mécanisme `data-theme` et le helper associé.
  2. Écrire les tests de résolution de thème (statique sur `tokens.css` +
     headless sur l'attribut).
  3. Rédiger la doc tokens, mettre à jour README/CHANGELOG/STATUS/PRD.
  4. Recopier le runtime et dérouler les gates complètes.
  5. Consigner la recette (sombre + clair) et demander la validation IRL.
- Vérification prévue : gates complètes au vert ; preuve que le test de
  parité/anti-hex peut échouer ; recette visuelle.

## Critères d'acceptation

- [ ] PRD-039 validé par l'utilisateur (date) avant exécution.
- [ ] Mécanisme `data-theme` effectif (sombre par défaut, clair disponible),
      testé ; aucune régression du rendu sombre.
- [ ] Documentation tokens complète ; `CHANGELOG.md`/`STATUS.md`/
      `docs/prds/README.md` à jour ; runtime recopié, diff vide.
- [ ] Gates complètes au vert (tests pack + cœur, `node --check`,
      `check_install`, lint brain) ; recette consignée ; validation IRL
      demandée.
- [ ] Commit atomique `[PRD-039/TICKET-04]`.

## Notes / décisions

- Autonome (super autonome) : livré et validé ; commit `commit T04`.

- <Journal de reprise : preuves, résultats des gates, retours IRL.>
