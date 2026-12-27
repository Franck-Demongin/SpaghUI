# PRD-008 — `nexAgent` : entrées prompt/instructions, polish UI et statistiques

- Référence : PRD-008
- Nature : `feat` (destination : `docs/prds/`) — amélioration locale du fork
- État : terminé
- Date d'ouverture : 2026-12-27
- Validé par l'utilisateur le : 2026-12-27 (PRD + décisions §5) ; clôture validée le 2026-12-27 (« Je valide »)
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  PRD-003/004/006/007, pack custom local)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-008/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé le 2026-12-27 par l'utilisateur (décisions
> §5 tranchées). Les tickets sont détaillés ci-dessous pour vérification avant
> exécution ; aucun code avant engagement de l'exécution.

## 1. Contexte et objectif

Le PoC `nexAgent` (PRD-007, terminé et validé IRL le 2026-12-27) est une base
fonctionnelle : chat multi-providers, profils `text`/`ideogram46_json` avec
validation stricte et reformatage, sortie unique `prompt` stockée dans le nœud,
éditeur ouvert via Open APP ou au run si nécessaire, libération mémoire. Avant
de poursuivre l'étude ETUDE-001 (R2–R9, version finale agentique), l'utilisateur
souhaite **intercaler un PRD de polish UI et d'entrées** pour rendre le nœud
plus ergonomique et exploitable au quotidien.

**Objectif** : ajouter deux entrées utiles à l'éditeur/nœud (`prompt` à
améliorer et `instructions` complémentaires), améliorer l'ergonomie de la zone
de chat (bouton unique envoi/arrêt, champ de saisie confortable), et afficher
sous chaque réponse LLM les statistiques de génération (durée, tokens
entrée/sortie, tokens/s en génération) en s'appuyant sur le socle providers
existant.

Faits observés (code actuel) :

- Nœud `nex_agent` (`custom_packs/nex/nex_agent/__init__.py`) : champs
  `prompt` (prompt validé stocké, sortie unique `prompt`), `session_id`,
  `provider`, `model`, `thinking`, `prompt_profile` ; **aucun port d'entrée**
  ni champ `instructions` aujourd'hui.
- Éditeur (`custom_packs/nex/web/nex_agent/index.js`) : modale avec sélecteurs
  provider/modèle/thinking/profil, messages, zone de saisie
  (`rows` implicite, CSS min-height 58px / max-height 160px, `resize: vertical`)
  et deux boutons distincts **Send** et **Stop** ; pas d'affichage de stats.
- Sessions (`sessions.py`) : fichiers JSON dans `data/nex_agent/sessions/`,
  **max 50 sessions** (purge des plus anciennes par mtime à chaque sauvegarde),
  **max 20 messages par session** (`messages[-20:]`). Le sélecteur du header
  liste les sessions sauvegardées (plus récentes d'abord, provider/modèle +
  aperçu du dernier message assistant) ; boutons New session / Delete ;
  aucune limite supplémentaire ni renommage/recherche.
- Statistiques providers (`providers/contracts.py`) : `ChatStats` existe déjà
  (`prompt_tokens`, `completion_tokens`, `ttft_s`, `total_s`), rempli par le
  transport OpenAI SSE (`client.py`) et Ollama natif (`ollama_native.py`) ;
  `completion_tokens_per_s` est actuellement calculé sur `total_s` (TTFT
  inclus). Le runtime (`runtime.py`) ne recopie pas encore `last_stats` dans
  l'état du tour ni dans les messages persistés ; l'UI n'affiche rien.
- Décisions PRD-007 toujours en vigueur : custom node uniquement (aucune
  modification du cœur), aucune injection MCP, sortie unique `prompt`,
  validation stricte déterministe + reformatage LLM sur échec, éditeur ouvert
  seulement via Open APP ou au run si sortie reliée + `prompt` vide.

## 2. Périmètre

### Inclus

1. **Entrées `prompt` à améliorer et `instructions`** :
   - deux nouvelles entrées éditables dans l'éditeur et persistées dans les
     paramètres du nœud (donc dans le workflow), avec possibilité de les
     câbler depuis le graphe (sockets texte optionnels) : proposition de clés
     techniques `source_prompt` (label « Prompt à améliorer ») et `instructions`
     (label « Instructions ») pour ne pas casser le paramètre/sortie `prompt`
     validé existant (point à trancher §5) ;
   - `instructions` : texte complémentaire injecté dans le **system prompt** de
     l'agent (concaténé aux instructions du profil `text`/`ideogram46_json`),
     utilisé pour le chat **et** le reformatage ; vide par défaut ;
   - `source_prompt` : prompt à améliorer, transmis au modèle comme contexte
     (bloc dédié dans le system prompt ou message de contexte) ; vide par
     défaut ; en cas d'entrée câblée dans le graphe, la valeur résolue par
     l'éditeur prévaut sur la valeur saisie ;
   - champs visibles et éditables dans la modale ; modification persistée via
     `context.setParams` ; compatibilité avec les sessions/workflows existants
     (champs absents → valeurs par défaut vides) ; pas de changement de la
     sortie `prompt` ni du flux Valider.
2. **Bouton unique Envoyer / Arrêter** :
   - fusion des boutons Send et Stop en **un seul bouton à état** (icône
     Envoyer quand inactif, icône Arrêter pendant un tour en cours/stopping),
     libellés/aria/tooltips accessibles ; états disabled cohérents
     (`starting`, `validating`, tour actif) ;
   - icônes si possible (SVG inline ou glyphes Unicode, sans dépendance) ; le
     bouton conserve sa place et évite les doubles actions pendant les
     transitions ; bouton **Valider** séparé conservé.
3. **Zone de saisie confortable** :
   - textarea de chat : **3 lignes minimum et par défaut**, extensible vers le
     haut jusqu'à **10 lignes maximum**, puis défilement vertical interne
     (`overflow-y: auto`) ; min-height/max-height calculés sur la hauteur de
     ligne ; poignée de redimensionnement verticale (ou auto-grow borné — point
     à trancher §5) ; `rows=3` ; placeholder et Ctrl+Entrée conservés.
4. **Statistiques sous chaque message LLM** :
   - sous chaque bulle assistant (live et message persisté/réaffiché) :
     **durée du run** format `H:m:s.ms` (ex. `0:00:02.350`), **tokens en
     entrée / sortie**, **tokens/s en génération** ;
   - normalisation provider : exploiter `ChatStats` existant et l'étendre si
     besoin pour mesurer la fenêtre de génération (exclure TTFT quand
     disponible) ; Ollama natif (`prompt_eval_count`/`eval_count`),
     OpenAI-compatible/OpenCode (`usage` SSE), PolyStrata (SSE `usage`) ;
     fallback mesuré par le client si un provider omet `usage` ; affichage
     « — » pour les valeurs indisponibles, jamais de crash ;
   - persistance des stats dans le message de session (champ optionnel
     rétrocompatible) pour les réafficher après rechargement ; état du tour
     (`/poll`) enrichi pour l'affichage live en fin de tour ;
   - pas de stats inventées : distinguer tokens comptés par le provider et
     fallback (ex. nb de chunks) ; documenter la limite.
5. **Historique des conversations** : documenter le comportement actuel dans
   le README (50 sessions, 20 messages, purge mtime, sélecteur, suppression) ;
   pas de changement de format sauf décision §5 (éventuelle configuration des
   limites ou libellés ; à trancher).
6. **Documentation et tests** : README nœud/pack (entrées, stats, limites
   sessions), `CHANGELOG.md`, `STATUS.md`, tests Python sans GPU/réseau
   (`unittest` pack + cœur), validation JS (`node --input-type=module --check`)
   et smoke headless si disponible.

### Exclus (hors périmètre)

- Modification du core ; nouveau provider ; vision/pièces jointes ; nouveau
  profil de prompt (FIBO VGL reste au backlog) ; refonte de la validation ou du
  flux Valider ; injection MCP ; outils agentiques (ETUDE-001 R2–R9).
- Changement de rétention des sessions par défaut sans décision utilisateur ;
  recherche/renommage/export de conversations (backlog).
- Dépendances front (framework, lib d'icônes, build Node).

## 3. Contraintes techniques

- **Périmètre code** : `custom_packs/nex/nex_agent/` + `custom_packs/nex/web/nex_agent/index.js`
  + `custom_packs/tests/` + docs ; copie runtime `data/custom_nodes/nex/`
  (ignorée). Aucun fichier cœur modifié.
- **Compatibilité** : conserver le paramètre `prompt` (prompt validé) et la
  sortie `prompt` ; les nouveaux champs absents des workflows/sessions
  existants prennent une valeur par défaut vide ; les messages de session sans
  `stats` restent lisibles.
- **UI** : JS vanilla, pas de build ; CSS inline du module ; icônes inline
  légères ; accessibilité (labels, aria-pressed/aria-label, focus) ; pas de
  régression du streaming ni du polling (tours en tâche de fond, arrêt
  coopératif).
- **Stats** : temps mesurés côté client/provider ; tokens lus dans les payloads
  usage natifs ; tok/s génération = tokens sortie / durée de génération
  (post-TTFT) si mesurable, sinon durée totale (à indiquer) ; valeurs
  optionnelles nullables côté Python et affichage « — » côté JS.
- **Tests** : `unittest` stdlib sans GPU/réseau (`custom_packs/tests`,
  `spaghui_app/tests`), JS `node --input-type=module --check`, smoke headless
  Firefox si disponible ; IRL borné avec Ollama/OpenCode/PolyStrata selon
  disponibilité ; gates : `unittest discover -s custom_packs/tests`,
  `unittest discover -s spaghui_app/tests`.
- **Fork** : aucun fichier d'organisation/config locale dans une PR amont (pas
  de PR amont ici) ; workflows amont intacts ; runtime mis à jour et restart
  SpaghUI nécessaire pour le code pack (reload page pour le JS).

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Recherche/renommage/export de conversations | hors PRD | Confort ultérieur ; sessions JSON déjà accessibles localement. |
| Limites de sessions configurables (50/20) | à trancher §5 | Défaut actuel documenté ; ne pas changer sans demande. |
| Affichage du coût / cache tokens / TTFT détaillé | backlog | Selon champs `usage` disponibles par provider. |
| Profil FIBO VGL / modes enhancement-formatage dédiés | backlog (ETUDE-001) | Les `instructions` sont la base complémentaire de ces options. |
| Auto-grow du textarea au lieu du resize manuel | à trancher §5 | Proposition par défaut : resize vertical borné 3→10 lignes. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Cadre | tranché (utilisateur) | PRD intercalé avant la suite d'ETUDE-001 pour polir l'éditeur/nœud et ajouter les entrées. | 2026-12-27 |
| 2 | Entrées demandées | tranché (utilisateur) | Au moins deux entrées : `prompt` (prompt à améliorer) et `instructions` (instructions spécifiques injectées dans le system prompt, complémentaires des options enhancement/formatage). | 2026-12-27 |
| 3 | UI boutons | tranché (utilisateur) | Fusionner Send et Stop en un bouton à état, icônes si possible. | 2026-12-27 |
| 4 | UI saisie | tranché (utilisateur) | 3 lignes min/par défaut, extensible jusqu'à 10 lignes vers le haut, puis scroll. | 2026-12-27 |
| 5 | Stats | tranché (utilisateur) | Sous le message LLM : durée `H:m:s.ms`, tokens entrée/sortie, tokens/s en génération (adapté par provider). | 2026-12-27 |
| 6 | Nommage des entrées | tranché (validé) | Clés `source_prompt` (label « Prompt à améliorer ») et `instructions` ; conserver `prompt` = prompt validé (paramètre + sortie) pour ne pas casser l'existant. Alternative : port d'entrée nommé `prompt` + renommage de la sortie/paramètre validé (migration requise). | 2026-12-27 |
| 7 | Nature des entrées | tranché (validé) | Champs texte persistés dans le nœud **et** sockets d'entrée texte optionnels (câblables dans le WF ; valeur câblée prioritaire résolue dans l'éditeur) ; affichés/éditables dans la modale. Alternative : champs d'éditeur seulement (non câblables). | 2026-12-27 |
| 8 | Injection dans le prompt | tranché (validé) | `instructions` concaténées au system prompt du profil (chat + reformatage) ; `source_prompt` ajouté comme bloc de contexte « Prompt to improve » dans le system prompt (ou message de contexte) ; vide = comportement actuel inchangé. | 2026-12-27 |
| 9 | Resize saisie | tranché (validé) | Redimensionnement manuel vertical (poignée) borné 3→10 lignes, scroll interne au-delà ; alternative auto-grow au fil de la frappe. | 2026-12-27 |
| 10 | Stats persistées | tranché (validé) | Stocker `stats` (durée, tokens, tok/s, source/fallback) dans le message assistant de la session ; rétrocompatible (messages anciens sans `stats`). | 2026-12-27 |
| 11 | tok/s génération | tranché (validé) | `completion_tokens / (total_s - ttft_s)` si mesurable, sinon `completion_tokens / total_s` avec mention/fallback ; mesurer aussi le dernier token pour les providers SSE/Ollama. | 2026-12-27 |
| 12 | Historique sessions | tranché (validé) | État actuel : 50 sessions max (purge mtime), 20 messages max/session, fichiers `data/nex_agent/sessions/`, sélecteur header + suppression. Aucun changement sauf demande utilisateur. | 2026-12-27 |
| 13 | Branche | tranché (validé) | Implémentation locale directe sur `main`, commits `[PRD-008/TICKET-NN]` (précédent pack `nex`). | 2026-12-27 |

Décisions #6–#13 validées par l'utilisateur le 2026-12-27 (les propositions
sont retenues telles quelles).

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Entrées prompt à améliorer et instructions](tickets/TICKET-01-entrees-prompt-instructions.md) | — | validé |
| T02 | [Bouton Envoyer/Arrêter et zone de saisie](tickets/TICKET-02-ui-bouton-saisie.md) | — | validé |
| T03 | [Statistiques sous les messages LLM](tickets/TICKET-03-stats-messages.md) | — | validé |
| T04 | [Intégration runtime, docs et validation IRL](tickets/TICKET-04-integration-irl.md) | T01–T03 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (2026-12-27).
- [x] Tous les tickets validés (T01–T04).
- [x] Critères observables : entrées `source_prompt`/`instructions` éditables
      (et câblables si décision #7) et injectées correctement dans le system
      prompt chat + reformatage ; bouton unique Envoyer/Arrêter à icône
      fonctionnel ; textarea 3→10 lignes/scroll ; stats affichées et persistées
      sous les réponses LLM avec fallback « — » ; sessions/workflows existants
      compatibles ; tests pack + cœur au vert ; JS valide.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs,
      `docs/prds/README.md`, PRD).
- [x] Validation IRL utilisateur finale (2026-12-27, « Je valide »).

## 7. Validation et clôture

**PRD-008 terminé et validé IRL par l'utilisateur le 2026-12-27.**

Livré : entrées `source_prompt` (« Prompt à améliorer ») et `instructions`
(champs persistés + sockets texte optionnels, valeur câblée prioritaire,
bloc repliable réduit par défaut, injection dans le system prompt chat +
reformatage) ; bouton unique Envoyer/Arrêter à icônes SVG ; textarea
auto-extensible 3→10 lignes puis scroll ; badges allégés/espacés ;
statistiques sous chaque message LLM (durée adaptative `s`/`m:ss`/`h:mm:ss`,
`E/S x/y tokens`, tok/s génération post-TTFT, fallback `—`/`(estimé)`,
persistées en session) ; documentation historique (50 sessions / 20 messages).
Commits : `77291e3` (T01), `eab1f3f` (T02), `71da445` (T03), `6139b35`
(ajustements post-test), `a076106` + clôture (T04). Tests : 102 pack,
168 cœur, JS valide, smoke headless. Reste au backlog : modes
enhancement/formatage dédiés, profil FIBO VGL, recherche/export/limites
configurables des sessions, coûts/cache tokens.
