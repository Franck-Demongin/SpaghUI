# PRD-034 — `nexAgent` Chat : navigation verticale de message en message

- Référence : PRD-034
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-02
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : 2027-01-01
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-034/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-01
> (propositions 3–6 acceptées : badge horizontal conservé, rail discret visible
> ≥ 2 messages avec bornes désactivées, alignement haut + marge/last sticky,
> périmètre Chat v1 + helper partagé). Exécution en **mode autonome** T01→T04
> livrée le 2027-01-01, arrêt au dernier ticket et remise de la main pour
> validation IRL.

## 1. Contexte et objectif

L'atelier Chat (PRD-029/031/033) utilise le contrôleur partagé
`web/shared/autoscroll.js` (PRD-020) : auto-scroll « sticky » collé en bas
pendant la génération, pause dès que l'utilisateur remonte, et badge horizontal
`.nxa-jump-bottom` qui ramène en bas et réactive le sticky.

Il n'existe pas de navigation ciblée entre messages dans une longue
conversation. L'utilisateur demande un **mécanisme discret sur la droite de la
fenêtre de chat, disposé verticalement**, pour :

- aller au **message précédent** ;
- aller au **message suivant** ;
- rejoindre le **premier message** ;
- rejoindre le **dernier message** ;

tout en **conservant le comportement fonctionnel lié au suivi de la réponse**
(l'auto-scroll pendant la génération). Le PRD doit cadrer l'UI, les ancres de
messages, les états, l'accessibilité et l'articulation exacte avec
`autoscroll.js` et le badge horizontal existant.

## 2. Périmètre

### Inclus

1. **Structure du rail vertical et ancrage des messages (T01)**
   - Nouveau module partagé `web/shared/message-nav.js` (vanilla ES module,
     zéro dépendance, testable en Node) : collecte ordonnée des ancres de
     messages utilisateur rendus (`.nxa-user-turn`, y compris le message
     utilisateur en attente), les réponses assistant restant sous leur
     question ; calcul de l'ancre courante à partir du scroll, actions
     premier/précédent/suivant/dernier, mise à jour des états
     (`disabled`, `active`, visibilité) sans coupler le module à Chat.
   - Gabarit d'atelier (`atelier-template.js`) : rail vertical discret
     `.nxa-msg-nav` positionné à droite de `.nxa-msgs-wrap` (hors flux du
     contenu, superposé discrètement), avec 4 boutons-icônes empilés
     verticalement :
     - premier message utilisateur (`⇤`/double flèche haut) ;
     - message utilisateur précédent (`↑`) ;
     - message utilisateur suivant (`↓`) ;
     - dernier message / bas de conversation (`⇥`/double flèche bas).
   - CSS : discret (opacité basse au repos, renforcée au survol/focus-within),
     zone cliquable carrée compacte (cohérente avec les boutons carrés de la
     sidebar), tooltips/`aria-label` explicites en anglais (`First user message`,
     `Previous user message`, `Next user message`, `Last message`), `prefers-reduced-motion`,
     pas de chevauchement avec la zone messages, le composer, le badge horizontal
     ni le scrollbar ; masqué si moins de 2 messages ou si le contenu ne déborde
     pas (ou état désactivé selon §5).
   - Tests Node du helper (collecte/ordre/index/états/bornes) + tests headless
     de structure/géométrie du rail (alignement vertical à droite, 4 boutons
     carrés, non-recouvrement messages/composer/status, responsive).
2. **Actions de navigation et intégration auto-scroll (T02)**
   - Câblage Chat (`ateliers/chat.js`, `atelier-template.js`) :
     - **précédent/suivant** : déplacent le scroll vers le message utilisateur
       voisin (alignement haut, marge discrète) dans l'ordre du DOM ;
     - **premier** : scroll vers le premier message ;
     - **dernier** : scroll vers le dernier message/bas de la conversation et
       **réactive le sticky auto-scroll** (même comportement que le badge
       horizontal/jump-bottom) ;
     - précédent/suivant/premier **mettent le sticky en pause** (arrêt du suivi
       automatique pendant la lecture) sans casser le rendu du stream ;
     - le scroll manuel vers le bas réactive le sticky comme aujourd'hui ;
     - les flèches reflètent les ancres réelles : mise à jour après
       `renderMessages`, ajout du message live/streaming, changement de session,
       et redimensionnement ; hors conversation / un seul message → boutons
       désactivés ou rail masqué.
   - **Conservation stricte du comportement auto-scroll** : le contrôleur
     `web/shared/autoscroll.js` et le badge horizontal `.nxa-jump-bottom`
     restent fonctionnels (PRD-020) ; le rail réutilise ses primitives
     (`capture`/`afterRender`/`setSticky`/`scrollToBottom`) sans régression du
     suivi pendant la génération. Décision §5 sur la coexistence badge
     horizontal + rail.
   - Tests headless : navigation premier/précédent/suivant/dernier sur une
     conversation multi-messages, pause du sticky en navigation, dernier →
     reprise sticky + suivi du stream, scroll manuel bas → reprise sticky,
     changement de session, un seul message, live/streaming, non-régression
     badge horizontal/auto-scroll.
3. **Accessibilité, responsive et non-régression (T03)**
   - Clavier : boutons focusables, ordre logique, tooltips visibles/focus,
     états `disabled`/`aria-disabled` ; le rail ne capture pas la molette ni ne
     masque le contenu ; `aria-label` explicites ; `prefers-reduced-motion`
     désactive le smooth scroll.
   - Responsive/étroit : rail discret ne déborde pas, reste accessible à droite
     de la zone messages, ne chevauche ni le composer, ni le statut, ni la
     sidebar ; sidebar ouverte/repliée et fenêtre réduite vérifiées en headless.
   - Tests statiques + headless Playwright (skippable si absent) : clavier,
     focus visible, disabled, géométrie, responsive, non-régression
     sessions/layout/autoscroll/streaming/Prompt/Code ; `node --check`.
4. **Documentation, runtime et validation IRL (T04)**
   - README pack/`nex_agent` (navigation verticale, raccourcis/états, articulation
     auto-scroll/badge, module partagé), `CHANGELOG.md`, `STATUS.md`,
     `docs/prds/README.md`, PRD/tickets ; runtime recopié
     (`custom_packs/nex/` → `data/custom_nodes/nex/`, diff vide hors
     `__pycache__`) ; gates complètes (`custom_packs/tests`, `spaghui_app/tests`,
     `node --check`, `check_install.py --mode cuda --require-cuda`, lint brain) ;
     recette headless/hors navigateur consignée ; validation IRL utilisateur
     remise.

### Exclus (hors périmètre)

- Navigation message-à-message dans Prompt/Code legacy (helper partagé
  réutilisable plus tard, mais câblage Chat uniquement en v1).
- Recherche dans les messages, sommaire/table des matières, marqueurs de
  favoris, raccourcis clavier globaux supplémentaires, modifications du backend
  sessions/streaming ou du protocole `/chat`/`/poll`.
- Réécriture du contrôleur `autoscroll.js` (PRD-020) ou changement du badge
  horizontal au-delà de la décision de coexistence §5.
- Cœur SpaghUI, dépendances, build JS, push/PR amont.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/web/` (`shared/message-nav.js`, `nex_agent/atelier-template.js`,
  `nex_agent/ateliers/chat.js`, CSS du gabarit) + `custom_packs/tests` ; JS
  vanilla, zéro dépendance, pas de build ; aucune modification du cœur.
- PRD-020 préservé : `autoscroll.js` garde ses sémantiques sticky/pause/badge ;
  le scroll programmatique du rail ne doit pas être interprété comme un scroll
  utilisateur (même précaution que `capture`/`afterRender`).
- Ancres DOM robustes : reconstruites après `renderMessages`/streaming ;
  ignorer les marqueurs de compaction et messages `role=tool` ; seuls les
  messages utilisateur `.nxa-user-turn` comptent pour une ancre, les réponses
  assistant restant attachées sous leur question.
- Anglais-first pour les nouveaux libellés ; accessibilité (`button`,
  `aria-label`, `title`, focus visible), `prefers-reduced-motion`, nettoyage
  listeners/observers au `dispose`.
- Gates : tests Node/statiques/headless, `node --check`, gates complètes en fin
  de PRD.

## 4. Architecture proposée

- **Rail** dans `.nxa-msgs-wrap` (à côté de `.nxa-msgs`, au-dessus du composer) :
  ```text
  .nxa-msgs-wrap
  ├─ .nxa-msgs
  ├─ button.nxa-jump-bottom (badge horizontal existant, conservé)
  └─ .nxa-msg-nav[role=group][aria-label="Message navigation"]
     ├─ button.nxa-msg-nav-btn[data-action="first"]   (⇤)
     ├─ button.nxa-msg-nav-btn[data-action="prev"]    (↑)
     ├─ button.nxa-msg-nav-btn[data-action="next"]    (↓)
     └─ button.nxa-msg-nav-btn[data-action="last"]    (⇥)
  ```
- **Ancres** : `.nxa-user-turn` uniquement (y compris le message utilisateur en
  attente), dans l'ordre du DOM ; les réponses assistant (historique et live)
  ne sont pas des arrêts ; `message-nav.js` expose collect/current/scroll
  helpers purs.
- **Auto-scroll** : `first`/`prev`/`next` appellent `setSticky(false)` puis
  scrollent l'ancre (haut, marge) ; `last` appelle `scrollToBottom({ stick: true })`
  (même chemin que le badge `.nxa-jump-bottom`). Le badge horizontal existant
  reste le contrôle de retour en bas pendant la lecture ; le rail ajoute les
  sauts ciblés.

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Position/forme | tranché (utilisateur) | Mécanisme discret vertical à droite de la fenêtre de chat, 4 actions (premier, précédent, suivant, dernier). | 2027-01-01 |
| 2 | Auto-scroll | tranché (utilisateur) | Conserver le comportement de suivi de la réponse (sticky auto-scroll) ; `last` réactive le sticky, les autres navigations le mettent en pause. | 2027-01-01 |
| 3 | Coexistence badge horizontal | tranché (utilisateur) | Conserver `.nxa-jump-bottom` inchangé (même action sticky que `last`) pour ne pas régresser PRD-020 ; possibilité de masquer le badge quand le rail est visible dans un PRD/ajustement ultérieur. | 2027-01-01 |
| 4 | Visibilité du rail | tranché (utilisateur) | Visible discrètement (opacité basse, renforcée au hover/focus) dès qu'il y a ≥ 2 ancres et défilement possible ; boutons bornes désactivés (first/prev au premier, next/last au dernier) ; rail masqué si un seul message / pas de débordement. | 2027-01-01 |
| 5 | Alignement des sauts | tranché (utilisateur) | `first`/`prev`/`next` alignent le message en haut de la zone messages (marge ~8 px) ; `last` va au bas de la conversation et active le sticky ; smooth scroll sauf `prefers-reduced-motion`. | 2027-01-01 |
| 6 | Périmètre ateliers | tranché (utilisateur) | Câblage Chat uniquement en v1 ; helper `shared/message-nav.js` réutilisable pour Prompt/Code plus tard. | 2027-01-01 |
| 7 | Validation et mode | tranché (utilisateur) | PRD validé le 2027-01-01 ; mode d'exécution à préciser (ticket par ticket ou mode autonome explicite). | 2027-01-01 |
| 8 | Ancres et amendement IRL | tranché (utilisateur) | Navigation de message utilisateur à message utilisateur : seules les ancres `.nxa-user-turn` comptent (les réponses assistant restent sous leur question) ; premier/précédent/suivant ciblent les messages utilisateur, dernier = bas + sticky ; tooltips `First/Previous/Next user message` et `Last message`. | 2027-01-01 |
| 9 | Retour dans un Chat masqué | tranché (utilisateur) | Pendant une génération, un panneau Chat masqué (`display:none`, changement d'onglet/atelier/modale) ne déplace plus le scroll à zéro ; au retour le sticky actif se resynchronise sur le bas et le stream reprend sans décalage. | 2027-01-01 |
| 10 | Apparence du rail | tranché (utilisateur) | Rail transparent sans bordure ni fond, inspiré de la capture : chevron haut = premier message utilisateur, chevron bas = dernier message (bas + sticky, sans régression), deux disques = précédent/suivant, point central plus gros purement décoratif (`aria-hidden`, sans effet) en accent vert discret pour la symétrie ; survol/focus limité à un changement de couleur d'icône sans fond ni bordure ; pas un disque par message. | 2027-01-02 |
| 11 | Badge pendant la génération | tranché (utilisateur) | Dans Chat, `.nxa-jump-bottom` n'est visible que pendant une génération active (sticky en pause) pour rejoindre et suivre la réponse en streaming ; il est masqué pendant l'historique et dès que la réponse est générée (la navigation revient au rail). Prompt/Code conservent le badge PRD-020 ; `autoscroll.js` expose `setBadgeEnabled` (activé par défaut). | 2027-01-02 |

**Points bloquants avant exécution** : aucun sur le cadrage ; mode d'exécution
à préciser. **Non bloquants** : icônes exactes, libellés tooltips.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Helper de navigation, rail vertical et ancres DOM](tickets/TICKET-01-helper-rail-ancres.md) | — | validé |
| T02 | [Actions premier/précédent/suivant/dernier et intégration auto-scroll](tickets/TICKET-02-actions-autoscroll.md) | T01 | validé |
| T03 | [Accessibilité, responsive et tests headless/non-régression](tickets/TICKET-03-accessibilite-responsive-tests.md) | T01, T02 | validé |
| T04 | [Docs, runtime, gates et validation IRL](tickets/TICKET-04-docs-tests-irl.md) | T01→T03 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-01).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01 `7c60d54`,
      T02 `14e4e00`, T03 `1cdfdc8`, T04 commit de clôture).
- [x] Rail vertical discret à droite avec 4 actions fonctionnelles ; ancres
      messages utilisateur `.nxa-user-turn` (réponses assistant sous leur
      question) ; premier/précédent/suivant/dernier ; états
      bornes/désactivation ; `last` réactive le sticky, navigation manuelle le
      met en pause ; retour d'un Chat masqué resynchronisé sur le bas ;
      badge horizontal limité à la génération active dans Chat (masqué en
      historique et après génération), autoscroll PRD-020 non régressé
      (Prompt/Code inchangés) ; clavier/responsive/tests headless.
- [x] Non-régression : `custom_packs/tests` **482/482**, `spaghui_app/tests`
      **183/183**, `node --check` OK, `check_install.py --mode cuda
      --require-cuda` OK, lint brain 13 notes/0 erreur.
- [x] Docs/runtime/recette headless consignés ; **validation IRL utilisateur
      OK le 2027-01-02** (« Fonctionne très bien, validé. ») ; push/PR :
      accord explicite requis (non effectué).

## 7. Validation et clôture

### Validation IRL (2027-01-02)

Validation IRL utilisateur **OK** (« Fonctionne très bien, validé. ») après la
série d'amendements issue des retours IRL :

- navigation de message utilisateur à message utilisateur (ancres
  `.nxa-user-turn` uniquement, réponses assistant sous leur question) ;
- correction du suivi du stream au retour dans un panneau Chat masqué
  (changement d'onglet/atelier/modale) : sticky resynchronisé sur le bas,
  pause conservée ;
- apparence du rail transparent sans bordure/fond, chevrons haut/bas
  premier/dernier, deux disques précédent/suivant, point central décoratif
  `aria-hidden` en accent vert discret, survol limité à la couleur d'icône ;
- badge `.nxa-jump-bottom` limité à la génération active dans Chat (masqué en
  historique et à la fin de la réponse ; Prompt/Code inchangés).

Commits : `7c60d54` (T01), `14e4e00` (T02), `1cdfdc8` (T03), `a0618b2` (T04),
`af47e0d` (scroll retour panneau masqué), `a9fe55a` (ancres user-to-user),
`b49401c` et `49dcdef` (apparence/hover/accent), `b732662` (badge stream actif).
Gates finales : `custom_packs/tests` **482/482**, `spaghui_app/tests`
**183/183**, `node --check` OK, `check_install --mode cuda --require-cuda` OK,
lint brain OK ; runtime recopié. Push `origin` volontairement différé (accord
explicite requis).
