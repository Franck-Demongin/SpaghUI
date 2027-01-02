# TICKET-04 — Extraire les outils et la gestion HITL

- PRD : `PRD-041-nex-agent-runtime-refactor`
- Statut : validé
- Dépend de : T03
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-041 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Sortir d'`AgentRuntime` la construction du registre d'outils, l'exécution des
tool calls et le cycle d'approbation HITL vers un collaborateur dédié, en
conservant le comportement et les endpoints d'approbation.

## Périmètre

- Extraire (relevé `runtime.py`) :
  `_tools_for`, `approve_turn`, `set_auto_approve_owned`, `_needs_approval`,
  `_request_approval`, `_tool_error_text`, `_execute_tool_call`,
  `_tool_message_result`, `_tool_target_path` (~300 lignes).
- Créer un collaborateur (proposition : `tools/runner.py` ou
  `tools/approvals.py` + runner) qui reçoit l'accès nécessaire (registre,
  filesystem/sandbox, atelier, tour, verrou/état partagé injectés étroitement)
  sans dépendre d'`AgentRuntime`.
- `AgentRuntime` conserve ses méthodes publiques (`approve_turn`,
  `set_auto_approve_owned`, etc.) et sa gestion d'état de tour (le moteur de
  tour appellera le collaborateur outils).
- Adapter les tests existants qui appellent les méthodes privées
  (`_execute_tool_call`, `_request_approval`, `_tools_for`, etc. — fichier
  `test_nex_agent_poc_tool.py`, `test_nex_agent_code_atelier.py`,
  `test_nex_agent_web_tools_runtime.py`) vers le collaborateur ou la façade,
  en préservant l'assertion.

Hors périmètre : changer la politique HITL, la validation de chemins, les
messages d'erreur, le format des événements `tool_call` ; outils eux-mêmes
(`tools/filesystem.py`, `tools/web.py`) inchangés ; moteur de tour (T05).

## Plan d'attaque

- Contexte / faits observés : logique outils/HITL répartie dans ~10 méthodes
  du runtime ; tests unitaires couvrent les approbations et l'exécution
  d'outils, dont certains via méthodes privées ; `routes.py` appelle
  `approve_turn` et `set_auto_approve_owned`.
- Étapes :
  1. Cartographier les entrées/sorties des méthodes outils/HITL et leur accès
     à l'état `turn`/session/verrou.
  2. Créer le collaborateur, déplacer le code à l'identique, définir une
     interface étroite pour l'état de tour (callbacks ou objet partagé).
  3. Déléguer/réorganiser les appels depuis le moteur de tour et les routes.
  4. Migrer les tests privés vers le nouveau module ; passer les tests
     HITL/outils/Code/approbations.
- Vérification prévue : tests `poc_tool`, `code_atelier`,
  `web_tools_runtime`, routes d'approbation + suite complète ; scénario IRL
  Code (approbation once/session/reject) si accessible.

## Critères d'acceptation

- [ ] PRD-041 validé par l'utilisateur (date) avant exécution.
- [ ] Outils + HITL dans le collaborateur dédié ; `AgentRuntime`/routes
      gardent leur contrat public inchangé.
- [ ] Politique, messages et événements identiques ; tests migrés au vert
      sans perte d'assertion.
- [ ] Gates `custom_packs/tests` + `spaghui_app/tests` au vert ; traces et
      commit atomique `[PRD-041/TICKET-04]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `6a2588f`.

- <Journal de reprise : interface état de tour/verrou, tests migrés.>
