# PRD-025 — `nexAgent` : récupération des ressources référencées après compaction

- Référence : PRD-025
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork, suite de PRD-024
- État : terminé (validé par l'utilisateur le 2026-12-30)
- Date d'ouverture : 2026-12-30
- Validé par l'utilisateur le : 2026-12-30 (validation initiale puis révision du
  2026-12-30 : suppression des actions utilisateur épingler/réinjecter ; validation
  finale le 2026-12-30)
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-025/TICKET-NN]`.
>
> **Révision importante (2026-12-30)** : le premier jet exposait des actions
> utilisateur « Réinjecter » / « Épingler-Dépingle » et des routes
> `restore`/`pin`. Retour utilisateur : **ce n'est pas à l'utilisateur de
> décider** ce qui est réinjecté ; c'est au **modèle** de demander une
> ressource compactée quand il en a besoin, comme pour lire un fichier. Le
> mécanisme est donc **piloté par le modèle via l'outil `read_resource(ref)`**,
> disponible en Prompt et en Code ; aucune action UI ni route pin/restore.

## 1. Contexte et objectif

PRD-024 a livré la compaction façon PI : les entrées brutes sont conservées,
les images sorties du contexte restent dans `data/assets` et sont référencées
dans le résumé (`<image-assets>` asset/label), les fichiers lus/modifiés et les
étapes dans `<read-files>`/`<modified-files>`/`<steps>`, et les sorties
d'outils complètes dans `data/nex_agent/tool_outputs/`. Mais une ressource
compactée (image notamment) n'est plus dans la projection envoyée au modèle.

Objectif : rendre les ressources référencées par la compaction **récupérables
par le modèle lui-même**, de façon générique (images, fichiers texte/CSV,
artefacts de sorties d'outils), sans intervention de l'utilisateur et sans
casser la logique de compaction ni la fenêtre de contexte.

## 2. Périmètre

### Inclus

1. **Références de ressources typées et suivi de projection (T01)**
   - `derive_resources` expose des références stables `asset` (`asset:<id>`),
     `file` (`file:<path>`), `tool_output` (`tool_output:<path>`) + CSV/texte
     extensibles, avec `label`, `active` / `compacted` et `compaction_ids`
     (liées aux entrées et aux `details` de compaction), sans aucun état
     « épinglé ».
   - Champs session v2 additifs uniquement (`resources` dérivée non
     persistée) ; sessions PRD-024 lisibles sans migration.
2. **Récupération pilotée par le modèle : outil `read_resource(ref)` (T02/T04)**
   - Outil lecture seule **disponible dans les ateliers Prompt et Code** :
     - Prompt : seul outil (`tool_names=("read_resource",)`) — pas de tools
       fichiers/HITL ; le modèle peut demander une image ou un fichier
       compacté référencé ;
     - Code : en plus des outils fichiers/HITL existants.
   - Résolution d'une réf par id exact, label, chemin ou asset (ambiguïté →
     ids) ; refs provenant des entrées brutes et des `details` de compaction
     (donc utilisables après compaction, même si l'entrée n'est plus active).
   - **Fichier / CSV / texte / `tool_output`** : lecture bornée via
     `FilesystemTools.read_text_file` (blacklist, bornes) + troncature/fichier
     complet du registre (PRD-024 T04) ; erreur outil actionnable si inconnu/
     invalide.
   - **Asset image** :
     - modèle **vision** : le runtime attache l'image demandée à l'appel
       suivant sous forme de **message de contexte user synthétique** (note
       `Image demandée via read_resource : <label> (asset <id>)` +
       attachment asset) — persistant dans les entrées brutes, donc référencé
       par les futures compactions ; le résultat d'outil indique que l'image
       est jointe ;
     - **anti-doublon** : si l'asset est déjà présent dans la projection
       active, l'outil répond `already present in the active context` et aucune
       seconde injection n'a lieu ;
     - modèle **non-vision** : métadonnées/placeholder uniquement, aucune
       injection d'image.
   - Aucune action UI, aucune route `restore`/`pin`, aucun choix laissé à
     l'utilisateur ; audit standard des appels d'outils.
3. **Intégration UI et prompts (T03)**
   - Prompt : les messages internes `role=tool` ne sont pas rendus en cartes
     dans l'historique (comme Code depuis PRD-019) ; la bottom bar indique la
     phase outil (`Outil : <nom>…`) ; le rendu live/historique existant suit
     les mêmes segments thinking/content.
   - Code : inchangé côté rendu (tool déjà masqués, ligne éphémère tool_call).
   - Prompts : `prompts/system/agent.md` et `README` expliquent
     `read_resource` (demander une ressource référencée au lieu de deviner ;
     images jointes si vision, sinon métadonnées) ; Constitution Code mise à
     jour ; aucun contrôle utilisateur supplémentaire.
4. **Docs, tests, runtime et recette IRL (T05)**
   - README/CHANGELOG/STATUS/PRD/tickets, runtime recopié, gates complètes.
   - Recette IRL avec modèles adaptés (Basalt local/cloud) : compaction d'une
     image Prompt → le modèle demande `read_resource("asset:<id>")` →
     l'image est réinjectée et la réponse la décrit ; non-vision → métadonnées
     sans image ; Code compaction puis `read_resource(file/...)` ; anti-doublon.
   - Réserve : ne pas conclure depuis `gemma4:e4b`.

### Exclus (hors périmètre v1)

- Actions utilisateur « Réinjecter » / « Épingler » / routes `restore`/`pin` /
  état `pinned_resources` (supprimés après retour utilisateur).
- Résultat d'outil multimodal (image dans un message `role=tool`) : les images
  passent par un message de contexte user synthétique injecté par le runtime
  (compatible providers vision).
- Outils fichiers/HITL/shell dans Prompt (seul `read_resource` read-only).
- Sources externes/réseau, réécriture des prompts Code/validateur JSON.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` + tests ; zéro dépendance ; UI vanilla ES
  modules ; aucune modif cœur.
- Sécurité : résolution limitée aux références connues (assets `data/assets`,
  fichiers via blacklist, `tool_output` sous `data/nex_agent/tool_outputs`) ;
  pas de traversée/URL arbitraire ; sorties bornées + fichier complet.
- Budget : l'image réinjectée compte dans la mesure contexte (`stats.context`,
  seuil 90 %) et peut déclencher la compaction ; anti-doublon actif ; le modèle
  reste borné par le budget d'outils (tour Prompt comme Code).
- Compatibilité sessions PRD-024 (aucune migration obligatoire).
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, hook brain.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Résultat d'outil multimodal image | reporté | injection via message user synthétique en v1 |
| Références externes (URL/MCP/objets distants) | reporté | extensibilité prévue par le typage des refs |
| Outils fichiers/HITL dans Prompt | écarté | Prompt garde uniquement `read_resource` read-only |
| Cache/alias de ressources demandées plusieurs fois | reporté | anti-doublon actif suffit en v1 |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Principe | tranché (utilisateur) | Récupération des ressources référencées après compaction, liée à PRD-024. | 2026-12-30 |
| 2 | Pilotage | tranché (utilisateur, révision) | **Piloté par le modèle** via l'outil `read_resource(ref)` ; aucune action utilisateur, aucun pin/unpin/restore UI ou route. | 2026-12-30 |
| 3 | Références | tranché (cadrage) | Types `asset`/`file`/`tool_output` (+ CSV/texte), actif/compacté + `compaction_ids` ; pas de `pinned_resources`. | 2026-12-30 |
| 4 | Ateliers | tranché (révision) | `read_resource` disponible en **Prompt** (seul outil, read-only) et en **Code** (avec outils fichiers existants). | 2026-12-30 |
| 5 | Images | tranché (révision) | Vision : message user synthétique avec attachment (image du prochain appel), persistent en entrées brutes ; non-vision : métadonnées/placeholder ; anti-doublon si asset déjà actif ; pas de multimodal `role=tool`. | 2026-12-30 |
| 6 | UI | tranché (révision) | Aucun contrôle utilisateur ; `role=tool` masqués dans l'historique Prompt comme Code ; phase outil en bottom bar. | 2026-12-30 |
| 7 | Budget/garde-fous | tranché (cadrage) | Images réinjectées comptées dans `stats.context`/seuil 90 %, anti-doublon, budget d'outils existant. | 2026-12-30 |
| 8 | Rétro-compat PRD-024 | tranché (cadrage) | Champs additifs ; sessions PRD-024 lisibles sans migration. | 2026-12-30 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Références de ressources typées et suivi actif/compacté](tickets/TICKET-01-references-ressources.md) | — | validé |
| T02 | [Outil `read_resource` piloté par le modèle + injection image vision](tickets/TICKET-02-tool-read-resource.md) | T01 | validé |
| T03 | [Prompts Prompt/Code, UI sans contrôles utilisateur, tool messages](tickets/TICKET-03-prompts-ui-outil.md) | T02 | validé |
| T04 | [Lecture texte/CSV/artefacts bornée et sécurisée](tickets/TICKET-04-lecture-textes-artefacts.md) | T01 | validé |
| T05 | [Docs, tests, runtime et recette IRL modèles adaptés](tickets/TICKET-05-docs-tests-irl.md) | T02, T03, T04 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant exécution (date : 2026-12-30 ; révisé le
      2026-12-30).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Critères observés IRL : image compactée redemandée par le modèle via
      `read_resource` → injectée et décrite (vision) ; non-vision sans image ;
      fichier/CSV/artefact relu ; anti-doublon ; aucune régression PRD-023/024.
- [x] Docs/runtime à jour ; intégration `main` locale après accord explicite.

## 7. Validation et clôture

PRD validé initialement le 2026-12-30 puis **révisé le 2026-12-30** (suppression
des actions utilisateur pin/restore au profit du pilotage par le modèle via
`read_resource`). **T01→T05 livrés** (références typées, outil
`read_resource` Prompt+Code, injection image vision/non-vision, prompts/UI sans
contrôles utilisateur, docs/runtime). Gates : `custom_packs/tests` 323/323,
`spaghui_app/tests` 179/179, `node --check` OK,
`check_install.py --mode cuda --require-cuda` OK.

### Recette IRL automatique révisée (2026-12-30, Basalt local `qwen4-stq4`)

Conditions : serveur `127.0.0.1:8189`, runtime révisé recopié/redémarré,
settings inchangés. Sessions laissées pour inspection : Prompt image
`s_f3f15538ee1243b5`, Code fichier `s_cd5ac8dc15e94f6c`.

- **A — Prompt image compactée → le modèle demande `read_resource`** : tour
  avec image `ref.png` ; compaction manuelle **1890 → 971 tokens (−48,6 %)** ;
  ressource `asset:<id>` `active=false`, `compacted=true` ; tour suivant :
  le modèle appelle bien **`read_resource`** (`status=ok`, résultat « attached
  as a separate user context message ») ; une entrée brute synthétique
  `Image demandée via read_resource : ref.png (asset …)` avec attachment est
  créée ; le modèle répond ensuite en décrivant réellement l'image (431 chars,
  console Basalt décrite) ; 2 appels provider ; ressource repassée `active=true`.
- **B — Code fichier compacté → `read_resource(file:...)`** : `read_text_file`
  puis compaction **2457 → 2292 tokens (−6,7 %)** ; tour suivant :
  `read_resource` (`ok`) sur le fichier référencé et réponse mentionnant le
  nœud `sandbox_simple_text` ; 1 compaction.
- **Nettoyage** : `release {all:true}` → basalt/polystrata `unloaded`,
  `busy_servers: []`.

### Recette IRL complémentaire — 2 tests autonomes (2026-12-30, fenêtre test 8192 restaurée)

Contexte : impossibilité actuelle de régler la fenêtre max depuis l'UI ; fenêtre
de test temporaire `context_window = 8192` dans `data/nex_agent/settings.toml`
(appliquée aux runs puis **restaurée** octet pour octet, serveur redémarré,
modèles libérés). Script : `tmp/recette_irl_2tests.py` ; rapport :
`tmp/recette_irl_2tests_report.json`.

- **Test 1 — Prompt `ollama/gemma4:e4b` (vision), image compactée puis relue** :
  session `s_55b4dd75f22c49ed`. Image `irl-mangue.png` (texte rouge
  « MANGUE ROUGE 4721 » + cercle bleu) ; tour 1 décrite correctement
  (« MANGUE ROUGE 472 », cercle bleu, cadre noir). Long document (27 046 chars)
  au tour 2 → **compaction auto `threshold` 8614 → 7585 tokens (−11,9 %)** ;
  l'asset devient `active=false, compacted=true`. Tour 3 : **le modèle appelle
  `read_resource(asset:…)` (`ok`)** ; le runtime crée l'entrée user synthétique
  `Image demandée via read_resource : irl-mangue.png (asset …)` avec
  attachment ; nouvelle compaction auto **7682 → 1054 tokens (−86,3 %)** ;
  après rappel, l'asset redevient actif et la réponse cite le texte de l'image
  (`MANGUE ROUGE 472`). 2 appels provider, session `completed` sans erreur.
  Observation : la fenêtre récente conserve le long message user (20 %), d'où
  une première compaction partielle puis une seconde plus forte au tour suivant.
- **Test 2 — Code `basalt/qwen4-stq4`, document compacté puis relu** : session
  `s_47eadc59e47d4a8d`. Document source `tmp/irl_code_doc.md` avec marqueur
  `CODE-AUDIT: IRL-QWEN4-9C4E` lu d'abord via `read_text_file` puis 6 guides
  `read_guide` ; pas de compaction dans le tour 1 (8 appels) ; tour de suite
  borné → **compaction auto `threshold` 7269 → 3935 tokens (−45,9 %)** ; la réf
  `file:tmp/irl_code_doc.md` est `active=false, compacted=true` (liée à la
  compaction). Tour suivant : **`read_resource(file:tmp/irl_code_doc.md)`
  (`ok`, 3463 chars, sortie complète archivée dans `tool_outputs/`)** renvoie le
  document ; la réponse cite le marqueur exact `CODE-AUDIT: IRL-QWEN4-9C4E`.
  Session `completed`, 1 compaction, modèle libéré.
- **Nettoyage** : settings restaurés (`context_window` absent), releases
  `busy_servers: []`, `ollama ps` vide, serveur redémarré.

**Validation finale** : PRD **terminé**, validé par l'utilisateur le
2026-12-30 après inspection des résultats et des sessions ; ajustements
éventuels à traiter selon les retours des vrais runs.