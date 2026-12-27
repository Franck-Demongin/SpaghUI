# TICKET-03 — Nœud `nex_agent`, routes et chat multi-tour

- PRD : PRD-007-nex-agent-poc
- Statut : validé
- Dépend de : TICKET-01, TICKET-02
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le nœud `nex_agent` (nom affiché `nexAgent`) expose un chat multi-tour
multi-providers utilisable depuis une modale du pack, avec sessions persistées
et sans exécuter le workflow global.

## Périmètre

- `custom_packs/nex/nex_agent/__init__.py` : `NODE` (`nex_agent`, champs
  `prompt`, `session_id`, `provider`, `model`, `thinking`, `prompt_profile` ;
  **sortie unique `prompt`**) et `process` (retourne le `prompt` stocké dans le
  nœud ; déterministe, aucun appel LLM ni lecture de session au run).
- Routes pack via `node_extensions.Routes` (`/api/nex_agent/*`) : catalogue
  providers/modèles (capacités, `local`, `key_present` seulement), lecture/écriture
  de config (sans clé), envoi d'un message (tâche de fond + polling), arrêt,
  reset, liste/chargement de sessions.
- Sessions : `data/nex_agent/sessions/` (JSON, sans secrets, fenêtre
  d'historique bornée, max 50 sessions) + reprise.
- UI `custom_packs/nex/web/nex_agent/index.js` : modale « Open APP » (précédent
  MetaPrompt) — conversation, sélection provider/modèle/thinking/profil,
  indicateur capacités (tool calling/streaming/thinking, local/cloud), statut,
  envoi/arrêt/reset, erreurs explicites ; ne s'ouvre jamais au rendu/ajout/
  redraw ; s'ouvre via « Open APP » ou au lancement d'un run si `prompt` vide
  et sortie reliée ; affiche le prompt validé dans la carte ; JS vanilla.
- `custom_packs/nex/__init__.py` : ajout `nex_agent` à `NODES` et
  `WEB_MODULES` (`nex_agent/index.js`).
- Tests sans réseau/GPU : `custom_packs/tests/test_nex_agent_routes.py`
  (fabrique mockée, sessions, polling, arrêt, absence de secrets).

Hors périmètre : profils/injection (T04), copie runtime/restart/IRL (T05),
outils agentiques, streaming token par token.

## Plan d'attaque

- Contexte / faits observés :
  - `node_extensions.py` : `Routes`/`ROUTES.get|post`, `web.json_response`,
    `Request` ; les routes de pack sont enregistrées par le chargeur de packs.
  - Précédent modale : `nodes/orion4d_metaprompt/web/*.js` (`Open APP`) et
    `custom_packs/nex/web/nex_loader/index.js` pour le branchement d'un panneau
    de nœud (`WEB_MODULES`).
  - `CustomNodesManager` charge `NODES`/`WEB_MODULES` au démarrage uniquement.
  - Serveur stdlib sans SSE : un tour de chat tourne dans un thread du pack,
    la modale poll une route d'état (pas de blocage HTTP long).
- Étapes :
  1. Définir le format de session et le stockage borné (`data/nex_agent/`,
     ignoré par git) ; aucune clé ni en-tête sensible dans les fichiers.
  2. Implémenter le gestionnaire de tours : un tour actif par session, lecture
     du flux normalisé du provider, accumulation des deltas
     (`reasoning`/`content`/`tool_call`), arrêt coopératif (`checkpoint`) ;
     conserver l'usage pour affichage éventuel.
  3. Routes : lister providers/modèles (via fabrique T01/T02), envoyer/arrêter/
     reset, charger/lister sessions ; valider toutes les entrées ; erreurs
     explicites (provider absent, clé manquante, provider injoignable).
  4. Nœud `nex_agent` : `NODE` + `process` ; champ `prompt` (stocké dans le
     workflow) + `session_id`/`provider`/`model`/`thinking`/`prompt_profile` ;
     sortie unique `prompt` renvoyant `params.prompt` (révision 2026-12-27).
  5. UI modale : conversation, sélecteurs, badges capacités, poll ~200 ms,
     gestion d'erreurs, pas de dépendance externe.
  6. Tests : routes avec mocks (tour simulé, poll, stop, reset, session
     persistée/rechargée, `key_present` sans clé, provider inconnu → 4xx),
     `process` du nœud.
- Vérification prévue : `.venv/bin/python -m unittest discover -s custom_packs/tests`
  + `unittest discover -s spaghui_app/tests` ; test manuel navigateur possible
  après copie runtime/restart en T05.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-27) avant exécution.
- [x] `nex_agent` enregistré dans `NODES` du pack, `describe()` valide.
- [x] Chat multi-tour fonctionnel via routes/polling sur fabrique mockée ;
      aucune exécution du workflow global.
- [x] Sessions persistées/reprises bornées, sans secrets.
- [x] Aucune clé API renvoyée par une route ou écrite dans un fichier/log.
- [x] Tests ajoutés/verts ; gates pack + cœur au vert.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit atomique
      `[PRD-007/TICKET-03]`.

## Notes / décisions

- `custom_packs/nex/nex_agent/__init__.py` : `NODE` `nex_agent` (nom
  `nexAgent`, champs `prompt`/`session_id`/`provider`/`model`/`thinking`/
  `prompt_profile`, sortie unique `prompt`), `process` renvoie `prompt` stocké
  (révisé 2026-12-27 : plus de `text`/`messages_json`, plus de lecture de
  session au run).
- `custom_packs/nex/agent/sessions.py` : stockage JSON borné sous
  `data/nex_agent/sessions/` (20 messages, 50 sessions, écriture atomique,
  identifiants validés, aucun secret).
- `custom_packs/nex/agent/runtime.py` : fabrique mise en cache (rechargée si
  `settings.toml` change), tours en tâche de fond (thread par tour), polling
  d'état, arrêt coopératif, garde-fou local inter-tours, libération
  Ollama/serveurs managés, sessions.
- `custom_packs/nex/agent/routes.py` : `GET providers/sessions/session/poll`,
  `POST session/new|reset|delete`, `chat`, `stop`, `release` ; erreurs JSON
  explicites, jamais de clé renvoyée (`key_present` booléen seulement).
- `custom_packs/nex/web/nex_agent/index.js` : mini-panneau + modale « Open APP »
  (chat, sélecteurs provider/modèle/thinking/profil, badges capacités, polling
  200 ms, send/stop, sessions, release local models) ; JS vanilla.
- `custom_packs/nex/__init__.py` exporte `ROUTES`, `NODES` (+`nex_agent`) et
  `WEB_MODULES` (`nex_agent/index.js`) ; test existant `test_nex_loader`
  ajusté pour le nouveau module web.
- Tests : `custom_packs/tests/test_nex_agent_routes.py` (10 tests) ; pack
  68/68 ; JS validé `node --input-type=module --check`.
- Écart assumé : le polling renvoie l'état accumulé (`content`/`reasoning`/
  `status`) plutôt qu'une liste d'évènements ; T04 ajoute les profils, la
  validation stricte et le stockage du prompt validé dans le nœud (révision
  2026-12-27 : l'injection MCP est retirée).
