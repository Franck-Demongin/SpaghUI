# PRD-044 — `nexAgent` Chat : composeur de pièces jointes unifié

- Référence : PRD-044
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé définitif
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : 2027-01-02 (validé IRL, ajustements inclus)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-044/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2027-01-02 ; tickets
> T01→T03 exécutés en mode autonome puis validés IRL ; PRD clôturé.

## 1. Contexte et objectif

Dans l'atelier Chat, les pièces jointes fonctionnent (images, documents texte,
maximum 4 par message, vignettes + suppression dans le composeur, badge/popover
dans les messages via PRD-038), mais **l'UI du composeur est lourde** : deux
boutons distincts `+ Add image` et `+ Add text file` sont mal intégrés sous le
champ de saisie, avec deux inputs fichier séparés et une rangée de contrôles
mélangée aux badges.

Faits observés dans le code actuel (2027-01-02) :

- `custom_packs/nex/web/nex_agent/ateliers/chat.js` :
  - slot `composer-extra` (l. 220–257) : construit `input.nxa-chat-image-input`
    (`accept="image/png,image/jpeg,image/webp"`), `input.nxa-chat-text-input`
    (`accept=".txt,.md,.json,.csv,.yaml,.yml,.xml,.log,text/plain"`), les deux
    boutons `.nxa-btn.nxa-add-image.nxa-chat-add-image` (`+ Add image`) et
    `.nxa-btn.nxa-add-image.nxa-chat-add-text` (`+ Add text file`), plus le
    compteur `.nxa-chat-attachments-count` ; rien n'est intégré au champ ;
  - `renderAttachments()` (l. 938–971) : rend les badges `.nxa-attachment`
    (vignette image 24×24, nom tronqué, bouton `×`) dans
    `.nxa-atelier-attachments` ; le compteur affiche `N/4` à côté des boutons ;
  - `uploadFiles(files, kind)` (l. 1419–1478) : reçoit un `kind` explicite du
    bouton, applique la limite `MAX_ATTACHMENTS = 4` sur lot entier et la règle
    vision (`config.vision === false` bloque le lot image) ; images → `POST
    /api/assets` (`{asset, label, width, height}`) ; textes → `POST /api/files`
    + `X-File-Name` (`{kind:"text", store_key, label, size}`).
- `atelier-template.js` (l. 154–165) : le composeur est
  `.nxa-compose.nxa-atelier-composer` > `.nxa-compose-main` > `textarea` puis
  `.nxa-attachments` (slot `composer-extra` + hôte `.nxa-atelier-attachments`),
  le bouton d'envoi étant à droite dans `.nxa-compose` ; le badge est **sous**
  le champ, pas dans une carte de saisie.
- `assets/nex-ui.css` : `.nxa-compose-main` est une simple grille sans carte ;
  `.nxa-attachments` a `min-height:26px` ; `.nxa-compose textarea` a un padding
  `7px 8px` ; les styles `.nxa-compose*` / `.nxa-attachments` sont **partagés**
  avec Prompt/Code legacy (`prompt.js`, `code.js`) et leurs marqueurs sont
  verrouillés par `test_nex_agent_ui_chat_parity.py::test_legacy_css_markers_stay_intact`.
- `assets/icons/plus.svg` + `.nxi-plus` existent déjà (PRD-036) : aucun nouvel
  asset n'est nécessaire pour un `+` dans un cercle stylé en CSS.
- Tests actuels à migrer : `test_nex_agent_ui_chat.py` (boutons/inputs/accepts
  séparés), `test_nex_agent_ui_chat_parity.py` (boutons Chat, marqueurs legacy),
  `test_nex_web_structure.py` (liste exacte des modules de
  `nex_agent/shared/`), `test_nex_agent_ui_atelier_template.py` +
  `nex_agent_atelier_template.test.mjs`, `nex_agent_ui_layout_check.mjs`
  (géométrie composeur/status/messages). Les tests backend
  `test_nex_agent_attachments.py` / `test_nex_agent_chat_images.py` couvrent
  déjà stockage, limites et vision : le backend ne change pas.

### Mesure du gap

| Aspect | Existant | Souhait | Modification nécessaire |
|---|---|---|---|
| Points d'entrée | 2 boutons texte (`+ Add image`, `+ Add text file`) + 2 inputs cachés | 1 icône unique `+` dans un cercle, 1 input unique multimodal | Nouveau contrôle de composeur + câblage Chat ; suppression des 2 boutons/inputs |
| Placement | Boutons et badges sous le textarea, dans la même rangée `.nxa-attachments` | Icône intégrée dans le champ en haut à gauche ; badges **au-dessus** du champ, dans la carte du composeur | Modifier le gabarit du composeur Chat + CSS scopé Chat ; padding-left du textarea |
| Sélection | L'utilisateur choisit un bouton donc un type ; 2 filtres `accept` | Un seul sélecteur fichiers ; tri automatique image/document selon la nature | Classifieur pur MIME + extension (`classifyAttachmentFile(s)`), un seul `accept` combiné |
| Badges | `.nxa-attachment` + compteur `N/4` mêlés aux boutons | Mêmes badges + compteur, rangée dédiée au-dessus du champ, dans la carte | Déplacer l'hôte `.nxa-atelier-attachments`, masquer la rangée vide, styles scopés |
| Carte | `.nxa-compose-main` simple grille ; `.nxa-compose` fond `bg-raised` | Carte englobant badges + champ de saisie | Styles de carte scopés `.nxa-atelier-composer` (sans casser Prompt/Code legacy) |
| Limites/règles | Max 4 par lot ; image bloquée si modèle sans vision ; textes limités aux extensions serveur | Inchangé, mais applicable à une sélection mixte | Vérifier la limite 4 sur les fichiers supportés du lot ; rejet explicite des fichiers non supportés ; vision : images refusées, textes acceptés |
| Backend / stockage | `/api/assets`, `/api/files`, métadonnées, PRD-038 | Aucun changement | Aucune route ni format nouveau |

**Objectif unique** : remplacer les deux boutons/inputs du composeur Chat par
**une icône `+` circulaire intégrée dans la carte du composeur**, ouvrant **un
sélecteur unique images/documents** avec **tri automatique**, et regrouper
**badges au-dessus du champ et champ de saisie dans une carte** de composeur,
sans changer le stockage, les limites, le rendu des messages ni Prompt/Code
legacy.

## 2. Périmètre

### Inclus

1. **Sélecteur unique et tri automatique (T01)**
   - Nouveau module partagé `web/nex_agent/shared/composer-attachments.js` :
     constantes `MAX_ATTACHMENTS = 4`, extensions/types acceptés, `accept`
     combiné unique, et fonction pure de classification d'un fichier
     (`image` / `text` / `unsupported`) :
     - **image** : MIME `image/png`, `image/jpeg`, `image/webp` ou extension
       `.png`, `.jpg`, `.jpeg`, `.webp` ;
     - **texte** : extensions `.txt`, `.md`, `.json`, `.csv`, `.yaml`, `.yml`,
       `.xml`, `.log` (aligné sur `TEXT_EXTENSIONS` backend) ;
     - **non supporté** (PDF, binaires, autres) : refusé explicitement, jamais
       uploadé.
   - Slot `composer-extra` Chat : remplace les 2 boutons + 2 inputs par
     **un seul bouton rond** (`iconSvg("plus")`, classe dédiée
     `nxa-composer-attach`, `type="button"`, `aria-label`/`title` anglais
     « Add attachments ») et **un seul `input type="file" multiple`** caché avec
     l'`accept` combiné images + textes.
   - Upload inchangé sur le fond : images → `POST /api/assets`
     (`Content-Type: application/octet-stream`, push `{asset, label, width,
     height}`) ; textes → `POST /api/files` (`Content-Type:
     application/octet-stream`, `X-File-Name: encodeURIComponent(name)`, push
     `{kind:"text", store_key, label, size}`).
   - Sélection mixte : classer chaque fichier, conserver l'ordre de sélection ;
     un lot dont le nombre de fichiers **supportés** dépasse `4 - attachments`
     est refusé avec le message de limite existant ; les fichiers non supportés
     sont refusés avec un statut/notification explicite sans bloquer les fichiers
     supportés du même lot ; si le modèle n'a pas la vision, les images sont
     refusées avec le message « does not support vision » existant et les textes
     du même lot restent acceptés ; une erreur réseau stoppe le lot comme
     aujourd'hui (les pièces déjà ajoutées restent).
   - `uploadFiles` devient une file d'attente unique (plus de paramètre `kind`),
     avec `state.uploading` / désactivation du bouton et des suppressions
     pendant l'upload ou un tour en cours ; `renderAttachments()` et
     `attachmentPayload()` conservent le format de métadonnées actuel.
   - Tests : script Node dédié pour la classification pure (images/textes/
     exclus/ordre/casse d'extension) + assertions statiques Chat/module et mise
     à jour de la liste exacte `NEX_AGENT_SHARED` dans
     `test_nex_web_structure.py`.

2. **Carte composeur, icône intégrée et badges au-dessus (T02)**
   - `atelier-template.js` (Chat uniquement) : dans `.nxa-compose-main` devenu
     la **carte de saisie**, placer `.nxa-atelier-attachments` (badges) **avant**
     le champ ; envelopper le slot `composer-extra` (bouton `+`) et le textarea
     dans un conteneur de champ (`.nxa-composer-field`) ; le bouton `+` est
     ancré à la carte en haut à gauche et centré verticalement sur la rangée de
     badges, tandis que les badges restent alignés au-dessus de la zone de
     saisie ; conserver les classes existantes `.nxa-compose`,
     `.nxa-compose-main`, `.nxa-input`, `.nxa-atelier-input`,
     `.nxa-atelier-attachments` (sélecteurs des tests et hooks) et le bouton
     d'envoi à droite dans `.nxa-compose`.
   - CSS scopé Chat (`.nxa-atelier-composer` / `.nxa-pane-chat`), via tokens
     `--nex-*` uniquement (aucun littéral couleur) :
     - carte : bordure/rayon/fond sur `.nxa-atelier-composer .nxa-compose-main`
       (ou classe dédiée), padding interne ; ne pas modifier les règles de base
       `.nxa-compose` / `.nxa-compose-main` utilisées par Prompt/Code legacy
       (marqueurs de `test_legacy_css_markers_stay_intact` conservés) ;
     - bouton `+` : rond (`width/height = 26px`, `border-radius:
       var(--nex-radius-round)`), positionné `absolute` dans la carte en haut à
       gauche (`left:--nex-space-14`, `top: calc(--nex-space-8 +
       --nex-space-2)` = padding 8 px + (30 px − 26 px) / 2), centré sur la
       rangée de badges (30 px) ; bordure/background/états hover et
       `:focus-visible` via tokens, non rogné, curseur pointer ;
     - textarea : `padding-left` adapté (`--nex-space-40`) pour aligner le texte
       avec les badges et dégager le bouton, padding droit/bas conservé ;
     - badges : rangée `.nxa-atelier-attachments` au-dessus du champ dans la
       carte, `padding-left:--nex-space-40` (alignée sur le texte), masquée
       quand vide (`:empty { display:none }`), hauteur uniforme 30 px
       (image/document), wrap multi-lignes ; badges `.nxa-attachment` avec
       vignette 24px, nom, `×` et bouton de prévisualisation
       `.nxa-attachment-open` ; compteur `N/4` discret dans la rangée (masqué à
       0) ; `min-height:0` sur les boutons internes des badges pour neutraliser
       le style hôte `button { min-height:32px }` ;
     - responsive étroit / sidebar ouverte ou repliée : la carte et les badges
       restent dans le composeur, le bouton ne chevauche pas le texte ni le
       bouton d'envoi ; `prefers-reduced-motion` respecté.
   - Tests : migrer `test_nex_agent_ui_chat_parity.py` /
     `test_nex_agent_ui_chat.py` (plus de boutons `.nxa-chat-add-image` /
     `.nxa-chat-add-text`, nouveaux sélecteurs/classes), adapter
     `test_nex_agent_ui_atelier_template.py` /
     `nex_agent_atelier_template.test.mjs` si structure du gabarit changée,
     ajouter un check headless Chat `nex_agent_chat_composer_attachments_check.mjs`
     (Playwright, skip si absent) couvrant :
     - un seul bouton rond en haut à gauche de la carte, centre bouton = centre
       de la rangée de badges = centre de chaque badge (< 1 px, style hôte
       `spaghui_app/web/style.css` chargé), `padding-left` du textarea ≥ bord
       droit du bouton + marge ;
     - rangée de badges au-dessus du textarea, alignée sur le retrait du texte,
       badges et compteur **dans** la carte `.nxa-compose-main`, rangée vide
       masquée à 0 ;
     - sélection mixte via l'input unique (fichiers image + `.md` + `.txt`) avec
       interception `POST /api/assets` et `POST /api/files` : bons endpoints,
       bons payloads, badges dans l'ordre, compteur `3/4` ;
     - suppression d'un badge met à jour compteur/état ; limite 4 (5 fichiers
       refusés, 4 acceptés) ; fichier non supporté refusé explicitement ; modèle
       `vision:false` refuse l'image et accepte le texte du lot mixte ;
     - géométrie étroite / sidebar repliée sans débordement ni chevauchement
       composeur/messages/status ; non-régression `nex_agent_ui_layout_check.mjs` ;
     - **ajustements IRL 11–13** : bouton `+` et input fichier désactivés au
       quota 4 atteint (`Maximum 4 attachments reached`), réactivés sous quota ;
       badges cliquables ouvrant le visualiseur partagé des messages
       (`openAttachmentViewer`/`closeAttachmentViewer` : zoom image, page
       document, navigation précédente/suivante, `Échap`/focus restitué).

3. **Documentation, runtime, gates et validation IRL (T03)**
   - Docs : `custom_packs/nex/README.md` et `custom_packs/nex/nex_agent/README.md`
     (composeur : icône `+`, sélecteur unique, tri auto, badges/carte),
     `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD/tickets ;
     `web/assets/icons/README.md` inchangé (réutilisation de `plus.svg`).
   - Version pack-local `nexAgent` **0.2.2** (PATCH : refonte UI sans nouvelle
     capacité), runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/`
     (`diff -rq -x '__pycache__'` vide).
   - Gates complètes : `custom_packs/tests`, `spaghui_app/tests`, `node --check`
     sur tous les JS du pack, `scripts/check_install.py --mode cuda
     --require-cuda`, lint brain, `scripts/check_status.py` ; recette headless
     consignée ; validation IRL Chat (sélection mixte réelle, badges, retrait,
     envoi avec pièces jointes, vision off, étroit) ; aucun push.

### Exclus (hors périmètre)

- Backend, routes, stockage, formats de métadonnées, limites serveur et
  comportement des modèles (vision, compaction, contexte) : inchangés.
- PDF et autres formats non supportés (toujours refusés en v1) ; nouvelles
  conversions/thumbnails de documents.
- Bulle de message / popover (PRD-038) : inchangés ; le visualiseur partagé est
  enrichi d'un point d'entrée depuis les badges du composeur (décision 13) ;
  édition des pièces jointes d'un message (PRD-035) : inchangée.
- Prompt et Code legacy : leurs composeurs, boutons (`+ Ajouter une image`,
  `+ Ajouter la preview`) et marqueurs CSS restent tels quels.
- Glisser-déposer, collage presse-papiers, réordonnancement des badges,
  prévisualisation/ouverture d'un document depuis un badge, progression
  d'upload ou annulation.
- Nouvel asset d'icône (le `plus.svg` existant suffit), nouveaux tokens de
  couleur, hôte SpaghUI, i18n runtime (English-first seulement ; PRD-042 non
  mêlé), dépendances, build.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/` + `custom_packs/tests` ; JS vanilla sans build,
  tests Python stdlib + Playwright headless skippable si absent
  (`NODE_PATH=$(npm root -g)`), aucune modification cœur.
- Nouveau module `nex_agent/shared/composer-attachments.js` : ajouter son nom à
  l'ensemble exact `NEX_AGENT_SHARED` de `test_nex_web_structure.py` ; imports
  relatifs résolus ; pas de dépendance vers Prompt/Code.
- `atelier-template.js` reste générique et sans injection de contenu modèle ;
  le slot `composer-extra` est conservé (contrat PRD-029/040) ; `index.js` n'est
  pas modifié et reste ≤ 600 lignes.
- CSS : tokens `--nex-*` exclusivement pour les couleurs (gate
  `test_nex_design_tokens.py`), styles nouveaux **scopés Chat**
  (`.nxa-atelier-composer` / `.nxa-pane-chat`) pour ne pas toucher Prompt/Code
  legacy ; les marqueurs existants de
  `test_legacy_css_markers_stay_intact` doivent rester présents ; privilégier
  les tokens d'espacement/rayon/bordure existants (si un token de dimension est
  ajouté, mettre à jour `tokens.css` et les tests concernés).
- Style hôte : `spaghui_app/web/style.css` impose `button { min-height:32px }` ;
  le composeur neutralise ce minimum sur le bouton d'ajout (26 px) et les
  boutons internes des badges (`min-height:0` sur `.nxa-attachment-open` /
  `.nxa-attachment-remove`) ; le check headless charge aussi le CSS hôte.
- Accessibilité : bouton `type="button"` focusable avec `aria-label`/`title`
  anglais, input fichier déclenché par le bouton, badge de retrait/prévisualisation
  avec `aria-label`, statut `role="status"` déjà présent, focus restitué par le
  visualiseur ; respect `prefers-reduced-motion` ; pas de changement des
  raccourcis `Ctrl/Cmd+Entrée` ni du bouton d'envoi.
- Sélecteurs stables à préserver : `.nxa-atelier-input` (utilisé par les checks
  chat draft/loading/optimistic/edit/nav/layout), `.nxa-atelier-attachments`,
  `.nxa-compose`, `.nxa-compose-main`, `.nxa-attachment*` ; nouveaux
  sélecteurs `.nxa-composer-field`, `.nxa-composer-attach` documentés dans le
  ticket T02.
- Gates de référence : `custom_packs/tests` **530**, `spaghui_app/tests` **183**,
  `node --check`, `check_install.py --mode cuda --require-cuda`, lint brain
  13 notes / 0 erreur, `scripts/check_status.py`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Glisser-déposer des fichiers sur le composeur | différé | La classe `.nxa-compose.dragover` existe mais aucun handler ; à cadrer séparément. |
| Collage d'image presse-papiers | différé | Hors demande ; nécessite gestion clipboard/format. |
| Réordonnancement des badges | différé | Ordre de sélection conservé en v1. |
| Même contrôle unifié dans Prompt legacy (image + preview) | différé | Prompt a une capacité spécifique « preview du workflow » ; ne pas régresser. |
| Barre de progression / annulation d'upload | différé | Statut texte existant conservé. |
| Support PDF | différé | Refus backend v1 actuel ; nécessite adapter + UI. |
| Vignettes/icônes par type de document dans les badges | différé | Badges actuels conservés (« comme actuellement »). |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre UI | validé | Chat atelier uniquement ; Prompt/Code legacy inchangés (Prompt garde `+ Ajouter une image` / `+ Ajouter la preview`). | 2027-01-02 |
| 2 | Icône unique | validé | Réutiliser `plus.svg` (`iconSvg("plus")`) dans un bouton rond stylé CSS (`--nex-radius-round`) ; pas de nouvel asset. | 2027-01-02 |
| 3 | Intégration au champ | validé | Bouton `+` rond dans la carte du composeur, ancré en haut à gauche et centré sur la rangée de badges ; textarea avec `padding-left: var(--nex-space-40)` aligné sur les badges (voir décision 11). | 2027-01-02 |
| 4 | Carte et bouton d'envoi | validé | Carte de saisie = `.nxa-compose-main` contenant badges au-dessus + champ ; bouton d'envoi conservé à droite dans `.nxa-compose` (hors carte). | 2027-01-02 |
| 5 | Badges et compteur | validé | Conserver `.nxa-attachment` (vignette/nom/`×`) et le compteur `N/4` ; rangée dédiée au-dessus du champ dans la carte, masquée quand vide. | 2027-01-02 |
| 6 | Sélecteur unique | validé | Un seul `input type="file" multiple` avec `accept` combiné images + textes ; un seul bouton déclencheur. | 2027-01-02 |
| 7 | Tri automatique | validé | Classification par MIME + extension (image png/jpeg/webp ; texte `.txt/.md/.json/.csv/.yaml/.yml/.xml/.log`) ; fichiers non supportés refusés explicitement sans bloquer les supportés du lot ; limite 4 sur les fichiers supportés ; vision off : images refusées, textes acceptés ; ordre de sélection conservé ; arrêt sur erreur réseau avec pièces déjà ajoutées conservées. | 2027-01-02 |
| 8 | Backend / formats | tranché | Aucune modification backend ; réutiliser `/api/assets`, `/api/files`, `MAX_ATTACHMENTS = 4`, adaptateurs existants ; pas de PDF. | 2027-01-02 |
| 9 | Message viewer / édition | tranché | Rendu des messages (PRD-038) et édition (PRD-035) inchangés ; le visualiseur partagé est réutilisé par les badges du composeur (décision 13). | 2027-01-02 |
| 10 | Version / runtime | validé | `nexAgent` 0.2.2 (PATCH), runtime recopié, aucun push. | 2027-01-02 |
| 11 | Alignement badges / bouton (IRL) | tranché (utilisateur, 2027-01-02) | Badges alignés au-dessus de la zone de saisie (`padding-left: var(--nex-space-40)`, rangée et chips image/document à hauteur uniforme 30 px) ; bouton `+` ancré à la carte en haut à gauche (`left: var(--nex-space-14)`) et centré verticalement sur la rangée de badges : padding 8 px + (30 px − 26 px) / 2 = `top: calc(var(--nex-space-8) + var(--nex-space-2))` (10 px) → centre bouton = centre badges (23 px). Le style hôte `button { min-height:32px }` est neutralisé par `min-height:0` sur `.nxa-attachment-open`/`.nxa-attachment-remove` (badges restent à 30 px) ; le check headless charge `spaghui_app/web/style.css`. | 2027-01-02 |
| 12 | Quota atteint (IRL) | tranché (utilisateur, 2027-01-02) | Bouton `+` et input fichier désactivés dès que `attachments.length >= 4` (tooltip `Maximum 4 attachments reached`), réactivés dès qu'une pièce est retirée. | 2027-01-02 |
| 13 | Visualiseur composeur (IRL) | tranché (utilisateur, 2027-01-02) | Badges du composeur cliquables (`.nxa-attachment-open`) et ouverture du **même visualiseur** que les messages émis via `openAttachmentViewer`/`closeAttachmentViewer` extraits de `shared/message-attachments.js` : zoom image fit/taille réelle, page document, navigation précédente/suivante, `Échap`/focus restitué. | 2027-01-02 |

**Points bloquants avant exécution** : aucun — PRD validé et exécuté en mode
autonome, ajustements IRL 11–13 appliqués et validés le 2027-01-02 ; PRD clos.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Sélecteur unique et classification automatique des pièces jointes](tickets/TICKET-01-selecteur-unique-classification.md) | — | validé |
| T02 | [Carte composeur, bouton intégré et badges au-dessus du champ](tickets/TICKET-02-carte-composeur-badges.md) | T01 | validé |
| T03 | [Documentation, runtime, gates et validation IRL](tickets/TICKET-03-docs-runtime-gates-irl.md) | T01, T02 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2027-01-02, mode autonome).
- [x] Un seul bouton `+` rond dans la carte, centré sur la rangée de badges,
      un seul sélecteur fichiers images/documents, tri automatique vérifié sur
      sélection mixte.
- [x] Badges et compteur au-dessus du champ dans la carte du composeur ; rangée
      masquée vide ; limites 4 et vision respectées ; suppression et envoi OK.
- [x] Prompt/Code legacy, viewer PRD-038, édition PRD-035 et backend inchangés ;
      tokens CSS sans littéral ; tests migrés et gates complètes au vert.
- [x] Documentation mise à jour (`STATUS.md`, `CHANGELOG.md`, READMEs pack),
      runtime recopié, version 0.2.2.
- [x] Validation IRL utilisateur Chat (sélection mixte réelle, badge, retrait,
      envoi, vision off, étroit, quota, visualiseur, alignement) ; aucun push.

## 7. Validation et clôture

PRD-044 exécuté en mode autonome puis finalisé après retours IRL le
2027-01-02 (commits T01 `c4d8f74`, T02 `eb23dbd`, T03 `abc5f19`, ajustements
IRL `eb8ee63`→`1889fca` et clôture sur `main` local) :

- **Sélecteur unique** : bouton rond `+` (`plus.svg`, `.nxa-composer-attach`) +
  input `multiple` combiné ; classification automatique images/textes/non
  supportés (`composer-attachments.js`) ; upload `/api/assets` et `/api/files`
  inchangé sur le fond ; limite 4, refus explicites, vision off mixte (images
  refusées, textes acceptés) ; quota 4 : bouton et input désactivés
  (`Maximum 4 attachments reached`) ; ordre conservé.
- **Carte composeur** : `.nxa-compose-main` bordée avec badges
  `.nxa-atelier-attachments` au-dessus du champ, alignés sur le retrait du texte
  (`padding-left: --nex-space-40`), hauteur uniforme 30 px ; bouton `+` centré
  verticalement sur la rangée de badges (formule `top:calc(var(--nex-space-8) +
  var(--nex-space-2))`) et `min-height:0` sur les boutons internes des badges
  pour neutraliser le `button { min-height:32px }` du style hôte ; rangée
  masquée vide ; compteur `N/4` conservé.
- **Visualiseur partagé** : badges cliquables `.nxa-attachment-open` ouvrant le
  visualiseur des messages émis (`openAttachmentViewer`/`closeAttachmentViewer`
  extraits de `shared/message-attachments.js` : zoom image fit/taille réelle,
  page document, navigation précédente/suivante, flèches, `Échap`, focus
  restitué).
- **Périmètre préservé** : Prompt/Code legacy, rendu des messages (PRD-038),
  édition (PRD-035) et backend inchangés ; styles scopés Chat via tokens ;
  `nexAgent` **0.2.2** ; runtime recopié (`diff -rq -x '__pycache__'` vide).

Preuves gates : `custom_packs/tests` **536/536**, `spaghui_app/tests`
**183/183**, `node --check` OK, `scripts/check_install.py --mode cuda
--require-cuda` OK, lint brain 13 notes / 0 erreur, `scripts/check_status.py`
OK ; check headless `nex_agent_chat_composer_attachments_check.mjs` OK (CSS
hôte chargé ; structure/carte, centres bouton/badges, sélection mixte,
endpoints/ordre, retrait, limite 4, non supportés, vision off mixte, envoi
payload + vidage, étroit/sidebar repliée, visualiseur image/document/Échap/
focus) ; non-régression layout/draft/message attachments OK.

Validation IRL utilisateur Chat le 2027-01-02 : OK après ajustements successifs
(alignement horizontal/vertical bouton/badges, désactivation au quota,
visualiseur partagé) — **PRD clos**. Aucun push effectué.
