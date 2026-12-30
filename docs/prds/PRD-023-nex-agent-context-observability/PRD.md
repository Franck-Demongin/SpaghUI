# PRD-023 — `nexAgent` : observabilité du contexte (étape 0)

- Référence : PRD-023
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé (validé IRL 2026-12-30)
- Date d'ouverture : 2026-12-30
- Validé par l'utilisateur le : 2026-12-30
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-023/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé le 2026-12-30 ; exécution en mode autonome
> autorisée explicitement par l'utilisateur (« Validé, mode autonome
> enclenché »). Les ticket sont enchaînés dans l'ordre, un commit par ticket.

## 1. Contexte et objectif

Issu de l'étude **ETUDE-004** (`docs/etudes/ETUDE-004-nex-agent-context/`,
validée le 2026-12-30, décision n° 0) : la gestion actuelle du contexte dans
`nexAgent` est un budget en **nombre de messages** (20/60/128), sans conscience
des tokens ni de la fenêtre du modèle ; seul `prompt_tokens` du **dernier**
appel provider est conservé (`runtime.py:_run_turn` écrase `chat.last_stats` à
chaque étape), et aucune capacité de contexte n'est résolue ni affichée.

Avant toute décision de régulation (compaction façon PI, PRD-024), l'utilisateur
a acté de commencer par **l'observation seule** : obtenir, provider par
provider, la **taille du contexte envoyée à chaque tour** et la **capacité
déclarée du modèle qui tourne** (architecture + limite autorisée par les
réglages du provider), sans rien décider ni modifier le comportement d'envoi.

Objectif unique et vérifiable : à chaque appel provider (y compris chaque étape
d'un tour d'outils), `nexAgent` enregistre et affiche en lecture seule
l'évolution du contexte (tokens évalués par le provider, estimation locale,
capacité déclarée : architecture, provider, source) par rapport au maximum
autorisé, sans aucune coupe ni réglage automatique.

## 2. Périmètre

### Inclus

1. **Socle de valeurs de base et estimation locale (T01)**
   - Module unique de constantes/paramètres de contexte (ex.
     `custom_packs/nex/nex_agent/context.py`) portant les valeurs de base
     partagées et ajustables pendant le dev : **fenêtre par défaut 32 768**
     (`DEFAULT_CONTEXT_WINDOW`), **forfait image 4 800 chars ≈ 1 200 tokens**
     (réf. PI), heuristique `chars/4` (`Math.ceil`/équivalent), etc. Aucune
     valeur magique dispersée ; les constantes de compaction (`0.90`, `0.20`)
     seront ajoutées par PRD-024, pas de code mort ici.
   - Estimateur local du payload réellement préparé (messages : texte, `tools`,
     `tool_calls`/arguments, images au forfait, system prompt) → tokens estimés,
     fonction pure testable.
2. **Capture par appel provider (T02)**
   - **Estimation à posteriori** ancrée sur les résultats renvoyés par le
     provider **après la réponse complète** (`usage.prompt_tokens` /
     `prompt_eval_count`, `completion_tokens`, **CoT inclus** quand le provider
     le compte dans `usage`), collectée/recalculée **à chaque fois que c'est
     possible** : chaque étape d'un tour, chaque retour d'outil, chaque appel
     provider (un tour d'outils = plusieurs appels).
   - Conserver les stats **par appel** (ne plus écraser les appels
     intermédiaires) : `provider_prompt_tokens`, `estimated_prompt_tokens`,
     `completion_tokens` (et indicateurs estimé/absent existants), index/phase ;
     persister dans la session et exposer dans `/poll`.
   - Estimation locale `chars/4` en complément/repli quand le provider ne
     fournit pas de chiffre (jamais présentée comme exacte).
3. **Capacité déclarée du modèle (T03)**
   - Résolution au démarrage du tour (par provider/modèle) d'un descripteur
     `{window, architecture_context, provider_context, source}` avec
     `source ∈ {probe, config, default}` :
     - **Ollama** : `/api/show` → `model_info.<arch>.context_length`
       (architecture) et `parameters` (`num_ctx` du Modelfile = contexte
       effectif) ; `/api/ps` si disponible pour le modèle chargé ;
     - **Basalt** : `/health` `max_context`, `/props`
       `default_generation_settings.n_ctx`, `/v1/models` `context_length` ;
     - **PolyStrata** : `/props` `default_generation_settings.n_ctx`,
       `/v1/models` `context_length`/`max_model_len` ;
     - **OpenAI-compat / OpenCode** : `/v1/models` `context_length` /
       `max_model_len` si présent ;
     - **config** : clé `capabilities.context_window` par provider et surcharge
       par modèle dans `settings.toml` (validation stricte, entier ≥ 1) ;
     - **défaut** : fenêtre inconnue → **32 768 tokens** (source `default`,
       affichée comme telle).
   - Cache court par provider/modèle ; aucune injection de `num_ctx` ni
     modification des requêtes (observation pure).
4. **Affichage lecture seule (T04)**
   - Ligne de stats complétée (Prompt et Code) montrant l'évolution du contexte
     par rapport au maximum autorisé : ex. « contexte : 8 102 / 32 768 (25 %) »
     avec marqueur estimé si le provider ne fournit pas le chiffre, et mention
     de la source `default` le cas échéant ; données présentes dans `/poll` et
     persistées dans la session pour analyse.
   - Aucune décision, aucune coupe, aucun déclenchement, aucun réglage UI de
     fenêtre (surcharge UI = plus tard, hors PRD).
5. **Docs, tests, runtime et IRL (T05)**
   - Tests sans GPU (module, fixtures providers, multi-appels, config,
     payloads, UI statique) ; README, CHANGELOG, STATUS, PRD/tickets ; runtime
     recopié ; recette IRL (Ollama local/cloud, Basalt ou PolyStrata, provider
     sans capacité → repli 32 768).

### Exclus (hors périmètre)

- **Toute régulation** : pas de compaction, pas de résumé, pas de troncature
  par tokens, pas de seuil 90 % actif, pas de `keepRecentTokens`, pas de
  `num_ctx` forcé, pas de retry d'overflow (cible PRD-024).
- Pas de surcharge de la fenêtre depuis l'UI ni de propositions/plages
  calculées (plus tard) ; pas de refonte du format de session/historique
  (aucune rétro-compat requise, décision ETUDE-004 n° 9 : les anciennes
  sessions peuvent être ignorées/supprimées).
- Pas de changement de politique images (placeholder hors-vision, références
  au résumé = PRD-024) ni des sorties d'outils.
- Pas de correction du comportement de troncature existant (`MAX_MESSAGES`,
  `max_history`, etc.) — l'observation doit refléter l'existant.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (+ tests `custom_packs/tests`, UI vanilla ES
  modules, zéro dépendance, aucune modification du cœur SpaghUI).
- Providers stdlib-only ; toute sonde HTTP est bornée (timeout court) et mise
  en cache ; une sonde qui échoue ne bloque jamais un tour (repli `config` ou
  `default`).
- **Lecture seule** : le payload envoyé au provider ne doit pas changer
  (aucune option ajoutée, aucun message retiré) ; seule l'observation et
  l'écriture de métadonnées de stats/session changent.
- Aucune rétro-compatibilité exigée pour les sessions existantes : schéma de
  stats/contexte nouveau accepté ; tests sur fixtures du nouveau format.
- Confidentialité : pas de contenu de message/image dans les logs ou les
  nouvelles métadonnées (uniquement des compteurs et sources).
- Gates : `.venv/bin/python -m unittest discover -s spaghui_app/tests`,
  `.venv/bin/python -m unittest discover -s custom_packs/tests`,
  `node --check` sur les JS modifiés,
  `.venv/bin/python scripts/check_install.py --mode cuda --require-cuda`
  (GPU disponible), hook brain pré-commit.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Surcharge de la fenêtre depuis l'UI (propositions/plages calculées à la volée) | reporté | dépend de l'affichage lecture seule livré ici |
| Indicateur d'en-tête permanent (hors ligne de stats) | reporté | v1 : ligne de stats par réponse |
| Comptage exact via endpoints `/tokenize` ou `/v1/messages/count_tokens` | reporté | estimation locale + usage provider suffisent en étape 0 |
| Compaction façon PI (seuil 90 %, `keepRecentTokens` 20 %, résumé structuré) | hors PRD | PRD-024 après mesures |

## 5. Décisions et points ouverts

Décisions issues d'ETUDE-004 (validée le 2026-12-30) ; aucun point bloquant
ouvert.

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Séquencement | tranché (utilisateur) | Étape 0 = observabilité lecture seule d'abord ; aucune décision de régulation. | 2026-12-30 |
| 2 | Estimation | tranché (utilisateur) | À posteriori, ancrée sur les résultats provider après réponse complète (prompt + completion, CoT inclus), collectée à chaque fois que possible (étapes, retours d'outils) ; estimation locale `chars/4` + forfait image ~4 800 chars en complément/repli. | 2026-12-30 |
| 3 | Fenêtre inconnue | tranché (utilisateur) | 32 768 tokens (source `default` affichée) ; surcharge UI plus tard. | 2026-12-30 |
| 4 | Capacité | tranché (cadrage) | Sonde provider (`/api/show`, `/props`, `/health`, `/v1/models`) + clé config `capabilities.context_window` (provider/modèle) + repli 32 768 ; `source` exposée. | 2026-12-30 |
| 5 | Affichage | tranché (utilisateur) | Observer l'évolution du contexte par rapport au maximum autorisé, en lecture seule. | 2026-12-30 |
| 6 | Rétro-compatibilité | tranché (utilisateur) | Aucune requise : feuille blanche pour les sessions/stats. | 2026-12-30 |
| 7 | Valeurs de base | tranché (utilisateur) | Module unique de constantes/paramètres de contexte, facilement modifiable pendant le dev. | 2026-12-30 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Socle de valeurs et estimation locale du contexte](tickets/TICKET-01-socle-estimation.md) | — | validé |
| T02 | [Capture par appel provider et persistance des stats de contexte](tickets/TICKET-02-capture-par-appel.md) | T01 | validé |
| T03 | [Résolution de la capacité de contexte provider/modèle](tickets/TICKET-03-capacite-provider-modele.md) | T01 | validé |
| T04 | [Affichage lecture seule de l'évolution du contexte](tickets/TICKET-04-ui-observation.md) | T02, T03 | validé |
| T05 | [Docs, tests, runtime et recette IRL](tickets/TICKET-05-docs-tests-irl.md) | T02, T03, T04 | validé |
| T06 | [Libération des ressources locales à la bascule et robustesse de release](tickets/TICKET-06-release-ressources-locales.md) | T03 | validé |
| T07 | [Robustesse UI : polling, arrêt, erreurs obsolètes et bouton Release](tickets/TICKET-07-ui-polling-release-robuste.md) | T06 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur le 2026-12-30 avant l'exécution des tickets.
- [x] Tous les tickets validés (T01→T07, gates au vert, commits référencés).
- [x] Critères de réussite observés en IRL (2026-12-30) : bascules
      Basalt ↔ Ollama ↔ Basalt ↔ Polystrata sans OOM, reprise de session,
      cohérence des stats d'utilisation vérifiée aussi avec images ; tours
      multi-appels, capacité résolue par provider/modèle, payload inchangé
      (tests), aucun message coupé, `num_ctx` non injecté.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, PRD/tickets,
      README) ; runtime recopié (`data/custom_nodes/nex/`).
- [x] Intégration sur `main` locale (implémentation directe, aucun push/PR).

## 8. Incident IRL du 2026-12-30 — bascule locale, release et UI bloquée

### 8.1 Analyse précise de la situation

Scénario utilisateur (atelier Prompt) : session multi-tours cohérente sur
Basalt (`qwen4-stq4`, modèle managé local), puis changement de provider/modèle
vers `ollama/gemma4:e4b` (local, 8.0B Q4_K_M ≈ 9,6 Go) → erreur
`HTTP 500 : {"error":"an error was encountered while running the model: CUDA
error: out of memory"}`. Symptômes associés : bouton **Release local models**
erratique, UI bloquée avec le bouton Stop affiché (sans effet apparent), message
d'erreur persistant alors que la VRAM a été libérée.

Constats vérifiés le 2026-12-30 :
- Basalt restait chargé après le tour (`GET :8081/health` → `loaded: true`,
  `nvidia-smi` → 15 077 / 16 303 MiB) ; Ollama n'avait rien chargé
  (`/api/ps` vide) ; la sonde de capacité de PRD-023 (`/api/show` sur
  `gemma4:e4b`) **ne charge pas le modèle** et ne change pas la VRAM
  (15 077 MiB avant/après) → **PRD-023 n'est pas la cause** de l'OOM.
- **Cause 1 — bascule locale sans libération du concurrent** : `release()` /
  `autoRelease` ne s'exécutent qu'à la fermeture de la modale ou au run d'un
  workflow. `OllamaNativeAdapter.ensure_ready` (lifecycle `external`, hérité
  d'OpenAIChatAdapter) n'appelle jamais `ctx.release_competing(...)`, et
  `BasaltAdapter` / `PolystrataAdapter` n'implémentent pas
  `release_competing_resources` (seul Ollama le fait via
  `release_local_models`). Asymétrie : Ollama → Basalt/PolyStrata libère (le
  managé appelle `release_competing`), mais Basalt/PolyStrata → Ollama local ne
  libère rien (et managé → managé non plus). De plus, un changement de modèle
  local Ollama ne décharge pas les autres modèles chargés (`/api/ps`).
- **Cause 2 — bouton Release erratique** :
  - `release(all=True)` n'annule pas les tours actifs : pendant un tour ou un
    chargement, `/v1/unload` répond `409 busy` (ou Ollama garde le modèle) →
    résultat dépendant du timing ;
  - pour Basalt, `release(all=True)` passe `spec.default_model` à
    `unload_basalt_model` ; si le modèle réellement chargé diffère (override /
    modèle sélectionné), le serveur répond 404 → exception classée `busy` ;
  - toute erreur de transport / serveur managé simplement arrêté est classée
    `busy` (`runtime.exited()` est faux quand aucun processus possédé n'existe)
    → l'UI affiche `busy` alors que rien n'est chargé, et le bouton semble ne
    « marcher qu'une fois sur deux » ;
  - un seul essai sans annulation ni retry, contrairement à
    `release_local_resources()` (workflow) qui annule les tours et retente ; le
    `autoRelease` de fermeture peut également courir contre un tour actif ;
  - côté UI, `releaseLocal()` n'a pas de garde en vol (clics multiples) et son
    message est écrasé par le polling d'un tour encore actif.
- **Cause 3 — UI bloquée sur le bouton Stop** : dans l'atelier Prompt,
  `pollTurn()` en cas d'échec réseau (`catch`) met `state.polling = null` sans
  réessai et laisse `state.turn` en `running`/`stopping` → le bouton Stop reste
  affiché ; `stopTurn()` passe en `stopping`, désactive le bouton, poste
  `/stop`, ignore la réponse et **ne relance jamais le polling** → bouton Stop
  affiché, désactivé, sans effet apparent. L'atelier Code a déjà un retry de
  polling, mais son `stopTurn()` en échec laisse aussi `stopping` sans
  relance garantie.
- **Cause 4 — erreur persistante après libération** : après un tour en
  `error`, `state.turn` reste en erreur et le texte d'erreur de la barre de
  statut n'est effacé ni par un changement de provider/modèle ni par un release
  réussi ; si le polling est mort (cause 3), l'UI ne se resynchronise plus.
  Le classement `busy` à tort (cause 2) affiche de surcroît `busy` alors que la
  VRAM est effectivement libérée.

### 8.2 Correctifs inclus

- **T06 (backend)** : libération des concurrents à la bascule locale
  (implémentations `release_competing_resources` Basalt/PolyStrata + Ollama
  local qui libère les autres providers et les autres modèles Ollama sauf la
  cible ; rien pour un modèle cloud), `release(all=True)` qui annule les tours
  actifs, retente une fois les `busy`, décharge Basalt sans nom de modèle
  imposé et classe un serveur injoignable comme `not loaded` (pas `busy`).
- **T07 (UI)** : polling Prompt robuste (retry borné puis remise à zéro de
  l'état), `stopTurn()` qui exploite la réponse, relance le polling si le tour
  reste actif et nettoie l'état sinon, `releaseLocal()` avec garde en vol et
  effacement des erreurs/tours terminés obsolètes, effacement de l'erreur
  résiduelle au changement de provider/modèle ; alignement de l'arrêt Code.

## 7. Validation et clôture

PRD validé le 2026-12-30 par l'utilisateur, mode autonome autorisé pour
l'enchaînement T01→T05. **Implémentation livrée le 2026-12-30** (commits
`236b68b` T01, `02bc64e` T02, `7cfc1f7` T03, `0a248ef` T04, T05) :

- **T01** : `nex_agent/context.py` (valeurs de base : 32 768, forfait image
  4 800 chars, `chars/4` ; estimateur payload + normalisation d'usage) et 9
  tests.
- **T02** : capture par appel (`ChatStats.estimated_prompt_tokens`,
  `ChatSession.call_stats`, estimation dans les deux transports sans modifier
  le payload, `stats.calls` par étape en session/`/poll`), 4 tests.
- **T03** : `capabilities.context_window` (provider/modèle, priorité config >
  sonde > 32 768 `default`), sondes Ollama `/api/show`+`/api/ps`, Basalt,
  PolyStrata, OpenAI-compat/OpenCode, cache 60 s, `turn["context"]` +
  `stats["context"]`, 14 tests.
- **T04** : `web/shared/context-stats.js` + ligne de stats Prompt/Code
  (`contexte : X / max (%)`, `≈ … (estimé)`, `· max par défaut`), 5 tests + 3
  assertions Node.
- **T05** : docs, runtime recopié, gates (`custom_packs/tests` 259/259,
  `spaghui_app/tests` 179/179, `node --check`, `check_install --require-cuda`
  OK), sondes réelles bornées (Ollama cloud 262 144 `probe`, Ollama local
  architecture 1 048 576 / provider 32 768, OpenCode Go 1 000 000 `probe`,
  Basalt/PolyStrata arrêtés → 32 768 `default`).

**Correctifs IRL du 2026-12-30 (§8, T06/T07)** :
- T06 : libération des concurrents à la bascule locale (Basalt/PolyStrata →
  Ollama local, managé → managé), `release_ollama_models(keep=)`,
  `release(all=True)` avec annulation des tours actifs + retry busy + Basalt
  déchargé sans nom imposé + serveur injoignable classé `not loaded`
  (8 tests `test_nex_agent_release_switch.py`).
- T07 : polling Prompt avec retries/reset, `stopTurn` qui exploite la réponse
  et relance le polling, `releaseLocal` avec garde en vol et purge des états
  terminaux/erreurs obsolètes, effacement de l'erreur au changement de
  provider/modèle, arrêt Code robuste (6 tests UI + `node --check`).

**Recette complémentaire atelier Code (outils)** : protocole détaillé dans
[`RECETTE-contexte-code.md`](RECETTE-contexte-code.md) (S1→S7 : capacité,
tour multi-outils lecture, outil volumineux, HITL/écriture/validation,
multi-tours/reprise, bascule provider/modèle, lecture des stats persistées) ;
à dérouler par l'utilisateur avant de calibrer PRD-024.

**Validation IRL utilisateur (2026-12-30)** : « D'après mes tests tout
fonctionne ! Passage de Basalt à Ollama à Basalt à Polystrata, reprise de
session, cohérence des stats d'utilisation (testée aussi avec des images). »
Les défauts remontés lors des tests sont **hors périmètre** de ce PRD.
**PRD-023 clos le 2026-12-30.** Aucune régulation : messages/options inchangés,
`num_ctx` non injecté. Suite : cadrage de PRD-024 (compaction façon PI) sur
demande.
