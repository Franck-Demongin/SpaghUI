# TICKET-01 — Contrat d'atelier déclaratif et atelier Chat backend

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Exposer les capacités déclaratives des ateliers et enregistrer l'atelier Chat
côté backend (routes scopées, sessions isolées, ordre `chat`, `prompt`, `code`),
avec `chat` comme atelier par défaut du core (plus de fallback legacy `prompt`).

## Périmètre

- `custom_packs/nex/nex_agent/ateliers/base.py` : ajouter au contrat `Atelier`
  des capacités explicites (map nom → booléen) couvrant `sessions`, `sidebar`,
  `attachments.images`, `attachments.text`, `tools`, `web.search`, `web.fetch`,
  `prompt_profiles`, `sandbox`, `hitl`, `validation`, `compaction`,
  `outputs.finalize` ; les exposer dans `payload()` sous `capabilities` en
  **additif** (champs historiques `tools`, `uses_prompt_profiles`,
  `sandbox_workspace`, `hitl` conservés).
- `custom_packs/nex/nex_agent/ateliers/chat.py` + `prompts/ateliers/chat.md` :
  nouvel atelier `Chat` (`id="chat"`, `label="Chat"`, description, prompt
  système de chat simple, `uses_prompt_profiles=False`, `sandbox_workspace=False`,
  `hitl=False`, allowlist initiale `("read_resource",)`, compaction).
- `custom_packs/nex/nex_agent/ateliers/__init__.py` : enregistrer Chat en
  premier (`chat`, `prompt`, `code`) ; `DEFAULT_ATELIER = "chat"` et
  `normalize_atelier("")` → `chat` ; `prompt`/`code` restent des ateliers
  valides quand ils sont explicites ; aucun atelier `legacy` (les sessions
  existantes vivent hors racine, T02).
- `custom_packs/nex/nex_agent/routes.py` : supprimer la liste codée en dur
  `_ATELIER_IDS = ("prompt", "code")` et enregistrer les routes scopées depuis
  le registre (ordre/dérivation uniques) pour exposer `/api/nex_agent/chat/*`.
- `sessions.py` : aucune migration ; vérifier que `sessions/chat/` fonctionne
  avec le schéma v2, la configuration possédée par session (PRD-026) et la
  compaction existante.
- Tests : `custom_packs/tests/test_nex_agent_ateliers.py` (adapter l'ordre
  attendu `["chat", "prompt", "code"]`), `test_nex_agent_routes.py`,
  `test_nex_agent_session_config.py` ; nouveaux tests capacités/payload,
  routes Chat, session Chat isolée des ateliers Prompt/Code, normalisation par
  défaut vers `chat`, `prompt`/`code` explicites.

Hors périmètre : changement du défaut du nœud ou du front (T03), migration
legacy (T02), UI Chat (T09), outil PoC (T06), outils web (PRD-030),
suppression des ateliers `prompt`/`code`.

## Plan d'attaque

- Contexte / faits observés : `ateliers/base.py` 40 lignes, `ateliers/__init__.py`
  registre `PromptAtelier`/`CodeAtelier`, `routes.py:22`
  `_ATELIER_IDS = ("prompt", "code")` et boucle finale
  `for _atelier_id in _ATELIER_IDS: _register_atelier_routes(...)` ;
  `test_nex_agent_ateliers.py:135,292` attendent `["prompt","code"]`.
- Étapes : définir le contrat capacités et ses défauts par atelier → implémenter
  `ChatAtelier` + prompt système → enregistrer/ordonner → dériver les routes du
  registre → compléter les tests.
- Vérification prévue : tests qui échouent si Chat n'a pas ses routes/sessions
  isolées, si l'ordre n'est pas `chat, prompt, code`, si `normalize_atelier("")`
  ne renvoie pas `chat`, ou si les champs historiques du payload disparaissent.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] `list_ateliers_payload()` expose `chat`, `prompt`, `code` (ordre) avec un
      champ `capabilities` explicite et les champs historiques inchangés.
- [x] `/api/nex_agent/chat/*` existe (session new/get/config/chat/poll/stop/
      compact/sessions/delete...) et les sessions Chat sont stockées dans
      `sessions/chat/` sans accès croisé avec `prompt`/`code`.
- [x] Un atelier omis/vide normalise vers `chat` ; `prompt`/`code` explicites
      restent valides ; aucun atelier `legacy` n'est exposé.
- [x] Tests ajoutés/mis à jour ; gates `custom_packs/tests` et
      `spaghui_app/tests` au vert ; `node --check` non concerné.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket, `CHANGELOG.md` si
      notable, `docs/prds/README.md` si état changé.
- [x] Commit atomique référencé `[PRD-029/TICKET-01]`.

## Notes / décisions

- Proposition : capacités sous forme de dictionnaire (`sessions: true`,
  `attachments.text: false`, ...) pour exprimer autoriser **et** interdire
  explicitement ; `web.search`/`web.fetch` restent `false` en v1 (PRD-030).
