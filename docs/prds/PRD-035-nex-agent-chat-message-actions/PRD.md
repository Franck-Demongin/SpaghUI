# PRD-035 — `nexAgent` Chat : actions des messages (copie et édition utilisateur)

- Référence : PRD-035
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-02
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-035/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02 (mode
> autonome accordé) ; exécution conditionnée à la validation du socle d'icônes
> PRD-036 (le module d'actions est générique à tous les ateliers, Chat n'est que
> le premier câblage).

## 1. Contexte et objectif

L'atelier Chat (`custom_packs/nex/web/nex_agent/ateliers/chat.js`) affiche les
messages utilisateur (`.nxa-user-turn`) et les réponses assistant agrégées
(`.nxa-msg.assistant`), mais leurs options ne sont pas homogènes :

- un message utilisateur possède seulement un petit bouton texte `Copy`
  (`.nxa-user-copy`) sous la bulle, qui copie `message.content` via
  `copyTextToClipboard` ;
- une réponse assistant n'a aucune action de copie ;
- il n'existe aucune édition d'un message utilisateur : le backend expose des
  entrées canoniques avec identifiants (`entries` v2) mais `derive_display_messages`
  ne transmet pas l'identifiant des messages utilisateur, et il n'existe ni
  primitive de troncature ni route d'édition/relance.

Objectif unique : **uniformiser la mise en page des actions sous les messages
(Copy pour user et assistant ; Edit pour user), et permettre d'éditer un
message utilisateur en tronquant l'historique à partir de ce message puis en
relançant une génération sur le contenu modifié**.

## 2. Périmètre

### Inclus

1. **Barre d'actions de message homogène et copie user/LLM (T01)**
   - Module **partagé et générique** `web/nex_agent/shared/message-actions.js`
     (réutilisable par tous les ateliers ; Chat n'est que le premier câblage,
     Prompt/Code l'adopteront après alignement de leur architecture) :
     composant visuel de pied d'actions discret sous chaque message
     (`.nxa-msg-actions`), adapté au type : aligné à droite sous la bulle
     utilisateur, aligné à gauche sous la carte assistant ; **icônes SVG du
     pack PRD-036 + tooltips**, boutons compacts discrets, couleur d'icône
     renforcée au survol/focus, sans fond ni bordure (cohérent avec le rail
     PRD-034).
   - **Messages utilisateur** : actions `Edit` et `Copy`.
   - **Réponses assistant** : action `Copy` uniquement (pas d'édition ni de
     régénération assistant en v1).
   - **Copie presse-papiers** : copie du contenu texte brut du message
     (`message.content`, pour l'assistant le Markdown source visible, hors
     `reasoning`, stats et pièces jointes) ; fonctionne sur l'historique, le
     message utilisateur en attente et le message assistant live de streaming
     (dès qu'il a du texte) ; feedback transitoire `Copied` / erreur
     (`Could not copy message.` + notification), accessible (`aria-label`,
     `title`, statut live) ; le collage reste celui du composer natif (pas
     d'action `Paste` dédiée).
   - Suppression de l'ancien bouton isolé `.nxa-user-copy` au profit de la
     barre d'actions ; libellés/tooltips nouveaux en anglais (English-first).
   - Tests headless/statiques : rendu des deux types, actions présentes,
     géométrie/alignement, clic copie user/assistant/live, feedback, erreur,
     clavier/focus, non-régression mise en page Chat/rail.

2. **API backend d'édition et troncature atomique (T02)**
   - Exposer un identifiant stable de message utilisateur affiché : champ
     additif `entry_id` sur les messages `role=user` dérivés par
     `context_projection.derive_display_messages` (les entrées canoniques ont
     déjà un `id`) ; aucun changement de schéma de session (v2 `entries`).
   - Primitive de troncature dans `SessionStore` : à partir d'un `entry_id`
     utilisateur cible, retirer l'entrée cible et **toutes les entrées
     suivantes** (user/assistant/tool et compactages inclus) ; conserver les
     entrées et compactages strictement antérieurs.
   - Méthode runtime d'édition (`AgentRuntime.edit_user_message` ou
     équivalent) et route scoped
     `POST /api/nex_agent/<atelier>/session/edit` (Chat en v1) :
     - API générique scopée atelier (pas spécifique Chat) ; requête proposée :
       `{session_id, entry_id, message}` ;
     - validations : session/atelier propriétaire, cible existante
       `role=user`, message non vide et borné (`MAX_MESSAGE_CHARS`), aucun tour
       actif sur la session (`running`/`stopping`/`awaiting_confirmation`),
       validation provider/modèle/vision avec les pièces jointes conservées de
       l'entrée cible ;
     - **avant mutation** : toute erreur de validation laisse la session
       strictement intacte ;
     - une fois accepté : troncature canonique + nouveau message utilisateur
       édité (contenu modifié, mêmes pièces jointes que la cible) persisté à
       la place, puis nouveau tour de génération démarré sur ce message ;
     - réponse proposée : `{session, turn}` (session tronquée avec le nouveau
       message utilisateur, turn à poller via le protocole `/poll` existant) ;
     - si la génération échoue ou est arrêtée après acceptation : le message
       utilisateur édité reste dans l'historique tronqué, la suite ancienne ne
       revient pas ; erreur/statut gérés comme un tour existant ;
     - audit de session : événement `edit_message` (entry cible, nombre
       d'entrées retirées) ; `updated_at` et cache de résumés/liste mis à jour
       via `SessionStore.save` ;
     - titre de session inchangé (aucun drapeau auto/manuel dans le schéma) ;
       fichiers/assets des messages supprimés non effacés du disque en v1.
   - Tests Python sans GPU (provider/turn runner mockés) : ids exposés,
     troncature début/milieu/fin, compactages après cible supprimés et
     compactages antérieurs conservés, message édité/pièces jointes/titre,
     garde tour actif, erreurs de validation sans mutation, échec de
     génération conservant le message édité, audit, cache/liste, route API.

3. **Édition inline d'un message utilisateur dans Chat (T03)**
   - Le bouton `Edit` n'apparaît que sur les messages utilisateur persistés
     (avec `entry_id`), hors message en attente/brouillon ; il est désactivé
     pendant un tour actif, un envoi, une compaction ou un upload (avec
     explication/tooltip), et le backend refuse aussi la course.
   - Au clic : remplacement inline du contenu de la bulle par un éditeur
     (textarea préremplie avec le texte du message), boutons `Save &
     regenerate` et `Cancel`, mention discrète que les messages postérieurs
     seront supprimés et la réponse régénérée ; un seul éditeur ouvert à la
     fois.
   - Clavier/accessibilité : focus dans l'éditeur, `Ctrl/Cmd+Enter` = sauver,
     `Échap` = annuler, focus restitué ; sauvegarde désactivée si vide ;
     `aria-label`/`title` anglais ; pas de modale de confirmation
     supplémentaire en v1 (bouton explicite + mention).
   - À la sauvegarde : appel de la route d'édition, passage en état occupé
     (message édité affiché en attente, historique postérieur retiré), démarrage
     du suivi du nouveau tour via le flux `/poll` existant, suivi sticky du
     stream, puis `loadSession` + `refreshSessions` à la fin ; en cas d'erreur
     de validation, historique et éditeur restaurés avec message d'erreur.
   - Les pièces jointes du message édité sont conservées (affichage, non
     éditables en v1) ; le titre de session n'est pas modifié ; la navigation
     verticale PRD-034 et la barre d'actions se mettent à jour après
     reconstruction.
   - Tests headless : bouton Edit selon état, ouverture/annulation/Échap,
     clavier, vide, garde tour actif, succès avec route mockée (historique
     tronqué + réponse streamée + session rechargée), erreur, pièces jointes,
     non-régression navigation/rail/autoscroll/badge.

4. **Documentation, runtime, gates et validation IRL (T04)**
   - README pack/`nex_agent` (actions de message, copie, édition/troncature,
     contrat API, garde-fous), `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, PRD/tickets ; runtime recopié
     (`custom_packs/nex/` → `data/custom_nodes/nex/`, diff vide hors
     `__pycache__`).
   - Gates complètes : `custom_packs/tests`, `spaghui_app/tests`,
     `node --check`, `scripts/check_install.py --mode cuda --require-cuda`,
     lint brain ; recette headless consignée ; validation IRL utilisateur
     remise ; aucun push.

### Exclus (hors périmètre)

- Prompt/Code legacy : restent sur leur rendu/actions actuels (pas de barre
  d'actions ni d'édition en v1).
- Édition des réponses assistant, régénération/retry d'une réponse seule,
  suppression unitaire d'un message autre que par troncature depuis un message
  utilisateur, branches/fork de session.
- Copie par bloc de code Markdown (bouton dédié dans chaque bloc) ; copie des
  blocs `reasoning`, stats, pièces jointes ou images.
- Action `Paste` explicite, édition des pièces jointes (ajout/suppression —
  reportée en v2), récupération/nettoyage des assets des messages supprimés.
- Modification du titre de session, du schéma de session v2 ou du protocole
  `/chat`/`/poll` existant (l'édition ajoute une route et un champ additif).
- Cœur SpaghUI, dépendances, build JS, push/PR amont.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/` + `custom_packs/tests` ; Python stdlib-only, JS
  vanilla sans build, aucune modification de `spaghui_app/`, `nodes/`, `app.py`.
- Stockage session v2 inchangé : `entries` canoniques + compactages ; la
  troncature opère sur les entrées canoniques et `messages`/`compactions`/
  `resources` restent dérivés ; pas de migration rétroactive nécessaire
  (`entry_id` additif calculé à la volée).
- Garde-fous existants à respecter : isolation par atelier, refus des tours
  actifs (même logique que rename/delete/config), bornage des messages,
  validation vision, secrets jamais exposés, cache de résumés invalidé par
  `SessionStore.save`.
- UI English-first pour les nouveaux libellés ; accessibilité boutons/focus/
  clavier ; pas de régression PRD-029/031/032/033/034 (sidebar, sessions,
  barre de sélection, recherche/pagination, rail vertical, autoscroll/badge).
- Tests sans GPU par défaut ; tests headless Playwright skippables si absent
  (`NODE_PATH=$(npm root -g)`), harnais simulant les règles cœur (dont
  `button:hover`) quand nécessaire.
- Gates de référence : `custom_packs/tests` (482 tests actuellement),
  `spaghui_app/tests` (183), `node --check` tous JS, `check_install.py --mode
  cuda --require-cuda`, lint brain 13 notes/0 erreur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Copie par bloc de code Markdown | différé | À évaluer après la barre d'actions globale. |
| Régénérer la réponse assistant / retry | différé | Nécessite un contrat de troncature assistant distinct. |
| Édition des pièces jointes utilisateur | différé | v1 conserve les pièces jointes existantes en lecture seule. |
| Nettoyage des assets orphelins après troncature | différé | Risque de partage d'assets entre sessions ; hors v1. |
| Navigation/édition dans Prompt/Code legacy | différé | Rail déjà partagé mais câblage Chat uniquement en v1. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre atelier | tranché (utilisateur) | Fonctionnalités **génériques à tous les ateliers** : module UI partagé `web/nex_agent/shared/message-actions.js` + API/route backend scopée générique ; Chat = premier câblage (labo), Prompt/Code seront portés après adaptation de leur architecture. | 2027-01-02 |
| 2 | Mise en page des actions | tranché (utilisateur) | Barre `.nxa-msg-actions` sous chaque message, alignée côté bulle (user à droite, assistant à gauche), icônes du pack PRD-036 + tooltips anglais, boutons compacts discrets sans fond/bordure ; user = `Edit` + `Copy`, assistant = `Copy`. | 2027-01-02 |
| 3 | Contenu copié | tranché (utilisateur) | Copie du `content` brut (Markdown source pour l'assistant), sans reasoning/stats/pièces jointes ; disponible historique, pending user et assistant live ; feedback `Copied`/erreur. | 2027-01-02 |
| 4 | Sémantique d'édition | tranché (utilisateur) | `Save & regenerate` tronque l'historique à partir du message utilisateur cible (lui inclus), supprime compactages et messages postérieurs, réinsère le message édité avec ses pièces jointes et relance une génération ; les erreurs de validation ne mutent rien ; un échec de génération conserve le message édité tronqué. | 2027-01-02 |
| 5 | Confirmation de suppression | tranché (utilisateur) | Pas de modale supplémentaire en v1 : bouton explicite `Save & regenerate` + mention inline des messages postérieurs supprimés. | 2027-01-02 |
| 6 | Garde tour actif | tranché (utilisateur) | Édition impossible pendant une génération/envoi/compaction/upload (bouton désactivé + refus backend) ; copie toujours disponible. | 2027-01-02 |
| 7 | Titre et pièces jointes | tranché (utilisateur) | Titre de session inchangé après édition ; pièces jointes de la cible conservées en lecture seule en v1 (édition des pièces jointes reportée en v2/backlog) ; aucun asset supprimé du disque. | 2027-01-02 |
| 8 | Identifiant cible/API | tranché (utilisateur) | `entry_id` additif sur les messages user dérivés ; route générique `POST /api/nex_agent/<atelier>/session/edit` body `{session_id, entry_id, message}` → `{session, turn}`. | 2027-01-02 |
| 9 | Icônes | tranché (utilisateur) | Icônes SVG externes dans le pack d'assets PRD-036 (`web/assets/icons/`), utilisées via le helper partagé ; tooltips/aria anglais ; style icônes seules. | 2027-01-02 |
| 10 | Mode d'exécution | tranché (utilisateur) | Mode autonome accordé ; démarrage après validation du PRD-036 (socle d'icônes). | 2027-01-02 |
| 11 | Amendement IRL apparence | tranché (utilisateur) | Actions user et assistant harmonisées : les deux barres sont **dans la carte du message**, alignées à gauche (anti-masquage par le rail de navigation) ; bulle utilisateur avec `min-width:160px` pour les messages courts (`Hi!`) ; boutons de l'éditeur (`Save & regenerate`/`Cancel`) aux standards `.nxa-btn` du node (padding/font/min-height non surchargés, gap 6px) ; carte en édition avec `padding-right:22px` calculé depuis le rail (`24px + 6px - 12px + 4px`) pour dégager saisie/boutons. | 2027-01-02 |

**Points bloquants avant exécution** : validation explicite du PRD et du
périmètre ci-dessus. **Non bloquants** : icônes exactes des boutons, libellé
`Save & regenerate` vs `Save`, durée du feedback `Copied`.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Barre d'actions des messages et copie user/LLM](tickets/TICKET-01-actions-messages-copie.md) | PRD-036 T01 | validé (`1748877`) |
| T02 | [Backend : identifiants de message, troncature et édition atomique](tickets/TICKET-02-backend-edition-troncature.md) | — | validé (`2471a48`) |
| T03 | [Chat : édition inline d'un message utilisateur et régénération](tickets/TICKET-03-ui-edition-utilisateur.md) | T01, T02 | validé (`2275f39`) |
| T04 | [Docs, runtime, gates et validation IRL](tickets/TICKET-04-docs-tests-irl.md) | T01→T03 | validé (commit T04) |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-02 ; en attente PRD-036).
- [x] Tous les tickets validés (T01 `1748877`, T02 `2471a48`, T03 `2275f39`, T04 commit docs/runtime).
- [x] Copie fiable user + assistant (historique, live, feedback, accessibilité).
- [x] Édition user : troncature canonique correcte (y compris compactages),
      régénération, garde tour actif, aucune perte sur erreur de validation,
      message édité conservé en cas d'échec de génération.
- [x] Non-régression complète : `custom_packs/tests` **504/504**,
      `spaghui_app/tests` **183/183**, `node --check`, `check_install.py --mode
      cuda --require-cuda`, lint brain 13 notes/0 erreur.
- [x] Documentation/`STATUS.md`/`CHANGELOG.md`/runtime à jour ; **validation IRL
      utilisateur OK le 2027-01-02** (« Ok, c'est bon, ça fonctionne très bien. »)
      ; push/PR : accord explicite requis (non effectué).

## 7. Validation et clôture

Implémentation livrée le 2027-01-02 en mode autonome (T01→T04) :
`web/nex_agent/shared/message-actions.js`, icônes `copy`/`edit` dans le pack
PRD-036, barre d'actions et copie user/assistant/live câblées dans Chat,
`entry_id` dérivé + troncature canonique + `AgentRuntime.edit_user_message` +
route générique `POST /api/nex_agent/<atelier>/session/edit`, édition inline
Chat avec régénération/erreurs/pièces jointes. Gates : `custom_packs/tests`
**504/504**, `spaghui_app/tests` **183/183**, `node --check`, `check_install
--mode cuda --require-cuda`, lint brain 13/0 ; runtime recopié.

### Validation IRL (2027-01-02)

Validation IRL utilisateur **OK** (« Ok, c'est bon, ça fonctionne très bien. »)
après test de la copie user/assistant/live, de l'édition de message avec
troncature/régénération, annulation/clavier/erreur, pièces jointes conservées
et non-régression sidebar/rail. Amendements IRL appliqués : actions user et
assistant harmonisées dans les cartes de message alignées à gauche, bulle user
`min-width:160px`, boutons d'édition aux standards `.nxa-btn`, carte en édition
`padding-right:22px` calculé. Commits : T01 `1748877`, T02 `2471a48`, T03
`2275f39`, T04 `e43a993`, amendements `1ba3d4c`, `43a14f8`, `d09d905`,
`742d8ec`. Push `origin` volontairement différé (accord explicite requis).
