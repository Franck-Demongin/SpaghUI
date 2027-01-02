# TICKET-02 — Carte composeur, bouton intégré et badges au-dessus du champ

- PRD : `PRD-044-chat-composer-attachments-ui`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-044 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Transformer le composeur Chat en carte de saisie avec le bouton `+` rond centré
sur la rangée de badges et les badges de pièces jointes au-dessus du champ,
dans la carte, avec quota et visualiseur partagé, sans impact sur Prompt/Code
legacy.

## Périmètre

- `custom_packs/nex/web/nex_agent/atelier-template.js` (Chat uniquement) :
  - `.nxa-compose-main` devient la carte de saisie contenant :
    1. `.nxa-atelier-attachments` (hôte des badges) **au-dessus** du champ ;
    2. `.nxa-composer-field` enveloppant le slot `composer-extra` (bouton `+`)
       et le `textarea.nxa-input.nxa-atelier-input` ;
  - conserver `.nxa-compose.nxa-atelier-composer`, `.nxa-compose-main`,
    le slot `composer-extra`, `.nxa-atelier-attachments`, et le bouton d'envoi
    à droite dans `.nxa-compose` ; pas de changement de `elements.input` ni des
    autres éléments du gabarit.
- `custom_packs/nex/web/assets/nex-ui.css` (styles **scopés**
  `.nxa-atelier-composer` / `.nxa-pane-chat`, tokens `--nex-*` uniquement) :
  - carte `.nxa-compose-main` : fond, bordure, rayon, padding (tokens) ;
  - bouton `.nxa-composer-attach` : rond (`--nex-radius-round`, 26 px), ancré
    en haut à gauche de la carte (`left:--nex-space-14`) et centré
    verticalement sur la rangée de badges (30 px) :
    `top:calc(var(--nex-space-8) + var(--nex-space-2))` = padding 8 px +
    (30 px − 26 px) / 2 = 10 px, centre bouton = centre badges = 23 px ;
    états hover/`:focus-visible`/`:disabled` via tokens ;
  - textarea : `padding-left: var(--nex-space-40)` (aligné sur les badges,
    dégage le bouton), sans chevauchement quand l'auto-grow atteint 10 lignes ;
  - `.nxa-atelier-attachments` : rangée de badges au-dessus du champ,
    `padding-left: var(--nex-space-40)`, `min-height` 30 px, masquée quand
    vide (`:empty`), wrap multi-lignes ; badges `.nxa-attachment` à hauteur
    uniforme 30 px (images et documents), bouton d'aperçu
    `.nxa-attachment-open`, compteur `N/4` discret (masqué à 0) ;
  - neutraliser le style hôte `spaghui_app/web/style.css` (`button {
    min-height:32px }`) sur les boutons internes des badges :
    `min-height:0` sur `.nxa-attachment-open` / `.nxa-attachment-remove`
    (sinon badge 38 px et décalage de 4 px) ;
  - responsive étroit / sidebar repliée ; `prefers-reduced-motion` ;
  - **ne pas modifier** les règles de base `.nxa-compose`,
    `.nxa-compose-main`, `.nxa-attachment*` partagées avec Prompt/Code legacy,
    ni retirer les marqueurs de `test_legacy_css_markers_stay_intact`.
- Quota et visualiseur (ajustements IRL 11–13) :
  - bouton `+` et input fichier désactivés dès `4/4`
    (`Maximum 4 attachments reached`), réactivés après retrait/envoi ;
  - badges cliquables ouvrant le visualiseur partagé des messages émis
    (`openAttachmentViewer`/`closeAttachmentViewer` extraits de
    `shared/message-attachments.js` : zoom image fit/taille réelle, page
    document, navigation précédente/suivante, flèches, `Échap`, focus restitué).
- Tests :
  - migrer `test_nex_agent_ui_chat_parity.py` et `test_nex_agent_ui_chat.py`
    (structure carte/badges/bouton, sélecteurs, absence des anciens boutons,
    marqueurs legacy conservés) ;
  - adapter `test_nex_agent_ui_atelier_template.py` si nécessaire ;
  - nouveau check headless `custom_packs/tests/nex_agent_chat_composer_attachments_check.mjs`
    (Playwright, skip si module absent, MIME CSS/JS corrects, **CSS hôte
    `spaghui_app/web/style.css` chargé**) : structure/carte, bouton rond centré
    sur la rangée et sur chaque badge (< 1 px), badges alignés au-dessus du
    champ, sélection mixte/endpoints/ordre, retrait, limite 4, non supportés,
    vision off mixte, quota désactivé, visualiseur image/document/`Échap`/
    focus, envoi payload + vidage, géométrie étroite/sidebar repliée ;
  - conserver `test_nex_design_tokens.py`, `nex_agent_ui_layout_check.mjs` et
    les checks Chat existants (draft, edit, loading, optimistic, nav) ;
  - vérifier la non-régression des messages (PRD-038) via
    `test_nex_message_attachments.py`.

Hors périmètre : logique de classification/upload (T01), docs finales/runtime/
version (T03), Prompt/Code legacy, nouveau design de badges, backend.

## Plan d'attaque

- Contexte / faits observés : gabarit Chat (composeur), `.nxa-compose-main`
  grille, `.nxa-attachments` partagé Prompt/Code, `plus.svg` existant, CSS hôte
  `button { min-height:32px }` affectant les boutons internes des badges.
- Étapes : restructurer le gabarit Chat (badges avant champ, wrapper de champ),
  ajouter CSS scopé tokens + neutralisation min-height hôte, rendre le compteur
  dans la rangée de badges, activer quota et viewer, migrer tests statiques,
  ajouter check headless avec CSS hôte.
- Vérification prévue : headless qui échoue si le bouton sort de la carte, si
  son centre diffère de la rangée/des badges, si le padding-left est
  insuffisant, si les badges sortent de la carte ou repassent sous le champ, si
  une sélection mixte appelle le mauvais endpoint ; `test_nex_design_tokens.py`
  et tests legacy au vert.

## Critères d'acceptation

- [x] PRD-044 validé par l'utilisateur (date) avant exécution.
- [x] Bouton `+` rond centré verticalement sur la rangée de badges (30 px
      uniformes, `min-height` hôte neutralisé), badges alignés au-dessus du
      champ avec texte en `padding-left: var(--nex-space-40)`.
- [x] Badges et compteur au-dessus du champ dans la carte ; rangée vide masquée.
- [x] Quota 4 : bouton/input désactivés puis réactivés ; badges cliquables
      ouvrant le visualiseur partagé.
- [x] Styles scopés Chat via tokens (aucun littéral couleur) ; Prompt/Code legacy
      et marqueurs CSS intacts ; `node --check` OK.
- [x] Tests headless/statiques migrés et ajoutés au vert ; `STATUS.md` à jour.
- [x] Commit atomique référencé `[PRD-044/TICKET-02]`.

## Notes / décisions

- Implémenté le 2027-01-02 puis ajusté après IRL : `atelier-template.js` place
  `.nxa-atelier-attachments` au-dessus de `.nxa-composer-field` dans
  `.nxa-compose-main` ; CSS scopé `.nxa-atelier-composer` (carte, bouton rond
  26×26 centré sur la rangée de badges 30 px, `padding-left:--nex-space-40`,
  badges uniformes 30 px, rangée masquée vide, compteur `N/4`, focus,
  `prefers-reduced-motion` inchangé). Le bouton/input sont désactivés au quota
  4 (`syncControls` + tooltip dédié) et les badges `.nxa-attachment-open`
  ouvrent `openAttachmentViewer` (viewer partagé PRD-038 extrait dans
  `message-attachments.js` avec `closeAttachmentViewer`).
- Cause racine du dernier décalage : `spaghui_app/web/style.css` impose
  `button { min-height:32px }`, portant les boutons internes des badges à
  32 px (badge 38 px au lieu de 30) ; neutralisé par `min-height:0` sur
  `.nxa-attachment-open`/`.nxa-attachment-remove` et le check headless charge
  désormais le CSS hôte. Tests migrés (`test_nex_agent_ui_chat_parity.py`,
  `test_nex_agent_ui_chat.py`, `test_nex_agent_ui_atelier_template.py`) +
  `test_nex_agent_chat_composer_attachments.py` /
  `nex_agent_chat_composer_attachments_check.mjs`. Gates :
  `custom_packs/tests` 536/536 OK, `node --check` OK, `test_nex_design_tokens.py`
  OK, headless layout/draft/message attachments OK. Validation IRL Chat OK le
  2027-01-02 (« Ouf ! On y est »), PRD clos.
