# PRD-019 — `nexAgent` : affichage compact du Thinking et des tool calls

- Référence : PRD-019
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé (validé IRL 2026-12-29)
- Date d'ouverture : 2026-12-29
- Validé par l'utilisateur le : 2026-12-29
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-019/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-29 ; les
> tickets restent `à faire` jusqu'à leur validation/exécution.

## 1. Contexte et objectif

Les cartes d'outils de l'atelier Code s'accumulent dans le fil de discussion :
même repliées sur une ligne et limitées en hauteur, elles peuvent remplir tout
le chat lors de longs enchaînements d'appels. Les blocs `Thinking` (CoT) sont
eux affichés en permanence en encadrés, ce qui consomme aussi beaucoup de
place.

Objectif :
1. **Ne plus afficher les réponses des tools** dans l'UI pour l'instant (les
   données restent stockées/auditées).
2. Remplacer les cartes d'appels d'outils du fil par une **information
   éphémère unique** `tool_call: nom_du_tool`, remplacée par l'appel suivant
   avec une transition rapide (fade in/out).
3. Afficher les **CoT comme des accordéons sur une ligne** (`Thinking`), le
   contenu complet s'ouvrant au clic (hauteur bornée puis scroll).

Les contrats backend/session/audit ne changent pas ; c'est une refonte de
présentation dans la modale `nexAgent` (Prompt + Code).

## 2. Périmètre

### Inclus

1. **CoT en accordéon (Prompt + Code)** (T01) :
   - chaque bloc de raisonnement devient une ligne repliée par défaut :
     `▸ Thinking` (accordéon `<details>` accessible, état ouvert/fermé conservé
     par message/appel) ;
   - au clic, affichage du texte complet avec hauteur bornée (~10 lignes) puis
     scroll ; contenu texte brut (pas de Markdown) ;
   - historique persisté et raisonnement live en streaming utilisent le même
     composant/contrat ; le raisonnement reste stocké inchangé côté session ;
   - suppression de l'ancien encadré `Thinking` toujours ouvert.
2. **Tool calls éphémères (Code)** (T02) :
   - **plus aucune carte d'appel/d'outil ni réponse de tool affichée dans le
     fil** (ni live, ni historique ; les anciens messages `role=tool` sont
     ignorés à l'affichage) ;
   - pendant un tour live, **une seule ligne éphémère** `tool_call:
     <nom_du_tool>` (ou `Outil : <nom>`) est affichée dans la zone des messages,
     remplacée par la suivante quand le modèle enchaîne les appels, avec une
     animation CSS rapide fade-out/fade-in (sans délai fonctionnel bloquant) ;
   - la ligne est retirée à la fin du tour / en cas d'erreur/arrêt ; elle n'est
     pas persistée dans la conversation (les `tool_events` et l'audit restent
     inchangés côté backend pour le modèle et une future UI détaillée) ;
   - la carte d'approbation HITL reste affichée et fonctionnelle comme
     aujourd'hui ; les erreurs/réponses d'outils ne sont plus affichées dans le
     fil en v1 (visibles dans l'audit/session) ;
   - le statut global de la bottom bar reste informé de la phase d'outil.
3. **Tests, docs et runtime** (T03) :
   - tests statiques UI (accords CoT, absence de rendu des tool messages,
     ligne éphémère, conservation approbation/HITL), `node --check`,
     non-régression des tests existants ;
   - audit Playwright headless (si disponible) pour vérifier le rendu live ;
   - README, CHANGELOG, STATUS, PRD/tickets, runtime recopié ; recette IRL.

### Exclus (hors périmètre v1)

- Modifier le stockage des sessions, l'audit, les `tool_events`, le modèle de
  données ou les routes backend.
- Une vue « historique détaillé des tools » (pourra être ajoutée plus tard).
- Afficher les erreurs/réponses d'outils dans le fil.
- Changer le rendu Markdown des réponses assistant, des messages utilisateur ou
  des pièces jointes.
- Refonte de l'auto-scroll (traitée dans PRD-020).

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/web/` (composants partagés/ateliers) + tests ;
  JS vanilla ES modules, zéro dépendance, pas de build.
- Sécurité DOM : création d'éléments + `textContent`, jamais d'`innerHTML` de
  contenu modèle.
- Streaming : mise à jour ciblée sans reconstruire tout l'historique inutilement ;
  les transitions CSS ne doivent pas retarder les mises à jour ni accumuler des
  timers non nettoyés (`onDispose`/dispose).
- Accessibilité : `<details>/<summary>` ou bouton clavier pour CoT ; labels
  explicites ; la ligne éphémère ne doit pas voler le focus.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py` ; hook brain inchangé.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Vue détaillée des tools en popover/panneau séparé | reporté | les données restent dans `tool_events`/audit |
| Journal des erreurs d'outils visible dans le fil | reporté | v1 masque toutes les réponses d'outils |
| Regrouper plusieurs appels simultanés en un compteur | reporté | v1 remplace simplement le nom affiché |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Réponses d'outils | tranché (utilisateur) | Ne plus les afficher dans l'UI ; conserver stockage/audit backend. | 2026-12-29 |
| 2 | Tool call live | tranché (utilisateur) | Une ligne éphémère `tool_call: nom_du_tool` remplacée par l'appel suivant (fade rapide), non persistée dans le fil. | 2026-12-29 |
| 3 | CoT | tranché (utilisateur) | Accordéon une ligne `Thinking` comme les cartes d'outils, corps scrollable borné ; Prompt + Code. | 2026-12-29 |
| 4 | HITL | tranché (cadrage) | La carte d'approbation reste affichée à part ; non impactée par la refonte. | 2026-12-29 |
| 5 | Erreurs d'outils | tranché (utilisateur) | Réponses masquées, mais indicateur d'erreur minimal sur la ligne éphémère (`— erreur` / `— refusé` + style). | 2026-12-29 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [CoT en accordéon partagé Prompt/Code](tickets/TICKET-01-cot-accordion.md) | — | terminé |
| T02 | [Tool calls éphémères et suppression des cartes/réponses](tickets/TICKET-02-tool-call-ephemere.md) | T01 | terminé |
| T03 | [Docs, tests, runtime et IRL](tickets/TICKET-03-docs-tests-irl.md) | T02 | terminé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant exécution (date : 2026-12-29).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] CoT repliés lisibles au clic, un seul tool call éphémère animé, aucune
      réponse/carte d'outil dans le fil, approbation HITL intacte (validé IRL
      par l'utilisateur le 2026-12-29).
- [x] Documentation mise à jour ; gates vertes (`custom_packs/tests` 211/211,
      `spaghui_app/tests` 179/179, `node --check`, `check_install.py` CUDA OK) ;
      runtime recopié.
- [x] Validation IRL utilisateur avant clôture (2026-12-29).

## 7. Validation et clôture

- Implémentation livrée en mode autonome le 2026-12-29 : commits
  `d591ae2` (T01), `aff7c40` (T02), `6eeafc4` (T03 docs/runtime).
- **Validé IRL par l'utilisateur le 2026-12-29** : Thinking en accordéon
  Prompt/Code, ligne `tool_call` éphémère + indicateur d'erreur, absence de
  cartes/réponses d'outils, HITL intact.
- Correction de polish associée (`aaf84b9`, 2026-12-29) : largeur fixe des
  cartes réponse assistant (86 %, `box-sizing:border-box`) et padding plus
  confortable du conteneur Thinking (`.nxa-cot` 3 px, summary 5×9, corps 8×10).
- Gates : `custom_packs/tests` 211/211 OK, `spaghui_app/tests` 179/179 OK,
  `node --check` OK, `check_install.py` CUDA OK ; runtime recopié.
- PRD clos.
