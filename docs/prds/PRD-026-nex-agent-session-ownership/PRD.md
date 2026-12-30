# PRD-026 — `nexAgent` : propriété des sessions par atelier et configuration unique

- Référence : PRD-026
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — T04 livré, validation finale en attente
- Date d'ouverture : 2026-12-30
- Validé par l'utilisateur le : 2026-12-30 (mode autonome autorisé)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-026/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après rédaction et attend la validation explicite
> de l'utilisateur avant toute branche, tout code ou tout commit de ticket.

## 1. Contexte et objectif

### Bug observé

Dans l'éditeur `nexAgent`, changer provider/modèle/thinking dans l'en-tête puis
fermer/rouvrir l'éditeur réaffiche les valeurs de l'ancienne session (repli
observé sur `ollama/gemma4:e4b`) au lieu des valeurs choisies.

Faits constatés par inspection du code et des données :

- `loadSession()` (`custom_packs/nex/web/nex_agent/index.js`) réécrit
  `els.provider.value`, `state.params.model`, `state.params.thinking` et
  `els.profile.value` depuis le record backend à chaque ouverture
  (`openModal()` → `refreshModal()` → `loadSession()`).
- Les listeners des sélecteurs n'écrivent que dans les paramètres du nœud via
  `setParams()` (`state.params` / `context.setParams`), jamais dans la session
  backend.
- Le backend n'écrit `provider/model/thinking/prompt_profile` que dans
  `new_session()`, `start_turn()` et `_commit_turn()` ; une session existante
  n'est jamais mise à jour par un changement de sélecteur.
- Exemple fautif : session `s_735257cf48094453` enregistrée
  `ollama/gemma4:e4b/on`, nœud FIBO 2.0 Turbo local sauvegardé avec une autre
  configuration ; à la réouverture, la session impose ses valeurs.
- Cause de conception : **deux propriétaires non synchronisés** pour la même
  information (`node.params` vs JSON de session), avec une synchronisation à
  sens unique et partielle. Le chargement de session à l'ouverture vient du
  refactor de modal `02db69e` ; PRD-023/024/025 n'ont fait qu'ajouter des appels
  à `loadSession()` après compaction/arrêt/poll.

### Responsabilités cibles (validées par l'utilisateur)

- **Nœud** : données workflow uniquement — les deux entrées partagées
  `source_prompt` et `instructions`, et la sortie validée `prompt`. Aucune
  donnée de session ni config d'exécution dans le nœud.
- **Atelier** (Prompt ou Code) : seul propriétaire de sa liste de sessions et de
  sa session active. Il expose les contrôles adaptés à son rôle (Prompt expose
  `prompt_profile`, Code non) et porte sa politique d'exécution.
- **Session** : un seul type de session, appartenant à **un seul atelier**
  (champ `atelier` propriétaire). Elle possède sa conversation (entrées,
  compaction, ressources) et sa configuration d'exécution
  (`provider/model/thinking`, plus `prompt_profile` pour Prompt).
- **Éditeur / modal** : vue uniquement. Les sélecteurs sont des projections de
  la session active de l'atelier courant ; ils ne possèdent aucun état.
- **Backend / runtime** : la session est la source de vérité de sa config ;
  toute opération sur une session est adressée avec son atelier propriétaire et
  vérifiée côté serveur.

Objectif vérifiable : à chaque changement utilisateur d'un sélecteur avec une
session active, la configuration est persistée immédiatement dans **cette
session** et les sélecteurs/state.session la reflètent ; à la réouverture, au
changement de session ou d'atelier, les sélecteurs affichent la config de la
session active (ou les défauts provider s'il n'y a aucune session) ; le nœud
n'écrit plus aucune donnée de config ou de session ; aucun champ legacy ni code
de compatibilité n'est conservé.

## 2. Périmètre

### Inclus

1. **Backend : propriété session/atelier et mise à jour de config (T01)**
   - Vérifier côté serveur qu'une session appartient à l'atelier ciblé pour
     toutes les opérations (lecture, config, tour, compact, suppression, HITL).
   - Nouvelle route scopée `POST /api/nex_agent/<atelier>/session/config` :
     validation provider/modèle/thinking/profil (mêmes règles que la création de
     session), sauvegarde immédiate dans le JSON de session, retour du record
     complet décoré (`messages/compactions/resources`).
   - Refus clair si la session est en cours de tour actif (pas d'écrasement par
     `_commit_turn`) ; erreurs explicites si provider/modèle/thinking/profil
     invalides ou session d'un autre atelier.
2. **Nœud et UI : un seul propriétaire par atelier (T02)**
   - Définition du nœud réduite à `prompt`, `source_prompt`, `instructions` :
     suppression de `provider`, `model`, `thinking`, `prompt_profile` et
     `session_id` (aucun champ legacy, aucune lecture de compatibilité).
   - Chaque atelier possède sa liste de sessions, sa session active et sa copie
     `state.session` ; la référence de session active est persistée dans l'état
     de l'atelier (clé workspace `nodeId + atelier`, unification Prompt/Code),
     pas dans les params du nœud.
   - Les sélecteurs affichent `state.session` ; sans session active, ils
     affichent les valeurs par défaut de `/api/nex_agent/providers`.
   - Changement utilisateur d'un sélecteur avec session active : appel immédiat
     de la route config, remplacement de `state.session` par le record retourné,
     repeint des sélecteurs ; en cas d'erreur, retour aux valeurs de
     `state.session`.
   - Changement d'atelier, sélection dans la liste, nouvelle session : chargent
     le record de la session concernée et repeignent les sélecteurs depuis lui ;
     aucune fuite d'état entre ateliers. Fermeture = aucune écriture.
   - Pendant un tour actif, sélecteurs désactivés (et backend refuse la modif).
   - Suppression de tous les `setParams` de config/session et de l'écriture
     silencieuse dans le nœud.
3. **Runtime et contrat API sans duplication (T03)**
   - `/chat` ne transporte plus `provider/model/thinking/prompt_profile` : il
     reçoit `session_id` + atelier + message + entrées partagées/pièces jointes,
     et lit la config dans la session.
   - `/session/new` reçoit la config initiale (validée) ; la création d'une
     session est explicite ou faite par l'UI avant le premier envoi.
   - `start_turn` / `_commit_turn` n'écrasent plus la config de session avec les
     valeurs d'un tour (la config ne change que par `session/config` ou
     `session/new`) ; la config utilisée par un tour reste tracée pour l'audit.
   - Suppression des routes legacy non scopées de session/tour au profit des
     routes `/api/nex_agent/<atelier>/...` (les routes globales hors session
     comme `/providers`, `/release`, validation restent transverses si
     nécessaires, sans écrire dans le nœud).
4. **Docs, tests, runtime et recette IRL (T04)**
   - README `nex_agent`, CHANGELOG, STATUS, PRD/tickets, `docs/prds/README.md`.
   - Tests backend (config persistée/validée, propriété atelier, verrou tour
     actif, chat sans config), tests UI statiques/Node (mise à jour immédiate,
     réouverture, défauts sans session, changement d'atelier/session, absence
     de `setParams` config/session, `node --check`).
   - Recette IRL bornée : sur le nœud FIBO Turbo local lié à `s_735...`, passer
     en `basalt/qwen4-stq4/high`, vérifier la mise à jour immédiate du JSON de
     session, fermer/rouvrir → valeurs conservées ; changer de session/atelier
     → config de la session ciblée ; aucune régression compaction/ressources.

### Exclus (hors périmètre)

- Aucune modification du comportement de compaction, des ressources
  (`read_resource`), des prompts/instructions partagés ni du `process` du nœud.
- Aucune migration/suppression des anciennes sessions : elles restent lisibles ;
  les anciens params de config/session des workflows sont ignorés sans code de
  compatibilité.
- Pas de surcharge UI de la fenêtre de contexte (backlog PRD-024/025).
- Aucune dépendance nouvelle, aucune modification du cœur SpaghUI ni des
  workflows perso de l'utilisateur.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (+ tests `custom_packs/tests`), UI vanilla ES
  modules, zéro dépendance ; backend stdlib-only.
- Aucun propriétaire multiple : la config d'exécution n'est écrite que par la
  création de session et l'endpoint de config ; le nœud n'en porte aucune copie.
- Toute opération session vérifie l'appartenance à l'atelier ; erreurs explicites
  (mauvais atelier, config invalide, tour actif).
- Pas de code mort ni de repli legacy dans le nœud/UI ; les défauts sans session
  viennent du payload providers.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda` (GPU disponible), hook brain.
- Recette IRL bornée sur le serveur local, sans téléchargement de modèles ni
  benchmark long ; si un override temporaire de settings est utilisé, le
  restaurer et redémarrer le serveur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Surcharge UI de la fenêtre de contexte | reporté | hors sujet, toujours backlog PRD-024/025 |
| Migration automatique des anciennes sessions/params de nœud | écarté | décision utilisateur : pas de code legacy, anciens champs ignorés |
| Configuration partagée entre ateliers | écarté | chaque session appartient à un seul atelier |
| Changement de provider/modèle autorisé pendant un tour actif | écarté | verrouillé pour éviter la course avec `_commit_turn` |
| Synchronisation de config entre deux nœuds partageant une session | écarté | une session appartient à un atelier ; l'UI recharge le record à la sélection |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Type/ownership session | tranché (utilisateur) | Un seul type `Session`, propriétaire unique : l'atelier (`atelier` dans le record). Toute opération est scopée et vérifiée par atelier ; pas de distinction de concepts Prompt/Code au niveau session. | 2026-12-30 |
| 2 | Données du nœud | tranché (utilisateur) | Le nœud ne porte que les données workflow : `source_prompt`, `instructions` (entrées partagées) et `prompt` (sortie validée). Suppression complète de `provider/model/thinking/prompt_profile/session_id` ; aucun legacy. | 2026-12-30 |
| 3 | Propriétaire de la config | tranché (utilisateur) | La session possède `provider/model/thinking` (+ `prompt_profile` pour Prompt). Le record backend est la source de vérité ; `state.session` en est la copie mémoire. | 2026-12-30 |
| 4 | Sélecteurs et changements | tranché (utilisateur) | Projection de la session active ; changement → sauvegarde backend immédiate + mise à jour `state.session`/DOM. Sans session : défauts providers affichés ; la création de session capture les valeurs courantes. Fermeture sans écriture. | 2026-12-30 |
| 5 | Session active | tranché (cadrage) | L'atelier possède liste + session active ; persistance workspace par `nodeId + atelier` (localStorage unifié Prompt/Code), plus de `session_id` dans le nœud. | 2026-12-30 |
| 6 | Changement d'atelier/session | tranché (cadrage) | Charger la session active de l'atelier cible et repeindre les sélecteurs depuis elle ; sélection explicite → charger le record ; les changements suivants modifient cette session. | 2026-12-30 |
| 7 | Tour actif | tranché (cadrage) | Sélecteurs désactivés et backend refuse la mise à jour de config pendant un tour actif de cette session. | 2026-12-30 |
| 8 | Contrat API | tranché (cadrage) | Endpoint dédié `session/config` ; `/chat` sans config ; `/session/new` reçoit la config initiale ; suppression des routes legacy non scopées de session/tour. | 2026-12-30 |
| 9 | Compatibilité | tranché (utilisateur) | Sessions existantes valides ; anciens params de config/session des workflows ignorés sans migration ni code mort. | 2026-12-30 |
| 10 | Vérification | tranché (cadrage) | Tests backend propriété/config/verrou, tests UI mise à jour immédiate/réouverture/défauts/isolation atelier, recette IRL sur FIBO Turbo `s_735...`, gates complètes. | 2026-12-30 |
| 11 | Atelier actif | tranché (utilisateur, T05) | L'atelier actif appartient au nœud : champ de workflow `active_atelier` (`prompt|code`), écrit à chaque changement d'onglet via `context.setParams`, restauré à l'ouverture ; aucun stockage localStorage pour cette information. | 2026-12-30 |

Aucun point bloquant ouvert avant exécution.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Backend : appartenance des sessions à l'atelier et mise à jour de configuration](tickets/TICKET-01-backend-config-session.md) | — | validé |
| T02 | [Nœud et UI : un seul propriétaire par atelier, sélecteurs projetés](tickets/TICKET-02-ui-noeud-proprietaire-unique.md) | T01 | validé |
| T03 | [Runtime et API : config lue dans la session, suppression des doublons legacy](tickets/TICKET-03-runtime-api-config-unique.md) | T02 | validé |
| T04 | [Docs, tests, runtime et recette IRL](tickets/TICKET-04-docs-tests-irl.md) | T03 | validé |
| T05 | [Persistance de l'atelier actif par nœud](tickets/TICKET-05-persistance-atelier-actif.md) | T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-30).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Critères de réussite observés : changement provider/modèle/thinking →
      JSON de session à jour immédiatement ; fermeture/réouverture → valeurs
      conservées ; changement de session/atelier → config de la session ciblée ;
      nœud sans champ config/session ; défauts providers sans session.
- [x] Non-régression compaction/ressources/validate (gates et smoke).
- [x] Documentation mise à jour ; runtime recopié ; recette IRL consignée.
- [x] Intégration locale sur `main` (mode autonome PRD validé ; pas de push/PR).

## 7. Validation et clôture

PRD validé le 2026-12-30 par l'utilisateur, mode autonome autorisé. **T01→T04
livrés** : backend config session/atelier, nœud/UI propriétaire unique, runtime/
API config unique, docs/gates/IRL.

### Gates (2026-12-30)

- `custom_packs/tests` : **334/334** OK.
- `spaghui_app/tests` : **179/179** OK.
- `node --check` : OK (`index.js`, `code.js`, `session-state.js`).
- `scripts/check_install.py --mode cuda --require-cuda` : OK (CUDA 13.2,
  kernel INT8 ConvRot OK, 370 types hors pack).
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/`, serveur
  redémarré.

### Recette IRL navigateur (2026-12-30)

- **API s_735...** : session `s_735257cf48094453` passée
  `ollama/gemma4:e4b/on → basalt/qwen4-stq4/high/fibo2_vgl` via
  `POST /api/nex_agent/prompt/session/config` ; JSON disque et GET relus à jour
  immédiatement, puis config d'origine restaurée pour ne pas modifier la
  session utilisateur.
- **Prompt (navigateur headless, geckodriver)** : défauts sans session
  (`polystrata/nemochonk-nano-95b-a7b-preview-ud-iq2_xxs`, thinking vide,
  profil `text`) ; changement immédiat des sélecteurs persisté dans une
  nouvelle session `s_ce965e6ba45f4e50` (`basalt/qwen4-stq4/high/fibo2_vgl`) ;
  fermeture/réouverture → valeurs conservées ; params du nœud limités à
  `prompt`, `source_prompt`, `instructions`. Session de test supprimée.
- **Code (navigateur headless)** : session `s_9f8575ed7eef43b3` créée
  `basalt/qwen4-stq4/high`, changement `thinking=xhigh` persisté immédiatement
  dans le JSON ; fermeture/réouverture → `xhigh` conservé ; onglet Prompt →
  défauts providers (pas de fuite Code), retour Code → config Code conservée.
  Session de test supprimée.
- **Persistance atelier actif (T05, bug IRL remonté)** : champ de nœud
  `active_atelier` (défaut `prompt`) dans le workflow ; aucun localStorage pour
  l'atelier actif. Recette navigateur headless : changement Code →
  `params.active_atelier === "code"` ; Close/Open → onglet et panneau Code
  actifs ; réouverture avec params du nœud restaurés → Code actif.
- Aucune modification des workflows perso ; modèle non chargé/aucun tour LLM
  lancé pendant la recette.
