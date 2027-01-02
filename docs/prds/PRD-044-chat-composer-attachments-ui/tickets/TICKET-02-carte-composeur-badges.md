# TICKET-02 — Carte composeur, bouton intégré et badges au-dessus du champ

- PRD : `PRD-044-chat-composer-attachments-ui`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-044 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Transformer le composeur Chat en carte de saisie avec le bouton `+` rond intégré
en haut à gauche du champ (textarea poussée par padding) et les badges de pièces
jointes au-dessus du champ, dans la carte, sans impact sur Prompt/Code legacy.

## Périmètre

- `custom_packs/nex/web/nex_agent/atelier-template.js` (Chat uniquement) :
  - `.nxa-compose-main` devient la carte de saisie contenant :
    1. `.nxa-atelier-attachments` (hôte des badges) **au-dessus** du champ ;
    2. un conteneur de champ `.nxa-composer-field` enveloppant le slot
       `composer-extra` (bouton `+`) et le `textarea.nxa-input.nxa-atelier-input` ;
  - conserver `.nxa-compose.nxa-atelier-composer`, `.nxa-compose-main`,
    le slot `composer-extra`, `.nxa-atelier-attachments`, et le bouton d'envoi
    à droite dans `.nxa-compose` ; pas de changement de `elements.input` ni des
    autres éléments du gabarit.
- `custom_packs/nex/web/assets/nex-ui.css` (styles **scopés**
  `.nxa-atelier-composer` / `.nxa-pane-chat`, tokens `--nex-*` uniquement) :
  - carte `.nxa-compose-main` : fond, bordure, rayon, padding (tokens) ;
  - bouton `.nxa-composer-attach` : rond (`--nex-radius-round`, ~26 px),
    positionné `absolute` en haut à gauche dans `.nxa-composer-field`, états
    hover/`:focus-visible`/`:disabled` via tokens ;
  - textarea : `padding-left` ≈ `var(--nex-space-40)` pour dégager le bouton,
    sans chevauchement quand l'auto-grow atteint 10 lignes ; padding droit/bas
    conservé ;
  - `.nxa-atelier-composer .nxa-attachments` : rangée de badges au-dessus,
    `min-height:0`, masquée vide (`:empty`/attribut), wrap multi-lignes ;
    compteur `N/4` discret dans la rangée (masqué à 0) ;
  - responsive étroit / sidebar repliée ; `prefers-reduced-motion` ;
  - **ne pas modifier** les règles de base `.nxa-compose`,
    `.nxa-compose-main`, `.nxa-attachment*` partagées avec Prompt/Code legacy,
    ni retirer les marqueurs de `test_legacy_css_markers_stay_intact`.
- Tests :
  - migrer `test_nex_agent_ui_chat_parity.py` et `test_nex_agent_ui_chat.py`
    (structure carte/badges/bouton, sélecteurs, absence des anciens boutons,
    marqueurs legacy conservés) ;
  - adapter `test_nex_agent_ui_atelier_template.py` /
    `nex_agent_atelier_template.test.mjs` si nécessaire (structure du gabarit) ;
  - nouveau check headless `custom_packs/tests/nex_agent_chat_composer_attachments_check.mjs`
    (Playwright, skip si module absent, MIME CSS/JS corrects) :
    - un seul bouton rond dans le rectangle du champ, en haut à gauche,
      `padding-left` du textarea ≥ bord droit du bouton + marge, pas de
      chevauchement texte/bouton ;
    - badges + compteur au-dessus du textarea, dans la carte
      `.nxa-compose-main`, rangée vide masquée à 0 ;
    - sélection mixte image + texte via l'input unique avec interception des
      endpoints : bons appels `/api/assets` et `/api/files`, badges dans l'ordre,
      compteur `3/4`, suppression → `2/4` ;
    - limite 4 (5 fichiers refusés, 4 acceptés), non supporté refusé, vision off
      (image refusée, texte accepté) ;
    - géométrie étroite/sidebar repliée : carte dans le composeur, pas de
      chevauchement avec messages/status/envoi ;
  - conserver `test_nex_design_tokens.py`, `nex_agent_ui_layout_check.mjs` et
    les checks Chat existants (draft, edit, loading, optimistic, nav).
- Docs/traces minimales du ticket : `STATUS.md`, PRD (décisions/notes),
  `CHANGELOG.md` si décision visible.

Hors périmètre : logique de classification/upload (T01), docs finales/runtime/
version/IRL (T03), Prompt/Code legacy, nouveau design de badges, backend.

## Plan d'attaque

- Contexte / faits observés : gabarit Chat l. 154–165 (textarea puis
  `.nxa-attachments`) ; `.nxa-compose-main` simple grille ; `.nxa-attachments`
  partagé avec Prompt/Code ; `plus.svg` existant ; tests headless existants
  mesurent compose/status/messages.
- Étapes : restructurer le gabarit Chat (badges avant champ, wrapper de champ),
  ajouter CSS scopé tokens, adapter le rendu du compteur dans la rangée de
  badges, migrer les tests statiques, ajouter le check headless, vérifier
  géométrie et non-régression legacy.
- Vérification prévue : check headless qui échoue si le bouton sort du champ, si
  le padding-left est insuffisant, si les badges sortent de la carte ou
  repassent sous le champ, si une sélection mixte appelle le mauvais endpoint ;
  `test_nex_design_tokens.py` et tests legacy au vert.

## Critères d'acceptation

- [ ] PRD-044 validé par l'utilisateur (date) avant exécution.
- [ ] Bouton `+` rond intégré en haut à gauche du champ, textarea poussée par
      `padding-left`, aucun chevauchement (headless).
- [ ] Badges et compteur au-dessus du champ dans la carte ; rangée vide masquée.
- [ ] Styles scopés Chat via tokens (aucun littéral couleur) ; Prompt/Code legacy
      et marqueurs CSS intacts ; `node --check` OK.
- [ ] Tests headless/statiques migrés et ajoutés au vert ; `STATUS.md` à jour.
- [ ] Commit atomique référencé `[PRD-044/TICKET-02]`.

## Notes / décisions

- Implémenté le 2027-01-02 : `atelier-template.js` place
  `.nxa-atelier-attachments` au-dessus de `.nxa-composer-field` dans
  `.nxa-compose-main` (carte), le slot `composer-extra` et le textarea vivant
  dans `.nxa-composer-field` ; CSS scopé `.nxa-atelier-composer` (carte avec
  bordure/rayon/padding, bouton rond 26×26 en haut à gauche du champ,
  `padding-left: var(--nex-space-40)` du textarea, rangée de badges masquée
  vide, compteur `N/4` poussé à droite, focus card/bouton, `prefers` inchangé) ;
  styles de base Prompt/Code et marqueurs legacy conservés. Tests migrés
  (`test_nex_agent_ui_chat_parity.py`, `test_nex_agent_ui_chat.py`,
  `test_nex_agent_ui_atelier_template.py`) + nouveau test Python/headless
  `test_nex_agent_chat_composer_attachments.py` /
  `nex_agent_chat_composer_attachments_check.mjs` (structure/carte, géométrie
  bouton/champ/badges, sélection mixte endpoints/ordre, retrait, limite 4,
  non supportés, vision off mixte, envoi payload + vidage, étroit/sidebar
  repliée). Gates : `custom_packs/tests` 536/536 OK, `node --check` OK,
  `test_nex_design_tokens.py` OK, headless layout/draft OK.
- Ajustements IRL 2027-01-02 (décisions PRD-044 11–13) : bouton `+`
  positionné par rapport à la carte (`.nxa-compose-main { position:relative }`,
  `top/left` tokens) pour rester en haut de carte quand les badges apparaissent ;
  badges alignés au-dessus du textarea (`padding-left:var(--nex-space-40)`,
  même retrait que le texte) ; bouton/input désactivés au quota 4
  (`syncControls` + tooltip dédié) ; badges cliquables `.nxa-attachment-open`
  ouvrant `openAttachmentViewer` (viewer partagé PRD-038 extrait de
  `message-attachments.js` avec `closeAttachmentViewer`) ; check headless
  composeur étendu (stabilité position bouton, alignement badges, quota,
  viewer image/document/Échap/focus).
- Polish IRL 2027-01-02 : badges alignés au-dessus de la zone de saisie
  (`min-height` 30 px sur la rangée `.nxa-atelier-attachments` et les badges
  `.nxa-attachment`, chips image/document uniformisés) ; bouton `+` ancré à la
  carte `.nxa-compose-main` et centré sur la rangée de badges :
  `top:calc(var(--nex-space-8) + var(--nex-space-2))` = padding 8 +
  (30 − 26) / 2 = 10 px, `left:var(--nex-space-14)` ; sans badges la rangée est
  masquée et le bouton reste aligné sur la première ligne du textarea ;
  contrôle headless : centre bouton = centre rangée = centre de chaque badge
  (tolérance < 1 px) en largeur nominale et étroite. Cause racine du décalage
  en application réelle : `spaghui_app/web/style.css` impose `button {
  min-height:32px }`, ce qui portait les boutons internes `.nxa-attachment-open`
  / `.nxa-attachment-remove` à 32 px (badge 38 px au lieu de 30) ; neutralisé
  par `min-height:0` sur ces boutons dans le composeur et le check headless
  charge désormais aussi `spaghui_app/web/style.css` pour reproduire l'hôte.
