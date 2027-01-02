# TICKET-05 — Dégraisser `index.js` en orchestrateur, purger le code mort et poser les garde-fous

- PRD : `PRD-040-nex-agent-ui-refactor`
- Statut : validé
- Dépend de : T04
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-040 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Réduire `web/nex_agent/index.js` à un orchestrateur mince (mini-carte, modale,
onglets, sélection), supprimer le code mort/résiduel de l'UI pack et poser les
garde-fous de taille/structure.

## Périmètre

- **`index.js` orchestrateur** (cible ≤ ~600 lignes, seuil à confirmer) :
  - mini-carte du nœud et cycle de vie (`render`, `getState`, `updateMini`,
    watcher de run, `cleanupState`, migration sessions legacy) ;
  - `createModal` : shell, montage des panes **piloté par le registre**
    d'ateliers, onglets, ouverture/fermeture ;
  - sélection provider/modèle/Thinking, barre de sélection, badges d'état,
    résolution des inputs du nœud ;
  - suppression des branches `if (atelier === ...)` / `legacy` devenues
    inutiles quand le registre suffit ;
  - suppression du code de configuration legacy inatteignable (à inventorier :
    peuplement/paint de `.nxa-config` masquée, helpers associés) après
    vérification des références et des tests ; conserver ce qui est encore
    requis au démarrage/aux providers.
- **Chasse au code mort UI pack** :
  - inventaire (script/test stdlib ou module Node sans dépendance) des
    exports/fonctions/classes CSS/icônes non référencés dans `web/` hors
    tests ; produire la liste dans le ticket ;
  - suppressions confirmées : `unregisterAtelier` (registry.js),
    `segmentsSignature` (segments.js + test associé, si aucun consommateur
    produit) ; autres candidats révélés par l'inventaire (ex. helpers de
    config legacy, règles CSS orphelines côté PRD-039) ;
  - nettoyage des imports inutilisés, commentaires obsolètes, constantes
    mortes.
- **Garde-fous** :
  - test structurel/taille : `index.js` ≤ seuil (~600 lignes), présence
    d'un seul propriétaire des helpers partagés (pas de redéfinition locale de
    `fetchJSON`/`postJSON`/`formatDuration`/`statsLine`/`appendStats`/
    `turnStatusText`), montage des ateliers via le registre ;
  - test/inventaire de code mort avec allowlist explicite (points d'entrée
    `render`, `mount*`, exports d'API testés/constantes) ;
  - mise à jour `test_nex_web_structure.py` pour les éventuels nouveaux
    modules et suppressions.
- **Tests** : migrer toutes les assertions statiques lisant `index.js` vers
  les modules cibles ; les tests headless des 3 ateliers restent verts ;
  ajouter les tests de garde-fou.

Hors périmètre : backend Python (PRD-041), changements visuels/fonctionnels,
nouveaux modules de tokens (PRD-039).

## Plan d'attaque

- Contexte / faits observés : `index.js` = 2 483 lignes après T02-T04 ; code
  mort vérifié : `unregisterAtelier`, `segmentsSignature` (test-only) ;
  résidus `.nxa-config` à confirmer ; ~60 tests lisent les sources JS.
- Étapes :
  1. Inventorier précisément les responsabilités restantes d'`index.js` et
     les références mortes (grep + script d'exports inutilisés).
  2. Réduire l'orchestrateur : retirer code de config legacy inatteignable,
     simplifier le montage des panes via le registre.
  3. Supprimer le code mort validé et les tests associés/adaptés.
  4. Écrire les garde-fous (taille, absence de doublons, registre, inventaire
     mort) et vérifier qu'ils échouent sur l'état d'avant (au moins par test
     temporaire ou revue).
  5. Migrer les assertions statiques restantes.
- Vérification prévue : `wc -l index.js` ≤ seuil, tests garde-fous au vert,
  tests headless 3 ateliers, `node --check`, `custom_packs/tests` complet,
  contrôle IRL de la modale (onglets, sélection, mini-carte).

## Critères d'acceptation

- [ ] PRD-040 validé par l'utilisateur (date) avant exécution.
- [ ] `index.js` ≤ ~600 lignes, orchestrateur seulement, montage par registre.
- [ ] Code mort UI purgé (liste consignée dans les notes), imports/
      commentaires nettoyés.
- [ ] Garde-fous taille/structure/code mort ajoutés et au vert ; tests migrés
      sans perte de couverture.
- [ ] Gates `custom_packs/tests` + `node --check` au vert ; traces et commit
      atomique `[PRD-040/TICKET-05]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `1cbc9e7`.

- <Journal de reprise : inventaire code mort, seuil de taille retenu,
  suppressions effectuées.>
