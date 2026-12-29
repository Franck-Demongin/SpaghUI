# PRD-021 — `nexAgent` : segments ordonnés thinking / réponses par étape

- Référence : PRD-021
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — implémentation livrée, validation IRL en attente
- Date d'ouverture : 2026-12-29
- Validé par l'utilisateur le : 2026-12-29
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-021/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé le 2026-12-29 ; exécution en mode autonome
> autorisée explicitement par l'utilisateur.

## 1. Contexte et objectif

Dans un tour Code/Prompt avec outils, le modèle peut produire plusieurs étapes :
`thinking → fragment de réponse → tool_call → thinking → fragment → … → réponse
finale`. Aujourd'hui le runtime agrège tout dans deux chaînes uniques
(`turn.reasoning` et `turn.content`, séparées par `\n\n`) et persiste un seul
message assistant avec les tool messages regroupés avant lui : l'ordre
chronologique réel est perdu et l'UI ne peut afficher qu'un accordéon Thinking
unique et une bulle de réponse unique.

Objectif : **préserver et afficher les segments ordonnés** d'un tour, sans
casser le modèle, les stats, Copier/Utiliser, les anciennes sessions ni la
politique PRD-019 (réponses/cartes d'outils masquées, ligne `tool_call`
éphémère).

## 2. Périmètre

### Inclus

1. **Runtime et session : segments ordonnés (T01)**
   - Ajouter une métadonnée optionnelle `segments` sur l'état du tour et le
     message assistant persisté : liste ordonnée
     `[{"type":"reasoning","text":"…"}|{"type":"content","text":"…"}]`.
   - Alimenter `segments` pendant `_consume_stream`/la boucle d'outils :
     fusionner les segments consécutifs de même type dans une même étape, mais
     **forcer une nouvelle frontière après chaque exécution d'outil** (deux
     blocs de thinking séparés par un tool call restent deux segments distincts,
     même sans contenu entre eux).
   - Conserver les champs agrégés `content` et `reasoning` (et leur séparation
     `\n\n`) pour l'historique provider, les stats, Copier/Utiliser et la
     rétrocompatibilité ; `segments` est une métadonnée d'affichage.
   - Persister `segments` dans le message assistant ; les anciennes sessions
     sans `segments` restent lisibles et retombent sur l'affichage agrégé.
   - Aucun changement des routes, de l'audit ni de la blacklist ; les tool
     messages/session_tools restent persistés comme aujourd'hui.
2. **UI Prompt et Code : rendu de la timeline (T02)**
   - Historique : **une seule carte assistant** (`.nxa-msg.assistant`, largeur
     fixe 86 %) par message/tour ; à l'intérieur, si le message possède
     `segments`, rendre chaque segment `reasoning` comme son propre accordéon
     `Thinking` et chaque segment `content` comme une **bulle/sous-bloc Markdown
     distinct à l'intérieur de cette même carte** (pas de cartes assistant
     multiples), dans l'ordre ; sinon conserver l'affichage agrégé actuel (un
     accordéon + une bulle dans la même carte).
   - Live : une seule carte assistant contient la timeline mise à jour au fil du
     stream (accordéons Thinking et bulles Markdown internes par segment), le
     dernier segment est mis à jour en place, l'état ouvert/fermé est conservé
     par segment, la ligne éphémère `tool_call: <nom>` + indicateur d'erreur de
     PRD-019 est insérée entre les segments concernés dans cette timeline (non
     persistée) et retirée en fin de tour.
   - Les appels/réponses d'outils restent **non affichés en historique** (pas de
     cartes, pas de marqueur d'outil en v1) ; la carte d'approbation HITL reste
     indépendante et inchangée.
   - Stats du tour et pied `Copier`/`Utiliser` uniquement sur le **dernier**
     segment `content` (les boutons agissent toujours sur le contenu agrégé
     `message.content`/`turn.content`) ; si un tour se termine sans `content`,
     gérer le cas sans pied orphelin.
   - Les clés d'état ouvert utilisent l'index de segment
     (`history:<session>:<message>:s<index>`, `live:<turn>:s<index>`) ; les
     anciennes clés historiques restent compatibles pour les messages agrégés.
3. **Tests, docs, runtime et IRL (T03)**
   - Tests runtime/session : ordre des segments sur plusieurs étapes, frontière
     forcée après outil, fusion intra-étape, champs agrégés inchangés,
     compatibilité ancienne session sans `segments`.
   - Tests UI statiques (Prompt/Code) : rendu segmenté + fallback agrégé,
     accordéons par segment, footer/stats sur dernier segment, ligne éphémère
     et HITL conservées ; `node --check`, suites existantes.
   - README, CHANGELOG, STATUS, PRD/tickets, runtime recopié ; recette IRL
     (multi-étapes avec/sans contenu intermédiaire, reload session, Copier/
     Utiliser, stats, Thinking ouvert/fermé, HITL).

### Exclus (hors périmètre v1)

- Afficher les réponses ou cartes d'outils en historique, ou un marqueur
  d'outil persistant (PRD-019 conservé) — idée reportée au backlog.
- Statistiques par segment (les stats restent celles du tour complet).
- Migration destructive des anciennes sessions ; réécriture de l'historique
  provider ou du format des messages `tool`.
- Refonte de l'auto-scroll (PRD-020).

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (runtime/sessions + web) et tests ; JS vanilla
  ES modules, zéro dépendance, pas de build ; aucune modification du cœur.
- Sécurité DOM : `createElement`/`textContent` uniquement, jamais d'`innerHTML`
  de contenu modèle ; Markdown inchangé (`shared/markdown.js`).
- Rétrocompatibilité : anciens messages sans `segments` strictement inchangés ;
  `content`/`reasoning` agrégés restent la source pour le modèle et la copie.
- Streaming : mise à jour ciblée du dernier segment sans perdre l'état ouvert /
  le scroll des accordéons ; pas de timers/listeners non nettoyés.
- Bornage : `segments` reste borné par le nombre de tours d'outils (max 64 en
  Code) ; fusion intra-étape pour éviter l'explosion de micro-segments.
- Gates : `custom_packs/tests`, `spaghui_app/tests`,
  `node --check`, `check_install.py --mode cuda --require-cuda`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Marqueur discret `tool_call` en historique entre segments | reporté | v1 : outils non affichés en historique (PRD-019) |
| Stats par segment / par appel d'outil | reporté | nécessite des mesures runtime par étape |
| Regrouper les fragments de contenu en une seule bulle avec séparateurs | écarté | v1 : un sous-bloc/bulle distinct par segment `content`, mais dans la même carte assistant |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Persistance | tranché (cadrage) | `segments` ordonnés persistés sur le message assistant ; fallback agrégé pour les anciennes sessions. | 2026-12-29 |
| 2 | Champs agrégés | tranché (cadrage) | `content`/`reasoning` conservés tels quels pour modèle/copie/stats/compat. | 2026-12-29 |
| 3 | Rendu | ajusté (utilisateur) | **Une seule carte assistant par message/tour** (largeur fixe 86 %) ; à l'intérieur : un accordéon Thinking par segment reasoning et une bulle/sous-bloc Markdown distinct par segment content (historique et live). | 2026-12-29 |
| 4 | Outils en historique | tranché (cadrage) | Pas de cartes/réponses ni de marqueur en v1 ; ligne éphémère live PRD-019 insérée entre les segments de la carte assistant. | 2026-12-29 |
| 5 | Stats/footer | tranché (cadrage) | Stats (Prompt/Code) et pied `Copier`/`Utiliser` (Prompt) sur le dernier segment content uniquement ; `Copier`/`Utiliser` portent sur le contenu agrégé du tour ; pas de pied si aucun contenu. | 2026-12-29 |
| 6 | Frontière de segment | tranché (cadrage) | Une nouvelle étape force un nouveau segment même si deux blocs reasoning se suivent après un outil. | 2026-12-29 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Runtime et session : segments ordonnés](tickets/TICKET-01-runtime-session-segments.md) | — | terminé |
| T02 | [UI Prompt/Code : timeline par segments](tickets/TICKET-02-ui-timeline-segments.md) | T01 | terminé |
| T03 | [Docs, tests, runtime et IRL](tickets/TICKET-03-docs-tests-irl.md) | T02 | terminé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant exécution (date : 2026-12-29).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [x] Un tour multi-étapes affiche plusieurs Thinking et bulles de contenu
      dans l'ordre, **dans une seule et même carte assistant**, y compris deux
      thinking consécutifs séparés par un outil (couvert par tests runtime/UI
      et helper ; à confirmer visuellement en IRL).
- [x] Anciennes sessions et fonctionnalités (Markdown, stats, Copier/Utiliser,
      HITL, ligne éphémère) non régressées (tests et fallback couverts).
- [x] Documentation mise à jour ; runtime recopié ; **validation IRL
      utilisateur en attente**.

## 7. Validation et clôture

- Implémentation livrée en mode autonome le 2026-12-29 : commits `0e36308`
  (T01 runtime/session), `a38b0e0` (T02 UI), puis T03 docs/runtime.
- Gates automatiques : `custom_packs/tests` 218/218 OK, `spaghui_app/tests`
  179/179 OK, `node --check` OK, `check_install.py --mode cuda
  --require-cuda` OK (RTX 5080, CUDA 13.2, tesseract absent non bloquant).
- Runtime recopié dans `data/custom_nodes/nex/` ; audit Playwright non exécuté.
- Recette IRL utilisateur à faire après redémarrage SpaghUI : tour multi-étapes
  (thinking→tool→thinking, fragments avant/après outil), une seule carte
  assistant, Thinking replié/déplié par segment, ligne `tool_call`/erreur bien
  placée, HITL, stats/Copier/Utiliser dernier segment, reload session et
  ancienne session sans `segments`. Clôture formelle après retour IRL.
