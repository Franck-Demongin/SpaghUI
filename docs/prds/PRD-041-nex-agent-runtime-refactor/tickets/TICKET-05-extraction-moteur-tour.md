# TICKET-05 — Extraire le moteur de tour et découper `_run_turn`

- PRD : `PRD-041-nex-agent-runtime-refactor`
- Statut : validé
- Dépend de : T04
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-041 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Extraire le moteur de tour (démarrage, streaming, compaction, outils, commit,
arrêt, état en mémoire) hors d'`AgentRuntime` et découper `_run_turn`
(309 lignes) en étapes nommées, sans modifier les transitions ni les réponses
HTTP.

## Périmètre

- Extraire (relevé `runtime.py`) :
  - `start_turn`, `_run_turn`, `_consume_stream`, `_step_entry`,
    `_load_chat_history`, `_find_entry`, `_is_context_overflow_error`,
    `_provider_summary_call`, `_make_compaction_caller`, `_run_compaction`,
    `compact_session`, `_set_turn_stage`, `_ensure_ready_staged`,
    `_restore_turn_display`, `_overflow_compact`, `_commit_turn`,
    `turn_state`, `stop_turn`, `_prune_turns` (~900+ lignes) ;
  - session helpers associés si nécessaire (`edit_user_message` reste
    public ; la découpe peut extraire des briques).
- Créer `turn_runner.py` (et éventuellement `turn_state.py` pour le
  cycle de vie/sérialisation des tours en mémoire et leur verrou) ; le
  runner reçoit l'état partagé/store/tools/compaction via une interface
  étroite, sans dépendre d'`AgentRuntime`.
- **Découper `_run_turn`** en étapes nommées et testables (proposition) :
  préparation du contexte et matérialisation de l'entrée user ; boucle de
  compaction seuil ; appel provider/stream ; gestion finish `length`/overflow
  ; boucle d'outils ; finalisation/commit. Mutualiser les blocs répétés de
  reset après compaction (`_load_chat_history` + remise à zéro des variables
  de tour) dans un helper unique. Objectif : aucune méthode > ~80-100 lignes.
- `AgentRuntime` conserve ses méthodes publiques (`start_turn`,
  `compact_session`, `turn_state`, `stop_turn`, `edit_user_message`,
  `last_assistant`…) par délégation fine.
- Adapter les tests existants qui appellent `_run_turn`, `_consume_stream`,
  `_run_compaction`, etc. vers le nouveau module ou la façade ; préserver les
  scénarios couverts (compaction seuil/overflow, tools, édition, stop).

Hors périmètre : changer la logique de compaction (`compaction.py`),
projection/contexte (`context*.py`), le format JSON des tours/stats, ou les
messages user-facing ; release/lifecycle + prompts (T06).

## Plan d'attaque

- Contexte / faits observés : `_run_turn` 309 lignes, trois blocs de reset
  quasi identiques, boucles imbriquées `for`/`while True` ; tests runtime
  existants (compaction, tool truncation, read_resource, code context,
  chat edit) sont la référence de comportement.
- Étapes :
  1. Cartographier l'état de tour et les transitions actuelles ; écrire la
     liste des étapes et des invariants (quand `turn` est publié, quand la
     session est commitée, gestion cancel/stop, compaction).
  2. Extraire l'état/verrou des tours puis le runner (déplacement à
     l'identique d'abord), `AgentRuntime` déléguant.
  3. Découper `_run_turn` en étapes nommées dans le runner ; supprimer les
     duplications de reset ; vérifier ligne à ligne la parité de contrôle.
  4. Migrer les tests privés ; ajouter des tests ciblés pour les étapes
     extraites (compaction seuil, overflow, boucle outils, stop) si la
     couverture ne le fait pas déjà via la façade.
- Vérification prévue : suites compaction/runtime/chat/code + headless ;
  scénario IRL (Chat + Code avec outils, compaction manuelle, stop en cours,
  édition et régénération).

## Critères d'acceptation

- [ ] PRD-041 validé par l'utilisateur (date) avant exécution.
- [ ] Moteur de tour dans son module, `_run_turn` découpé en étapes nommées
      (aucune méthode > ~80-100 lignes), reset post-compaction mutualisé.
- [ ] Transitions/comportement/JSON strictement identiques ; tests migrés et
      complétés au vert.
- [ ] Gates `custom_packs/tests` + `spaghui_app/tests` au vert ; traces et
      commit atomique `[PRD-041/TICKET-05]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `8b76ee6`.

- <Journal de reprise : étapes extraites, invariants vérifiés, tests
  ajoutés.>
