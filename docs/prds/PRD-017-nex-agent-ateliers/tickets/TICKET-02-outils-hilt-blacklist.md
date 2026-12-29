# TICKET-02 — Registre d'outils, boucle tool-calling, HITL et blacklist

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-017 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Fournir le registre d'outils et la boucle d'exécution tool-calling avec HITL 3
options, blacklist de lecture et audit, sans exposer d'outils hors allowlist.

## Périmètre

- `tools/` : registre + schémas JSON function-calling + implémentations
  `list_directory`, `read_text_file`, `search_files`, `write_text_file`,
  `edit_text_file` (lecture UTF-8, lignes numérotées, bornes taille/lignes,
  binaire refusé, écriture atomique, édition motif unique/`replace_all`).
- Boucle runtime multi-tours (~8 max) : passage des outils au provider
  (`build_session(tools=...)`), exécution des `tool_calls`, messages `tool` avec
  `tool_call_id`, erreurs renvoyées au modèle, arrêt/annulation respectés,
  résultats tronqués.
- HITL : pause du tour en `awaiting_confirmation` pour toute écriture/édition
  (v1), stockage de l'appel en attente, reprise après approbation, rejet renvoyé
  au modèle ; 3 options sur fichier possédé (ponctuel / auto session stocké
  `auto_approve_owned` / refuser), 2 options hors fichier possédé ; reset du flag
  à chaque nouvelle session ; `owned_paths` posé pour la v2.
- Blacklist lecture par chemin canonique (symlinks/`..`) : motifs par défaut
  (`.env*` sauf `.env.example`, clés/certificats, `.ssh/.aws/.gnupg/.kube`,
  `.git`, `.venv`, `node_modules`, caches, `models/`, poids, binaires,
  `data/nex_agent/sessions/`) + extension `data/nex_agent/tools.toml` ; listing
  et recherche filtrent, lecture directe refusée explicitement.
- Aucun shell/suppression/déplacement ; aucune écriture dans `custom_packs/`.
- Tests sans réseau/GPU : provider mocké (tool_call → résultat → réponse
  finale, multi-tours, erreur outil, max tours, stop), tests outils/blacklist/
  chemins/HITL/audit.

Hors périmètre : UI d'approbation/diff (T03), outil de validation Code (T04),
auto-validation v2 effective, Web/shell.

## Plan d'attaque

- Contexte / faits observés : le transport providers gère déjà `tools`,
  `tool_calls` et `tool_call_id` ; `runtime._run_turn` enregistre seulement les
  fragments `tool_call` sans les exécuter ; `sessions.py` ne persiste que
  user/assistant.
- Étapes :
  1. Implémenter le registre + outils fichiers + résolution/blacklist.
  2. Ajouter la boucle d'exécution dans le runtime et la persistance/audit des
     événements d'outils.
  3. Ajouter l'état d'approbation en attente et les routes de reprise/rejet.
  4. Tester la boucle avec un provider mocké et tous les cas de refus/erreur.
- Vérification prévue : tests unitaires tools/blacklist/HITL + tests runtime
  mockés ; non-régression des tests Prompt/providers existants.

## Critères d'acceptation

- [x] PRD-017 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] Les 5 tools fichiers fonctionnent avec schémas, bornes et erreurs claires.
- [x] La boucle exécute les outils uniquement si autorisés par l'atelier ; max
      tours, arrêt et erreurs gérés.
- [x] Toute écriture/édition passe par HITL en v1 ; rejet et auto-session
      correctement persistés/ignorés selon le cas.
- [x] Blacklist effective sur lecture/listing/recherche et extensible via
      `tools.toml`.
- [x] Tests ajoutés/mis à jour ; suites au vert ; commit `[PRD-017/TICKET-02]`.

## Notes / décisions

- Décision PRD : v1 HITL sur toute mutation ; le mécanisme de session est prêt
  pour l'auto-validation des fichiers possédés en v2.
- Décision PRD : pas de shell, pas de suppression/déplacement.

- Implémentation : `tools/` (registre, schémas, filesystem, blacklist `tools.toml`), boucle multi-tours dans `runtime.py`, HITL 3/2 options avec état `awaiting_confirmation` et route `approval` scopée, audit session, tests `test_nex_agent_tools.py`.
