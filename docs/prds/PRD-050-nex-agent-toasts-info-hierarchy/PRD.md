# PRD-050 — `nexAgent` : composant Toast et hiérarchie des messages d'information

- Référence : PRD-050
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé définitif
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (validé IRL, ajustements inclus)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-050/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02, mode
> autonome accordé pour l'exécution des tickets T01→T03.

## 1. Contexte et objectif

Les messages d'information de `nexAgent` sont aujourd'hui éclatés entre
plusieurs mécanismes sans règle claire :

- un service/rendu de toasts pack-level (`web/nex_agent/notifications.js`,
  PRD-029 T04) : niveaux `info/success/warning/error`, TTL
  `info/success=4000 ms`, `warning=6000 ms`, `error` persistant, pile
  `.nxa-toast-stack` fixée en bas à droite du `body`, ajout en fin de colonne,
  **sans animation**, fermeture `×`, `role/aria-live`, fallback `window.notice`
  uniquement sans DOM ;
- des statuts texte libres dans plusieurs éléments concurrents :
  `.nxa-status` (Prompt legacy), `.nxa-code-status` (Code legacy),
  `.nxa-status.nxa-atelier-status` (gabarit d'atelier), `.nxa-slot-notifications`
  (slot du gabarit **vide, aucun consommateur**), plus `.nxa-validation-errors`,
  `.nxa-model-warning`, `.nxa-vision-warning`, `.nxa-code-approval`,
  `.nxa-mini-status` (carte du nœud), le busy overlay de validation et les
  icônes de footer ;
- un mélange des natures dans un même `setStatus` : phases de tour
  (`starting_server`, `loading_model`, `thinking`, `tool`, `generating`,
  `compacting`, `stopping`, `reconnecting`), succès d'actions
  (`Session renamed.`, `Context compacted…`, `New Chat session.`), erreurs
  d'API/validation et avertissements (pièces jointes, outils web) ;
- dans Chat, de nombreux événements sont émis **deux fois** (ex.
  `setStatus(error, true)` + `notify("error", error)` pour édition, tour,
  compactage, pièces jointes), tandis que Prompt/Code legacy n'émettent pas de
  toasts du tout ;
- côté cœur SpaghUI, vérification faite : **il n'existe pas de composant toast
  popup natif** ; `window.notice(text, error)` (`spaghui_app/web/app.js`)
  écrit dans `#message` de `.status-bar` (`index.html`), utilisé par le cœur et
  les workflows. `nexAgent` n'appelle `window.notice` qu'en fallback sans DOM
  (tests) ; aucune utilisation navigateur aujourd'hui. Le système `#message`
  du cœur est donc bien à réserver au workflow et `nexAgent` doit avoir son
  propre composant Toast sans modifier le cœur.

**Objectif unique** : définir et outiller une hiérarchie claire des messages
`nexAgent` — **Toast** pack-level pour les informations ponctuelles
(succès/avertissement/alerte/info), **zone de flux** dans le footer de la zone
de chat pour la vie du tour/atelier uniquement (jamais succès/alerte), et
zones inline conservées pour les états contextuels/blocking — puis migrer Chat
et les modules partagés, les composants restant génériques pour les autres
ateliers (Prompt/Code à terme).

## 2. Périmètre

### Inclus

1. **Composant Toast `nexAgent` (T01)**
   - Remplacer le rendu DOM actuel de `notifications.js` par un composant
     Toast pack-level dédié (service pur conservé pour tests sans DOM) :
     - niveaux `info`, `success`, `warning`, `alert` (alias `error`/`danger`
       normalisés vers `alert`, compat ascendants des appels existants) ;
     - contenu texte (éventuellement titre/source optionnel), icône/ton par
       niveau via tokens `--nex-*` uniquement ;
     - **durée de vie programmée** : 5 s par défaut (constante/option
       surchargeable par toast et par niveau ; `persistent` reste possible sur
       demande explicite, pas par défaut) ; minuterie annulée à la fermeture ;
     - **fermeture manuelle anticipée** par croix `×` accessible
       (`aria-label`), touches clavier ;
     - **empilement** : plusieurs toasts simultanés, le plus récent est inséré
       côté point d'ancrage (haut pour une pile ancrée en haut → pousse les
       précédents vers le bas ; bas pour une pile ancrée en bas → pousse les
       précédents vers le haut), ordre visuel/lecture cohérent, limite douce
       à définir (backlog) ;
     - **animations fluides** : apparition, disparition (avant retrait DOM) et
       réorganisation de la pile (FLIP/transitions CSS), durées via tokens,
       `prefers-reduced-motion` respecté ;
     - **placement souple/configurable** : cible et ancrage configurables
       (par défaut dans l'éditeur/panneau nexAgent, position proposée
       `top-right`, modifiable par option ou attribut/CSS pour tester
       rapidement d'autres coins/centres) sans coupler le composant à Chat ;
     - accessibilité : `role=status`/`alert`, `aria-live` poli/assertif,
       focus non volé, croix focusable, contraste thèmes sombre/clair.
   - Retirer le fallback `window.notice` du notifier `nexAgent` (ou le limiter
     explicitement au non-navigateur) pour ne plus mélanger avec la barre de
     statut du cœur réservée au workflow ; ne pas modifier le cœur SpaghUI.
   - Tests : service pur (niveaux, TTL/override, dismiss, historique),
     headless composant (placement/ancrage, pile récente→ancienne, TTL 5 s +
     fermeture `×`, animations/durées/reduced-motion, a11y, thèmes), non-
     régression PRD-029.

2. **Zone de flux footer et taxonomie des messages (T02)**
   - **Taxonomie normative** (tableau ci-dessous) : trier chaque source de
     message observée en trois destinations :
     1. **Toast** : information ponctuelle (succès, avertissement, alerte,
        info) liée à une action/opération/état transitoire ;
     2. **Footer flow status** : déroulement du tour/atelier uniquement
        (lancement serveur, chargement modèle, thinking, tool call,
        génération, compactage, arrêt, reconnexion, confirmation, profil ;
        `Done`/`Stopped` comme fin de flux à préciser) — **jamais** succès,
        alerte ou erreur ;
     3. **Inline contextuel conservé** : états persistants liés à un contrôle
        ou bloquants (avertissement modèle/vision, validation inline, busy
        overlay de validation, approbation HITL, statut de sélection,
        icônes de footer, mini-carte).
   - **Footer flow status partagé** : composant/contrat structuré réutilisable
     par tous les ateliers (pas seulement Chat), rendu dans le footer de la
     zone de chat (emplacement à conserver) ; API du type
     `setFlow({ phase, label, detail, profile, busy, ... })` ou équivalent,
     dérivée des données de tour existantes (`turn.status`, `phase`,
     `load_stage`, `current_tool`, `prompt_profile`, `provider/model`,
     `thinking`) ; style neutre + indicateur busy, aucune classe sémantique
     error/success ; slot `.nxa-slot-notifications` vide supprimé ou
     explicitement remplacé par ce footer sans doublon d'élément.
   - **Migrer Chat + modules partagés + shell/modal** :
     - Chat : `setStatus` ne conserve que les phases de flux ; tous les succès/
       warnings/alertes/erreurs/infos ponctuels passent par `notify` sans
       doublon ; pièces jointes (progression en flux, résultat/refus en
       toast), édition (validation inline ou toast à trancher, pas les deux),
       compactage (succès toast, erreurs toast), web tools (toasts), copie
       (micro-feedback bouton conservé + échec toast), sessions (nouvelle/
       renommée/supprimée = toast succès/info ; erreurs toast), tours
       (phases en footer ; erreur de tour en toast) ;
     - shell/modal : refresh providers, release local models, settings/entrées
       liées, gates de validation → toasts pour résultats/erreurs ponctuels,
       états de progression/busy conservés là où ils sont bloquants ;
     - supprimer les doubles émissions status+toast et les états `error` dans
       le footer ; conserver les zones inline listées ;
     - Prompt/Code legacy : inventoriés/triés dans la taxonomie ; composants
       partagés prêts à les recevoir ; migration complète à planifier en
       suivi (backlog) sauf décision d'inclure leur migration dans ce PRD.
   - Tests : contrats statiques/headless de routage (un message = une
     destination, pas de doublon), footer uniquement phases neutres, toasts
     pour succès/warning/alert/info, non-régression Chat/Prompt/Code,
     pièces jointes/édition/web tools/hitl/validation, headless CSS hôte réel.

3. **Documentation, runtime, version 0.7.0, gates complètes et IRL (T03)**
   - Docs : READMEs pack/`nex_agent` (taxonomie, Toast, footer flow, fin du
     fallback `window.notice`, composants génériques ateliers), `CHANGELOG.md`,
     `STATUS.md`, `docs/prds/README.md`, PRD/tickets.
   - Version `nexAgent` **0.7.0** (MINOR : nouveau composant Toast + contrat
     flow footer) ; runtime recopié (`diff -rq -x '__pycache__'` vide).
   - Batterie complète et recette IRL (placement/animations/pile/TTL/close,
     tri Chat, footer neutre, absence de doublons, non-régression ateliers) ;
     aucun push.

### Inventaire des zones/messages observés et tri proposé

| Source (fichier/fonction) | Exemples observés | Nature | Destination proposée |
|---|---|---|---|
| `notifications.js` / `createNotifier` | toasts Chat (web tools, copie, compactage, pièces jointes, erreurs tour/édition) | Ponctuel | **Toast** (nouveau composant) ; fallback `window.notice` retiré |
| `chat.js::setStatus` / `turnStatusText` | `Sending…`, `Starting server…`, `Loading model…`, `Thinking…`, `Tool: …`, `Generating…`, `Compacting context…`, `Stopping…`, `Reconnecting…`, `Awaiting confirmation` | Déroulement tour | **Footer flow** |
| `chat.js::setStatus` succès/actions | `Session renamed.`, `New Chat session.`, `Chat session deleted.`, `Context compacted…`, `Done.`/`Stopped.` (fin de flux) | Ponctuel / fin de flux | **Toast** succès/info (sauf `Done`/`Stopped` en footer à préciser) |
| `chat.js` doublons `setStatus(..., true)` + `notify` | erreurs édition/tour/envoi/suppression/compactage, avertissements `tool_warning`/`web_tool_warning` | Ponctuel | **Toast** seul (supprimer le doublon footer/status) |
| `shared/composer-attachments.js` | `Importing/Uploading…` puis `N attachment(s) added.` ; refus quota/vision/types/upload | Activité + ponctuel | Progression en **footer flow** ; refus/erreurs/ajout en **Toast** |
| `shared/message-actions.js` | `Could not copy message.` + micro-feedback bouton `Copied` | Ponctuel / inline micro | Échec **Toast alert** ; micro-feedback bouton conservé |
| `chat.js` web tools | `Web tools are not configured…`, warning/erreur provider/débit | Ponctuel | **Toast** (dédupliqué par signature) |
| `index.js` / `modal-controls.js` | refresh providers, settings path, entrées liées non résolues, release local models, gate prompt validé | Ponctuel / opération modal | Résultats/erreurs en **Toast** ; progression bloquante dans busy/flow selon cas ; settings path contexte à trancher |
| `atelier-template.js` `.nxa-status` | statut libre du gabarit Chat | Déroulement | **Footer flow partagé** (remplace le texte libre) |
| `atelier-template.js` `.nxa-slot-notifications` | slot déclaré mais **aucun contenu** | Mort | Supprimer / remplacer par le footer flow (pas de zone vide) |
| `prompt.js` `api.setStatus` | flux tour + `Réponse copiée`, `Preview ajoutée`, `Session deleted`, erreurs/validation | Mixte | Tri taxonomy cible : flux → footer, ponctuels → Toast, validation inline ; migration Prompt legacy backlog/suivi |
| `code.js` `setStatus` | flux tour, `Décision transmise`, `Contexte compacté`, sessions, erreurs, HITL | Mixte | Tri taxonomy cible : flux → footer, ponctuels → Toast ; migration Code backlog/suivi |
| `ateliers/prompt.js` `.nxa-validation-errors`, `code/chat` édit error | erreurs de validation bloquantes attachées à un formulaire/éditeur | Contextuel | **Inline conservé** (pas de doublon toast) |
| `atelier-template.js` `.nxa-model-warning`, `.nxa-vision-warning`, `code.js` `.nxa-code-approval`, HITL badge, busy overlay | avertissements modèle/vision, approbation HITL, attente validation prompt | Contextuel/blocking | **Inline conservé** |
| `selection-bar.js`, footer sidebar (web tools/settings), `index.js` `.nxa-mini-status` | dot provider/status, icônes indisponibles, résumé provider/session de la carte nœud | État persistant | **Inline conservé** |
| Cœur SpaghUI `window.notice` / `#message` (`spaghui_app/web/app.js`, `index.html`) | messages workflow/cœur | Hors nexAgent | Réservé au **workflow/cœur**, jamais appelé par nexAgent navigateur ; cœur non modifié |

## 3. Contraintes techniques

- JS vanilla sans build ; styles `tokens.css` + `nex-ui.css` uniquement
  (`--nex-*`, aucun littéral couleur), thèmes sombre/clair, animations via
  tokens + `prefers-reduced-motion` ; aucun changement du cœur SpaghUI.
- Service de notifications pur testable sans DOM ; composant Toast sans
  dépendance Chat/atelier ; footer flow contrat générique réutilisable par
  tous les ateliers.
- Accessibilité : `role=status`/`alert`, `aria-live`, croix focusable, focus
  non volé, pas de piège clavier ; textContent uniquement (pas d'innerHTML).
- Harnais headless fidèles (CSS hôte réel) ; chaque doublon supprimé garde
  une assertion de non-régression.
- Stratégie de gates : set ciblé par ticket (commandes exactes dans chaque
  ticket) ; batterie complète au ticket T03 et sur changement de contrat
  partagé (`shared/`, gabarit/CSS, shell) — voir `docs/prds/README.md`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Migration complète Prompt/Code legacy vers Toast + footer flow | reporté (à confirmer §5) | Composants génériques prêts ; PRD/suivi dédié si non inclus ici |
| Pause du timer au survol/focus du toast | reporté | Confort possible après IRL |
| Limite/regroupement (déduplication) de toasts identiques | reporté | À définir après usage |
| Stade `prefill` backend (si « preffil » désigne prefill) | ouvert §5 | Aucun phase `prefill` exposée aujourd'hui par `turn_runner` |
| Toasts ancrés dans la barre d'état du cœur (`#message`) | rejeté | Réservé au workflow ; nexAgent garde ses toasts |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Décomposition | validé (utilisateur, 2027-01-02) | Un PRD, 3 tickets : T01 Toast, T02 footer flow + taxonomie/migration Chat, T03 docs/runtime/version/gates/IRL | 2027-01-02 |
| 2 | Niveaux Toast | validé (utilisateur, 2027-01-02) | `info`, `success`, `warning`, `alert` (alias `error`/`danger` → `alert`) ; icône/ton par niveau via tokens | 2027-01-02 |
| 3 | Durée de vie | validé (utilisateur, 2027-01-02) | 5 s par défaut pour tous les niveaux, surcharge par toast/niveau ; `persistent` uniquement sur demande explicite ; minuterie annulée au dismiss/`dispose` | 2027-01-02 |
| 4 | Placement / pile | validé (utilisateur, 2027-01-02) | Placement configurable (conteneur + ancrage) pour tester ; défaut proposé `top-right` dans le panneau/éditeur nexAgent ; insertion côté ancrage (haut : récent en haut pousse vers le bas ; bas : récent en bas pousse vers le haut) ; animations entrée/sortie/réordonnancement FLIP, reduced-motion | 2027-01-02 |
| 5 | Footer flow | validé (utilisateur, 2027-01-02) | Footer de la zone de chat conservé comme **unique** zone de flux par atelier (contrat structuré générique) ; n'affiche jamais succès/alerte/erreur (ni classe error/success) ; erreurs/succès → Toast | 2027-01-02 |
| 6 | Zones inline | validé (utilisateur, 2027-01-02) | Conserver inline : avertissements modèle/vision, validation inline, busy overlay, approbation HITL, statut sélection, icônes footer, mini-carte ; pas de doublon toast | 2027-01-02 |
| 7 | SpaghUI natif | confirmé par analyse | Pas de toast popup dans le cœur : `window.notice` = barre `#message` réservée workflow/cœur ; retirer le fallback `window.notice` de nexAgent ; cœur non modifié | 2027-01-02 |
| 8 | Périmètre ateliers | validé (utilisateur, 2027-01-02) | Migrer Chat + modules partagés + shell/modal dans ce PRD ; Prompt/Code legacy triés et composants prêts, migration complète en suivi (sauf validation contraire) | 2027-01-02 |
| 9 | « preffil » | ouvert | À clarifier : profil de prompt (`prompt_profile` déjà présent) ou stade `prefill` (non exposé par le backend aujourd'hui) | 2027-01-02 |
| 10 | Version / runtime | validé (utilisateur, 2027-01-02) | `nexAgent` **0.7.0** (MINOR), runtime recopié, batterie complète, aucun push | 2027-01-02 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Composant Toast nexAgent (pile, TTL, fermeture, animations, placement)](tickets/TICKET-01-composant-toast.md) | — | validé |
| T02 | [Footer flow partagé et routage des messages Chat/shell](tickets/TICKET-02-footer-flow-routage.md) | T01 | validé |
| T03 | [Documentation, runtime, version 0.7.0, gates complètes et IRL](tickets/TICKET-03-docs-runtime-gates-irl.md) | T01, T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (2027-01-02).
- [ ] Tous les tickets validés (gate ciblée au vert, commit référencé).
- [ ] Batterie complète exécutée au ticket T03 (preuves consignées).
- [ ] Critères observés : Toast conforme (placement souple, niveaux, TTL 5 s,
      close, pile récent d'abord, animations fluides), footer flow neutre
      uniquement, plus de doublon message/status, zones inline préservées,
      `window.notice` cœur non utilisé par nexAgent, non-régression ateliers.
- [ ] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs,
      `docs/prds/README.md`).
- [ ] Accord explicite avant push.

## 7. Validation et clôture

Implémentation exécutée le 2027-01-02 (T01 `4862f35`, T02 `9d6236b`, T03 à ce
commit) :

- **T01 — Toast** : composant `shared/toast.js` (positions, pile récente côté
  ancrage, TTL, croix, animations FLIP, reduced-motion, placement/conteneur),
  `notifications.js` niveaux `info/success/warning/alert`, TTL 5 s, plus de
  fallback `window.notice`, CSS tokens-only, tests service/headless.
- **T02 — flow/routage** : `shared/flow-status.js` neutre dans le gabarit
  (`setFlowStatus`, suppression slot vide), phases `loading/prefill/thinking/
  tool/generating/compacting/stopping/awaiting/reconnecting/done/stopped`,
  `prefill` backend (`turn_runner.py`) + libellé, Chat/composer/message-actions/
  index routés toasts vs footer vs inline sans doublon, Prompt/Code legacy non
  modifiés, tests headless/statiques/routes.
- **T03 — docs/runtime/gates** : READMEs/CHANGELOG/PRD/STATUS/INDEX à jour ;
  `nexAgent` **0.7.0** ; runtime recopié (`diff -rq -x '__pycache__'` vide) ;
  batterie complète ci-dessous.

Preuves gates complètes T03 : `custom_packs/tests` **556/556**, `spaghui_app/tests`
**183/183**, `node --check` pack + `.mjs` OK, `scripts/check_install.py --mode
cuda --require-cuda` OK, lint brain 13 notes / 0 erreur,
`scripts/check_status.py` OK.

Ajustements IRL 2027-01-02 (avant clôture) : les toasts sont ancrés sous le
bord de l'éditeur nexAgent (conteneur `.nxa-panel`, `position:relative`), plus
en fenêtre/app SpaghUI ni sous le bord de la zone de chat ; fonds saturés par
statut (`--nex-color-bg-toast-info/success/warning/alert` sombre/clair) et
texte limité à deux lignes avec ellipse ; assertions headless ajoutées
(ancrage dans l'éditeur, fonds distincts par niveau, clamp 2 lignes).

Validation IRL utilisateur le 2027-01-02 : **OK** (composant Toast, footer flow
neutre + `Prefill…`/`Done`/`Stopped`, absence de doublons, zones inline
conservées, non-régression ateliers) après ajustements : ancrage sous le bord
de l'éditeur (`.nxa-panel`), fonds saturés par statut, texte limité à 2 lignes,
démo console multi-toasts validée. **PRD clos.** Aucun push effectué.
