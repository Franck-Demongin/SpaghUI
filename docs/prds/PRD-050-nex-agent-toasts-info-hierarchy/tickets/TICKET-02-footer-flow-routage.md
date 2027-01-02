# TICKET-02 — Footer flow partagé et routage des messages Chat/shell

- PRD : PRD-050-nex-agent-toasts-info-hierarchy
- Statut : à faire
- Dépend de : TICKET-01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter avant que PRD-050 soit `validé`.

## Objectif (atomique)

Mettre en place la taxonomie et le footer flow partagé, puis migrer Chat +
modules partagés + shell/modal : le footer n'affiche que le déroulement du flux,
les messages ponctuels passent par les toasts sans doublon.

## Périmètre

- `atelier-template.js` / CSS : footer flow structuré neutre (remplace le texte
  libre et le slot `.nxa-slot-notifications` vide) ; contrat générique ateliers.
- `chat.js`, `shared/composer-attachments.js`, `shared/message-actions.js`,
  `index.js`, `shared/modal-controls.js`, `shared/format.js` : routage
  flow/toast/inline, suppression des doublons status+toast, `Done`/`Stopped`
  à trancher.
- Tests statiques/headless Chat, composer attachments, édition, message
  actions, web tools, notifications, shell/template, design tokens.

Hors périmètre : migration complète Prompt/Code legacy (inventoriée/backlog),
Toast component (T01), cœur SpaghUI, backend tour (sauf clarification besoin
champ flow).

## Plan d'attaque

- Contexte / faits observés : inventaire PRD-050 §2 ; `chat.js` mélange
  phases de tour et succès/erreurs dans `setStatus` et double certains
  événements via `notify` ; `composer-attachments` et `message-actions`
  émettent statut+toast ; Prompt/Code legacy utilisent leurs propres
  `.nxa-status`/`.nxa-code-status` ; `.nxa-slot-notifications` est vide.
- Étapes :
  1. Définir le contrat footer flow (champ/phase/label/detail/profile/busy)
     et l'API du gabarit (`setFlowStatus`/équivalent) neutre sans classes
     error/success ; supprimer/remplacer le slot notifications vide.
  2. Router Chat : phases de tour et progression d'activité (upload) dans le
     footer ; succès/warnings/alertes/infos ponctuels dans les toasts ;
     supprimer les doubles `setStatus(..., true)`+`notify` ; conserver inline
     warnings modèle/vision, édition/validation, busy, HITL, micro-feedback
     copie, mini-carte, sélection/footer.
  3. Router shell/modal : refresh providers/release local/gate validation/
     entrées liées en toasts (résultats/erreurs), progressions bloquantes
     conservées ; supprimer le fallback `window.notice` restant.
  4. Mettre à jour tests headless/statiques (un message = une destination,
     footer sans succès/erreur, toasts ponctuels, non-régression Chat/
     Prompt/Code, pièces jointes/édition/web tools).
  5. Consigner la table de routage finale et le suivi Prompt/Code legacy.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_session_search.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_composer_attachments.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_edit_ui.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_web_tools.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_message_actions.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_shell.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  `node --check custom_packs/nex/web/nex_agent/ateliers/chat.js`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Footer flow de la zone de chat : uniquement déroulement (phases tour/
      activité), aucune erreur/succès/alerte, plus de slot notifications vide.
- [ ] Messages ponctuels Chat + modules partagés + shell/modal routés vers
      les toasts sans doublon ; zones inline listées conservées.
- [ ] `Done`/`Stopped` et « preffil » traités conformément à la décision
      validée ; aucune régression Chat/Prompt/Code.
- [ ] Aucun appel navigateur à `window.notice` ; cœur SpaghUI intact.
- [ ] Gate ciblée du ticket au vert + tests ajoutés/mis à jour.
- [ ] Commit atomique référencé `[PRD-050/TICKET-02]`.

## Notes / décisions

- À compléter à l'exécution.
