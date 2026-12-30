# PRD-024 — `nexAgent` : compaction du contexte façon PI

- Référence : PRD-024
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — implémentation livrée + tests IRL automatiques OK, validation IRL utilisateur en attente
- Date d'ouverture : 2026-12-30
- Validé par l'utilisateur le : — (obligatoire avant tout ticket `en cours`, code/commit)
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-024/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après rédaction et attend la validation explicite
> de l'utilisateur avant toute branche, tout code ou tout commit de ticket.

## 1. Contexte et objectif

Issu d'**ETUDE-004** (validée le 2026-12-30, §2.4/2.5/3.5/4/5) et de
**PRD-023** (étape 0 d'observabilité livrée et validée IRL le 2026-12-30) :
`nexAgent` observe désormais le contexte par appel (`stats.calls`,
`stats.context`, capacité provider/modèle, ligne UI) mais ne régule rien. Les
tours Code multi-outils font croître le contexte (mesures recette : estimé
1617→4312 en 5 appels ; 29 appels/6526 tokens lors d'une boucle de refus HITL)
et la session reste bornée par nombre de messages (`MAX_MESSAGES=60`,
`MAX_TOOL_MESSAGES=128`) avec perte définitive des messages évincés.

Cible retenue par l'utilisateur : la **compaction façon harness PI** — robuste
à la reprise (informations essentielles, étapes, références fichiers/images),
déclenchée manuellement (`/compact [instructions]`) ou automatiquement au
**seuil réel de 90 %** de la fenêtre, avec une réduction observée de 70–80 %
chez PI, en conservant **toutes les entrées brutes**.

Objectif vérifiable : lorsqu'un tour approche 90 % de la fenêtre (ou sur
commande manuelle), `nexAgent` produit un résumé structuré (modèle courant,
outils désactivés), ajoute une entrée de compaction, reconstruit la projection
envoyée au modèle (system + résumé + messages conservés) et continue/retente
sans perdre les entrées brutes ni casser les paires `tool_calls`/`tool`.

## 2. Périmètre

### Inclus

1. **Modèle de données de session et projection (T01)**
   - Entrées brutes **intégralement conservées** (fin de l'élagage par count
     destructif `MAX_MESSAGES`/`MAX_TOOL_MESSAGES` ; `MAX_SESSIONS` reste) ;
     aucune rétro-compatibilité requise (décision ETUDE-004 n° 9 : schéma v2
     repensé, anciennes sessions jetables).
   - Entrée de compaction `{type:"compaction", id, createdAt, summary,
     firstKeptEntryId, tokensBefore, usage, details:{read_files,
     modified_files, images/assets, steps}}` ; compactions répétées repartent
     de la frontière précédente ; `tokensBefore` recalculé sur la projection
     réelle.
   - Projection modèle : system prompt courant + **résumé de compaction**
     (message de contexte dédié, préfixe/suffixe explicites comme PI) + entrées
     depuis `firstKeptEntryId` (**y compris** appels/résultats d'outils
     conservés, paires préservées — décision n° 5) ; les entrées résumées ne
     sont plus envoyées mais restent dans le JSON/API session.
   - Session API/UI : lecture des entrées brutes + compaction entries ; les
     anciens champs `messages` utiles à l'historique UI restent dérivables/rendus
     (timeline + marqueur de compaction).
2. **Moteur de compaction déterministe + résumé (T02)**
   - Constantes centralisées dans `nex_agent/context.py` : seuil **0,90** réel
     (`contextTokens > 0.9 × window`), **`keepRecentTokens` = 20 % de la
     fenêtre** (interne au module de compaction, **jamais exposé à
     l'utilisateur**), forfait image, truncation sérialisation
     `TOOL_RESULT_MAX_CHARS = 2000`, borne de sortie du résumé (défaut
     ~1–2k tokens ou ≤ 10–15 % fenêtre, ajustable), ratio inline outils T04.
   - Points de coupe valides : `user`, `assistant`, messages custom ; **jamais
     un `toolResult`**. Si un même span user dépasse `keepRecentTokens`, coupe à
     un message assistant → deux résumés (historique + préfixe de tour)
     fusionnés avec séparateur explicite ; résumé précédent passé en contexte
     (itératif).
   - Sérialisation linéaire `[User] / [Assistant] / [Assistant tool calls] /
     [Tool result]`, `thinking` omis, résultats d'outils tronqués à 2 000 chars
     dans le texte à résumer.
   - Prompts (externalisés dans `prompts/` comme le reste) : system prompt de
     synthèse (ne pas continuer la conversation, format imposé) + prompts
     création / mise à jour / préfixe de tour ; format `Goal`, `Constraints &
     Preferences`, `Progress` (Done/In Progress/Blocked), `Key Decisions`,
     `Next Steps`, `Critical Context` + blocs `<read-files>` /
     `<modified-files>` cumulés + références images/assets/étapes (mieux que
     PI, via `data/assets`).
   - Extraction déterministe des fichiers lus/modifiés depuis les appels
     d'outils nexAgent (`read_text_file`, `write_text_file`, `edit_text_file`,
     `validate_sandbox_node`, guides) ; listes cumulées d'une compaction à
     l'autre ; listes `<read-files>/<modified-files>` ajoutées après le texte
     généré par passe déterministe et recopiées dans `details`.
   - Garde-fous : modèle/provider courants, **outils désactivés** ; réponse
     `error`/`length` → échec dur (pas de résumé tronqué persisté) ; rejet si
     le résumé contient un `toolCall` ; retry borné des coupures transitoires ;
     `usage` du résumé compté dans la session ; durée/latence visible ; échec
     propre (session utilisable, aucune perte d'entrée brute).
3. **Intégration runtime (T03)**
   - Déclenchement automatique **avant chaque appel provider** (`contextTokens
     > 0.9 × window`), y compris **en cours de tour d'outils** (Code) après
     chaque lot d'outils — pas seulement entre prompts ; le seuil utilise la
     mesure hybride PRD-023 (dernier usage provider + estimation du suffixe, ou
     ré-estimation après compaction).
   - **Récupération d'overflow** : erreur de contexte provider ou
     `stopReason: "length"` précoce → **une** tentative compaction + retry
     (aucun retry si la compaction échoue/est annulée).
   - Déclenchement manuel : route scopée `POST /api/nex_agent/<atelier>/compact`
     (et route legacy Prompt) avec `{session_id, instructions?}` ; refus propre
     si un tour est actif ou session invalide ; même moteur que l'auto.
   - Audit `compaction` (`tokens_before`, `tokens_after_est`, réduction,
     `usage`, `reason` manual|threshold|overflow) ; stats par appel inchangées
     pour le reste ; le tour expose l'état compaction (en cours/terminée/échec)
     pour l'UI/poll sans bloquer le stream.
4. **Sorties d'outils tronquées à la source + fichier complet (T04)**
   - Troncature avec **marqueur explicite** + **fichier complet sauvegardé**
     dont le chemin est fourni au modèle (dossier autorisé hors blacklist :
     ex. `data/nex_agent/tool_outputs/`, nettoyage borné taille/âge) ; fin du
     plafond muet 24 k chars de `tools/registry.py`.
   - Limite inline **adaptée à la fenêtre** (constante centralisée, défaut
     ≈ 10 % de la fenêtre en tokens ≈ 8–13k chars sur 32k, pas les 50 Ko de
     PI) ; résultat porte `truncated`/taille omise + chemin du fichier
     complet ; les outils fichiers existants gardent leurs bornes propres
     (lignes/entrées) mais signalent la troncature de façon homogène.
5. **Images : références, sortie au résumé, placeholder hors-vision (T05)**
   - Politique PI : pas de purge séparée ; l'image reste dans la projection
     tant que son message y est, sort du contexte modèle quand son message est
     résumé (asset conservé dans `data/assets`) ; le résumé référence
     `asset`/label/étape (pas de base64 dans le résumé).
   - Modèle non-vision avec images historiques : **placeholder explicite**
     `[image — asset <label>]` + avertissement UI (plus de refus de toute la
     session) ; refus conservé pour de **nouvelles** pièces jointes sur modèle
     non-vision ; retour automatique des images si on rebascule vision.
6. **UI compaction (T06)**
   - Commande manuelle `/compact [instructions]` dans le composer (Prompt +
     Code), interceptée localement (jamais envoyée au modèle) ; appel route
     scoped ; refus si tour actif.
   - Marqueur/carte non-modèle dans l'historique : « Contexte compacté :
     X → Y tokens (≈ −Z %) » ; ligne de stats/fenêtre continue d'afficher
     l'usage courant ; état compaction en cours/échec dans la bottom bar ;
     aucune action automatique supplémentaire.
   - Tests UI statiques + Node (`node --check`).
7. **Docs, tests, runtime et recette IRL (T07)**
   - README `nex_agent` (session v2, compaction auto/manuel, seuil/keep, format
     résumé, sorties d'outils, images), CHANGELOG, STATUS, PRD/tickets,
     `docs/prds/README.md`.
   - Tests sans GPU : modèle de données/projection, coupe (jamais toolResult,
     paires tool préservées, split turn), prompts/sérialisation/garde-fous,
     déclenchement 90 % y compris en cours de tour Code, manual/overflow une
     tentative, sorties d'outils + fichier complet, images/placeholder, UI.
   - Recette IRL : **avec des modèles adaptés** (cloud et local : ex. Basalt/
     Polystrata/Opencode/cloud) ; vérifier compaction vers 90 %, réduction
     observée, reprise après reload/rechargement (résumé + messages conservés),
     entrées brutes intactes, `/compact`, overflow si simulable, images.
     **Note** : les mesures/comportements de `gemma4:e4b` (modèle non destiné
     aux tâches agentielles, ex. boucle de refus) ne doivent pas conditionner
     de modification des prompts/déterministe sans confirmation sur modèles
     adaptés.

### Exclus (hors périmètre)

- Surcharge de la fenêtre depuis l'UI (propositions/plages calculées à la
  volée) : toujours reportée, clé config/probe + défaut 32 768 suffisent ici.
- Toggle UI d'activation/désactivation de l'auto-compaction (défaut : auto
  activée à 90 %, manuelle toujours disponible) — à réévaluer après IRL.
- Arbre de branches PI (`/tree`, branch summary) et mécanisme `context_edit`
  (omit/replace) : sans objet/faible valeur pour nexAgent v1.
- Réinjection des tool events des messages déjà résumés, archivage/UI
  d'historique complet, migration/suppression des anciennes sessions.
- Changement des prompts d'instructions de l'atelier Code ou du validateur
  JSON (sujets séparés).

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (+ tests `custom_packs/tests`, UI vanilla ES
  modules, zéro dépendance, aucune modification du cœur SpaghUI).
- Provider/session stdlib-only ; appels de synthèse bornés (timeout, sortie
  max, un seul retry transitoire), jamais de boucle de compaction infinie : un
  échec laisse la session utilisable et remonte l'erreur.
- Intégrité des paires `assistant(tool_calls)` → `tool(tool_call_id)` dans la
  projection (OpenAI-compat et Ollama native) ; jamais de coupe sur `tool`.
- Les fonctions déterministes (coupe, projection, sérialisation, extraction
  fichiers, comptage) doivent être pures/testables sans GPU ni réseau ; le seul
  appel LLM est la synthèse (prompt + parse/validation de format minimal :
  non vide, stopReason non `length`/`error`, pas de toolCall).
- Aucune régression PRD-023 : stats par appel (`stats.calls`), capacité
  (`stats.context`), ligne de stats, bascule/release local, robustesse
  UI/stop, pas de `num_ctx` injecté.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda` (GPU disponible), hook brain.
- Tests comportementaux IRL à mener avec des modèles adaptés (cf. T07).

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Surcharge UI de la fenêtre de contexte (propositions/plages calculées) | reporté | config + sondes + défaut 32 768 opérationnels |
| Toggle auto-compaction et réglage `reserve`/`keep` par l'utilisateur | reporté | constantes internes `context.py` |
| `context_edit` (omit/replace ciblé) et résumé de branches | écarté v1 | PI l'utilise surtout pour overflow/extensions |
| Vue « historique complet » des entrées brutes | reporté | données conservées côté stockage |
| Archivage/nettoyage des fichiers complets de sorties d'outils | inclus T04 borné | dossier dédié + purge taille/âge |
| Compaction sur un modèle de synthèse dédié différent du modèle de chat | reporté | v1 : modèle/provider courants, outils désactivés |

## 5. Décisions et points ouverts

Décisions issues d'ETUDE-004 (validée le 2026-12-30) ; aucun point bloquant
ouvert.

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Cible | tranché (utilisateur) | Compaction façon PI, entrées brutes conservées, résumé structuré, coupe aux tours/jamais toolResult, seuil 90 % réel, `keepRecentTokens` 20 % interne, manuel `/compact` + auto. | 2026-12-30 |
| 2 | Rétention/projection | tranché (utilisateur) | Toutes entrées brutes conservées ; compaction = entrée ajoutée + projection depuis `firstKeptEntryId` ; tool events conservés rejoués (paires préservées) ; aucune rétro-compat requise (schéma v2). | 2026-12-30 |
| 3 | Déclenchement | tranché (utilisateur) | Seuil réel 90 % (`0.9 × window`), vérifié avant chaque appel provider (y compris en cours de tour d'outils) ; commande manuelle `/compact [instructions]` ; une tentative compaction+retry sur overflow/length précoce. | 2026-12-30 |
| 4 | Budget conservé | tranché (utilisateur) | `keepRecentTokens` = 20 % de la fenêtre, interne au module de compaction, jamais exposé à l'utilisateur ; constantes dans `context.py`. | 2026-12-30 |
| 5 | Résumé | tranché (cadrage) | Format PI (Goal/Constraints/Progress/Key Decisions/Next Steps/Critical Context) + `<read-files>/<modified-files>` cumulés + références images/assets/étapes ; sérialisation linéaire, thinking omis, tool results tronqués 2 000 chars ; résumé itératif ; sortie bornée ; usage compté. | 2026-12-30 |
| 6 | Garde-fous synthèse | tranché (cadrage) | Modèle/provider courants, outils désactivés ; échec dur si `error`/`length` ; rejet si `toolCall` ; retry transitoire borné ; échec propre sans perte de données. | 2026-12-30 |
| 7 | Sorties d'outils | tranché (utilisateur) | Troncature à la source avec marqueur + fichier complet sauvegardé et chemin fourni ; limite inline adaptée à la fenêtre (≈ 8–13k chars sur 32k), pas 50 Ko. | 2026-12-30 |
| 8 | Images | tranché (utilisateur) | Pas de purge séparée : l'image sort du contexte quand son message est résumé, asset conservé et référencé dans le résumé ; hors-vision : placeholder `[image — asset <label>]` + avertissement UI (refus conservé pour nouvelles pièces jointes). | 2026-12-30 |
| 9 | Valeurs de base | tranché (utilisateur) | Module unique `context.py` : 32 768, seuil 0,90, keep 0,20, forfait image, troncature sérialisation 2 000 chars, borne sortie résumé, ratio inline outils — ajustables pendant le dev. | 2026-12-30 |
| 10 | Tests comportementaux | tranché (utilisateur) | Les échecs de `gemma4:e4b` (modèle non adapté) ne conditionnent pas de modifs ; valider les gates/prompts avec des modèles adaptés cloud et local. | 2026-12-30 |
| 11 | UI fenêtre/toggle | défaut | Hors périmètre v1 (backlog) : pas de surcharge UI de fenêtre ni toggle auto ; commande `/compact` + marqueur historique + état compaction. | 2026-12-30 |
| 12 | `context_edit`/branches | défaut | Écartés v1 (sans objet/faible valeur). | 2026-12-30 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Modèle de données session v2 et projection compaction](tickets/TICKET-01-modele-donnees-projection.md) | — | validé |
| T02 | [Moteur de compaction : coupe, sérialisation, résumé, garde-fous](tickets/TICKET-02-moteur-compaction.md) | T01 | validé |
| T03 | [Intégration runtime : auto 90 %, manuel, overflow, audit](tickets/TICKET-03-runtime-declenchement.md) | T02 | validé |
| T04 | [Sorties d'outils tronquées à la source avec fichier complet](tickets/TICKET-04-sorties-outils-fichier-complet.md) | T01 | validé |
| T05 | [Images : références au résumé et placeholder hors-vision](tickets/TICKET-05-images-placeholder-references.md) | T02 | validé |
| T06 | [UI : commande `/compact`, marqueur et état de compaction](tickets/TICKET-06-ui-compaction.md) | T03 | validé |
| T07 | [Docs, tests, runtime et recette IRL avec modèles adaptés](tickets/TICKET-07-docs-tests-irl.md) | T03, T04, T05, T06 | validé |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères de réussite observés en IRL avec modèles adaptés : compaction
      déclenchée vers 90 % (et manuelle), réduction mesurée, reprise sans perte
      (résumé + messages conservés), entrées brutes intactes, paires d'outils
      valides, fichier complet des sorties tronquées, images/placeholder.
- [ ] Non-régression PRD-023 (stats/appel, capacité, ligne UI, release/stop).
- [ ] Documentation mise à jour ; runtime recopié.
- [ ] Intégration sur `main` locale après accord explicite.

## 7. Validation et clôture

PRD validé le 2026-12-30 par l'utilisateur, mode autonome autorisé. **T01→T07
livrés** : session v2/projection, moteur de compaction, runtime auto 90 % /
manuel / overflow, sorties d'outils + fichier complet, images/placeholder,
UI `/compact` + marqueur, docs/runtime/gates. Gates : `custom_packs/tests`
313/313, `spaghui_app/tests` 179/179, `node --check` OK,
`check_install.py --mode cuda --require-cuda` OK.

### Recette IRL automatique (2026-12-30, modèle adapté local)

Conditions : serveur `127.0.0.1:8189`, `basalt/qwen4-stq4`, override temporaire
`context_window = 8192` pour provoquer le seuil (restauré et serveur redémarré
après tests ; modèles libérés). Sessions laissées pour inspection : Code
`s_fa6ac2b6ed1345dd`, Prompt `s_39cdf06b240d45f0`, Code manuel
`s_5158768262894633`.

- **A — Code auto + outils + troncature** : 1er tour 8 appels/outils lecture
  (estimé 1678→6032) ; tour suivant 3 appels, **compaction automatique**
  déclenchée entre lots d'outils (`reason=threshold`, 7075 → 3888 tokens estimés,
  réduction **45 %** — fenêtre de test réduite à 8192 avec surcoût
  system+tools ; sur 32k la réduction attendue est plus proche des 65–75 %,
  summary split-turn `Original Request/Progress/Context` + 580 tokens de
  résumé, usage 3401/580). Entrées brutes conservées (23 messages dont 10 tool
  + 1 compaction, 11 assistant tool_calls), `stats.calls` par appel OK,
  sortie `read_guide("standards")` tronquée (3462 chars) + fichier complet
  5754 o dans `data/nex_agent/tool_outputs/`.
- **B — Prompt manuel `/compact` avec image** : tour image (Basalt vision),
  `POST /api/nex_agent/compact` avec instructions → `ok`, 1663 → 747 tokens
  estimés (réduction **55,1 %**), 1,5 s, `details.image_assets` contient
  `ref.png` + asset, résumé `<image-assets>` avec asset, instructions stockées,
  pièce jointe brute conservée, résumé split-turn de préfixe.
- **C — Code manuel scopé** : `read_guide` tronqué (3459 chars + fichier),
  `POST /api/nex_agent/code/compact` → `ok`, 2607 → 2139 tokens (18 %, contexte
  court), 1 compaction, 2 appels.
- **Ajustement issu du run** : la première tentative a échoué en `length`
  (`Compaction failed: generation hit the token cap…`) car le modèle de
  résumé héritait du thinking par défaut (`high`) ; le résumé est passé en
  `thinking="off"` (repli si provider refuse) et la borne de sortie minimale à
  1024 tokens ; échec propre observé (aucune entrée perdue, tour poursuivi),
  puis les 3 scénarios passent.
- **Nettoyage** : `settings.toml` restauré à l'identique, serveur redémarré,
  `POST /api/nex_agent/release {all:true}` → basalt/polystrata `unloaded`,
  `busy_servers: []`.

**Validation finale** : en attente du retour utilisateur (rapport ci-dessus et
sessions inspectables dans l'UI) avant passage à `terminé`.

**Suite liée** : la récupération des ressources référencées après compaction
(images compactées, fichiers, artefacts, extension CSV/texte) est cadrée dans
**PRD-025** (`docs/prds/PRD-025-nex-agent-compaction-resources/`, brouillon à
valider).
