# TICKET-03 — Prompts Prompt/Code, UI sans contrôles utilisateur, tool messages

- PRD : `PRD-025-nex-agent-compaction-resources`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2026-12-30

## Notes / décisions

- `PromptAtelier.tool_names = ("read_resource",)` (seul outil, read-only, pas
  de tools fichiers/HITL) ; `CodeAtelier` ajoute `read_resource` à ses outils ;
  `runtime._tools_for(atelier, record=...)` n'instancie `FilesystemTools` que si
  des outils fichiers sont présents.
- `prompts/system/agent.md` : consigne « appeler `read_resource` pour une
  ressource référencée au lieu de deviner ; image jointe si vision » ;
  `prompts/ateliers/code.md` mise à jour ; README.
- UI : **aucun contrôle utilisateur** (pas de boutons Réinjecter/Épingler, pas
  de bandeau d'épingles, pas de routes restore/pin) ; Prompt masque les
  messages internes `role=tool` dans l'historique et affiche la phase outil en
  bottom bar ; Code inchangé (tool déjà masqués).
- Tests : `test_nex_agent_ui_tool_resources.py` (2 tests, absence contrôles
  utilisateur + masquage tool + syntaxe JS), `test_nex_agent_code_atelier.py`
  ajusté (Prompt `read_resource`, Code + `read_resource`).
