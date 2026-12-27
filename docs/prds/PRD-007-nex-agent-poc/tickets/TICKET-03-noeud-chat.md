# TICKET-03 — Nœud `nex_agent`, routes et chat multi-tour

- PRD : PRD-007-nex-agent-poc
- Statut : à faire
- Dépend de : TICKET-01, TICKET-02
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le nœud `nex_agent` (nom affiché `nexAgent`) expose un chat multi-tour
multi-providers utilisable depuis une modale du pack, avec sessions persistées
et sans exécuter le workflow global.

## Périmètre

- `custom_packs/nex/agent/__init__.py` : `NODE` (`nex_agent`, champs
  `session_id`, `provider`, `model`, `thinking`, `prompt_profile` ; sorties
  `text`, `messages_json`) et `process` (retourne le dernier texte assistant et
  l'historique borné sans secrets ; n'appelle pas le LLM au run sauf demande
  explicite — le chat vit dans les routes/UI).
- Routes pack via `node_extensions.Routes` (`/api/nex/agent/*`) : catalogue
  providers/modèles (capacités, `local`, `key_present` seulement), lecture/écriture
  de config (sans clé), envoi d'un message (tâche de fond + polling), arrêt,
  reset, liste/chargement de sessions.
- Sessions : `data/nex_agent/sessions/` (JSON, sans secrets, fenêtre
  d'historique bornée, max 50 sessions) + reprise.
- UI `custom_packs/nex/web/nex_agent/index.js` : modale « Open APP » (précédent
  MetaPrompt) — conversation, sélection provider/modèle/thinking/profil,
  indicateur capacités (tool calling/streaming/thinking, local/cloud), statut,
  envoi/arrêt/reset, erreurs explicites ; JS vanilla.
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
  4. Nœud `nex_agent` : `NODE` + `process` ; champs sans nom interdit par MCP
     (`mcpCanSet`) si nécessaire pour une future édition ; sorties `text` /
     `messages_json`.
  5. UI modale : conversation, sélecteurs, badges capacités, poll ~200 ms,
     gestion d'erreurs, pas de dépendance externe.
  6. Tests : routes avec mocks (tour simulé, poll, stop, reset, session
     persistée/rechargée, `key_present` sans clé, provider inconnu → 4xx),
     `process` du nœud.
- Vérification prévue : `.venv/bin/python -m unittest discover -s custom_packs/tests`
  + `unittest discover -s spaghui_app/tests` ; test manuel navigateur possible
  après copie runtime/restart en T05.

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] `nex_agent` enregistré dans `NODES` du pack, `describe()` valide.
- [ ] Chat multi-tour fonctionnel via routes/polling sur fabrique mockée ;
      aucune exécution du workflow global.
- [ ] Sessions persistées/reprises bornées, sans secrets.
- [ ] Aucune clé API renvoyée par une route ou écrite dans un fichier/log.
- [ ] Tests ajoutés/verts ; gates pack + cœur au vert.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit atomique
      `[PRD-007/TICKET-03]`.

## Notes / décisions

À remplir à l'exécution.
