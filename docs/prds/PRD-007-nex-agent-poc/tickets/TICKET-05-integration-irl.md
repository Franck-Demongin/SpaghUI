# TICKET-05 — Intégration pack `nex`, documentation et validation IRL

- PRD : PRD-007-nex-agent-poc
- Statut : validé
- Dépend de : TICKET-01, TICKET-02, TICKET-03, TICKET-04
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-007 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le pack `nex` avec `nex_agent` est copié dans le runtime, documenté et validé
par un smoke IRL borné (chat multi-tour multi-providers, libération locale,
flux **Valider** : profil texte et Ideogram JSON avec validation/reformatage,
sortie `prompt` utilisée dans un WF), gates vertes.

## Périmètre

- Documentation : `custom_packs/nex/README.md` (nœud ajouté),
  `custom_packs/nex/nex_agent/README.md` (configuration `settings.toml`, kinds,
  capacités, secrets, limites VRAM avec renvoi à
  `brain/notes/memoire-vram-ram-workflows.md`, utilisation modale (chat,
  Valider, auto-open si `prompt` vide, erreurs Pydantic, reformatage),
  attribution MIT AI_Studio) ; exemple de configuration sans secrets.
- Copie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (ignorée) +
  activation déjà en place dans `data/custom_nodes_manager.json` ; rappel du
  restart obligatoire.
- Validation IRL bornée et annoncée :
  - démarrage avec le pack chargé (vérifier la ligne `[Custom Nodes] nex … [OK]`) ;
  - chat multi-tour sur Ollama local (modèle texte installé) ;
  - second provider : OpenAI-compatible local ou OpenCode Go si une clé est
    disponible (sinon documenter comme non testé IRL) ; Polystrata si
    l'installation locale est prête ;
  - libération Ollama (`keep_alive: 0`) vérifiée via `/api/ps` avant/après ;
  - flux Valider : profil `text` → `prompt` stocké dans le nœud et visible
    dans la carte/au run via la sortie unique `prompt` ; profil
    `ideogram46_json` → succès direct si valide, erreur Pydantic affichée +
    reformatage LLM si invalide, aucune écriture si toujours invalide ;
    ouverture automatique de l'éditeur quand `prompt` est vide.
- Traces : `STATUS.md`, `CHANGELOG.md`, PRD §7, `docs/prds/README.md`, notes
  éventuelles dans `brain/` si connaissance durable nouvelle (limites VRAM,
  contrat bridge).

Hors périmètre : modifications du cœur, nouveaux profils/outils, benchmark de
performance long, téléchargement de modèle.

## Plan d'attaque

- Contexte / faits observés :
  - README/conventions du pack `nex` (`custom_packs/README.md`,
    `custom_packs/nex/README.md`) ; runtime ignoré sous `data/` ;
  - gates : `.venv/bin/python -m unittest discover -s custom_packs/tests`,
    `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
    `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda`
    (optionnel si CUDA disponible) ;
  - le restart du serveur est nécessaire pour charger le nouveau type de nœud
    (`CustomNodesManager` lit au démarrage).
- Étapes :
  1. Compléter README du pack + README du nœud + exemple `settings.toml`.
  2. Copier le pack dans `data/custom_nodes/nex/` ; vérifier l'activation ;
     redémarrer l'application (sur accord utilisateur si le serveur tourne en
     dev) et lire le log de chargement.
  3. Dérouler le smoke IRL borné (durées courtes, pas de gros modèle) et
     consigner les preuves (réponses, `/api/ps`, succès/undo injection).
  4. Corriger les éventuels écarts (dans le périmètre du pack uniquement) et
     mettre à jour tests/docs.
  5. Mettre à jour `STATUS.md`, `CHANGELOG.md`, PRD §7 et
     `docs/prds/README.md` ; clôturer le PRD sur accord utilisateur.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-27) avant exécution.
- [x] Pack chargé au démarrage sans erreur ; `nex_agent` visible dans la
      bibliothèque de nœuds.
- [x] Smoke IRL consigné : chat multi-tour Ollama local, OpenCode Go et
      PolyStrata validé par l'utilisateur.
- [x] Libération Ollama ciblée + déchargement PolyStrata doux observés ;
      aucune régression `nex_loader`/`nex_ksampler`.
- [x] Flux Valider validé (texte + JSON valide/invalide/reformaté + sortie
      `prompt` utilisée dans un WF) ; ajout/déplacement/redraw n'ouvrent jamais
      l'éditeur ; auto-open unique au run si sortie reliée + `prompt` vide ;
      pas d'auto-open si sortie non reliée ; plus d'injection MCP.
- [x] Gates vertes : tests pack (95/95) + cœur (168/168) ; aucune modification
      hors périmètre.
- [x] Traces mises à jour ; commit atomique `[PRD-007/TICKET-05]`.

## Notes / décisions

Clôture T05/PRD-007 (2026-12-27) : validation IRL utilisateur de l'ensemble du
flux (« tout fonctionne ») — chat/providers, Valider/sortie `prompt`, auto-open
au run, libération mémoire et sortie propre du serveur managé ; session
navigateur migrée. Gates finales : pack 95/95, cœur 168/168, JS valide.

Migration session navigateur (2026-12-27, incident IRL) : « Could not restore the
preserved session. Autosave is paused » + app vierge à chaque rechargement.
Cause confirmée en lisant la session Firefox (`spaghui.workflow-session`,
décompressée snappy) : l'onglet « Workflow 7 » contenait encore une connexion
depuis l'ancienne sortie `nex_agent.text` (supprimée au profit de `prompt`) vers
`display_any.value` ; `restoreWorkflow` lève « invalid connection », préserve la
session sans la restaurer et met l'autosave en pause. Correctif custom-only :
migration au chargement du module web (avant `restoreSession`) qui réécrit les
liens sortants legacy `nex_agent` (`text`/`messages_json` → `prompt`) dans
`localStorage` et `sessionStorage`. Vérifié sur la session réelle de
l'utilisateur en Firefox headless : 5 onglets restaurés, bannière de récupération
masquée, plus aucun port legacy. Le warning `GET /api/nex_agent/poll · 404` est
indépendant : ancien onglet resté ouvert qui pollait un tour perdu au
redémarrage du serveur ; disparaît au rechargement.

Déchargement doux PolyStrata + mort avec SpaghUI (2026-12-27, retour IRL) : le
kill du serveur managé à la fermeture était trop violent. Le déchargement passe
par `POST /api/models/unload` (statuts `unloaded`/`not loaded`/`busy`/
`unsupported` ; VRAM rendue, serveur conservé, rechargement paresseux à la
requête suivante ; fallback stop seulement si endpoint indisponible ou
processus mort). Lancement managé avec `STRATA_EXIT_WITH_PARENT=1` (+
`STRATA_EXECV=1`) pour que le parentwatch PolyStrata termine le serveur — et son
moteur via `serve/lifeline` — quand le processus SpaghUI disparaît, même en cas
de kill/crash. Tests pack 95/95. Le bouton « Release local models » décharge
désormais aussi les modèles managés (`all: true`).

Libération mémoire (2026-12-27, retour test IRL) : le serveur PolyStrata managé
et les modèles Ollama restaient chargés après fermeture de l'éditeur/run
(observé : `strata-poly` ~20 Go RSS). Correctifs : suivi des paires locales
utilisées (`_touched_local`) ; `release()` ciblé par défaut (Ollama
`release_ollama_model` par modèle + arrêt du serveur managé possédé),
`all=True` pour le bouton « Release local models » ; libération automatique à
la fermeture de l'éditeur (Close/clic extérieur/Valider), sur `pagehide`, et
quand `nex_agent.process()` est évalué par un WF (avant la génération aval) ;
route `/api/nex_agent/release` accepte `all`. Tests pack 92/92.

Boutons désactivés après validation (2026-12-27, test IRL) : `validatePrompt`
désactivait Send/Valider puis fermait la modale sans les réactiver ; à la
réouverture (modale persistante) les boutons restaient grisés. Centralisation
via `syncControls(state)` (état `turn`/`starting`/`validating`) appelé à
l'ouverture, après validation, envoi, arrêt et polling ; boutons réinitialisés
avant fermeture.

Machine à états modale + déclenchement au run (2026-12-27, retour test UI) :
l'auto-open au rendu était la cause des ouvertures incessantes (redraws
recréent les panneaux, `existingModal.show()` et `AUTO_OPENED` au niveau page).
Réécriture de la partie web : état par nœud au niveau module (jamais dans la
closure du rendu), `render()` ne touche plus la visibilité de la modale,
`close()` persiste, nettoyage sur retrait nœud/onglet, `process()` lève
`NEX_AGENT_EMPTY_PROMPT` si `prompt` vide. Watcher `/api/queue` uniquement si
`prompt` vide + sortie `prompt` reliée en aval + modale fermée ; ouverture
automatique une seule fois quand un run échoue avec le marqueur du nœud ; pas
d'auto-open si sortie non reliée (y compris nœud sélectionné comme cible).
Tests Python mis à jour (process fail-fast).

Implémentation du flux révisé (2026-12-27) : sortie unique `prompt` stockée
dans le nœud, bouton **Valider** dans l'éditeur, validation stricte
déterministe façon Pydantic + un reformatage LLM sur échec structuré,
auto-open si `prompt` vide, suppression de l'injection MCP (`bridge.py`,
`/targets`, `/apply`) ; tests pack 90/90, JS valide, runtime recopié. Reste le
smoke IRL du nouveau flux (Valider texte + Ideogram JSON + sortie prompt dans
un WF) après redémarrage SpaghUI.

Révision du flux (2026-12-27, retour utilisateur) : l'injection MCP « Apply to
node » est retirée du PoC (fragile/compliquée/contre-productive). Nouveau flux :
chat → **Valider** → validation stricte déterministe (erreurs Pydantic-style) →
si profil structuré invalide, un appel LLM de reformatage avec le message
d'erreur puis re-validation → écriture de `prompt` dans le nœud et fermeture de
l'éditeur ; auto-open si `prompt` vide ; sortie unique `prompt` utilisée au run
sans LLM. Tests IRL du nouveau flux à refaire après implémentation.

Cibles d'injection (2026-12-27, test UI) : l'onglet actif était vide ou
plusieurs éditeurs partageaient MCP Live (`Multiple editors are sharing`) →
liste de cibles vide. Correctifs : `select_editor` (action `list_editors`,
choix de l'éditeur focalisé/visible, erreur explicite si ambigu) transmis à
`inspect_tab`/`edit_tab` ; aide visible dans la modale, sélection automatique du
premier champ cible, message clair si aucun champ texte éditable.

Attente de readiness PolyStrata (2026-12-27, test IRL) : après lancement managé,
le pack attend désormais que `/health` réponde puis que `/v1/models` confirme le
modèle chargé (timeout borné 180 s, arrêt propre si le processus meurt ou
expire) au lieu de lancer la requête chat immédiatement (cause du
`Connection refused` transitoire). Lancement avec `STRATA_EXECV=1` pour que
SIGTERM atteigne le vrai serveur. Tests ajoutés (timeout, sortie immédiate,
env).

Simplification (2026-12-27, retours IRL) : un seul provider `polystrata` dans
`data/nex_agent/settings.toml` (`polystrata-4` retiré, gestion du serveur
managé à revoir plus tard) ; UI : thinking affiché au-dessus de la réponse dans
un conteneur limité en hauteur (140 px, scroll) avec auto-scroll pendant le
stream.

Bug URL chat/completions corrigé (2026-12-27, test IRL) : `chat_url()` utilisait
`derive_url()` qui retire le suffixe `/v1` → opencode-go et polystrata
appelaient `/chat/completions` au lieu de `/v1/chat/completions` (HTTP 404) ;
Ollama natif n'était pas touché car il dérive `/api/chat` explicitement.
Aligné sur AI_Studio (`base_url + "/chat/completions"`), tests ajoutés.

Réutilisation config AI Studio (2026-12-27, retour test IRL) : `data/nex_agent/
settings.toml` reprend désormais la section `[providers]` d'AI Studio (ollama,
polystrata, polystrata-4, opencode-go) ; le chargeur `.env` lit aussi
`~/.config/ai-studio/.env` (précédence process > explicite > `.env` racine >
`data/nex_agent/.env` > voisin `NEX_AGENT_SETTINGS` > AI Studio) ; chemin de
settings avec repli sur `~/.config/ai-studio/settings.toml` si le fichier local
est absent. Vérifié : `opencode-go` `key_present=True`, 21 modèles ; polystrata
2 modèles ; 87 tests pack OK ; aucune clé dans le payload. Redémarrage SpaghUI
requis pour charger le nouveau code env/config du pack.

Bug UI corrigé (2026-12-27, test IRL) : le chat affichait « Sending… » sans
réponse alors que le serveur avait répondu et persisté la session. Cause :
`send()` appelait `context.setParams(...)` avant le POST, ce qui déclenchait un
redraw du canevas ; `onDispose` arrêtait le polling et le flag `disposed`
faisait sortir `send()`/`poll()` avant l'affichage. Correctif : la modale
survit au redraw (`onDispose` ne stoppe plus le polling, plus de retour anticipé
sur `disposed`, `MODALS` réaffiche la modale sans refresh) ; JS validé
`node --input-type=module --check`, runtime recopié. Recharger la page
navigateur pour prendre le JS.

Renommage de cohérence (2026-12-27, avant tests IRL) : sous-dossier
`custom_packs/nex/agent/` → `custom_packs/nex/nex_agent/` (convention
`<type>` du pack), imports/tests/docs ajustés, routes `/api/nex_agent/*` ;
runtime recopié.

Fait le 2026-12-27 (mode autonome PRD-007) :

- Documentation : `custom_packs/nex/nex_agent/README.md` (settings, kinds, capacités,
  secrets, profils, injection, limites VRAM, routes, dépannage) +
  `custom_packs/nex/nex_agent/settings.example.toml` ; READMEs
  `custom_packs/nex/README.md` et `custom_packs/README.md` mis à jour.
- Copie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (ignorée) ;
  `data/custom_nodes_manager.json` a déjà `"enabled": ["nex"]`. Fichier runtime
  `data/nex_agent/settings.toml` créé depuis l'exemple (Ollama
  `lfm3-omni:latest` ; providers cloud/polystrata en commentaire).
- Vérification d'import du pack runtime (même mécanisme `spec_from_file_location`
  que le manager) : `NODES` = `nex_agent`, `nex_ksampler`, `nex_loader` ;
  12 routes ; `WEB_MODULES` OK ; `NODES['nex_agent'].describe()['name']` =
  `nexAgent`.
- IRL borné sans perturber le serveur en cours (sans redémarrage) :
  - providers réels chargés depuis `data/nex_agent/settings.toml` (Ollama) ;
    inventaire filtré : 29 modèles éligibles (ex. `d3:4b` exclu car sans
    `completion`/`tools`, comportement attendu) ;
  - chat réel Ollama `lfm3-omni:latest` (prompt « Réponds uniquement par le mot
    OK. », `max_tokens=16`, `thinking=off`) → réponse `OK` en 10,18 s
    (20 tokens prompt / 2 générés) ;
  - `release_ollama_models` → `['lfm3-omni:latest']` déchargé, `/api/ps` vide ;
  - bridge éditeur en lecture seule (`editable_targets`) : 26 champs texte
    cibles listés sur l'onglet actif (MCP Live actif) — aucune écriture faite
    dans le graphe de l'utilisateur.
- Reste à valider avec l'utilisateur (IRL live) : redémarrage de SpaghUI pour
  charger le nouveau type de nœud, apparence/utilisation de la modale, chat
  depuis l'UI, injection `Apply to node` + undo dans un onglet ouvert, repli
  copie avec MCP désactivé, second provider si clé disponible. C'est l'objet du
  rendez-vous de test ; T05 reste `en cours` et PRD-007 `en cours` d'ici là.
