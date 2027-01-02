# TICKET-02 — Extraire le workspace sandbox

- PRD : `PRD-041-nex-agent-runtime-refactor`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-041 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Déplacer la logique sandbox/navigateur de projets hors d'`AgentRuntime` vers
un module dédié, en conservant les méthodes publiques du runtime via délégation.

## Périmètre

- Extraire les méthodes liées au dossier sandbox et au navigateur de projets
  (relevé `runtime.py`) :
  `sandbox_root`, `_is_sandbox_path`, `list_sandbox_projects`, `_project_dir`,
  `_project_web_dir`, `_tree_entries`, `sandbox_project_tree`,
  `sandbox_project_read`, `sandbox_listing`, `sandbox_read`,
  `validate_sandbox` (~200 lignes).
- Créer un module dédié (`nex_agent/sandbox.py`, ou intégration dans
  `tools/filesystem.py` si plus cohérent — décision à trancher au ticket) sans
  dépendance à `AgentRuntime` : recevoir racines/config ou un accès minimal
  au store/atelier.
- `AgentRuntime` compose ce collaborateur et garde ses méthodes publiques
  (`sandbox_listing`, `sandbox_read`, `sandbox_project_tree`,
  `sandbox_project_read`, `list_sandbox_projects`, `validate_sandbox`) comme
  délégations fines.
- Adapter les tests éventuels qui ciblent des méthodes privées de sandbox ;
  conserver/étendre la couverture du comportement public existant.

Hors périmètre : changer les règles de sécurité/chemins, le format JSON des
réponses, l'UI Code (JS) ; extraction d'autres responsabilités (T03+).

## Plan d'attaque

- Contexte / faits observés : ~200 lignes de logique fichiers/projets dans
  `runtime.py` ; `tools/filesystem.py` et `tools/validation.py` portent déjà
  des briques voisines ; `routes.py` appelle les méthodes publiques du runtime.
- Étapes :
  1. Lister les méthodes, leurs dépendances (`self.project_root`,
     `self.store`, atelier sandbox) et leurs appelants (`routes.py`, moteur
     de tour, tests).
  2. Créer le module collaborateur, y déplacer le code à l'identique, injecter
     les dépendances nécessaires.
  3. Remplacer les corps dans `AgentRuntime` par des délégations ; garder les
     signatures publiques.
  4. Vérifier les imports (pas de cycle) et passer les tests ciblés puis
     complets.
- Vérification prévue : tests sandbox/Code atelier existants + `routes`
  au vert ; contrôle manuel/headless des endpoints sandbox via les tests
  existants ; `grep` que le code déplacé n'existe plus dans `runtime.py`.

## Critères d'acceptation

- [ ] PRD-041 validé par l'utilisateur (date) avant exécution.
- [ ] Logique sandbox dans son module dédié, `AgentRuntime` en façade fine.
- [ ] Comportement/JSON inchangés, tests existants au vert (complétés si
      nécessaire).
- [ ] Gates `custom_packs/tests` + `spaghui_app/tests` au vert ; traces et
      commit atomique `[PRD-041/TICKET-02]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `aa31ea7`.

- <Journal de reprise : emplacement choisi (sandbox.py vs filesystem.py),
  dépendances injectées.>
