# PRD-028 — `nexAgent` : cycle de vie serveur, ressources et UI providers

- Référence : PRD-028
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — T01→T06 livrés, validation finale IRL en attente
- Date d'ouverture : 2026-12-31
- Validé par l'utilisateur le : 2026-12-31
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-028/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

Second lot issu d'**ETUDE-005** (validée le 2026-12-31), après **PRD-027**
(socle contrat/inventaire/capacités/validation). L'audit a montré que le socle
providers a des failles de cycle de vie et de ressources indépendantes de la
seule découverte Basalt :

- `runtime.ensured` est un booléen définitif (`factory.py:79-84`) : crash,
  redémarrage ou changement de config serveur ne sont jamais détectés
  (`adapters.py:295-315`, `472-491`).
- `BasaltAdapter.ensure_ready()` ne vérifie jamais le modèle demandé ;
  `_wait_loaded()` ne compare pas `payload["model"]` au modèle cible
  (`adapters.py:493-511`). PolyStrata a un chemin `allow_model_switch` jamais
  activé dans le runtime (`runtime.py:1280,1322,1729`) et `effective_model` est
  enregistré après `build_session()` (`factory.py:398-414`).
- `probe_ok()` accepte toute réponse HTTP (401/404/500) comme prête et
  `request_json()` écrase les erreurs (`http.py:14-54`) ; un port occupé par un
  autre service est accepté.
- `unload_basalt_model(..., "")` cible `router.shown()` en Basalt v0.12 et non
  tous les modèles (`resources.py:297-349` ; handler Basalt `672-702`) ;
  `release_competing_resources()` avale les exceptions (`adapters.py:513-522`).
- Un rechargement de `settings.toml` (mtime) appelle `old.stop()` et tue les
  serveurs managés pendant un tour actif possible (`runtime.py:157-185`).
- L'inventaire est synchrone dans une route async, sans cache : boucle sur tous
  les providers, sous-processus PolyStrata 20 s, probes par modèle
  (`routes.py:44-49`, `runtime.py:187-240`, `adapters.py:670-705`).
- L'UI n'affiche ni provenance, ni état (`ready/loading/unloaded/failed`), ni
  alias/fichier, ni erreur par modèle ; le rafraîchissement est manuel.

Objectif unique et vérifiable : le runtime ne sert jamais un modèle différent de
celui demandé, récupère/échoue proprement sur un serveur arrêté ou changé,
libère réellement les modèles locaux (multi-modèles inclus), applique les
changements de config sans casser un tour actif, expose un inventaire non
bloquant et une UI qui montre provenance/état/erreurs — **sans aucune régression
fonctionnelle**.

## 2. Périmètre

### Inclus

1. **Machine d'état serveur/modèle et `ensure_ready(desired)` (T01)**
   - Remplacer `runtime.ensured` par un état vérifiable : processus possédé
     (pid/sortie), serveur joignable, identité/version (Basalt `/health`
     `service`/`version` si présent, sinon contrainte documentée), modèles
     disponibles, modèle chargé.
   - `ensure_ready(desired_model)` : réveiller/prober, vérifier le modèle dans
     l'inventaire serveur, puis décider explicitement `reuse / switch / launch /
     refuse` ; Basalt : choisir la config via PRD-027 et attendre que le modèle
     cible soit réellement chargé/servi ; PolyStrata : activer
     `allow_model_switch=True` dans le runtime et vérifier le modèle effectif ;
     jamais tuer un serveur externe non possédé.
   - Construire la session avec le modèle effectivement validé (ou mettre à jour
     `chat.model`/session avant envoi) ; tracer le modèle effectif dans le tour ;
     invalider l'état sur crash/échec de stream/redémarrage détecté ; message
     explicite si le modèle n'est pas servi.
   - Tests : réutilisation serveur conforme, port étranger, crash processus
     managé, `desired` différent, multi-modèles Basalt, switch PolyStrata,
     `chat.model` cohérent, `lifecycle external/remote` préservés.

2. **Rechargement de configuration sûr et invalidation (T02)**
   - `AgentRuntime.factory()` ne tue plus un serveur managé pendant un tour
     actif : validation complète avant application, application différée tant
     qu'un tour utilise l'ancienne config (ou erreur explicite documentée),
     arrêt des anciens processus seulement après décision et hors tour actif.
   - Invalider les caches (thinking, contexte, inventaire, résolution config) lors
     d'un changement de `settings.toml` ou d'une config Basalt découverte
     (mtime/signature), sans casser les sessions en cours ; revalider les
     sessions orphelines de manière non destructive.
   - Préserver le comportement actuel quand aucun tour n'est actif (reload
     immédiat, arrêt propre des processus possédés) ; tests reload commentaire
     seul, reload avec tour actif, config invalide, config Basalt modifiée.

3. **Ressources locales et release par modèle (T03)**
   - Suivre les modèles réellement `(provider, model effectif)` utilisés/chargés,
     plus seulement le couple demandé ; `_touched_local` et release ciblé
     utilisent le modèle effectif.
   - Basalt : libérer chaque modèle chargé explicitement (`/v1/unload` avec
     modèle) ou via une procédure « tous modèles » vérifiée ; plus de `{}`
     supposé tout libérer ; vérifier l'état post-release.
   - `release_competing_resources()` ne masque plus un échec busy/5xx/404 : ne
     pas démarrer un provider concurrent si la mémoire n'a pas pu être libérée
     (ou erreur explicite documentée) ; préserver le contrat `busy` (409) et le
     comportement `NEX_AGENT_RELEASE_BUSY` avant workflow.
   - Ollama : libérer l'ancien modèle lors d'un changement de modèle même si le
     provider est déjà `ensured` ; éviter les modèles résidents multiples.
   - Tests : unload ciblé multi-modèles, release(all), busy/404/5xx, workflow
     release, Ollama switch keep, non-régression PRD-012/023/024.

4. **Inventaire non bloquant, cache et timeouts (T04)**
   - Sortir l'inventaire de la boucle d'événements (exécution hors thread
     événementiel/parallélisation bornée) et plafonner chaque provider ; cache
     TTL par provider avec invalidation sur changement de config/serveur/refresh
     explicite.
   - Réduire les coûts : pas de sous-processus PolyStrata 20 s ni de N×2 probes
     par modèle à chaque ouverture ; `providers_payload` conserve exactement sa
     forme (champs additifs PRD-027 tolérés), refresh par provider possible.
   - Tests : provider lent/mort ne bloque pas au-delà du budget, cache respecté
     et invalidé, forme du payload inchangée, route `/providers` réactive.

5. **UI providers : provenance, alias, état, erreurs et rafraîchissement (T05)**
   - Afficher pour chaque provider/modèle : libellé lisible + alias/fichier,
     provenance (config/probe), état (`ready/loading/unloaded/failed/unverified`),
     erreur/avertissement (fallback dégradé, auth, format) ; distinguer
     clairement un modèle servi d'un modèle déclaré non vérifié.
   - Adapter les sélecteurs/badges/disabled sans casser la propriété de session
     PRD-026 (sélecteurs = projection de `state.session`, mise à jour immédiate,
     verrou tour actif) ; rafraîchissement global et par provider ; état de
     chargement visible ; messages explicites pour modèle indisponible.
   - Tests : UI Node/statiques sur rendu des nouveaux états/alias, payload UI
     rétrocompatible, `node --check`.

6. **Docs, tests d'intégration, non-régression et recette IRL (T06)**
   - Documentation : README `nex_agent` (cycle de vie, états, release, reload,
     cache/refresh, UI), PRD-012/notes de compatibilité, `CHANGELOG.md`,
     `STATUS.md`, `docs/prds/README.md`, PRD-028/tickets, `brain/` pour les faits
     durables Basalt v0.12.
   - Tests d'intégration bornés (mocks serveur/processus) + recette IRL :
     Basalt v0.12 Qwen + Muse (découverte/switch/unload/reload), PolyStrata
     switch si disponible, Ollama switch/release, OpenCode/OpenAI smokes ;
     restaurer configs/sessions, libérer les modèles.
   - Gates complètes : `spaghui_app/tests`, `custom_packs/tests`, `node --check`,
     `check_install.py --mode cuda --require-cuda` (GPU disponible), hook brain.

### Exclus (hors périmètre)

- Découverte des configs Basalt, parsing des capacités par modèle, contrat
  d'inventaire/erreurs initial et validation session : **PRD-027** (dépendance).
- Modification du cœur SpaghUI, de `~/Dev/Basalt/`, des poids, workflows perso ;
  dépendance nouvelle ; PR amont.
- Surcharge UI de la fenêtre de contexte et réglages de compaction (backlog
  PRD-024/025).
- Téléchargement de modèles ou benchmarks longs.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (+ tests `custom_packs/tests`, UI vanilla ES
  modules), stdlib-only, zéro dépendance nouvelle.
- **Aucune régression fonctionnelle** : providers existants, parcours
  Prompt/Code, sessions JSON v2, compaction/ressources, contrats `unload/busy`,
  `release_local_resources`, `NEX_AGENT_RELEASE_BUSY`, verrouillage session
  PRD-026, fallback hors ligne PRD-027 restent fonctionnels. Toute évolution
  d'API/payload est additive ou accompagnée d'une mise à jour des tests et de la
  documentation.
- Compatibilité Basalt v0.11/v0.12 : identité/version détectée ou absence gérée
  sans crash ; PolyStrata/Ollama/OpenCode/OpenAI gardent leurs endpoints actuels.
- Aucune sonde ou opération réseau ne doit bloquer le tour ou la boucle
  événementielle au-delà d'un budget borné ; l'inventaire ne charge pas de
  modèle.
- **Modifications de comportement assumées et documentées** (README/PRD-012/
  CHANGELOG/STATUS et tests) :
  1. Reload `settings.toml` pendant un tour actif : application différée/refus
     explicite au lieu de tuer le serveur managé ; reload immédiat conservé au
     repos.
  2. Serveur externe/concurrent incompatible (identité, version, config,
     modèle) : refus/erreur explicite au lieu d'être réutilisé aveuglément ; il
     n'est toujours pas tué par nexAgent.
  3. Release : un échec d'unload (busy/5xx/404) n'est plus silencieux ; le
     provider concurrent n'est pas lancé tant que la libération n'est pas
     confirmée (contrat `busy` conservé).
  4. Inventaire en cache/rafraîchi : un changement serveur peut nécessiter un
     refresh explicite ou l'invalidation TTL (documenté dans l'UI/README), au
     lieu d'un probe réseau à chaque ouverture.
  5. PolyStrata change réellement de modèle lorsque demandé (fin du silence
     utilisant l'ancien modèle) ; le tour/session trace le modèle effectif.
- Gates : commandes de `AGENTS.md` ; tests GPU/IRL bornés et annoncés ; hook
  brain.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Support générique de bascule multi-modèles pour tous les kinds | reporté | Basalt/PolyStrata couverts ; extension ensuite |
| Supervision/auto-restart proactif des serveurs managés | reporté | v1 : détection à l'usage + erreur/relance ; pas de daemon |
| Réglages UI avancés de cache/timeouts | reporté | défauts bornés dans le code/README |
| Téléchargement/chargement explicite de packs Basalt depuis nexAgent | écarté | hors périmètre |
| Refonte visuelle complète de la modale | écarté | v1 : ajouts/états ciblés sans casser PRD-026 |

## 5. Décisions et points ouverts

Décisions issues d'ETUDE-005 (validée comme base de conception le 2026-12-31) ;
le détail d'implémentation reste à confirmer à la validation de ce PRD.

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Dépendance PRD-027 | tranché (utilisateur) | PRD-028 s'appuie sur le contrat/inventaire/capacités de PRD-027 ; exécution après PRD-027. | 2026-12-31 |
| 2 | État serveur/modèle | proposition | Remplacer `runtime.ensured` par un état vérifiable ; `ensure_ready(desired)` décide reuse/switch/launch/refuse et valide le modèle effectif. | 2026-12-31 |
| 3 | Reload config | proposition | Reload atomique différé/refusé si un tour actif utilise l'ancienne config ; jamais tuer pendant le tour ; caches invalidés sur config/settings/configs Basalt. | 2026-12-31 |
| 4 | Release | proposition | Libération par modèle effectif ; Basalt multi-modèles ciblé ; échec non silencieux ; pas de provider concurrent sans libération confirmée ; contrat busy conservé. | 2026-12-31 |
| 5 | Inventaire | proposition | Hors boucle événementielle, cache TTL + invalidation, budget par provider, refresh par provider, payload rétrocompatible. | 2026-12-31 |
| 6 | UI | proposition | Ajouts ciblés provenance/alias/état/erreur/warning + refresh ; sélecteurs toujours projections de `state.session` (PRD-026). | 2026-12-31 |
| 7 | Compatibilité v0.11 | proposition | Comportement dégradé sans crash (identité/version absente) ; v0.12 recette principale. | 2026-12-31 |
| 8 | Stratégie d'échec release | ouvert | Refus explicite du provider concurrent vs retry borné : trancher en T03 avec preuve `busy`/workflow. | — |
| 9 | Validation et séquencement | tranché (utilisateur) | PRD-028 validé le 2026-12-31 ; exécution uniquement après validation explicite du PRD-027, en mode autonome, avec vérifs d'usage puis remise de main pour tests finaux IRL. | 2026-12-31 |

**Points bloquants avant exécution** : aucun si les propositions 2 à 7 sont
validées ; le point 8 peut être tranché en début de T03 avec proposition
documentée. **Non bloquants** : valeurs TTL/timeouts, format exact des badges UI.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Machine d'état serveur/modèle et `ensure_ready(desired)`](tickets/TICKET-01-etat-serveur-ensure-ready.md) | PRD-027 | validé |
| T02 | [Rechargement de configuration sûr et invalidation](tickets/TICKET-02-reload-config-sur.md) | T01 | validé |
| T03 | [Ressources locales et libération par modèle](tickets/TICKET-03-ressources-release-modele.md) | T01 | validé |
| T04 | [Inventaire non bloquant, cache et timeouts](tickets/TICKET-04-inventaire-non-bloquant.md) | PRD-027 | validé |
| T05 | [UI providers : provenance, alias, état, erreurs et rafraîchissement](tickets/TICKET-05-ui-provenance-etat.md) | T04, PRD-027 | validé |
| T06 | [Docs, tests d'intégration, non-régression et recette IRL](tickets/TICKET-06-docs-tests-irl.md) | T01, T02, T03, T04, T05 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-31).
- [x] PRD-027 livré et validé (dépendance ; validé finalement par l'utilisateur
      après IRL Basalt v0.12 + long run Code avec tools/modifications).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01 `650c4a9`,
      T02 `b850fd0`, T03 `9383c0d`, T04 `33bbdb4`, T05 `de663c8`, T06 commit de
      clôture).
- [x] Critères de réussite observés/couverts : mauvais modèle impossible
      (Basalt externe/étranger refusé, PolyStrata switch vérifié ou refusé) ;
      crash du processus possédé détecté/relancé ; reload différé sans tuer de
      tour actif ; release par modèle chargé + échecs explicites ; inventaire
      hors event loop/caché TTL 30 s ; UI provenance/alias/état/erreur/refresh
      et blocage des modèles indisponibles/en échec.
- [x] Non-régression prouvée : `custom_packs/tests` **383/383**, `spaghui_app/tests`
      **179/179**, `node --check` tous JS, `check_install --mode cuda
      --require-cuda` OK ; tests providers/Basalt/routes/sessions/compaction/
      ressources/UI PRD-026 conservés.
- [x] Modifications de comportement §3 reportées/justifiées dans `README.md`,
      note PRD-012, `CHANGELOG.md`, `STATUS.md`.
- [x] Documentation mise à jour ; runtime recopié
      (`custom_packs/nex/` → `data/custom_nodes/nex/`) ; recette IRL consignée.
- [x] Intégration locale sur `main` (aucune branche/PR, aucun push) après accord
      explicite et mode autonome.

## 7. Validation et clôture

PRD-028 validé le 2026-12-31 par l'utilisateur (mode autonome après validation
explicite du PRD-027). **T01→T06 livrés** : état serveur/modèle vérifiable et
`ensure_ready(desired)`, reload config différé/sûr, release par modèle et refus
des échecs silencieux, inventaire caché/non bloquant, UI provenance/état/refresh,
docs/tests/runtime.

### Gates (2026-12-31)

- `custom_packs/tests` : **383/383** OK (nouveaux :
  `test_nex_agent_provider_lifecycle.py` 6,
  `test_nex_agent_reload_config.py` 5,
  `test_nex_agent_resource_release.py` 6,
  `test_nex_agent_inventory_cache.py` 4,
  `test_nex_agent_ui_provider_state.py` 4 ; tests existants adaptés aux
  nouveaux contrats sans affaiblissement).
- `spaghui_app/tests` : **179/179** OK.
- `node --check` : OK (tous JS `nex_agent`, ateliers, shared).
- `scripts/check_install.py --mode cuda --require-cuda` : OK (CUDA 13.2,
  kernel INT8 ConvRot OK, 370 types).
- Lint brain : 13 notes, 0 erreur.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).

### Recette IRL bornée (2026-12-31, sans GPU, sans toucher le serveur utilisateur)

- Basalt v0.12.0 `--mock-engine` sur port temporaire : `ensure_ready` Basalt
  sur serveur externe conforme → `state=ready`, `ensured=True`,
  `loaded_model=qwen4-stq4`, identité `{'service':'basalt'}`, `served_models`
  `('qwen4-stq4',)`, `owns_process=False` (aucun spawn/kill) ;
  `basalt_loaded_models` → `['qwen4-stq4']` ; contexte `/props?model=` → 32768
  (`source=probe`).
- Serveur externe ne servant pas le modèle demandé (`muse-stq30`) → refus
  explicite avec modèles disponibles, serveur non tué.
- Service HTTP étranger retournant `{"service":"not-basalt"}` sur `/health` →
  `ProviderUnavailableError` identité, aucun lancement/kill.
- Serveur utilisateur `127.0.0.1:8081` (Muse) non modifié ; aucun processus
  mock résiduel après tests.

### Points à confirmer en tests finaux IRL utilisateur

1. **Redémarrer SpaghUI** pour charger le runtime recopié (UI T05 et lifecycle).
2. Vérifier dans la modale : libellés/alias/provenance/état/erreurs, bannière
   de blocage modèle, refresh global `Refresh providers` et bouton `↻` par
   provider ; absence de régression changement de session/atelier/Close/Open.
3. Tester un run réel Basalt v0.12 (Qwen/Muse) et le release/switch (y compris
   multi-modèles si configuré) ; PolyStrata/Ollama smokes si disponibles.
