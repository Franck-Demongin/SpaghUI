# TICKET-04 — Intégration runtime, documentation et validation IRL

- PRD : PRD-008-nex-agent-ui-polish
- Statut : validé
- Dépend de : TICKET-01, TICKET-02, TICKET-03
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-008
> et vérification des tickets par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

Le pack `nex` avec entrées, polish UI et statistiques est copié dans le runtime,
documenté, validé par smoke headless et IRL borné, prêt pour la clôture du
PRD-008.

## Périmètre

- Copie runtime `custom_packs/nex/` → `data/custom_nodes/nex/` (ignorée) ;
  rappel : redémarrage SpaghUI pour le code pack, reload page pour le JS.
- Documentation :
  - `custom_packs/nex/nex_agent/README.md` : entrées `source_prompt` /
    `instructions` (champs + sockets, priorité valeur liée, injection system
    prompt chat/reformatage), bouton unique Envoyer/Arrêter, textarea 3→10
    lignes, statistiques (source par provider, fallback estimé/`—`),
    historique (50 sessions / 20 messages / purge mtime / sélecteur) ;
  - `custom_packs/nex/README.md`, `custom_packs/README.md` si besoin ;
  - `CHANGELOG.md`, `STATUS.md`, PRD/tickets, `docs/prds/README.md`.
- Validation IRL bornée :
  - smoke headless Firefox sur le serveur local : zones
    `source_prompt`/`instructions` éditables et persistées + valeur liée
    prioritaire (test avec un nœud text câblé si possible) ; injection visible
    dans system prompt (via réponse ou test mocké) ; bouton unique + bascule
    Envoyer/Arrêter ; textarea dimensions/scroll ; streaming non régressé ;
    stats affichées sous la réponse et après reload ;
  - vérification Python : `unittest discover -s custom_packs/tests`,
    `unittest discover -s spaghui_app/tests`, `node --input-type=module
    --check` ;
  - IRL utilisateur : chat avec prompt à améliorer + instructions, Valider,
    session rechargée avec stats visibles ; Ollama/OpenCode/PolyStrata selon
    disponibilité ; aucune modification hors périmètre (`git status`).
- Clôture PRD sur validation utilisateur.

Hors périmètre : modification du cœur, nouveaux providers/profils, changement
des limites de sessions sans décision, outils agentiques.

## Plan d'attaque

- Étapes :
  1. Compléter README + docs/CHANGELOG/STATUS/PRD/tickets.
  2. Copier runtime et lancer gates complètes.
  3. Smoke headless + IRL borné (durées courtes), consigner preuves et limites
     (stats indisponibles par provider, etc.).
  4. Corriger les écarts dans le périmètre pack, puis clôture sur accord
     utilisateur.
- Vérification prévue : gates + smoke + IRL ; `git status` limite les fichiers
  modifiés à `custom_packs/nex/`, `custom_packs/tests/`, docs et runtime `data/`.

## Critères d'acceptation

- [x] PRD parent validé et tickets vérifiés par l'utilisateur (2026-12-27).
- [x] Runtime copié ; entrées/UI/stats opérationnels vérifiés en smoke headless (serveur test 8190).
- [x] IRL utilisateur consigné + ajustements intégrés (auto-grow, icônes, stats, badges, entrées repliables) ; validation finale 2026-12-27 (« Je valide »).
- [x] Gates vertes (pack 102/102 + cœur 168/168 + JS) ; documentation et traces à jour.
- [ ] Validation IRL utilisateur ; commit `[PRD-008/TICKET-04]` ; clôture PRD.

## Notes / décisions

Correctif post-clôture (2026-12-27) : un champ lié pouvait rester vide avec le
badge « connecté au graphe » lorsque `/api/node-parameters/resolve` échouait
(ex. serveur en attente de redémarrage → HTTP 409) : l'erreur était avalée
silencieusement. `resolveInputs` mémorise désormais l'erreur, le badge indique
« connecté — résolution impossible », le statut affiche l'erreur et Envoyer /
Valider s'arrêtent au lieu d'envoyer des entrées vides. Serveur redémarré
ensuite ; vérifié en headless (instructions liées résolues).

Technique OK (2026-12-27, mode autonome) :
- README nœud mis à jour (entrées `source_prompt`/`instructions`, bouton
  Envoyer/Arrêter, textarea 3→10 lignes, stats, historique 50/20, routes).
- Runtime recopié ; gates : pack 102/102, cœur 168/168, JS valide.
- Smoke headless Firefox (serveur de test 8190, profil neuf) : entrées
  persistées et transmises ; socket `source_prompt` câblée depuis un nœud
  `text` → champ résolu/disabled + badge « connecté » ; bouton unique
  send→stop→send + clic Arrêter (`Stopped.`) ; textarea rows=3, min 72px /
  max 198px, `overflow:auto`, `resize:vertical` ; stats
  `durée 0:00:06.102 · entrée 77 tok · sortie 482 tok · 128.8 tok/s`
  conservées après fermeture/réouverture.
- Retour utilisateur intégré (`6139b35`) : auto-grow textarea 3→10 lignes,
  bascule d'icône Envoyer/Arrêter via `toggleAttribute` (SVG), durée adaptative
  + `E/S x/y tokens`, badges allégés/espacés, `<details>` d'entrées replié par
  défaut. Validation finale utilisateur 2026-12-27 (« Je valide ») : T04 et
  PRD-008 clôturés.
