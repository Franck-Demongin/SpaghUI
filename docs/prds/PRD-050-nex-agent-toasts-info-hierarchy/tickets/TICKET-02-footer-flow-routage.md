# TICKET-02 — Footer flow partagé et routage des messages Chat/shell

- PRD : PRD-050-nex-agent-toasts-info-hierarchy
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-050 validé le 2027-01-02 (mode autonome).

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
  dans le footer.
- `custom_packs/nex/nex_agent/turn_runner.py` : phase `prefill` exposée
  après chargement modèle avant le premier événement streamé/étape provider
  suivante ; `shared/format.js` libellé `Prefill…` ; tests de tour.
- Tests statiques/headless Chat, composer attachments, édition, message
  actions, web tools, notifications, shell/template, design tokens.

Hors périmètre : **modification de Prompt/Code legacy** (code legacy non
modifié ; bénéficieront des composants au portage), Toast component (T01),
Cœur SpaghUI, autres changements backend hors phase `prefill`.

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
  2. Backend `turn_runner.py` : poser `turn["phase"] = "prefill"` après
     `ensure_ready`/avant l'itération du stream (et avant chaque appel
     provider d'étape suivante), passer à thinking/generating au premier
     événement ; libellé `Prefill…` dans `shared/format.js` ; `Done`/`Stopped`
     restent des états de flow footer.
  3. Router Chat : phases de tour et progression d'activité (upload) dans le
     footer ; succès/warnings/alertes/infos ponctuels dans les toasts ;
     supprimer les doubles `setStatus(..., true)`+`notify` ; conserver inline
     warnings modèle/vision, édition/validation, busy, HITL, micro-feedback
     copie, mini-carte, sélection/footer.
  4. Router shell/modal : refresh providers/release local/gate validation/
     entrées liées en toasts (résultats/erreurs), progressions bloquantes
     conservées ; supprimer le fallback `window.notice` restant.
  5. Mettre à jour tests headless/statiques (un message = une destination,
     footer sans succès/erreur, toasts ponctuels, non-régression Chat/
     Prompt/Code, pièces jointes/édition/web tools).
  6. Consigner la table de routage finale ; ne toucher aucun fichier Prompt/Code legacy.
- Vérification prévue (commandes exactes) :
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_chat.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_session_search.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_composer_attachments.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_edit_ui.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_web_tools.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_message_actions.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_shell.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_routes.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_ui_ateliers.py'`
  `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_design_tokens.py'`
  `node --check custom_packs/nex/web/nex_agent/ateliers/chat.js`
  `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur le 2027-01-02.
- [x] Footer flow de la zone de chat : uniquement déroulement (phases tour/
      activité), aucune erreur/succès/alerte, plus de slot notifications vide.
- [x] Messages ponctuels Chat + modules partagés + shell/modal routés vers
      les toasts sans doublon ; zones inline listées conservées.
- [x] `Done`/`Stopped` affichés dans le footer flow ; phase `prefill`
      observable backend + affichée dans le footer ; aucune régression
      Chat/Prompt/Code (legacy non modifié).
- [x] Aucun appel navigateur à `window.notice` ; cœur SpaghUI intact.
- [x] Gate ciblée du ticket au vert + tests ajoutés/mis à jour.
- [x] Commit atomique référencé `[PRD-050/TICKET-02]`.

## Notes / décisions

- Exécuté le 2027-01-02 : phase backend `prefill` ajoutée dans
  `turn_runner._call_provider_step` (après chargement, avant chaque stream)
  + libellé `Prefill…` dans `shared/format.js` ; nouveau composant partagé
  `shared/flow-status.js` (`FLOW_PHASES`, `createFlowStatus`, neutre sans
  classes error/success) branché dans `atelier-template.js` via
  `setFlowStatus` ; slot `.nxa-slot-notifications` vide supprimé
  (`ATELIER_SLOT_NAMES`, template, chats/tests alignés) ; routage Chat :
  phases de tour/progression dans le footer, succès/warnings/alertes/infos en
  toasts, doublons supprimés, `Done`/`Stopped` en footer, validation d'édition
  inline conservée sans toast ; `composer-attachments` : progression en flux,
  succès/refus/erreurs en toasts ; `message-actions` erreur copie en `alert` ;
  `index.js` : refresh/release/validation workflow en toasts, `setModalStatus`
  conservé pour Prompt legacy non modifié ; fallback `window.notice` absent ;
  tests headless/statiques migrés (composer, édition, message actions, loading
  spinner avec `Prefill…`, chat/shell/template/web structure/tokens) et
  `test_nex_agent_routes.py` étendu (`prefill`).
