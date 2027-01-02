# STATUS — SpaghUI (fork local)

> **Point de reprise unique du projet** (C-005) : état courant + prochaine action.
> Protocole : `AGENTS.md`, `docs/PROCESS.md`. Conventions : `CONVENTIONS.md`.
> Vivier d'idées : `BACKLOG.md`. Dernière mise à jour : 2027-01-02.
>
> **Règle de minceur** : ≤ ~150 lignes, pas d'historique (→ `git log`,
> `CHANGELOG.md`, dossiers PRD/études, `brain/`).

## État courant

- **Fork et outillage** : `origin` = `Franck-Demongin/SpaghUI` (inscriptible),
  `upstream` = `orion4d/SpaghUI` (lecture seule), `main` = intégration locale,
  worktree PR `/home/franck/Dev/SpaghUI-upstream`, hook pré-commit lint brain
  actif (`core.hooksPath = scripts/git-hooks`).
- **Base amont** : SpaghUI **`0.1.9`** synchronisée le 2027-01-01 (merge
  `--no-ff` du tag `0.1.9` `b325c97`, commit `403d780`, tag de repli
  `pre-upstream-0.1.9` sur `10df675` ; `VERSION` = `0.1.9`). Travaux locaux
  antérieurs consolidés dans `10df675`. Aucune dépendance modifiée :
  `requirements.txt` re-pinné `torch==2.16.0` / `torchvision==0.29.2` +
  `pyproject.toml`/`uv.lock` cu132 conservés (pins amont 2.15 non appliqués).
  Nouveautés utiles : `context.submitWorkflow()` additif, `run-submission.js`
  async/params différés, `https_client.py` SSL Windows. Repli possible :
  `git reset --hard pre-upstream-0.1.9`. Push `origin` non effectué.
- **Modèles partagés** : `data/model_paths.json` pointe
  `/home/franck/Applications/ComfyUI/models` (+ override `BiRefNet`) — voir
  `brain/notes/modeles-partages-comfyui.md`.
- **Custom nodes** : pack actif `nex` — `nex_loader` (source d'image MCP,
  masque, aperçu cliquable + glisser-déposer) et `nex_ksampler` (KSampler
  drop-in + Krea 2 FP8 scaled + matmul FP8 natif) ; source `custom_packs/nex/` (un sous-dossier
  par nœud), doc `custom_packs/README.md` + READMEs, runtime
  `data/custom_nodes/nex/` activé dans `data/custom_nodes_manager.json`.
- **Moteur externe Basalt** : `~/Dev/Basalt/` (v0.12.0, packs
  Qwen4-35B-A3B STQ 4.000 bpw `configs/qwen4-stq40.json` et Muse-Glimmer-1.5
  `configs/muse-stq30.json` alias `muse-stq30`, port 8081) ; provider
  `basalt` (`kind = "basalt"` managed, `directory`/`config`,
  `data/nex_agent/settings.toml`) : déchargement `/v1/unload` + contrat
  `busy`, lancement à la demande, superviseur anti-orphelin, logs
  `data/nex_agent/basalt.log` (PRD-012 terminé, validé IRL le 2026-12-28 :
  démarrage à la demande, unload avant image, rechargement auto, arrêt propre à
  la sortie sans orphelin). Incident v0.12 : `muse-stq30` invisible dans le
  sélecteur → audit providers et **ETUDE-005** ouverte (`brouillon`).
- **Version `nexAgent`** : version de travail locale **`0.1.0`** dans
  `custom_packs/nex/nex_agent/VERSION` (SemVer, sans tag git, indépendante du
  `VERSION` racine SpaghUI), exposée par `/api/nex_agent/providers` et affichée
  `v0.1.0` dans l'en-tête de l'éditeur.
- **Catalogue d’icônes** : `custom_packs/nex/examples/icons.html` refondu en
  bibliothèque compacte interactive (grille, recherche/filtres, détail overlay
  3 tailles + métadonnées/usages + copie SVG, thèmes sombre/clair avec bascule
  persistée).
- **Gates** : `unittest` cœur 183/183 (avant 0.1.9 : 179 + 4 tests
  `test_https_client.py`) ; `custom_packs/tests` 482/482 ;
  `check_install.py --mode cuda --require-cuda` OK (CUDA 13.2, RTX 5080
  Laptop, kernel INT8 ConvRot OK, 370 types hors pack custom) ; lint brain
  13 notes, 0 erreur. `tesseract` absent du PATH (OCR indisponible, non
  bloquant).
- **Workflow PR amont** : `brain/notes/procedure-pr-amont.md` + skill
  `upstream-pr` (`pr_workflow.py status|start|check|sync-main|cleanup`).
- **Workflows perso** : `workflow/Local/` (FIBO2, Z-Image, Krea2 — C-011),
  fichiers amont intacts.
- **Points bloquants** : aucun.

## Prochaine action

1. **Validation IRL partielle reçue le 2027-01-02 — en attente d'accord explicite pour `validé définitif`** :
   - Chat : toutes fonctionnalités sauf compaction auto — VERT ;
   - Code : usage intensif tools lecture/écriture/édition — VERT ;
   - Prompt : test minimaliste, erreur isolée ajout d'image acceptée (atelier à reconstruire avec les briques récentes) ;
   - providers/modèles, sessions, sidebar : aucune régression.
   Reste : compaction auto (Chat) + accord explicite. **Push `origin` en attente d'accord explicite.**
1. **PRD-042 — `nex` : cartographie des chaînes, English-first et préparation i18n** :
   cadrage `brouillon` livré (`CARTOGRAPHIE.md` : ~118 occurrences FR web dans
   11 fichiers JS, ~116 côté Python dans 23 fichiers ; prompts système déjà EN ;
   propositions clés/`.po` gettext, traduction en PRD séparé après IRL des 3
   refactors) — **en attente de validation** avant exécution.1. **Super autonome — PRD-041 `nexAgent` runtime refactor : implémentation livrée (T01→T06), auto-validé (IRL finale en attente)** :
   `runtime.py` 2 381 → ~140 lignes (façade `AgentRuntime` + mixins
   `SandboxMixin`, `ProviderStateMixin`, `ToolsHitlMixin`, `SessionOpsMixin`,
   `TurnRunnerMixin`, `ProviderLifecycleMixin`, `PromptRepairMixin`) ;
   `_run_turn` découpé en étapes, `start_turn` en préparation/construction ;
   code mort retiré (`_record_step`, `_approval_pending`, `_request_atelier`,
   `asset_digest`, `extract_message`) ; garde-fou
   `test_nex_agent_runtime_structure.py`. **Points IRL à valider** :
   non-régression providers/inventaire/reload, release/switch Basalt/Ollama,
   Chat/Code/Prompt, compaction, HITL, reprise de session, mini-carte.
1. **Super autonome — PRD-040 `nexAgent` UI refactor : implémentation livrée (T01→T06), auto-validé (IRL finale en attente)** :1. **Super autonome — PRD-040 `nexAgent` UI refactor : implémentation livrée (T01→T06), auto-validé (IRL finale en attente)** :
   `index.js` 2 483 → ~567 lignes orchestrateur ; `ateliers/prompt.js` extrait
   et monté via registre ; modules partagés `shared/{http,format,session-turn,
   message-view,provider-config,modal-controls,selection-actions,
   atelier-mounts}.js` ; code mort UI retiré (`unregisterAtelier`,
   `segmentsSignature`) ; garde-fous taille/structure ; tests migrés. **Points
   IRL à valider** : non-régression modale Prompt/Code/Chat (sessions, envoi/
   poll/stop, édition, pièces jointes, compaction, HITL Code, sidebar Chat,
   sélection provider/modèle/Thinking, mini-carte nœud, badges providers).
1. **Super autonome — PRD-039 `nex` design tokens CSS : implémentation livrée (T01→T04), validé en super autonome (IRL finale en attente)** :1. **Super autonome — PRD-039 `nex` design tokens CSS : implémentation livrée (T01→T04), validé en super autonome (IRL finale en attente)** :
   `web/assets/tokens.css` (catégories `--nex-*`, dark défaut + light paritaire),
   `web/assets/nex-ui.css` (CSS extrait des 7 modules JS), `web/shared/styles.js`
   (`ensurePackStyles` + `readPackTheme`/`setPackTheme`), `examples/icons.html`
   aligné sur les tokens, gates `test_nex_design_tokens.py` (10 tests) +
   `nex_design_tokens_check.mjs` ; tests migrés ; runtime recopié ; gates
   complètes au vert. **Points IRL à valider** : rendu sombre non régressé
   (modale shell/Prompt/Code/Chat, loader/galerie, toasts, pièces jointes),
   bascule clair/sombre du catalogue `examples/icons.html`, contrôle visuel
   mode clair de la modale (`document.documentElement.dataset.theme = "light"`).
   Bascule en `validé définitif` après IRL + accord explicite.
1. **Refactoring UI/runtime — PRD-039/040/041 auto-validés en super autonome (IRL finale en attente)** :
   - **PRD-039 — `nex` : design tokens CSS** (`web/assets/tokens.css` par catégories couleur/typo/espacement/rayon/ombre/motion/z-index, palettes dark+light paritaires, extraction des 7 blocs CSS embarqués dans les JS vers `nex-ui.css` + `shared/styles.js`, gates anti-littéraux) — priorité n°1 demandée ;
   - **PRD-040 — `nexAgent` UI : dégraissage de `index.js`** (2 483 → cible ≤ ~600 lignes orchestrateur ; extraction `ateliers/prompt.js`, helpers `http.js`/`format.js`, cycle session/tour et rendu messages mutualisés Prompt/Code/Chat, chasse au code mort UI) ;
   - **PRD-041 — `nexAgent` runtime : décomposition de `AgentRuntime`** (2 381 lignes, 78 méthodes → façade ≤ ~700 lignes + collaborateurs sandbox/providers state/tools+HITL/turn_runner/lifecycle, `_run_turn` 309 lignes découpé, purge code mort vérifié).
   Ordre proposé : 039 → 040 → 041 (041 indépendant du CSS). Arbitrages ouverts dans chaque PRD §5 ; attendre validation explicite avant tout code. Détails et inventaires dans les dossiers `docs/prds/PRD-039…`, `PRD-040…`, `PRD-041…`.
1. **PRD-038 — `nexAgent` Chat : affichage des pièces jointes dans les messages** : **terminé et validé IRL le 2027-01-02** (« Validé ! » ; mode autonome T01→T03 + amendements IRL : `762abec`, `4bb088f`, `dee9a39`, `81b97db`, `b12e442`, `3545544`, `38d47da`, `58cd29c`, `9d4d5a3`) — asset `paperclip`, module `web/nex_agent/shared/message-attachments.js` (bouton + badge 14px à gauche de `Copy`/`Edit`, popover portail listant images `preview` et documents placeholder rectangle blanc, visionneuse `role=dialog` images/documents avec navigation précédente/suivante `chevron-left/right` + compteur + flèches clavier, switcher taille réelle/fit en icônes 24×24 fixes actif/inactif sans déplacement des contrôles, lecture documents via `GET /api/nex_agent/attachment?store_key=…`, clavier/focus trap/Échap/backdrop/responsive), Chat/éditeur sans vignettes inline, contenu des messages hors édition `padding-right:22px` pour dégager le rail (carte inchangée) ; tests headless/statiques/Python (**509/509**), cœur **183/183**, `node --check`, `check_install --mode cuda --require-cuda`, lint brain OK ; runtime recopié. **Push `origin` en attente d'accord explicite**.
1. **PRD-037 — `nex` : refactorisation de la structure web du pack** : **terminé et validé IRL le 2027-01-02** (« Pas de regression de mon côté. Validé. » ; mode autonome T01→T02 : `c766be9`, `73383fb`) — `web/shared/` strictement pack-level (`icons.js`, `render-source.js`), `web/nex_agent/shared/` interne nexAgent (9 modules déplacés), `workflow-images.js` dans `web/nex_loader/`, imports/tests/docs alignés, garde-fou `test_nex_web_structure.py` (5 tests) ; règle souple pack-level à la promotion multi-nœuds ; gates **493/493** + **183/183**, `node --check`, `check_install --mode cuda --require-cuda`, lint brain OK ; runtime recopié. **Push `origin` en attente d'accord explicite**.
1. **PRD-036 — `nex` : pack d'icônes SVG centralisé dans les assets web** : **terminé et validé IRL le 2027-01-02** (« Validé pour les icones » ; mode autonome T01→T03 : `adbe2eb`, `230bf35`, `84ad628`) — `custom_packs/nex/web/assets/icons/` (19 SVG + `icons.css` mask/currentColor + README), helper partagé `web/shared/icons.js` (`iconSvg` inline `<svg><use>`, `iconEl`, `iconUrl`, `ensureIconStyles`, validation), migration complète des icônes inline `nexAgent`/`nex_loader`, catalogue `examples/icons.html`, garde-fou anti-inline + tests Node/headless/HTTP. Gates **487/487** + **183/183**, `node --check`, `check_install --mode cuda --require-cuda`, lint brain OK ; runtime recopié. **Push `origin` en attente d'accord explicite**.
1. **PRD-035 — `nexAgent` Chat : actions des messages (copie et édition utilisateur)** : **terminé et validé IRL le 2027-01-02** (« Ok, c'est bon, ça fonctionne très bien. » ; mode autonome T01→T04 + amendements IRL : `1748877`, `2471a48`, `2275f39`, `e43a993`, `1ba3d4c`, `43a14f8`, `d09d905`, `742d8ec`) — module partagé `web/nex_agent/shared/message-actions.js` (barre `.nxa-msg-actions` dans les cartes, alignée à gauche, icônes PRD-036 + tooltips : user `Copy`+`Edit`, assistant `Copy`), copie brute user/assistant/live avec feedback/erreur ; backend `entry_id` additif, troncature canonique (`SessionStore.truncate_from_entry`), `AgentRuntime.edit_user_message` + route générique `POST /api/nex_agent/<atelier>/session/edit` (`{session_id, entry_id, message}` → `{session, turn}`), garde tour actif, validation sans mutation, pièces jointes/titre conservés, audit `edit_message`, message édité conservé si génération en échec ; édition inline Chat (`Save & regenerate`/`Cancel`, `Ctrl/Cmd+Enter`/`Échap`, focus, busy guards, erreur conservée, pièces jointes lecture seule, stream+reload, `padding-right:22px` calculé, boutons `.nxa-btn` standards) ; bulle user `min-width:160px` ; tests Node/headless/Python (504/504), `node --check`, `check_install --mode cuda --require-cuda`, lint brain OK ; runtime recopié. **Push `origin` en attente d'accord explicite**.
1. **PRD-032 — `nexAgent` UI : barre de sélection provider/modèle/Thinking mutualisée** : **terminé et validé IRL le 2027-01-01** (« Validé pour moi » ; mode autonome T01→T05 : `4408cdb`, `1371b38`, `cf7e9a8`, `6c38519`, `b179112`, correctifs `4a007b5`, `097f201`, `ad085fb`, `49923cc`) — module mutualisé `selection-bar.js` à droite des onglets : badge provider/modèle (pastille active/waiting/error + label + chevron), badge Thinking séparé dynamique + menu des niveaux acceptés, menu deux colonnes liées providers/modèles, mock `⋮` options futures, suppression mock sidebar `Providers / Models` et placeholder footer `Provider / model`, `.nxa-config` masquée. Correctifs validés : sélection optimiste + spinner pendant mise à jour, menu idempotent, statut local/managed dégradé/unverified = accessible (orange = chargement réel, rouge = erreur), nouvelle discussion conserve la sélection (`chatDraftConfig`) / chargement session restaure ses réglages, spinner footer Chat distinct `Starting server…` puis `Loading model…` masqué dès la génération. Gates finales **479/479** + **183/183**, `node --check`, `check_install --mode cuda --require-cuda`, lint brain OK ; runtime recopié (`data/custom_nodes/nex/`, diff vide). **PRD-033** et **PRD-031** : terminés validés IRL le 2027-01-01. **Push `origin` en attente d'accord explicite**. **PRD-028** : T01→T06 livrés, tests finaux IRL en attente.
1. **PRD-034 — `nexAgent` Chat : navigation verticale de message en message** : **terminé et validé IRL le 2027-01-02** (« Fonctionne très bien, validé. » ; mode autonome T01→T04 + amendements IRL : `7c60d54`, `14e4e00`, `1cdfdc8`, `a0618b2`, `af47e0d`, `a9fe55a`, `b49401c`, `49dcdef`, `b732662`) — rail vertical discret `.nxa-msg-nav` à droite de la zone messages (4 boutons carrés 24×24 premier/précédent/suivant/dernier, tooltips/aria, opacité basse, masquage <2 ancres/pas de débordement), module partagé `web/shared/message-nav.js` (ancres `.nxa-user-turn` uniquement : navigation de message utilisateur à message utilisateur, réponses assistant sous leur question, bornes, scroll cible), `autoscroll.scrollToOffset` additif : first/prev/next mettent le sticky en pause, last le réactive (même chemin que `.nxa-jump-bottom`), badge horizontal PRD-020 conservé et streaming suivi ; correctif retour d'un panneau Chat masqué : le sticky se resynchronise sur le bas et le stream reprend sans décalage ; apparence du rail affinée sur retour utilisateur : transparent sans bordure/fond, chevrons premier/dernier, deux disques précédent/suivant, point central décoratif `aria-hidden` en accent vert discret, hover limité à la couleur d'icône sans fond ; badge `.nxa-jump-bottom` affiché uniquement pendant une génération active dans Chat (masqué en historique et à la fin de la réponse, rail pour la navigation ; Prompt/Code inchangés via `setBadgeEnabled`). Tests Node/headless (helpers, rail/géométrie, 4 actions, pause/reprise sticky, stream, masquage/retour, conversation courte, non-régression autoscroll). Gates **482/482** + **183/183**, `node --check`, `check_install --mode cuda --require-cuda`, lint brain OK ; runtime recopié. **Validé IRL** (rail, navigation user-to-user, sticky/stream, retour panneau masqué, apparence, badge limité au stream actif). **Push `origin` en attente d'accord explicite**.
1. **PRD-028 — `nexAgent` : cycle de vie serveur, ressources et UI providers** : validé le 2026-12-31, mode autonome après validation PRD-027 ; **T01→T06 livrés** (`650c4a9`, `b850fd0`, `9383c0d`, `33bbdb4`, `de663c8`, commit T06) : état serveur/modèle vérifiable + `ensure_ready(desired)`, reload settings/configs différé hors tour actif, release Basalt par modèle + refus des échecs silencieux, inventaire caché TTL 30 s hors event loop + refresh ciblé, UI provenance/alias/état/erreurs/refresh/blocage ; gates 383/383 + 179/179, `node --check`, `check_install --require-cuda` OK ; runtime recopié ; recette IRL Basalt v0.12 `--mock-engine` + service étranger consignée. **Tests finaux IRL utilisateur en attente** (redémarrer SpaghUI pour runtime recopié, contrôle visuel UI, run réel/release/switch, smokes providers) avant clôture.
1. **PRD-027 — `nexAgent` : socle providers, inventaire et capacités par modèle** : **terminé et validé par l'utilisateur le 2026-12-31** (après IRL Basalt v0.12 `muse-stq30` visible/fonctionnel + long run Code avec tools/modifications sans problème) (`c1b46e0`, `e483a75`, `d1be234`, `797b4d6`, `9f73608`, `6b3fdfb`).
1. **PRD-026 — `nexAgent` : propriété des sessions par atelier et configuration unique** : validé le 2026-12-30, mode autonome autorisé (`docs/prds/PRD-026-nex-agent-session-ownership/`) ; **T01→T05 livrés** (backend config session/atelier `c2eec64`, nœud/UI propriétaire unique `cd8727a`, runtime/API config unique `10684c3`, docs/runtime/IRL `b61c11b`, persistance atelier actif T05 dans le nœud `active_atelier`) ; gates 334/334 + 179/179, `node --check`, `check_install --require-cuda` OK ; runtime recopié, serveur redémarré ; recette IRL navigateur Prompt+Code OK (changement immédiat, réouverture, onglets isolés, atelier actif restauré après Close/Open et reload, nœud sans champs config/session) ; **validation finale utilisateur en attente** avant clôture. Objet : une session appartient à un seul atelier et possède sa config (`provider/model/thinking/prompt_profile`), le nœud ne porte que `source_prompt`/`instructions`/`prompt`, les sélecteurs projettent `state.session` et mettent à jour la session immédiatement.
1. **Aucun ticket actif — PRD-024 et PRD-025 terminés et validés le
   2026-12-30** (inspection des résultats/sessions par l'utilisateur ;
   ajustements éventuels à traiter selon les vrais runs).
   - **PRD-024 — `nexAgent` : compaction du contexte façon PI** : session v2 +
     projection, moteur de compaction, auto 90 %/manuel/overflow, sorties
     d'outils tronquées + fichier complet, images/placeholder, UI `/compact` +
     marqueur ; tests IRL auto OK (`basalt/qwen4-stq4`, fenêtre test 8192
     restaurée), gates vertes.
   - **PRD-025 — `nexAgent` : récupération des ressources référencées après
     compaction** : références typées `asset`/`file`/`tool_output`, outil
     `read_resource` Prompt+Code piloté par le modèle, injection image vision
     par message user synthétique (anti-doublon ; métadonnées seules hors
     vision), aucun contrôle utilisateur pin/restore ; tests IRL révisés +
     complémentaires OK (Prompt `ollama/gemma4:e4b` session
     `s_55b4dd75f22c49ed`, Code `basalt/qwen4-stq4` session
     `s_47eadc59e47d4a8d`), gates vertes (`custom_packs/tests` 323/323,
     `spaghui_app/tests` 179/179, `node --check`,
     `check_install --require-cuda` OK), runtime recopié.
1. **Recette IRL contexte avec les outils de l'atelier Code — exécutée
   automatiquement le 2026-12-30** (`ollama/gemma4:e4b`, session
   `s_cf048b3a671242d0`, résultats dans
   `docs/prds/PRD-023-nex-agent-context-observability/RECETTE-contexte-code.md`) :
   S1→S5 OK (stats par appel, croissance estimé 1617→4312, capacité 131072
   architecture puis 65536 `provider_context` chargé, création+validation
   sandbox, reprise multi-tours, persistance) ; S4b refus HITL = modèle qui
   réessaie en boucle (28 rejets, stoppé proprement, fichier inchangé) ;
   `release {all:true}` OK sans `busy` (PRD-023 clos ; suite PRD-024/025
   terminée le 2026-12-30).
1. **Backlog (correctifs directs) — les deux entrées livrées le 2026-12-30** :
   (1) rendu JSON seulement pour une vraie réponse JSON (`markdown.js` +
   tests Node) ; (2) JSON structuré invalide/vide bloquant à la validation
   (`prompts.py` : `finalize_prompt` renvoie `ok: false`, reformatage LLM
   déclenché ; schéma valide non strict toujours en avertissement) — runtime
   recopié. **Aucun ticket actif.**
1. **Aucun ticket actif** — **PRD-023 `nexAgent` : observabilité du contexte
   (étape 0, lecture seule) terminé et validé IRL le 2026-12-30** (T01→T07 :
   `236b68b`→`0a248ef`, T05 docs/runtime, `695ab83` T06 bascule/release,
   `6baf215` T07 UI robuste, `5163e3b` libellés génériques ; gates
   `custom_packs/tests` 273/273, `spaghui_app/tests` 179/179, `node --check`,
   `check_install --require-cuda` OK ; runtime recopié). Retour IRL : bascules
   Basalt ↔ Ollama ↔ Basalt ↔ Polystrata, reprise de session, stats cohérentes
   (aussi avec images) ; défauts remontés hors périmètre. **Suite PRD-024/025
   terminée le 2026-12-30.**
1. **ETUDE-004 — `nexAgent` : gestion du contexte (fenêtre, troncature,
   mémoire)** : étude **validée le 2026-12-30**
   (`docs/etudes/ETUDE-004-nex-agent-context/`) ; §1–§5 complets (pipeline
   actuel, mesures sessions, disponibilité provider §2.3, cas concret harness
   PI §2.4/§2.5, avis §3.5, options A–E) — **étape 0 : observabilité lecture
   seule** (estimation à posteriori via retours provider, CoT et outils inclus,
   collectée à chaque fois que possible ; évolution contexte / max autorisé,
   aucune décision) ; **fenêtre inconnue = 32 768** (défaut unique,
   surchargeable depuis l'UI plus tard avec propositions/plages calculées à la
   volée selon provider et modèle) ; **cible retenue = compaction façon PI**
   avec **seuil réel 90 %** (`0.9 × fenêtre`, réserve fixe 16 384 écartée) et
   **`keepRecentTokens` = 20 % de la fenêtre** (interne au module de
   compaction, jamais exposé à l'utilisateur ; constantes dans un module unique
   ajustable) ; **aucune rétro-compatibilité requise** (feuille blanche pour le
   format de session) ; **images hors-vision : placeholder explicite
   `[image — asset <label>]` + avertissement UI** (refus conservé pour les
   nouvelles pièces jointes). **PRD-023 terminé et validé IRL le 2026-12-30** ;
   **PRD-024/025 terminés et validés le 2026-12-30.**
1. **PRD-022 — `nexAgent` : badge HITL permanent et switch de session** :
   PRD validé le 2026-12-29 (`docs/prds/PRD-022-nex-agent-hitl-badge-switch/`) ;
   T01→T03 livrés en mode autonome (`00b650f`, `65f008e`, + T03 docs/runtime),
   gates vertes, runtime recopié — **validation IRL utilisateur en attente**
   (badge Code strict/auto, switch + croix, persistance/reload, effet tour
   actif, hors sandbox, aucun badge Prompt) avant clôture.
1. **Aucun ticket actif** — correctif `nexAgent` ouverture des Thinking en live
   (course `toggle`/reconstruction) **validé IRL le 2026-12-29** : mise à jour
   en place de la timeline live + état ouvert synchrone au clic
   (`reconcileSegmentNodes`, commits `390d0bc`, `1afd698`).
1. **Aucun ticket actif** — PRD-020 `nexAgent` : auto-scroll intelligent et
   badge dernier message **terminé et validé IRL le 2026-12-29** (`7432427`,
   `e023d73` : sticky 28 px, badge `↓ Rejoindre le dernier message`, états
   Prompt/Code indépendants).
1. **Aucun ticket actif** — PRD-021 `nexAgent` : segments ordonnés thinking /
   réponses par étape **terminé et validé IRL le 2026-12-29** (`0e36308`,
   `a38b0e0`, `f8ca1b4` : une carte assistant unique, Thinking/bulles internes
   par segment, `tool_call` intercalé, fallback anciennes sessions).
1. **Aucun ticket actif** — PRD-019 `nexAgent` : affichage compact du Thinking
   et des tool calls **terminé et validé IRL le 2026-12-29**
   (`d591ae2`, `aff7c40`, `6eeafc4`, polish `aaf84b9` : Thinking en accordéon
   Prompt/Code, ligne `tool_call` éphémère + erreur, plus de cartes/réponses
   d'outils, HITL intact, cartes réponse largeur fixe et padding Thinking).
1. **PRD-018 — `nexAgent` : rendu Markdown incrémental des réponses** : PRD
   validé le 2026-12-29 ; T01→T03 livrés, gates vertes, runtime recopié
   (`docs/prds/PRD-018-nex-agent-markdown/`) — **validation IRL utilisateur en
   attente** (Prompt/Code : streaming, titres/listes/code/tableaux/liens,
   Copier/Utiliser bruts, XSS inoffensif) avant clôture.
1. **PRD-017 — `nexAgent` : socle d'ateliers et outillage (v1)** : PRD validé le
   2026-12-29 en mode autonome ; T01→T05 livrés, gates vertes, runtime recopié
   (`docs/prds/PRD-017-nex-agent-ateliers/`) — **validation IRL utilisateur en
   attente** (redémarrer SpaghUI : onglets Prompt/Code, lecture/écriture HITL,
   blacklist `.env`, brouillon sandbox + validation, onglet Prompt inchangé)
   avant clôture.
1. **Aucun ticket actif** — PRD-016 Favicon SVG (monogramme SU) **terminé et
   validé visuellement le 2026-12-29** (`favicon.svg`, route `/favicon.svg`,
   lien `index.html`, test HTTP ; commit `e1cd4df`, merge local `b848da0`,
   aucun push ni PR amont).
1. **ETUDE-003 — Diffusion de nos custom nodes (SpaghUI-Registry)** : étude
   `brouillon` (registre `tritant/SpaghUI-Registry`, dépôt public dédié au pack
   `nex`, licence/README, `min_spaghui_version 0.1.8`, release stable,
   checklist de publication) → attend validation §4-§5 avant PRD/actions
   (`docs/etudes/ETUDE-003-custom-nodes-distribution/`).
1. **Aucun ticket actif** — PRD-015 `nexLoader` : galerie d'images du workflow
   **terminé et validé IRL le 2026-12-28** (module `workflow-images.js`, icône
   galerie, modale entrées + previews, grille flex unique, hauteur 2–3 rangées,
   alignement haut ; PRD-014/013/012 également terminés le 2026-12-28).
1. **Aucun ticket actif** — PRD-014 `nexLoader` : dernier rendu du workflow
   **terminé et validé IRL le 2026-12-28** (module partagé
   `web/shared/render-source.js`, boutons-icônes upload + dernier rendu) ;
   PRD-013/PRD-012 également terminés et validés IRL le 2026-12-28.
1. **ETUDE-001 — Système agentique dans un custom node** : R1 (socle providers
   AI_Studio) fait et consigné (§2.1), premier PoC livré et validé via
   **PRD-007/008 terminés** → poursuivre R2–R9 point par point pour la version
   finale (outils agentiques, MCP/custom nodes, backlog PRD-007).
1. Sur accord explicite : lancer l'**étude NVFP4 — Support NVFP4 pour FIBO 2.0**
   (numéro attribué au lancement ; faisabilité : shapes packées, adaptateur de
   projection, budget DynamicVRAM, qualité vs INT8 ConvRot, tests sans GPU +
   benchmark borné).

## Situation des chantiers

| Réf | Titre | État | Dossier |
|---|---|---|---|
| PRD-001 | Finitions UI minimales | terminé (2026-12-23) | `docs/prds/PRD-001-ui-minimal-polish/` |
| PRD-002 | PoC custom node « Hello Image Info » | abandonné, PoC supprimé (2026-12-26) | `docs/prds/PRD-002-hello-image-info/` |
| PRD-003 | Pack `nex` + nœud `nexLoader` (source MCP) | terminé, validé IRL (2026-12-26) | `docs/prds/PRD-003-nex-loader/` |
| PRD-004 | Nœud `nex_ksampler` (Krea 2 FP8 scaled) | terminé, validé IRL (2026-12-27) | `docs/prds/PRD-004-nex-ksampler/` |
| PRD-005 | Optimisation `nex_ksampler` (Krea 2 FP8) | suspendu (remplacé par PRD-006) | `docs/prds/PRD-005-optimisation-nex-ksampler/` |
| PRD-006 | Matmul FP8 natif `nex_ksampler` (Krea 2 FP8) | terminé, validé IRL (2026-12-26) | `docs/prds/PRD-006-matmul-fp8-natif-krea2/` |
| ETUDE-001 | Système agentique encapsulé dans un custom node | brouillon — recherches R1–R9 à dérouler | `docs/etudes/ETUDE-001-agent-custom-node/` |
| ETUDE-002 | Sélecteur visuel des images du workflow (galerie vignettes entrées + previews) | validé — PRD-015 terminé | `docs/etudes/ETUDE-002-workflow-image-gallery/` |
| ETUDE-003 | Diffusion des custom nodes (SpaghUI-Registry, dépôt public, release) | brouillon — attend validation §4-§5 | `docs/etudes/ETUDE-003-custom-nodes-distribution/` |
| ETUDE-004 | `nexAgent` : gestion du contexte (fenêtre, troncature, mémoire) | validé (2026-12-30) — PRD-023 étape 0 à cadrer | `docs/etudes/ETUDE-004-nex-agent-context/` |
| ETUDE-005 | `nexAgent` : architecture providers, inventaire et cycle de vie des modèles | validé (2026-12-31) — PRD-027/028 brouillon | `docs/etudes/ETUDE-005-nex-agent-provider-architecture/` |
| PRD-007 | `nexAgent` minimal : PoC système agentique custom node | terminé, validé IRL (2026-12-27) | `docs/prds/PRD-007-nex-agent-poc/` |
| PRD-008 | `nexAgent` : entrées, polish UI et stats | terminé, validé IRL (2026-12-27) | `docs/prds/PRD-008-nex-agent-ui-polish/` |
| PRD-009 | `nexAgent` : prompts externalisés, hiérarchie, finalisation | terminé (validé IRL 2026-12-27) | `docs/prds/PRD-009-nex-agent-prompts-cleanup/` |
| PRD-010 | `nexAgent` : ingestion d'images (sélecteur éditeur + vision) | terminé (validé IRL 2026-12-27) | `docs/prds/PRD-010-nex-agent-image-input/` |
| PRD-011 | `nexAgent` : bouton « Ajouter le rendu » (dernier résultat image) | terminé (validé IRL 2026-12-27) | `docs/prds/PRD-011-nex-agent-add-render/` |
| PRD-012 | `nexAgent` : provider Basalt géré (unload + cycle de vie) | terminé (validé IRL 2026-12-28) | `docs/prds/PRD-012-nex-agent-basalt-managed/` |
| PRD-013 | `nexLoader` : sélecteur de fichier natif (remplace Tkinter) | terminé (validé IRL 2026-12-28) | `docs/prds/PRD-013-nex-loader-native-picker/` |
| PRD-014 | `nexLoader` : dernier rendu du workflow (module partagé) | terminé (validé IRL 2026-12-28) | `docs/prds/PRD-014-nex-loader-workflow-render/` |
| PRD-015 | `nexLoader` : galerie d'images du workflow (modale entrées + previews) | terminé (validé IRL 2026-12-28) | `docs/prds/PRD-015-nex-loader-image-gallery/` |
| PRD-016 | Favicon SVG de l'éditeur (monogramme SU) | terminé (validé visuellement 2026-12-29) | `docs/prds/PRD-016-favicon-svg/` |
| PRD-017 | `nexAgent` : socle d'ateliers et outillage (v1) | en cours — implémentation livrée, validation IRL en attente | `docs/prds/PRD-017-nex-agent-ateliers/` |
| PRD-018 | `nexAgent` : rendu Markdown incrémental des réponses | en cours — implémentation livrée, validation IRL en attente | `docs/prds/PRD-018-nex-agent-markdown/` |
| PRD-019 | `nexAgent` : affichage compact du Thinking et des tool calls | terminé (validé IRL 2026-12-29) | `docs/prds/PRD-019-nex-agent-chat-compact/` |
| PRD-020 | `nexAgent` : auto-scroll intelligent et badge dernier message | terminé (validé IRL 2026-12-29) | `docs/prds/PRD-020-nex-agent-autoscroll/` |
| PRD-021 | `nexAgent` : segments ordonnés thinking / réponses par étape | terminé (validé IRL 2026-12-29) | `docs/prds/PRD-021-nex-agent-segments/` |
| PRD-022 | `nexAgent` : badge HITL permanent et switch de session | en cours — implémentation livrée, validation IRL en attente | `docs/prds/PRD-022-nex-agent-hitl-badge-switch/` |
| PRD-023 | `nexAgent` : observabilité du contexte (étape 0, lecture seule) | terminé (validé IRL 2026-12-30) | `docs/prds/PRD-023-nex-agent-context-observability/` |
| PRD-024 | `nexAgent` : compaction du contexte façon PI | terminé (validé 2026-12-30) | `docs/prds/PRD-024-nex-agent-compaction/` |
| PRD-025 | `nexAgent` : récupération des ressources référencées après compaction | terminé (validé 2026-12-30, révision pilotage modèle) | `docs/prds/PRD-025-nex-agent-compaction-resources/` |
| PRD-026 | `nexAgent` : propriété des sessions par atelier et configuration unique | en cours — implémentation livrée, validation finale en attente | `docs/prds/PRD-026-nex-agent-session-ownership/` |
| PRD-027 | `nexAgent` : socle providers, inventaire et capacités par modèle | terminé (validé IRL 2026-12-31) | `docs/prds/PRD-027-nex-agent-provider-inventory/` |
| PRD-028 | `nexAgent` : cycle de vie serveur, ressources et UI providers | en cours — T01→T06 livrés, tests finaux IRL en attente | `docs/prds/PRD-028-nex-agent-provider-lifecycle/` |
| PRD-029 | `nexAgent` : socle d'ateliers partagé et atelier Chat v1 | terminé (validé IRL 2027-01-01) | `docs/prds/PRD-029-nex-agent-ateliers-socle-chat/` |
| PRD-030 | `nexAgent` : outils web du Chat (Ollama/Tavily) | terminé (validé IRL 2027-01-01) | `docs/prds/PRD-030-nex-agent-web-tools/` |
| PRD-031 | `nexAgent` Chat : section Sessions, titres et cycle de vie différé | terminé (validé IRL 2027-01-01, amendements UI appliqués) | `docs/prds/PRD-031-nex-agent-chat-sessions-ui/` |
| PRD-032 | `nexAgent` UI : providers/modèles, réglages et zones d'information | brouillon — différé après PRD-031 | `docs/prds/PRD-032-nex-agent-ui-providers-zones/` |
| PRD-034 | `nexAgent` Chat : navigation verticale de message en message | terminé (validé IRL 2027-01-02) | `docs/prds/PRD-034-nex-agent-chat-message-navigation/` |
| PRD-035 | `nexAgent` Chat : actions des messages (copie et édition utilisateur) | terminé (validé IRL 2027-01-02) | `docs/prds/PRD-035-nex-agent-chat-message-actions/` |
| PRD-036 | `nex` : pack d'icônes SVG centralisé dans les assets web | terminé (validé IRL 2027-01-02) | `docs/prds/PRD-036-nex-icons-assets-pack/` |
| PRD-037 | `nex` : refactorisation de la structure web du pack | terminé (validé IRL 2027-01-02) | `docs/prds/PRD-037-nex-web-structure-refactor/` |
| PRD-038 | `nexAgent` Chat : affichage des pièces jointes dans les messages | terminé (validé IRL 2027-01-02) | `docs/prds/PRD-038-nex-agent-message-attachments-display/` |
| PRD-033 | `nexAgent` Chat : recherche et pagination des sessions | en cours — implémentation livrée, validation IRL en attente | `docs/prds/PRD-033-nex-agent-chat-sessions-search/` |
| PRD-039 | `nex` : design tokens CSS, fondation de thèmes et extraction des styles | auto-validé — implémentation livrée, IRL finale en attente | `docs/prds/PRD-039-nex-design-tokens/` |
| PRD-040 | `nexAgent` UI : dégraissage de `index.js` et mutualisation des ateliers | auto-validé — implémentation livrée, IRL finale en attente | `docs/prds/PRD-040-nex-agent-ui-refactor/` |
| PRD-041 | `nexAgent` runtime : décomposition de `AgentRuntime` et purge du code mort | auto-validé — implémentation livrée, IRL finale en attente | `docs/prds/PRD-041-nex-agent-runtime-refactor/` |
| PRD-042 | `nex` : cartographie des chaînes, alignement English-first et préparation i18n | brouillon — en attente de validation | `docs/prds/PRD-042-nex-i18n-cartography/` |

## Comment reprendre

1. Lire `STATUS.md` + `AGENTS.md` + `CONVENTIONS.md` + `BACKLOG.md` +
   `git log --oneline -10` + `git status` (+ `git worktree list`).
2. S'il existe un ticket « en cours », lire sa section « Notes / décisions ».
3. Connaissance : `brain/INDEX.md` puis les notes (`skills/documentaliste`).
4. PR amont : lire `brain/notes/procedure-pr-amont.md` et le skill
   `upstream-pr` ; ne jamais coder une PR dans le workspace principal.
5. Mettre ce fichier à jour à chaque jalon.
