# Changelog

Tous les changements notables de ce fork de SpaghUI sont documentés dans ce
fichier. Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

## [Unreleased]

### Added

- **`nexAgent` — composant Toast, footer flow partagé et phase prefill (PRD-050, `nexAgent` 0.7.0)** :
  nouveau composant partagé `web/nex_agent/shared/toast.js`
  (`TOAST_POSITIONS`, `createToastStack`) : niveaux `info/success/warning/alert`
  (alias `error`/`danger`), TTL 5 s par défaut surchargeable, fermeture `×`,
  pile multi-toasts récent côté ancrage (haut→bas / bas→haut), animations
  entrée/sortie/reflow FLIP, reduced-motion, placement/conteneur configurables
  (`TOAST_POSITIONS`) ; ancrage sous le bord de l'éditeur nexAgent (`.nxa-panel`, pas la fenêtre/app
  SpaghUI ni la zone de chat), fond saturé par niveau
  (`--nex-color-bg-toast-*`) et texte limité à deux lignes avec ellipse ;
  `notifications.js` refactoré (service pur, plus de
  fallback `window.notice` — barre `#message` du cœur réservée au workflow) ;
  `shared/flow-status.js` neutre branché dans `atelier-template.js`
  (`setFlowStatus`, slot `.nxa-slot-notifications` vide supprimé) pour le footer
  de la zone de chat : phases de tour/atelier uniquement, `Done`/`Stopped` en
  footer, jamais succès/alerte/erreur ; phase backend `prefill` exposée par
  `turn_runner.py` + libellé `Prefill…` ; routage Chat/shell/modal : succès/
  warnings/alertes/infos ponctuels en toasts, doublons supprimés, zones inline
  conservées, Prompt/Code legacy non modifiés ; tests service/headless/
  composer/édition/actions/loading/routes/chat/shell/template/structure/tokens ;
  version pack-local `nexAgent` **0.7.0** (MINOR) ; runtime recopié ; validé
  IRL le 2027-01-02 (ajustements : toasts ancrés sous le bord de l'éditeur,
  fonds saturés par statut, texte 2 lignes).
- **`nexAgent` Chat — recherche des sessions limitée au titre (PRD-049, `nexAgent` 0.6.1)** :
  correction de PRD-033 : `SessionStore` filtre uniquement sur le `title`
  normalisé (casse/accents, termes AND, tri récence, cap 50, pagination et
  cache inchangés) ; `provider`, `model` et `preview` retirés du haystack ;
  suppression du champ calculé `preview` des résumés et de
  `context_projection.derive_preview()` (aucun consommateur UI) ; tests
  backend/headless migrés (non-correspondance provider/modèle/contenu, faux
  positif « Hi! »/`tu` couvert) ; recherche dans les messages remise au
  backlog (option explicite à case + tooltip si ajoutée) ; version pack-local
  `nexAgent` **0.6.1** (PATCH) ; runtime recopié ; validé IRL le 2027-01-02.
- **`nexAgent` Chat — recherche des sessions dans le header de la sidebar (PRD-048, `nexAgent` 0.6.0)** :
  la loupe migre dans `.nxa-sidebar-section-actions` juste avant `New session` ;
  le champ partagé `createSearchBar` s'ouvre dans l'espace existant du header
  `.nxa-sidebar-section-header` (classe `search-open`, icône/label `Sessions`
  et bouton header masqués, `New session`/chevron conservés, aucune rangée
  supplémentaire dans `.nxa-sidebar-section-content`, header stabilisé à 34 px
  sans décalage de liste) avec ouverture progressive (`nxa-model-search-expand`,
  180 ms, reduced-motion), loupe intégrée au champ à gauche (`Close session
  search`), input compact 24 px sans outline accent ; Échap (requête ou vide),
  croix `×` ou loupe du champ vident et referment avec focus restitué au bouton
  header (ainsi que clic sur une session de la liste ou sur `New session`),
  la fermeture recharge la liste complète ; activer la recherche déplie la
  section `Sessions` si elle était repliée ; recherche PRD-033 conservée
  (debounce 200 ms, serveur, sequence guard, pagination/scroll,
  draft/active, `No matching sessions.`) ; repli sidebar ferme/vide la
  recherche ; tests headless/statiques migrés (CSS hôte réel, pagination/
  sessions/sidebar/search bar/tokens) ; version pack-local `nexAgent`
  **0.6.0** (MINOR) ; runtime recopié ; validé IRL le 2027-01-02 (ajustements :
  fermeture clic session/New session, ouverture de section, recherche titre
  PRD-049).
- **`nexAgent` — barre de recherche mutualisée, recherche de modèles et header du menu providers/models (PRD-047, `nexAgent` 0.5.0)** :
  composant partagé `shared/search-bar.js` (`createSearchBar` : icône, input,
  clear `×`, aria, debounce configurable, clear/Échap/focus, dispose) et styles
  génériques `.nxa-search-bar*` tokens-only ; sidebar Chat migrée sur le
  composant (debounce 200 ms et comportement inchangés) ; loupe à droite du
  header Models ouvrant un champ dans le header avec ouverture progressive
  (`nxa-model-search-expand`), loupe intégrée au champ à gauche (bouton de
  fermeture), icône/label/bouton header masqués pendant la saisie, champ
  compact 22 px, focus sans outline accent, option `onIconClick`/`iconLabel`
  du composant partagé ; Échap ou clic sur le `×` vident et referment le champ
  (focus restitué au bouton du header, menu ouvert) ; filtre local insensible à la casse sur
  `id`/`label`/`name`/`alias`, état vide, clear, Échap en deux temps, reset
  provider/fermeture, ArrowDown vers le premier modèle, updates stables) ;
  header Providers/Models agrandi (12px, padding
  8×10, icône 14px, colonnes alignées) ; tests dédiés + headless sélection/
  session migrés et étendus ; version pack-local `nexAgent` **0.5.0** (MINOR) ;
  runtime recopié ; validé IRL le 2027-01-02 (ajustements : champ dans le
  header à ouverture progressive avec loupe intégrée, fermeture Échap/croix,
  focus sans outline accent).
- **`nexAgent` — métadonnées des modèles dans le sélecteur providers/models (PRD-046, `nexAgent` 0.4.0)** :
  `ModelDescriptor.as_dict()` expose `size_bytes`, `parameters`, `quantization`
  (additifs, `null` si absents) ; Ollama lit `size`/`details.*`/`context_length`
  depuis `/api/tags` avec repli borné `/api/show` si un champ manque (priorité
  config `capabilities.context_window` conservée) ; PolyStrata lit
  `context_tokens` et le profil `source_config` (`display_name`/`model_name`,
  `--max-context` en repli, sans inférence params/quant/taille) ; OpenCode/
  `opencode-go` résout la clé console `opencode-go`→`opencode` et parse
  `limit.context`/`name`/caps dans le console et le fallback `/v1/models` ;
  le menu compose `ctx · parameters · quantization · taille` (champs absents
  omis, état `unknown` masqué, erreur/état en fin) au lieu de choisir un seul
  champ ; tests
  descripteur/adaptateurs/cache + headless menu mis à jour ; version
  pack-local `nexAgent` **0.4.0** (MINOR) ; runtime recopié ; validé IRL le
  2027-01-02 (état `unknown` masqué).
- **`nexAgent` Chat — édition des messages utilisateur avec composeur unifié et pièces jointes éditables (PRD-045, `nexAgent` 0.3.0)** :
  contrôleur partagé `createComposerAttachments` dans `shared/composer-attachments.js`
  (bouton `+`/input unique, upload `/api/assets` et `/api/files`, quota 4,
  vision, badges + compteur `N/4`, viewer partagé, payload, disabled/dispose)
  utilisé à la fois par le composeur et par l'éditeur inline ; styles communs
  `.nxa-composer-card`/`.nxa-composer-attachments`/`.nxa-composer-field`/
  `.nxa-composer-attach` (tokens uniquement, `min-height` hôte neutralisé) ;
  l'édition d'un message utilisateur Chat reprend la carte/contrôle du
  composeur (badges au-dessus, bouton `+` centré, retrait texte 40 px, badges
  cliquables + viewer, quota/vision) et permet l'ajout/suppression de pièces
  jointes, tout en conservant largeur 75 %/rail, mention de régénération,
  erreur, `Save & regenerate`/`Cancel`, `Ctrl/Cmd+Entrée`/`Échap` et focus ;
  le paperclip lecture seule de l'éditeur est retiré ; API
  `POST /api/nex_agent/<atelier>/session/edit` : champ `attachments` optionnel
  (absent = conservé PRD-035, fourni dont `[]` = remplace), validation avant
  mutation via `attachment_factory().adapt_all` (max 4, types/PDF, vision),
  métadonnées adaptées persistées, troncature/audit/rollback/échec génération
  inchangés ; tests backend, headless édition migré sur le CSS hôte réel
  (`spaghui_app/web/style.css`) et étendu (carte/alignement, ajout mixte,
  quota, viewer image/document, vision off, payload, erreur avec pièces
  conservées, annulation, étroit/sidebar), non-régression composeur/messages ;
  version pack-local `nexAgent` **0.3.0** (MINOR) ; runtime recopié ; batterie
  complète au vert ; validé IRL le 2027-01-02 (ajustement : outline focus du
  textarea d'édition retiré).
- **`nexAgent` Chat — composeur de pièces jointes unifié (PRD-044, `nexAgent` 0.2.2)** :
  remplacement des deux boutons `+ Add image` / `+ Add text file` et des deux
  inputs séparés par un unique bouton rond `+` (`plus.svg`, `.nxa-composer-attach`)
  et un seul sélecteur `multiple` (`accept` combiné images + textes) ; module
  partagé `web/nex_agent/shared/composer-attachments.js` (`MAX_ATTACHMENTS = 4`,
  `ATTACHMENT_ACCEPT`, `classifyAttachmentFile(s)`) et upload unifié (tri
  automatique image/texte/non supporté, endpoints `/api/assets` et `/api/files`
  inchangés, limite 4, refus explicites des non supportés, vision off : images
  refusées et textes du lot mixte acceptés, ordre conservé) ; carte composeur
  `.nxa-compose-main` avec badges `.nxa-atelier-attachments` au-dessus du champ
  (alignés sur le retrait du texte, rangée et badges image/document uniformes
  30 px, rangée masquée vide, compteur `N/4` conservé), bouton `+` ancré en
  haut à gauche de la carte et centré verticalement sur la rangée de badges
  (`top: calc(var(--nex-space-8) + var(--nex-space-2))` = padding 8 px +
  (30 px − 26 px) / 2, `min-height:0` sur les boutons internes des badges pour
  neutraliser le `button { min-height:32px }` du style hôte), bouton et input
  désactivés au quota 4 (`Maximum 4 attachments reached`), badges cliquables
  `.nxa-attachment-open` ouvrant le visualiseur partagé des messages émis
  (`openAttachmentViewer`/`closeAttachmentViewer` : zoom image, page document,
  navigation précédente/suivante, `Échap`/focus) ; styles scopés Chat via
  tokens, Prompt/Code legacy et rendu des messages PRD-038 inchangés ; tests
  `test_nex_agent_composer_attachments.py` + helper Node et
  `test_nex_agent_chat_composer_attachments.py` + check headless (CSS hôte
  chargé), tests Chat/parité/gabarit migrés ; version pack-local `nexAgent`
  **0.2.2** (PATCH UI) ; runtime recopié ; validé IRL le 2027-01-02.
- **`nexAgent` Chat — dégagement du rail par marge externe et cartes utilisateur plafonnées (PRD-043, `nexAgent` 0.2.1)** :
  suppression des `padding-right:22px` internes de dégagement du rail
  (`.nxa-atelier-messages .nxa-msg` et `.nxa-msg.user.nxa-msg-editing`) ;
  padding standard `8px 10px` rétabli pour le texte et la carte d'édition ;
  décalage externe `.nxa-user-turn { margin-right: var(--nex-layout-rail-offset) }`
  (22 px, 4 px de respiration avant le rail) ; largeur des cartes utilisateur
  (historique + édition) plafonnée à **75 %** ; hauteur des messages
  utilisateur historiques plafonnée à **7 lignes** avec scroll interne auto
  (`overflow-y:auto`, `overscroll-behavior:contain`) ; tests statiques et
  headless migrés (padding 10 px, marge externe, géométrie carte/rail, scroll
  interne) ; version pack-local `nexAgent` **0.2.1** (PATCH UI) ; runtime
  recopié.
- **`nexAgent` — version de travail locale `0.2.0`** : bump **MINOR** (trois
  PRD rétrocompatibles livrés : design tokens/thèmes PRD-039, refactor UI
  `index.js`/ateliers PRD-040, refactor runtime `AgentRuntime`/mixins PRD-041 ;
  PRD-042 i18n cadré avec `msgid` = texte anglais complet, exécution différée) ;
  `VERSION` pack-local, READMEs et tests alignés ; validé définitif IRL le
  2027-01-02.
- **`nexAgent` runtime — décomposition de `AgentRuntime` et purge du code mort (PRD-041)** :
  `nex_agent/runtime.py` réduit de 2 381 à ~140 lignes (façade `AgentRuntime`
  composant des mixins sans changer l'API publique) ; nouveaux modules
  `runtime_support.py`, `sandbox.py`, `session_ops.py`, `turn_runner.py`,
  `prompt_repair.py`, `providers/state.py`, `providers/lifecycle.py`,
  `tools/runner.py` ; `_run_turn` (309 lignes) découpé en étapes nommées
  (`_prepare_turn_context`, `_maybe_threshold_compact`, `_call_provider_step`,
  `_record_step_and_tools`, `_execute_tool_batch`, `_finalize_turn`) et
  `start_turn` en `_prepare_start_turn`/`_build_turn` ; code mort supprimé
  (`runtime._record_step`, `runtime._approval_pending`,
  `routes._request_atelier`, `images.asset_digest`,
  `providers/contracts.extract_message`) ; garde-fou
  `test_nex_agent_runtime_structure.py` ; tests adaptés (patch
  `runtime_support.attachment_factory`, version lue dans
  `providers/state.py`) ; validé en super autonome, IRL finale en attente.
- **`nexAgent` UI — refactoring de l'orchestrateur et mutualisation des ateliers (PRD-040)** :
  `web/nex_agent/index.js` réduit de 2 483 à ~570 lignes (orchestrateur :
  mini-carte, shell, onglets, glue sélection) ; atelier Prompt extrait dans
  `ateliers/prompt.js` et monté via le registre ; socle partagé ajouté :
  `shared/http.js` + `shared/format.js` (helpers HTTP/stats/statuts dédupliqués,
  libellés FR Prompt/Code et EN Chat conservés), `shared/session-turn.js`
  (`createSessionApi(atelier)` pour toutes les routes session/tour/compaction,
  `turnBusy`), `shared/message-view.js` (accordéon thinking, marqueurs de
  compaction, signatures d'historique), `shared/provider-config.js` +
  `shared/modal-controls.js` + `shared/selection-actions.js` +
  `shared/atelier-mounts.js` (config providers/modèles, contrôles modale,
  actions de sélection, montage Code/Chat) ; code mort UI supprimé
  (`unregisterAtelier`, `segmentsSignature`, wrappers/imports inutilisés) ;
  garde-fous : `index.js` ≤ 600 lignes, absence de helpers ré-inlinés, liste
  blanche `shared/`, symboles morts retirés ; tests statiques/headless migrés ;
  validé en super autonome, IRL finale en attente.
- **`nex` — design tokens CSS et extraction des styles du pack (PRD-039)** :
  `custom_packs/nex/web/assets/tokens.css` (source unique de variables
  `--nex-*` par catégories : couleur, typographie, espacement, layout, rayon,
  bordure, élévation/ombres, animation, z-index ; palette sombre par défaut
  + palette claire complète et paritaire via `:root[data-theme="light"]`) ;
  extraction des 7 blocs `<style>` embarqués dans les modules JS (~710 lignes)
  vers `web/assets/nex-ui.css` chargé par `web/shared/styles.js`
  (`ensurePackStyles` idempotent, helpers `readPackTheme`/`setPackTheme`,
  clé `spaghui.nex.theme`) ; migration des 358 couleurs/27 rgb, tailles,
  rayons, ombres, durées, espacements et z-index vers les tokens ; styles
  inline `nex_loader` passés en classes ; `examples/icons.html` branché sur
  `tokens.css` (bascule clair/sombre conservée) ; gates
  `test_nex_design_tokens.py` + `nex_design_tokens_check.mjs` (parité
  dark/light, zéro littéral couleur hors tokens en CSS/JS, zéro
  `<style>`/`style.textContent` dans les JS, refs `var(--nex-*)` résolues,
  catégories et `prefers-reduced-motion` présents) ; tests statiques/headless
  migrés vers les feuilles `.css` ; validé en super autonome, IRL finale en
  attente.
- **Catalogue d’icônes `examples/icons.html` — bibliothèque interactive** :
  grille compacte de cartes centrées 24×24 avec marges généreuses, recherche
  en en-tête (nom, source, node, tags) + filtres Cœur/Pack nex/Legacy et
  node/usage, colonne de détail escamotable en overlay (sans déplacement de
  la grille) affichant l’icône en 24/48/96 px, métadonnées (ID, portée,
  origine, fichier/source, ViewBox, taille initiale, style/trait, legacy, tags),
  nodes/usages et code SVG copiable ; thème **light** complet (variables CSS,
  bascule soleil/lune en en-tête, préférence persistée `spaghui.icons.theme`)
  en plus du thème sombre ; 46 icônes (21 cœur + 25 pack) ; tests
  statiques/headless ajoutés.
- **`nexAgent` — version de travail locale `0.1.0`** : fichier source
  `custom_packs/nex/nex_agent/VERSION` (SemVer, indépendant du `VERSION` racine
  SpaghUI et sans tag git), lecteur/validateur `version.py`, champ additif
  `version` dans `GET /api/nex_agent/providers`, affichage discret `v0.1.0`
  dans l'en-tête de la modale (`◉ nexAgent v0.1.0`) ; conventions de bump
  documentées dans les READMEs ; tests Python + headless.
- **`nexAgent` Chat — affichage des pièces jointes dans les messages (PRD-038)** :
  module partagé `web/nex_agent/shared/message-attachments.js` et icône asset
  `paperclip` ; bouton pièces jointes avec badge circulaire compteur à gauche
  de `Copy`/`Edit` (uniquement si le message a des pièces jointes) ; popover
  portail `position:fixed` ancrée/clampée au viewport listant les pièces
  jointes (vignettes `preview` pour les images avec zoom en visionneuse
  `image` ajusté/taille réelle, placeholder rectangle blanc pour les documents
  avec label/type/taille) ; fermeture clic extérieur/`Échap`/scroll, une seule
  popover, clavier/focus trap/`aria-modal`/focus restitué, responsive ;
  suppression des vignettes/chips inline `.nxa-msg-attachments` dans les
  messages Chat (composer et Prompt/Code legacy inchangés) ; bouton pièces
  jointes aussi dans l'éditeur de message ; amendements IRL : badge 12px
  décalé hors de l'icône, fallback rectangle blanc masqué hors erreur, lecture
  des documents texte dans la même visionneuse (`GET /api/nex_agent/attachment`)
  avec navigation précédente/suivante (boutons `chevron-left`/`chevron-right`,
  compteur, flèches clavier), icône `chevron-right` ajoutée au pack ; second
  passage IRL : badge 14px légèrement chevauchant l'icône, en-tête du
  visualiseur nom à gauche et tous les contrôles `< n/total >` + taille
  réelle/fit + fermer concentrés à droite ; switcher taille réelle/fit en
  icônes `actual-size`/`fit` de largeur fixe 24×24 (sans flirk), toujours
  affiché (actif image, désactivé document/image indisponible, aucun déplacement
  des contrôles) ; tests
  headless/statiques/Python ajoutés ; runtime recopié ; validé IRL utilisateur
  le 2027-01-02 (« Validé ! »).
- **`nexAgent` — actions des messages : copie user/LLM et édition utilisateur
  (PRD-035)** : module partagé `web/nex_agent/shared/message-actions.js`
  (barre `.nxa-msg-actions` discrète sous chaque message, icônes du pack
  PRD-036 + tooltips, user `Copy`+`Edit`, assistant `Copy` uniquement) ;
  copie du contenu brut sur historique, pending user et assistant live avec
  feedback `Copied`/`Copy failed` et notification d'échec ; API générique
  `POST /api/nex_agent/<atelier>/session/edit` (`entry_id` additif sur les
  messages user dérivés, troncature canonique depuis la cible avec suppression
  des messages/compactages postérieurs, conservation des antérieurs, pièces
  jointes et titre, audit `edit_message`, validation préalable sans mutation,
  garde tour actif, message édité conservé en cas d'échec de génération,
  réponse `{session, turn}`) ; édition inline Chat (`Save & regenerate`,
  `Cancel`, `Ctrl/Cmd+Enter`, `Échap`, focus, désactivation pendant
  génération/occupation, erreur conservée sans mutation, pièces jointes en
  lecture seule) ; actions user/assistant harmonisées dans les cartes de
  message, alignées à gauche, bulle user `min-width:160px` ; boutons de
  l'éditeur (`Save & regenerate`/`Cancel`) alignés sur les standards `.nxa-btn`
  du node (aucune surcharge de taille) ; carte en édition avec `padding-right:22px` (24px rail + 6px offset -
  12px padding messages + 4px marge = 22px) pour dégager la zone de
  saisie/boutons du rail de navigation ; tests Node/headless/Python ajoutés ;
  runtime recopié.
- **`nex` — pack d'icônes SVG centralisé dans les assets web (PRD-036)** :
  dossier `custom_packs/nex/web/assets/icons/` (un fichier `name.svg` par
  icône, `viewBox 24×24`, `id="icon-name"`, `currentColor`, dimensions CSS) +
  `icons.css` (classes `.nxi`/`.nxi-<name>` via `mask` et
  `background-color:currentColor`) + helper partagé `web/shared/icons.js`
  (`iconSvg` retournant un `<svg><use href="…/name.svg#icon-name">` inline
  synchrone, `iconEl`, `iconUrl`, `ensureIconStyles`, validation stricte des
  noms). Toutes les icônes inline de `nexAgent`/`nex_loader` (gabarit, Chat,
  barre de sélection, Prompt/Code legacy, boutons loader) sont migrées dans les
  assets ; les glyphes Unicode et disques CSS du rail restent inchangés.
  Catalogue `examples/icons.html` mis à jour, garde-fou statique contre les
  chemins inline et tests Node/headless/HTTP ajoutés ; runtime recopié ;
  validé IRL utilisateur le 2027-01-02 (« Validé pour les icones »).
- **`nexAgent` — navigation verticale de message en message dans le Chat (PRD-034)** :
  rail discret à droite de `.nxa-msgs-wrap` (`.nxa-msg-nav`, 4 boutons carrés
  24×24 : premier/précédent/suivant/dernier, tooltips/aria anglais, opacité
  basse renforcée hover/focus, masqué si <2 ancres/pas de débordement,
  `aria-hidden`, reduced-motion) ; module partagé `web/shared/message-nav.js`
  (collecte ordonnée des ancres `.nxa-user-turn`, index courant, bornes,
  scroll cible, observers/dispose) : les sauts `first/prev/next` vont d'un
  message utilisateur au suivant, les réponses assistant restant sous leur
  question ; tooltips `First/Previous/Next user message` et `Last message`.
  Le sticky auto-scroll PRD-020 est conservé : `first/prev/next` mettent le
  sticky en pause et alignent le message utilisateur en haut (marge 8 px) via
  `autoscroll.scrollToOffset` ; `last` va au bas et réactive le sticky (même
  chemin que `.nxa-jump-bottom`), qui reste fonctionnel pendant le stream.
  Apparence : rail transparent sans bordure ni fond (chevrons haut/bas pour
  premier/dernier, deux disques pour précédent/suivant, point central plus gros
  purement décoratif et `aria-hidden` pour la symétrie, en accent vert discret) ;
  survol limité à un éclaircissement d'icône sans fond/bordure (règle cœur
  `button:hover` neutralisée). Dans Chat, le badge `.nxa-jump-bottom` n'est
  affiché que pendant une génération active (sticky en pause) pour rejoindre et
  suivre le stream ; il reste masqué en navigation d'historique et disparaît
  dès que la réponse est terminée (le rail reprend la navigation) ; Prompt/Code
  conservent le badge historique via `autoscroll.setBadgeEnabled` (activé par
  défaut).
  Tests Node/headless : helpers, rail/géométrie, 4 actions, pause/
  reprise sticky, streaming, conversation courte, non-régression autoscroll ;
  `custom_packs/tests` **482/482**, `spaghui_app/tests` **183/183**,
  `node --check` OK, `check_install --require-cuda` OK, lint brain OK ; runtime
  recopié, validé IRL utilisateur le 2027-01-02 (« Fonctionne très bien,
  validé. »).
- **`nexAgent` — améliorations UI post-PRD-032 (menu providers/modèles et copie utilisateur)** :
  menu de sélection à **hauteur fixe 360 px** indépendante du nombre de
  modèles/providers (colonnes scrollables, ~3 lignes de plus), largeur 560 px
  avec colonne providers fixe 214 px et colonne modèles flexible ; icônes
  devant les en-têtes
  `Providers` et `Modèles` ; icônes discrètes des capacités modèle à droite
  (tools, vision, thinking, local) et deuxième ligne par modèle avec infos
  succinctes disponibles (`ctx 128k`, taille/paramètres/quantisation si fournis,
  état/erreur) ; bouton **Copy** sous chaque message utilisateur du Chat avec
  copie presse-papiers (fallback `execCommand`), feedback `Copied` et
  restauration du libellé. Tests headless/statiques mis à jour ; gates
  `custom_packs/tests` **479/479**, `spaghui_app/tests` **183/183**,
  `node --check` OK.
- **`nexAgent` — barre de sélection provider/modèle/Thinking mutualisée (PRD-032)** :
  suppression du mock sidebar `Providers / Models` et de l'icône footer
  placeholder `Provider / model` ; nouvelle zone `.nxa-tabs-status` à droite
  des onglets avec module réutilisable `selection-bar.js` : badge provider/
  modèle (pastille ronde `active` `#7cc9ba` / `waiting` `#f2c879` / `error`
  `#fca5a5`, label, chevron), badge Thinking séparé dynamique selon les
  capacités du modèle (`Thinking: high|default|n/a` + menu des niveaux
  acceptés), bouton mock `⋮` pour options futures (seed/température/contexte),
  menu dynamique deux colonnes liées providers/modèles (sélection couple ou
  Thinking appliquée à la session PRD-026, fermeture sélection/`Échap`/clic
  dehors, clavier/a11y). Barre `.nxa-config` masquée (`hidden`) pour libérer la
  hauteur tout en conservant les contrôles cachés pour la compatibilité
  Prompt/Code legacy ; footer `Settings` placeholder conservé. Tests
  `custom_packs/tests` **475/475**, `spaghui_app/tests` **183/183**,
  `node --check` OK, `check_install --require-cuda` OK, lint brain OK ; runtime
  recopié. **Validation IRL utilisateur OK le 2027-01-01** (« Validé pour
  moi »), correctifs inclus : sélection optimiste/spinner, menu idempotent,
  statut local/managed accessible, conservation config sur nouvelle discussion,
  restauration config au chargement session, spinner footer avec étapes
  `Starting server…`/`Loading model…`. Gates finales **479/479** +
  **183/183**.
  Correction IRL : sélection optimiste d'un couple local/Thinking — le menu se
  ferme immédiatement, le badge affiche la nouvelle sélection et un spinner
  remplace la pastille pendant l'opération (serveur démarrage/chargement modèle)
  jusqu'à la fin de la mise à jour de session ; restauration de l'ancienne
  sélection en cas d'erreur. Correctif : `selection-bar.update` est idempotent
  (signatures des menus providers/Thinking) — les rafraîchissements périodiques
  de `syncControls` ne reconstruisent plus le menu ouvert, évitant le double
  clic sur un modèle après changement de provider.
- **`nexAgent` — recherche et pagination des sessions du Chat (PRD-033)** :
  `GET /api/nex_agent/<atelier>/sessions` accepte `q`/`limit`/`offset` et
  renvoie une réponse additive `{sessions, total, has_more, limit, offset,
  query}` (sans params = legacy ≤50 ; plafond `MAX_SESSIONS = 50` conservé,
  `limit` borné, erreurs 400) ; recherche serveur insensible casse/accents,
  termes multiples AND sur titre/provider/modèle/aperçu, tri `updated_at`
  desc ; cache mémoire de résumés par fichier `(mtime_ns, size)` invalidé sur
  save/delete/prune (aucun format disque nouveau). UI Chat : barre de recherche
  fixe sous l'en-tête `Sessions` (loupe intégrée en surimpression dans le champ,
  `Search sessions…`, `× Clear search`,
  Échap, masquée sidebar repliée), debounce 200 ms + sequence guard, état
  `No matching sessions.`, session active/brouillon préservés ; pagination par
  30, compteur `Showing X of Y`, bouton `Load more` + sentinelle
  `IntersectionObserver` (scroll préservé, déduplication, recherche paginée),
  suppression ajustant le total (active supprimée → brouillon). Tests :
  `custom_packs/tests` **472/472**, `spaghui_app/tests` **183/183**,
  `node --check` OK, `check_install --require-cuda` OK, lint brain OK ; runtime
  recopié ; validation IRL utilisateur en attente (redémarrage SpaghUI).
  Amendement post-livraison : la loupe et le texte du champ de recherche ne se
  chevauchent plus (barre en layout flex : icône 13 px hors position absolue,
  input `padding:4px 6px`, bouton `×` frère flex) ; assertion géométrique
  ajoutée au test headless de recherche ; 50 sessions fictives locales
  générées dans `data/nex_agent/sessions/chat/` (hors git, sauvegarde dans
  `data/nex_agent/backups/chat-sessions-before-fake-20270101/`) pour tester
  les longues listes IRL.
- **`nexAgent` — section Sessions du Chat, titres et cycle de vie différé
  (PRD-031)** : champ `title` normalisé dans les sessions (sans fallback pour
  les anciennes), route scopée `POST /api/nex_agent/<atelier>/session/rename`
  (refus tour actif, titre vide refusé) et suppression refusée pendant tout
  tour actif. Sidebar Chat : bouton Nouvelle session icône `+` + tooltip dans
  l'en-tête `Sessions`, suppression du bouton Delete global et de la toolbar
  vide, liste aérée deux lignes (titre + date/heure + nombre de messages,
  tooltip provider/modèle), trait de séparation discret entre entrées, session
  active `aria-current`, menu `⋮` (vertical, zone cliquable carrée 24×24)
  Renommer/Supprimer clavier avec modales (confirmation suppression, champ
  renommage) et sélection de remplacement après suppression. Cycle de vie :
  clic Nouvelle session = brouillon local sans session backend ; premier
  message = création via `/session/new` avec titre auto déterministe (60 chars
  max, pas de LLM en v1) puis envoi ; abandon/erreur sans session vide, message
  conservé et `/compact` sans session inertes. États chargement/erreur/indice
  brouillon, focus trap/Échap/restauration, responsive sidebar ouverte/repliée,
  tests statiques + headless Playwright ; gates **461/461** +
  **183/183**, `node --check` OK, `check_install --require-cuda` OK, lint brain
  OK, runtime recopié. Amendement UI post-IRL 2027-01-01 : trait de séparation
  discret entre sessions, ellipse verticale `⋮` avec zone cliquable carrée
  24×24, bouton `+` placé devant le chevron de section (chevrons alignés,
  padding des titres aéré, bouton au bord avant le chevron) ; validation IRL
  utilisateur OK (« C'est bien, ça fonctionne comme attendu »). Dernier
  ajustement IRL : la suppression de la session active affiche désormais un
  **brouillon vierge** au lieu de sélectionner la première session restante.
- **`nexAgent` — outils web du Chat Ollama/Tavily (PRD-030)** : section
  `[web_tools]` dans `data/nex_agent/settings.toml` (validation fail-fast
  isolée des providers LLM), catalogue/secrets via `api_key_env` (jamais dans
  le TOML/sessions/logs/payload), route dédiée `GET /api/nex_agent/web_tools`
  (états `unconfigured/invalid/ready/missing_key/unavailable`, `key_present`
  seulement, aucune sonde réseau). Outils `web_search`/`web_fetch` réservés à
  Chat (capacités `web.search`/`web.fetch` = true ; Prompt/Code inchangés),
  exposés seulement si un fournisseur prêt, sinon dégradation non bloquante
  avec `web_tools`/`web_tool_warning`. Adaptateurs `ollama`
  (`/api/web_search`, `/api/web_fetch`, clé optionnelle) et `tavily`
  (`/search`, `/extract`, clé requise) avec client HTTP stdlib borné
  (redirections refusées, taille max, timeouts, erreurs structurées sans
  secret). Sécurité `web_fetch` : http(s) public uniquement, refus
  identifiants/localhost/privé/loopback/link-local/réservé via résolution DNS
  contrôlée, contenu non fiable borné. UI Chat : icône d'état
  active/inactive dans le footer de la sidebar (`sidebar-extra`), tooltip
  simplifié `search: <provider> · fetch: <provider>`, sidebar animée, bouton
  toggle carré 24×24 et footer ancré en bas sans déplacement de l’icône au
  repli, sections de sidebar génériques avec accordéon « Sessions » et icône
  historique (icône sous le toggle quand la barre est fermée), icônes
  placeholder inactives provider/model et settings dans le footer, toasts non
  bloquants, ligne `tool_call:` existante, transition du repli de sidebar
  harmonisée par FLIP (toggle + icônes footer/section, reduced-motion),
  accordéon exclusif, ouverture animée des sections (fondu/glissement,
  reduced-motion) et section mock « Providers / Models » (champs fictifs
  désactivés) avant « Sessions » dans la sidebar ; message utilisateur
  optimiste affiché immédiatement à l'envoi (avant réponse, dédupliqué à la
  fin du tour, test headless dédié). Tests
  offline (mocks HTTP, serveur local) : `custom_packs/tests` **444/444**,
  `spaghui_app/tests` **183/183**, `node --check` OK,
  `check_install.py --mode cuda --require-cuda` OK, lint brain OK ; runtime
  recopié. Validation IRL 2027-01-01 : Tavily search/fetch OK et Ollama
  search/fetch OK après clé valide (contrats confirmés), Chat validé, clés
  isolées dans `data/nex_agent/.env`.

### Changed

- **`nex` — refactorisation de la structure web du pack (PRD-037)** : le
  dossier `web/shared/` est désormais strictement **pack-level** (`icons.js`,
  `render-source.js`, consommés par `nex_agent` et `nex_loader`) ; les 9
  modules internes partagés entre le shell `nex_agent` et ses ateliers
  (`active-atelier.js`, `autoscroll.js`, `compaction.js`, `context-stats.js`,
  `markdown.js`, `message-nav.js`, `segments.js`, `session-state.js`,
  `thinking.js`) migrent dans `web/nex_agent/shared/` ; `workflow-images.js`
  (spécifique loader) migre dans `web/nex_loader/`. Imports, tests et docs
  mis à jour, garde-fou statique `test_nex_web_structure.py` (liste blanche
  `web/shared/`, imports relatifs résolus, absence de dépendance loader →
  nex_agent) ; refactor pur sans changement de comportement/rendu/API ; runtime
  recopié ; validé IRL utilisateur le 2027-01-02 (« Pas de regression de mon côté.
  Validé. »).
- **`nexAgent` — contrat d'ateliers déclaratif et espace legacy (PRD-029 T01/T02)** :
  capacités explicites exposées dans `/api/nex_agent/providers` (champs
  historiques conservés), nouvel atelier **Chat** en premier (`chat`, `prompt`,
  `code`), routes scopées dérivées du registre, sessions rangées par
  `sessions/<atelier>/`, défaut core/nouveaux nœuds `chat`. Les conversations
  existantes ont été migrées dans `data/nex_agent/legacy/sessions/` (75
  fichiers, JSON intacts) hors du store actif, invisibles du core ; procédure
  de restauration documentée dans `custom_packs/nex/nex_agent/README.md`.
- **`nexAgent` — socle d'ateliers partagé et atelier Chat v1 (PRD-029 T03→T10)** :
  `active_atelier` par défaut `chat` (options Chat/Prompt/Code) ; capacités
  déclaratives par atelier, coquille modale commune (`shell.js`) et registre
  d'ateliers frontend, gabarit d'atelier piloté par capacités avec sidebar
  escamotable/slots, Prompt/Code conservés en façade legacy. Notifications
  pack-level (service + toasts accessibles + repli `window.notice`), pipeline
  de pièces jointes commun (`AttachmentAdapter`/factory/registre) avec texte
  v1 (`.txt/.md/.json/.csv/.yaml/.yml/.xml/.log` ≤ 1 Mo, upload `/api/files`,
  métadonnées additives, contexte/compaction, refus PDF/binaires) et images
  existantes ; PoC outil `poc_echo` dans l'allowlist Chat + dégradation
  `tools=false` non bloquante. Atelier **Chat UI v1** (anglais direct) :
  sidebar sessions/historique, config provider/modèle/thinking possédée par la
  session (PRD-026), composer Envoyer/Arrêter, rendu Markdown/segments/Thinking/
  stats/auto-scroll/compaction, pièces jointes images+texte, notifications,
  ligne tool éphémère. Tests : `custom_packs/tests` **413/413**,
  `spaghui_app/tests` **183/183**, `node --check` OK,
  `check_install.py --mode cuda --require-cuda` OK, lint brain OK ; runtime
  recopié dans `data/custom_nodes/nex/`. Tests IRL navigateur du nouvel atelier
  Chat remis à l'utilisateur (serveur à redémarrer).

### Fixed

- **`nexAgent` Chat — suivi du stream au retour dans un panneau masqué
  (PRD-034)** : `autoscroll.js` ignore désormais la géométrie nulle d'un
  conteneur masqué (`display:none`) au lieu de ramener le scroll à zéro ; au
  retour (changement d'onglet/atelier/modale fermée), le sticky actif se
  resynchronise instantanément sur le bas et le suivi des derniers mots
  streamés reprend sans décalage, tandis qu'un scroll en pause conserve sa
  position et son badge. Testé en headless et en tests unitaires Node.
- **`nexAgent` — survol des lignes de sessions et des en-têtes de sections
  (PRD-031/PRD-033)** : le hover couvre désormais toute la ligne (fond + bordure
  sur `.nxa-session-row:hover`) et tout l'en-tête de section (fond sur
  `.nxa-sidebar-section-header:hover`, incluant `+` et chevron) au lieu du seul
  bouton interne ; le `button:hover` global du cœur (`background:#364458`) est
  neutralisé sur `.nxa-session-open` et `.nxa-sidebar-section-head` ; ajout
  d'un séparateur `border-top` (`#3a4d63`) au-dessus de chaque section suivante ;
  fond des en-têtes de sections aligné sur la sidebar (`#111a24`, hover
  `rgba(255,255,255,.045)`) et en-tête de section active/ouverte distinct
  (`#0d151e`, hover `#16212e`) ; fond des lignes de sessions aligné sur la
  sidebar (`#111a24`, hover `#172230`, sélection `#1b2a3a`, titre actif
  `#f0f6fc`). **Architecture des bordures corrigée** :
  propriétaire unique par frontière — la `border-bottom` du header est retirée,
  le contenu repliable `.nxa-sidebar-section-content` porte le `border-top`
  header/contenu et la `border-top` d'entre-section reste sur les sections ;
  la barre de recherche est déplacée dans ce wrapper repliable (masquage
  structurel, plus de sélecteur CSS sur `.nxa-session-search`) ; bordures
  inter-sections masquées dans la sidebar repliée. Dernière section du
  conteneur : `.nxa-sidebar-section:last-child` porte la `border-bottom`
  (`#2a3849`, masquée sidebar repliée) et le footer conserve son `border-top` ;
  quand une section est ouverte (classe `has-expanded-section` sur le
  conteneur), la dernière section — éventuellement repoussée au-dessus du
  footer — perd sa bordure basse pour éviter tout doublon, et la retrouve
  seulement quand aucune section n'est ouverte (espace libre sous elle) ; tests
  headless avec règle `button:hover` simulée, accordéon section, cas
  section précédente ouverte + dernière repliée poussée en bas, présence de la
  bordure basse quand aucune section n'est ouverte et absence de double
  bordure supérieure repliée ; lignes de sessions sans `border-radius`, hover
  et sélection harmonisés dans le ton ardoise de la sidebar (`#172230` /
  `#1b2a3a`, plus de vert) ; liste sans padding/gap, lignes pleine largeur
  collées verticalement et séparées par un `border-top` 100 % colonne
  (`#233244`). Validation IRL PRD-033 le 2027-01-01 (« Validé »).
- **`nexAgent` — parité visuelle du gabarit et de l'atelier Chat avec les
  ateliers legacy (PRD-029 T11/T12)** : suite au retour IRL (Chat fonctionnel,
  ajout texte/image OK, mais UI trop divergente de Prompt/Code), le gabarit et
  Chat réutilisent désormais la structure et les classes CSS legacy
  (`.nxa-pane-toolbar`, `.nxa-msgs-wrap`/`.nxa-msgs`, `.nxa-compose`/
  `.nxa-compose-main`, `.nxa-input`, `.nxa-attachments`, `.nxa-status`,
  `.nxa-msg`/`.nxa-content-segment`, chips `.nxa-attachment*`, boutons
  `.nxa-add-image`/`.nxa-file-input`) ; sidebar alignée sur le panneau Code
  (`.nxa-code-bar`, `.nxa-code-layout`, `.nxa-project-btn`, `.nxa-empty`) avec
  repli accessible ; liens image `/api/assets/<asset>/image` en historique ;
  styles `.nxa-atelier-*` divergents supprimés ; Prompt/Code et leur CSS
  intacts. Amendement post-capture IRL : la coquille avait introduit
  `.nxa-pane-host` sans CSS de dimensionnement, écrasant la zone messages à
  0 px (Chat et potentiellement Prompt/Code) ; règles `.nxa-pane-host`/
  `.nxa-pane` + `grid-template-rows:minmax(0,1fr)` ajoutées, test de géométrie
  DOM réelle en navigateur headless (`nex_agent_ui_layout_check.mjs`,
  `test_nex_agent_ui_layout.py`, skip si Playwright absent) et tests de parité
  (`test_nex_agent_ui_chat_parity.py`). Gates **419/419** + **183/183**,
  `node --check` OK, `check_install.py --mode cuda --require-cuda` OK, lint
  brain OK ; runtime recopié. Tests IRL visuels remis à l'utilisateur
  (redémarrage SpaghUI).

- **Synchronisation amont SpaghUI 0.1.9 ([`403d780`](commit/403d780))** :
  merge du tag `0.1.9` (`b325c97`, 18 fichiers, +513/−86) sur `main` propre
  après consolidation des travaux locaux (`10df675`, tag de repli
  `pre-upstream-0.1.9`). Apports amont : API additive
  `context.submitWorkflow()` dans `node-extensions.js` (`runWorkflow()`
  conservé pour compatibilité), refonte `run-submission.js` (soumission
  asynchrone, réponse différée sans écraser les params édités après envoi),
  MaskPro/SAM 3.1 Interactive, `spaghui_app/https_client.py` (validation SSL
  native Windows pour Manager/Updates/téléchargements), `VERSION` = `0.1.9`,
  notes `docs/RELEASE_NOTES_0.1.9.md`. Aucun conflit ; pins locaux conservés
  (`requirements.txt` `torch==2.16.0`/`torchvision==0.29.2`, `pyproject.toml`/
  `uv.lock` cu132 inchangés, dépendances amont inchangées). Comparaison
  avant/après : `spaghui_app/tests` **179 → 183** (+ `test_https_client.py`),
  `custom_packs/tests` **383/383** inchangé, `node --check` OK,
  `check_install.py --mode cuda --require-cuda` OK, lint brain 13 notes/0
  erreur ; `workflow/Local/`, `data/nex_agent/settings.toml`,
  `data/model_paths.json` et runtime `data/custom_nodes/nex/` (diff vide)
  intacts. `scripts/test_editor.py` (navigateur) non exécuté : Playwright absent
  du venv, aucune dépendance ajoutée. Push `origin` non effectué.

### Fixed

- **`nexLoader` / `nexAgent` — import de la preview active en pleine résolution** :
  le helper partagé `web/shared/render-source.js` récupère désormais l'original
  du cache `/api/previews/.../image` (index/révision de la frame batch courante)
  pour les nœuds de preview en cache au lieu de la vignette plafonnée à 1000 px
  (fallback blob pour les previews non cachées) ; les dimensions du rendu sont
  conservées dans l'asset importé (`1392×816` et non `1000×586`). Libellés
  précisés : bouton nexAgent « + Ajouter la preview », tooltip nexLoader
  « Charger la preview active du workflow actif » (la preview active peut être
  le dernier rendu ou un rendu/image affiché dans l'éditeur), pièces jointes
  `preview.png`/`preview-<n>.png`, docs du pack et tests mis à jour ; runtime
  `data/custom_nodes/nex` recopié.

- **`nexAgent` — cycle de vie serveur, ressources et UI providers (PRD-028)** :
  état serveur vérifiable (`ProviderRuntime.state`, modèle chargé, identité,
  modèles servis) remplaçant le booléen `ensured` ; `ensure_ready(desired)`
  re-probe, rejette un service étranger/un serveur ne servant pas le modèle
  demandé, relance un processus possédé en crash, attend le modèle cible et
  active réellement la bascule PolyStrata (refus explicite sinon) ; reload
  `settings.toml`/configs Basalt validé puis différé hors tour actif
  (`settings_reload_pending`, jamais de serveur tué mid-tour) ; release Basalt
  par modèle chargé (`/v1/models` -> `/v1/unload` par nom), échecs
  busy/5xx/404 explicites sans busy infini, refus de lancer un provider
  concurrent si la libération échoue ; inventaire mise en cache TTL 30 s par
  provider + route hors boucle événementielle avec `?refresh=1[&provider=id]` ;
  UI libellés/alias/provenance/état/erreurs/warning, blocage explicite des
  modèles indisponibles ou en échec, refresh global et par provider. Tests :
  `test_nex_agent_provider_lifecycle.py`, `test_nex_agent_reload_config.py`,
  `test_nex_agent_resource_release.py`, `test_nex_agent_inventory_cache.py`,
  `test_nex_agent_ui_provider_state.py` ; IRL Basalt v0.12 (mock engine,
  serveur externe/étranger) et non-régression complète (383 + 179 tests) ;
  runtime recopié ; note compatibilité PRD-012 complétée.

- **`nexAgent` — socle providers : inventaire, découverte Basalt v0.12 et
  capacités par modèle (PRD-027)** : l'inventaire Basalt lit désormais les
  configs JSON découvertes sous `<directory>/configs/` (hors `*.totals.json`)
  en plus de `/v1/models`, expose alias/libellé/provenance/état/erreur et un
  mode dégradé marqué (`warning`, `degraded`, `inventory_state`) au lieu d'un
  fallback silencieux ; le lancement managé résout la config du modèle demandé
  (`spec.config` en fallback, `command` prioritaire) ; les capacités par modèle
  v0.12 (`reasoning`, modalités, contexte, statut) et `/props?model=` sont
  exploitées avec fallback v0.11/config ; la validation de session refuse un
  modèle absent d'un inventaire en ligne autoritaire (permissive hors ligne) et
  canonicalise alias/libellé ; `probe_ok` ne traite plus les 4xx/5xx comme
  prêts ; contrats providers morts supprimés sans changement de comportement.
  Tests : `test_nex_agent_inventory_contract.py`,
  `test_nex_agent_provider_capabilities.py`, `test_nex_agent_model_validation.py`
  + fixtures Basalt déterministes ; IRL Basalt v0.12 (mock engine Qwen + config
  Muse découverte, hors ligne dégradé) consignée dans PRD-027/T06 ; runtime
  recopié. Note de compatibilité PRD-012.

- **`nexAgent` — langue des prompts générés (Prompt atelier)** : les
  instructions imposent explicitement l'anglais pour tout prompt généré,
  y compris les profils JSON (`ideogram46_json`, `fibo2_vgl`) et tous leurs
  champs descriptifs/`edit_instruction`, même avec une demande, un
  `source_prompt` ou des instructions en français ; `text_render` et le texte
  visible dans l'image restent dans leur langue d'origine. Règle renforcée dans
  `system/agent.md`, les profils `outputs/*.md`, `tasks/repair.md` et
  `templates/user_instructions.md` ; test ajouté (`test_prompt_language_rules_explicit_for_text_and_json_profiles`).

- **`nexAgent` — détection vision du catalogue OpenCode** : l'adaptateur
  `opencode` lit désormais `modalities.input` (`image/*`) du catalogue console
  quand `capabilities.vision` est absent (format actuel), en plus de l'ancien
  champ `vision` ; la sonde `probe_vision` applique la même règle. Les modèles
  `deepseek-v4.1-flash`, `glm-5.4`, `kimi-k3*`, `hy4*`, etc. exposent donc
  `vision: yes` dans les sélecteurs (16/21 modèles chat-completions sur
  `opencode-go`). Test `test_opencode_catalogue_vision_and_explicit_openai`
  étendu aux deux formats ; runtime recopié.

- **`nexAgent` — propriété des sessions par atelier et configuration persistée
  (PRD-026)** : changer provider/modèle/thinking/profil dans l'éditeur ne
  revient plus aux valeurs de l'ancienne session à la réouverture. Chaque
  atelier possède sa liste de sessions, sa session active (persistée par
  `nodeId + atelier`) et sa configuration ; le nœud ne porte plus que
  `prompt`, `source_prompt`, `instructions` (suppression de `provider`, `model`,
  `thinking`, `prompt_profile`, `session_id`, aucun code legacy). Les sélecteurs
  projettent `state.session` ; sans session ils affichent les défauts providers,
  sinon chaque changement est persisté immédiatement via
  `POST /api/nex_agent/<atelier>/session/config` (validation, record décoré,
  rollback en erreur, verrouillage pendant un tour actif). `/chat` ne transporte
  plus la config (lue dans la session) ; `new_session` valide la config
  initiale ; tours/compaction/HITL/Stop ne réécrivent plus la config ; routes
  legacy non scopées supprimées. Vérifié en IRL navigateur (Prompt et Code :
  changement immédiat, fermeture/réouverture, onglets isolés) ; tests
  `test_nex_agent_session_config.py`, `test_nex_agent_ui_session_ownership.py`
  + helper `session-state`. L'atelier actif (Prompt/Code) appartient au nœud et
  est persisté dans le paramètre workflow `active_atelier`, restauré à la
  réouverture ou au rechargement du workflow.

- **`nexAgent` — JSON structuré invalide bloquant à la validation** : pour les
  profils structurés non stricts (`fibo2_vgl`), un JSON non parsable ou vide
  était accepté (`ok: true` + avertissement non bloquant) et écrit tel quel
  dans le nœud, provoquant `Invalid FIBO JSON at line …` au run du workflow.
  `finalize_prompt` rejette désormais ces cas (`ok: false`, erreur
  `Invalid JSON` / `string_too_short`) et déclenche le reformatage LLM unique
  existant ; les diagnostics de schéma sur un JSON valide restent non
  bloquants. Tests `fibo2_prompt` + `finalize` ajoutés.

- **`nexAgent` Prompt — rendu JSON seulement pour une vraie réponse JSON** :
  avec un profil `ideogram46_json` / `fibo2_vgl`, les réponses
  conversationnelles ne sont plus forcées dans un bloc de code. Le choix
  bloc JSON vs Markdown dépend désormais du **contenu** (`shouldRenderAsJson`
  parse le JSON objet/tableau, garde le bloc pour un JSON incomplet en
  streaming et laisse le Markdown pour le texte, y compris les blocs de code
  JSON imbriqués) ; les profils texte gardent la détection objet/tableau.
  Tests Node `markdown` étendus.

- **`nexAgent` — ouverture fiable des accordéons Thinking pendant un run** :
  le live n'est plus reconstruit (`replaceChildren`) à chaque token ; la
  timeline met à jour les nœuds existants en place (corps Thinking via
  `updateThinkingAccordion`, Markdown dans son conteneur, ligne `tool_call`
  réutilisée/déplacée, stats sur le dernier contenu). L'état ouvert est aussi
  enregistré synchroniquement au clic sur le `summary`, supprimant la course
  avec l'événement `toggle` asynchrone. Ajout de `reconcileSegmentNodes` et
  tests Node associés.

- **`nexAgent` — cartes réponse et confort du Thinking (PRD-019)** : les cartes
  réponse assistant ont désormais une largeur fixe (86 %,
  `box-sizing:border-box`) au lieu de varier avec le contenu ; le conteneur
  `Thinking` gagne du padding (conteneur 3 px, summary 5×9 px, corps 8×10 px).

- **`nexAgent` — mode d'emploi des standards de code SpaghUI** : guide
  `read_guide("standards")` (réutilisation des helpers/constantes du core,
  validation fail-fast, erreurs étroites, budgets pixels/ressources avant
  allocation, UI accessible/nettoyée, checklist pré-code) rendu obligatoire
  avant toute création/édition de code par la constitution Code.

- **`nexAgent` — séparation des réponses assistant entre étapes d'outils** : les
  contenus émis avant/après chaque appel d'outil sont désormais séparés par une
  ligne vide (`\n\n`) côté runtime, au lieu d'être concaténés sans saut de ligne
  (les paragraphes Markdown sont ainsi restitués).

- **`nexAgent` — mémoire conversationnelle et budget d'outils (PRD-017/T09)** :
  la conversation user/assistant n'est plus élaguée par les cartes d'outils
  (caps séparés : 60 messages de conversation, 128 cartes d'outils par session ;
  migration des sessions déjà tronquées impossible) ; le tour Code garde son
  historique complet (`max_history=0`) pour ne plus oublier le début en cours de
  boucle ; chaque résultat d'outil porte
  `[tool budget: used X/64 tool rounds, Y remaining]` et, à 0, un avertissement
  impose une réponse finale avec appel suivant sans outils.

### Added

- **`nexAgent` — récupération des ressources référencées après compaction
  (PRD-025, pilotée par le modèle)** : références typées
  `asset`/`file`/`tool_output` (+ CSV/texte) dans la session/compaction avec
  état actif/compacté ; outil lecture seule `read_resource(ref)` disponible en
  **Prompt** (seul outil) et en **Code** ; fichiers/CSV/artefacts lus avec
  blacklist/bornes/troncature + fichier complet ; image asset demandée par le
  modèle → message de contexte `user` synthétique avec pièce jointe injecté
  pour l'appel suivant sur modèle vision (anti-doublon si déjà actif),
  métadonnées seules sur modèle non-vision ; messages `role=tool` masqués dans
  l'historique Prompt comme Code. Aucun contrôle utilisateur pin/restore.
  Tests ajoutés (`resource_refs`, `read_resource_runtime`,
  `tool_read_resource`, `ui_tool_resources`) ; runtime recopié.

- **`nexAgent` — compaction du contexte façon PI (PRD-024)** : session v2
  canonique `entries` (entrées brutes user/assistant/tool + compactions, plus
  d'élagage destructif par count ; `messages`/`compactions` dérivées, paires
  tool rejouées) ; compaction automatique au seuil réel 90 % avant chaque
  appel provider (y compris entre lots d'outils Code) et manuelle
  `/compact [instructions]` (routes `/api/nex_agent/<atelier>/compact` et
  `/api/nex_agent/compact`) ; `keepRecentTokens` = 20 % de la fenêtre (interne,
  jamais exposé) ; coupe aux frontières user/assistant sans jamais couper un
  résultat d'outil, split de tour fusionné, résumé structuré PI + blocs
  `<read-files>`/`<modified-files>`/`<image-assets>`/`<steps>` cumulés,
  sérialisation linéaire avec résultats d'outils tronqués à 2 000 chars,
  résumé itératif, garde-fous (`error`/`length`/`toolCall`, sortie bornée,
  usage compté) ; récupération overflow une tentative + retry ; audit
  `compaction` + marqueur UI « Contexte compacté : X → Y tokens (≈ −Z %) » ;
  sorties d'outils tronquées avec marqueur + fichier complet sous
  `data/nex_agent/tool_outputs/` ; images référencées dans le résumé et
  placeholder `[image — asset <label>]` + avertissement UI hors-vision (refus
  seulement pour nouvelles pièces jointes). Tests ajoutés
  (`projection`, `compaction`, `compaction_runtime`, `tool_truncation`,
  `ui_compaction`, chats images) ; runtime recopié.

- **`nexAgent` — observabilité du contexte, étape 0 (PRD-023)** : valeurs de
  base centralisées (`nex_agent/context.py` : fenêtre inconnue 32 768, forfait
  image 4 800 chars, `chars/4`) et estimation locale du payload ; capture par
  appel provider (prompt/completion provider + estimation, CoT inclus,
  multi-appels d'outils conservés dans `stats.calls`) ; résolution de la
  capacité via `capabilities.context_window` (provider/modèle) et sondes
  Ollama `/api/show`+`/api/ps`, Basalt `/props`/`/health`, PolyStrata
  `/props`, OpenAI-compat `/v1/models` (repli 32 768 source `default`, cache
  60 s, échec non bloquant, aucun `num_ctx` injecté) ; ligne de stats
  lecture seule Prompt/Code `contexte : X / max (%)` avec marqueurs estimé et
  défaut (`web/shared/context-stats.js`). Aucune régulation, aucune coupe,
  aucune rétro-compatibilité de session. Tests `test_nex_agent_context*`,
  `test_nex_agent_release_switch` et `test_nex_agent_ui_context`/`robustness`
  (46 tests Python + scripts Node), runtime recopié.
- **`nexAgent` — bascule locale, Release et UI robustes (PRD-023 T06/T07,
  incident IRL 2026-12-30)** : libération du modèle local concurrent avant
  chargement (Basalt/PolyStrata déchargés au passage vers Ollama local ou un
  autre managé ; autres modèles Ollama déchargés sauf la cible ; aucun
  déchargement pour un modèle cloud) ; `release(all=True)` annule les tours
  actifs, retente une fois les `busy`, décharge Basalt sans nom imposé et
  classe un serveur injoignable `not loaded` au lieu de `busy` ; UI Prompt :
  polling avec 2 retries puis reset (plus de bouton Stop figé), `stopTurn`
  exploitant la réponse et relançant le polling, `releaseLocal` avec garde en
  vol et purge des erreurs/tours obsolètes, effacement de l'erreur au
  changement de provider/modèle ; arrêt Code robuste. 14 tests ajoutés
  (`test_nex_agent_release_switch.py`, `test_nex_agent_ui_robustness.py`).

- **`nexAgent` — badge HITL permanent et switch de session (PRD-022)** :
  capacité `hitl` déclarée par atelier (`Code` true, `Prompt` false) ; l'atelier
  Code affiche un badge/switch permanent `HITL : strict` ↔ `HITL : auto-session
  active` avec croix `×` en auto-session pour revenir en strict. Route scopée
  `POST /api/nex_agent/<atelier>/session/hitl` (booléen strict, atelier HITL
  requis), persistée et appliquée aux tours actifs, audit `approval_mode` ;
  option d'approbation `session` conservée. Tests runtime/routes/UI.

- **`nexAgent` — auto-scroll intelligent et badge dernier message (PRD-020)** :
  module partagé `web/shared/autoscroll.js` (seuil 28 px, sticky par défaut,
  détection scroll/molette/tactile sans boucle programmatique, préservation de
  la position hors sticky y compris aux reconstructions d'historique). Prompt et
  Code affichent un badge `↓ Rejoindre le dernier message` quand l'utilisateur
  est remonté ; clic ou retour manuel en bas réactive l'auto-scroll et masque le
  badge. Contrôleurs indépendants par atelier, reset à l'ouverture/session/
  nouveau message, nettoyage au dispose ; tests Node + UI statiques.

- **`nexAgent` — segments ordonnés thinking / réponses par étape (PRD-021)** :
  le runtime enregistre une liste `segments` (`reasoning`/`content`) fusionnée
  par étape avec frontière après chaque outil, persistée en option sur le
  message assistant sans changer `content`/`reasoning` agrégés ni les routes.
  L'UI Prompt/Code rend une **carte assistant unique** contenant une timeline
  `.nxa-segments` (un accordéon `Thinking` par segment reasoning, une bulle
  Markdown interne par fragment content), en historique et en live ; les
  anciennes sessions sans `segments` gardent l'affichage agrégé. La ligne
  `tool_call` éphémère reste intercalée via `tool_event.segment_index`, les
  stats et `Copier`/`Utiliser` restent sur le dernier segment content ; tests
  Node `segments` + runtime/session + UI.

- **`nexAgent` — affichage compact du Thinking et des appels d'outils
  (PRD-019)** : les CoT de Prompt et Code deviennent des accordéons repliés
  par défaut sur une ligne (`web/shared/thinking.js`, `nxa-cot`, corps texte
  brut borné 168 px + scroll, état ouvert/fermé conservé pendant le stream) et
  les réponses/cartes d'outils ne sont plus rendues dans le fil Code (données
  conservées dans `tool_events`/sessions/audit). Pendant un tour Code, une
  seule ligne éphémère `tool_call: <nom>` (`.nxa-tool-flash`) remplace l'appel
  suivant avec un fade rapide et disparaît en fin de tour ; un indicateur
  minimal `— erreur` / `— refusé` reste visible sans réafficher les réponses.
  La carte d'approbation HITL et la bottom bar restent inchangées. Tests Node
  `thinking` + `test_nex_agent_tool_flash.py`.

- **`nexAgent` — rendu Markdown incrémental des réponses (PRD-018)** : module
  pack-local vanilla `web/shared/markdown.js` (sans dépendance/lib externe,
  parseur avec buffer de constructions incomplètes + rendu DOM sûr par
  `textContent`, jamais `innerHTML`) intégré aux ateliers Prompt et Code.
  Sous-ensemble v1 : titres, paragraphes/retours, listes ul/ol imbriquées,
  citations, hr, blocs de code ```/~~~, code inline, gras/italique/barré,
  liens/autolinks limités à `http`/`https`/`mailto`, tableaux GFM simples ;
  HTML brut littéral, images en lien, pas de script/iframe. Streaming live
  (`final=false`) avec flush final, historique re-rendu à la demande,
  Copier/Utiliser conservent le Markdown brut. Tests Node du parseur + checks
  UI ; parseur cœur `node-notes.js` non modifié. Les réponses JSON brutes
  (`ideogram46_json`, `fibo2_vgl` ou contenu `{`/`[` hors fence) sont rendues
  en bloc `pre/code.language-json` sans parsing inline ; `prompt_profile` est
  stocké dans les messages assistant.

- **`nexAgent` — ateliers Prompt/Code et outillage fichiers (PRD-017)** : le
  nœud unique `nex_agent` devient une porte d'entrée à onglets complets
  (Prompt conservé à l'identique, Code avec sandbox
  `data/custom_nodes/nex_agent_sandbox/` sans `__init__.py` racine). Chaque
  atelier isole ses sessions (`sessions/code/`, migration legacy → `prompt`),
  ses tours/streaming, son composer et bouton Envoyer/Arrêter, ses outils et
  son audit ; provider/modèle/thinking restent communs en v1. Socle d'outils
  fichiers (`list_directory`, `read_text_file`, `search_files`,
  `write_text_file`, `edit_text_file`) avec boucle tool-calling bornée,
  HITL 3 options sur fichier possédé / 2 options hors fichier possédé (v1 :
  toute écriture demande confirmation, flag d'auto-session stocké et reset à
  chaque session), blacklist lecture par défaut + extension
  `data/nex_agent/tools.toml`, audit de session. Atelier Code :
  `validate_sandbox_node` en sous-processus borné (compile/import/`Node`/
  `WEB_MODULES`/`Routes`/JS) sans chargement dans SpaghUI, routes scopées
  `/api/nex_agent/<atelier>/*` + `approval`/sandbox, viewer sandbox et
  approbations/diff dans l'UI. **Évolution T06** : pack sandbox commun
  `data/custom_nodes/nex_agent_sandbox/` activé une fois (agrégateur dynamique
  des projets, ids `sandbox_*`, panneaux `web/<projet>/`), projets existants
  migrés dans ce pack ; sidebar Code = liste des
  projets + explorateur à plat (retour `←`, chemin + profondeur, contenu
  immédiat) et aperçu fichier hors sidebar ; routes
  `/api/nex_agent/code/projects*`. **T07** : outil `read_guide(topic)`
  (`architecture`, `node-api`, `web-panel`, `routes`, `policies`, `examples`,
  `environment`), guides Markdown dans `nex_agent/guides/`, constitution Code
  (dépendances stdlib + core uniquement, permissions/HITL, pas de Lit) et
  validateur renforcé (préfixe `sandbox_`, kinds whitelist, `WEB_MODULES`,
  export `render`, rejet Lit). **T08** : erreurs outils/validation actionnables
  (`FAILED:`/`Tool error:` + `Hint`/`Example`/`Guide: read_guide(...)`, statut
  `error` propagé dans audit/tool_events/UI). Tests `test_nex_agent_ateliers.py`,
  `test_nex_agent_tools.py`, `test_nex_agent_code_atelier.py`,
  `test_nex_agent_ui_ateliers.py`.

- **Favicon SVG de l'éditeur (PRD-016)** : ajout de `spaghui_app/web/favicon.svg`
  (monogramme **SU** à partir des tracés de `logonode.svg`, S blanc `#fff`, U
  cyan `#69c5da`, fond arrondi `#171d27`), route `/favicon.svg` dans
  l'allowlist des assets de l'éditeur et `<link rel="icon">` dans `index.html`.
  Test HTTP ajouté (`test_http_handler.py`). Validé visuellement le 2026-12-29.

- **`nexLoader` — galerie d'images du workflow (PRD-015)** : bouton-icône SVG
  style image (sans label, tooltip « Voir la galerie d'images ») ouvrant une
  fenêtre modale dans `nex_loader` (pas de nouveau nœud, aucun changement cœur).
  Inventaire client-only `web/shared/workflow-images.js` : **Entrées** =
  images des nœuds Load Image (`source`) et `nex_loader` dédupliquées par hash
  (`demo` une fois, provenance, placeholder) ; **Rendus** = previews en cache
  des nœuds `editor="preview"` de l'onglet actif (`thumbnail?index=-1`, batch
  dernière frame + badge compteur). Clic entrée → `source`/`label` ; clic
  rendu → import pleine résolution vers `POST /api/assets` → `source`/
  `rendu-<nœud>.png` ; source courante surlignée, fermeture, undo ; refresh
  bouton + poll léger, timers/listeners/URLs blob nettoyés au dispose. Grille
  en **un seul conteneur `flex-wrap`** (badges Entrée/Rendu par carte, largeur
  de carte fixe calculée, colonnes recalculées au resize ; corps limité de 2 à
  3 rangées de cartes + gaps avant scroll, cartes alignées en haut) pour
  remplir les rangées. Tests Node du helper + statiques JS ; runtime recopié ;
  validé IRL 2026-12-28.

- **`nexLoader` — charger le dernier rendu du workflow (PRD-014)** : module
  partagé `custom_packs/nex/web/shared/render-source.js` (détection
  `currentRender(context)` PRD-011 + fetch/validation/upload `/api/assets`)
  utilisé par `nexAgent` (sans changement de comportement) et `nexLoader` ;
  boutons-icônes SVG sans label (tooltips/`aria-label`) : « Ouvrir un cluster »
  pour le dernier rendu (désactivé avec tooltip sans rendu, poll 700 ms nettoyé
  au dispose, déduplication « déjà chargé ») et « Upload depuis le navigateur »
  pour le sélecteur natif (clic sur l'aperçu conservé) ;
  import du rendu comme asset et `source`/`label = "rendu.png"` ; réutilisable
  MaskPro/KSampler/MCP. Tests statiques + test Node du module partagé ; runtime
  recopié ; validé IRL 2026-12-28.

- **`nexLoader` — sélecteur de fichier natif navigateur/OS (PRD-013)** : le
  clic sur l'aperçu ouvre un `<input type="file">` caché de l'extension
  (`accept="image/*"`, reset `value` pour rechoisir le même fichier) et importe
  via le chemin `upload()` existant (`POST /api/assets`, `setParams({source,
  label})`) ; plus aucun appel `/api/assets/pick` (Tkinter) depuis `nex_loader`.
  Drag-drop, menu contextuel, MCP, MaskPro et cœur inchangés. Tests statiques
  (`test_nex_loader.py`) ; runtime recopié ; validé IRL 2026-12-28.

- **`nexAgent` — provider Basalt géré (PRD-012)** : nouveau `kind = "basalt"`
  (`lifecycle = "managed"` par défaut) avec déchargement à la demande via
  `POST /v1/unload {"model": NAME}` (serveur conservé actif, VRAM/RAM du moteur
  rendues, rechargement automatique à la requête suivante) et contrat `busy`
  (`409 model_busy` → `busy_servers`, paire conservée ; avant workflow,
  annulation bornée des tours nexAgent actifs puis retry, échec explicite
  `NEX_AGENT_RELEASE_BUSY` si toujours occupé). Cycle de vie du chargeur :
  `directory` + `config` (port déduit de `base_url`, override `command`),
  lancement à la demande si `/health` ne répond pas, réutilisation d'un serveur
  déjà lancé sans le tuer, attente bornée du chargement, logs
  `data/nex_agent/basalt.log`, superviseur parent-watch anti-orphelin, arrêt
  propre au reload settings/à la sortie ; inventaire hors ligne depuis la
  config (`default_model`/`models`). Tests pack sans GPU/réseau
  (`test_nex_agent_basalt.py`) ; runtime recopié ; validé IRL 2026-12-28
  (démarrage à la demande, unload avant image, rechargement auto, arrêt propre
  à la sortie de SpaghUI).

- **`nexAgent` — provider `basalt` (serveur local externe)** : exemple et
  documentation `openai-chat` avec `lifecycle = "external"` (probe `/health`,
  capacités `/props`, `reasoning_effort`/`reasoning_content`, vision, seed,
  température) dans `custom_packs/nex/nex_agent/README.md` et
  `settings.example.toml`. Config locale `data/nex_agent/settings.toml`
  (ignorée) validée avec Basalt v0.11.0 et Qwen4-35B-A3B STQ 4.000 bpw
  (`qwen4-stq4`) : chat, thinking, vision et tool calls testés ; serveur arrêté
  et fichiers temporaires nettoyés.

- **`nexAgent` — bouton « Ajouter le rendu » (PRD-011)** : bouton adjacent à
  « Ajouter une image » sous le champ de saisie, actif quand un résultat image
  du dernier run du workflow actif est présent dans l'éditeur (previews du
  graphe courant, priorité au viewer, fallback viewer ; polling léger modale
  ouverte). Le clic importe le rendu dans `data/assets` et l'ajoute aux pièces
  jointes (`rendu.png`/`rendu-<n>.png`, déduplication, limite 4 et vision
  partagées) comme une image sélectionnée ; aucun backend/cœur modifié.
  Tests statiques/JS ; runtime recopié ; validé IRL 2026-12-27.

- **`nexAgent` — images jointes et capacité vision (PRD-010)** : sélecteur
  d'images dans l'éditeur (bouton « + Ajouter une image » sous le champ de
  saisie, input fichier navigateur/OS PNG/JPEG/WebP ou drag-drop, pas de
  Tkinter), 1 à 4 images par message conservées dans l'historique de session
  (métadonnées d'assets uniquement, jamais de base64), normalisation EXIF sans
  contrainte de ratio (côté max 2048 px, poids max 4 MiB, alpha → PNG sinon
  JPEG), payloads multimodaux OpenAI (`image_url` data URI) et Ollama natif
  (`images` base64), rejeu des images de l'historique. Capacité `vision`
  explicite obligatoire par provider/modèle (config `capabilities.vision`,
  sondes PolyStrata `/props.modalities.vision` et `/health.images`, profil
  `vision` local, Ollama `/api/tags`, OpenCode), badge UI, blocage explicite
  UI/serveur des modèles sans vision (message et historique avec images).
  Tests pack sans réseau/GPU ; runtime à recopier, redémarrage SpaghUI à la
  charge de l'utilisateur. Validé IRL 2026-12-27 (ellipsis des noms de
  vignettes ajouté ; erreur VRAM PolyStrata avec 4 images diagnostiquée côté
  profil, vision GPU → CPU recommandée).

- **`nexAgent` — output FIBO 2.0 / VGL** : ajout du profil `fibo2_vgl`
  (`outputs/fibo2_vgl.md`, `schemas/fibo2_vgl.schema.json`) au manifeste des
  prompts ; schéma JSON permissif (clés canoniques VGL, `text_render` ≤ 128,
  `edit_instruction`/`structured_caption`, `additionalProperties` autorisés)
  et `strict = false` (avertissements non bloquants), testé avec `jsonschema`,
  `finalize_prompt` et le skill `fibo2-prompt/scripts/validate.py` (6 tests
  dédiés). Runtime pack à recopier ; redémarrage SpaghUI à la charge de
  l'utilisateur.

- **`nexAgent` — prompts externalisés, hiérarchie et finalisation (PRD-009,
  tickets T01–T05)** : prompts `.md` (texte libre) externalisés dans
  `custom_packs/nex/nex_agent/prompts/` avec manifeste TOML validé (source de
  vérité UI), socle agent anglais par défaut (réponses directes dans la langue
  de l'utilisateur, prompts en anglais), hiérarchie `socle → instructions
  utilisateur → sortie spécifique → source_prompt (données)`, overrides
  utilisateur `data/nex_agent/prompts/` (contenu par même chemin ou manifeste
  utilisateur fusionné par id), schémas JSON externes validés avec
  `jsonschema` (sans Pydantic), nettoyage **100 % déterministe** et validation
  finale (route `/api/nex_agent/finalize`, `strict` bloquant Ideogram 4.6 /
  non bloquant sinon), reformatage LLM unique conservé en échec strict ;
  boutons **Copier** (réponse brute) et **Utiliser** par réponse assistant
  (alignés à droite), bouton global Valider retiré ; modal de progression
  pendant la préparation (spinner, message Ideogram 4.6/reformatage, chrono).
  Tests pack sans GPU + smoke ; runtime recopié, redémarrage SpaghUI requis.
  Validé IRL 2026-12-27.

- **`nexAgent` — correctif post-PRD-008 : résolution des entrées liées** :
  une erreur de `/api/node-parameters/resolve` (ex. serveur en attente de
  redémarrage) n'est plus avalée ; badge « connecté — résolution impossible »,
  erreur en statut et blocage d'Envoi/Valider tant que la valeur liée n'est pas
  résolue.

- **`nexAgent` — polish éditeur/nœud (PRD-008, terminé, validé IRL
  2026-12-27)** : entrées `source_prompt`
  (« Prompt à améliorer ») et `instructions` (champs persistés + sockets texte
  optionnels, valeur câblée prioritaire), injectées dans le system prompt du
  chat et du reformatage ; bouton unique Envoyer/Arrêter avec icônes SVG ;
  textarea 3 lignes par défaut/min → 10 lignes max puis scroll ; statistiques
  sous chaque message LLM (durée adaptative `s`/`m:ss`/`h:mm:ss`, `E/S x/y
  tokens`, tok/s génération post-TTFT, fallback estimé/`—`, persistées en
  session) ; bloc d'entrées repliable réduit par défaut, badges allégés ;
  textarea auto-extensible 3→10 lignes puis scroll ; doc historique
  (50 sessions / 20 messages). Runtime recopié, 102 tests pack, smoke headless
  OK ; SpaghUI restart + reload page requis.

- **`nexAgent` — PoC de système agentique en custom node (PRD-007, terminé,
  validé IRL 2026-12-27)** : nœud `nex_agent` du pack `nex` (nom
  affiché `nexAgent`) avec chat multi-tour multi-providers sans exécuter le
  workflow global, socle providers pack-local adapté d'AI Studio (MIT,
  stdlib : `settings.toml` validé fail-fast, kinds `openai-chat`,
  `ollama-native`, `polystrata`, `opencode`, capacités/thinking, inventaire des
  modèles éligibles, secrets via env/`.env` dont `~/.config/ai-studio/.env`),
  garde-fous ressources locales/VRAM (exclusivité locale, déchargement Ollama
  `keep_alive: 0`, cycle PolyStrata `managed` avec attente de readiness),
  profils `text` / `ideogram46_json` avec validation stricte déterministe
  (erreurs façon Pydantic) et un reformatage LLM sur échec, bouton **Valider**
  qui stocke le prompt dans le nœud (sortie unique `prompt`, déterministe au
  run ; erreur explicite `NEX_AGENT_EMPTY_PROMPT` si vide ; `text`/
  `messages_json` et l'injection MCP retirés), éditeur ouvert via « Open APP »
  ou automatiquement au run si `prompt` vide + sortie reliée en aval (jamais
  au rendu/ajout/redraw), libération automatique de la mémoire locale
  (déchargement du modèle Ollama utilisé + déchargement doux du modèle
  PolyStrata via `POST /api/models/unload` à la fermeture de l'éditeur et quand
  le WF consomme le prompt ; serveur managé lié à SpaghUI par
  `STRATA_EXIT_WITH_PARENT=1` pour ne pas survivre à l'app ; bouton « Release
  local models » pour tout décharger), migration automatique des sessions
  navigateur antérieures (anciennes sorties `nex_agent.text`/`messages_json`
  réécrites vers `prompt` pour éviter le blocage de restauration), modale web
  « Open APP » et routes `/api/nex_agent/*` ; 95 tests pack sans GPU/réseau,
  IRL chat multi-providers validé (Ollama, opencode-go, PolyStrata). Runtime copié dans
  `data/custom_nodes/nex/` + `data/nex_agent/settings.toml` ; redémarrage
  SpaghUI requis pour charger le code du pack.

- **Matmul FP8 natif dans `nex_ksampler` (PRD-006, terminé, validé IRL
  2026-12-26)** : `Fp8MatmulLinear` remplace le GEMM BF16 par `torch._scaled_mm`
  (quantification d'activation per-tensor, reshape ND, fallback BF16 exact,
  kill-switch `NEX_FP8_MATMUL=0`) pour les checkpoints Krea 2 FP8 scaled
  metadata-only ; micro-bench 3,33× sur une projection réelle, workflow 1024²
  seed 42 : **DiT −54 % / total −43 %**, 1216×1664 **22,03 s vs 45,11 s** (−51 % total),
  PSNR 32,58 dB ; 29 tests pack.

- **Nœud custom `nex_ksampler` (PRD-004, terminé, validé IRL 2026-12-27)** :
  KSampler drop-in du pack `nex`, mêmes ports/champs que le KSampler cœur,
  délègue à `qwen_runtime().sample()` ; support des checkpoints Krea 2
  **FP8 scaled** sans `.comfy_quant` (`krea2_turbo_fp8_scaled.safetensors`) via
  un loader qui synthétise les descripteurs `.comfy_quant` depuis
  `__metadata__._quantization_metadata` (patch borné, fallback délégué au cœur
  pour les autres modèles). Workflow `Local/Krea2/Krea2 Turbo (local)` mis à
  jour ; run GPU borné validé (45 s, Dynamic VRAM OK) ; 13 tests dédiés ;
  validation IRL confirmée (image non bruitée, gains de performance probants
  avec l'optimisation PRD-006 : 22,03 s vs 45,11 s, PSNR 32,58 dB).

- **Pack custom `nex` et nœud `nexLoader` (PRD-003, terminé, validé IRL
  2026-12-26)** : pack local `custom_packs/nex/` (préfixe `nex_`), nœud
  `nex_loader` avec champ texte `source` modifiable via MCP (`"demo"` ou hash
  d'asset du store `data/assets/`), sorties `out`/`out_mask`/`out_width`/`out_height`,
  panneau web (aperçu, nom de fichier seul, dimensions lues en JS, clic pour le
  dialogue Tkinter, glisser-déposer d'image) ; README et 14 tests dédiés.
- **Cadre de travail déterministe du fork** (2026-12-23) : `AGENTS.md`,
  `CONVENTIONS.md`, `GLOSSARY.md`, `STATUS.md`, `BACKLOG.md`, `brain/` (second
  cerveau + skills `documentaliste` et `relecteur`), `docs/` (templates PRD /
  TICKET / ETUDE, arbres `prds/`, `process/`, `etudes/`, `PROCESS.md`), hook
  pré-commit de lint brain, kit générique `.agent-workflow-kit/`.
- **Workflow PR amont propre** : remote `upstream` en lecture seule, worktree
  dédié `/home/franck/Dev/SpaghUI-upstream`, skill `upstream-pr` et outil
  `pr_workflow.py` (`status`, `start`, `check`, `cleanup`) qui interdit les
  fichiers d'organisation et la config locale dans une PR amont.
- **Environnement UV/CUDA 13.2** : `pyproject.toml` + `uv.lock` avec index
  PyTorch cu132 ; `requirements.txt` re-pinné `torch==2.16.0` /
  `torchvision==0.29.2` (aligné sur `scripts/update_dependencies.py`).
- **Modèles partagés ComfyUI** : racine `~/Applications/ComfyUI/models` +
  override `BiRefNet` → `background_removal` via `data/model_paths.json`
  (sans copie de poids), documenté dans le brain.

### Fixed

- **`nexAgent` — statut de chargement dans le bandeau de la modale** : le
  runtime expose la phase du tour (`loading` → `thinking`/`generating`) et le
  bandeau de statut affiche un spinner avec l'action en cours (`Loading
  model…` / `Waiting for response…` / `Thinking…` / `Generating…`) au lieu de
  rester figé sur `Sending…` pendant le chargement lazy du modèle.

- **`nexAgent` — nom des tool calls en streaming OpenAI-compatible** :
  `providers/client.py` émet désormais un événement `tool_call` quand un chunk
  porte le nom de l'outil avec des `arguments` vides (comportement standard
  OpenAI/Basalt) au lieu de le perdre ; `last_tool_calls` reste l'assemblage
  complet. Test de non-régression sans réseau dans
  `custom_packs/tests/test_nex_agent_providers.py`.

### Removed

- **PoC custom node `hello_image_info` supprimé (2026-12-26)** : pack
  `custom_packs/hello_image_info/`, test dédié et copie runtime supprimés
  (valeur de PoC ponctuel uniquement, remplacé par le pack `nex`) ; PRD-002
  passé à `abandonné`. Documentation des custom nodes consolidée :
  `custom_packs/README.md` (index + conventions, packs = petits projets avec
  README dans leur dossier) et renvoi depuis `docs/README.md`.

### Changed

- **Workflows personnels déplacés dans `workflow/Local/` (C-011)** : copies
  fork-local des workflows FIBO2 (`Edit (local)`, `Text to Image (local)`,
  chemins VAE relatifs, `cacheId` retiré) commitées sur `main` ; les fichiers
  amont `workflow/FIBO2/` sont restaurés intacts pour éviter tout conflit à la
  synchro amont.

- **Structure du pack `nex` (2026-12-26)** : un sous-dossier par nœud
  (`custom_packs/nex/nex_loader/` avec `__init__.py` + `README.md`), panneau web
  dans `custom_packs/nex/web/nex_loader/index.js`, `__init__.py` du pack réduit
  à l'agrégateur `NODES`/`WEB_MODULES` ; convention documentée dans
  `custom_packs/README.md`.

- **Synchronisation amont SpaghUI 0.1.8 (2026-12-26)** : fusion de
  `upstream/main` (`aa658f3`, tag `0.1.8`, 85 commits : nœuds ERNIE-Image,
  Kandinsky ImageSR 2.0, guides d'installation/ développement, tests) dans
  `main` local (`263a4ad`) puis push sur `origin/main`. Aucun conflit, aucune
  dépendance modifiée (`requirements.txt` et pins torch `2.16.0+cu132`
  inchangés, pas de `uv sync`). Tag local de sauvegarde
  `pre-upstream-0.1.8`. Gates : `unittest` 168/168, `check_install.py` OK
  (370 nœuds), lint brain 0 erreur.

- **Intégration locale automatique dans `main` (C-010, 2026-12-23)** : chaque
  commit d'une branche de travail du worktree PR est fusionné `--no-ff` dans
  `main` local via `pr_workflow.py sync-main` (sans push) ; PRD-001 intégré par
  merge `2cec99d`. Push/PR/merge amont restent sur accord explicite.
- **Conventions et kit durcis — gate cadrage/validation (2026-12-23)** : C-003
  réécrite (feu vert à périmètre déterminé, cadrage ≠ implémentation, PRD
  `brouillon` → `validé` avant tout ticket/branche/code/commit, mode autonomie
  sur consigne explicite seulement, arrêt dernier ticket + remise de la main,
  merge/push/PR toujours sur accord explicite) ; C-002 élargie ; `AGENTS.md`
  restreint l'autonomie à l'exécution ; templates PRD/TICKET/ETUDE, PROCESS,
  BACKLOG, GLOSSARY, docs et `.agent-workflow-kit/` alignés.

- **UI — PRD-001 (terminé, intégré localement dans `main`, poussé sur `origin`)** :
  labels des sélecteurs de checkpoint alignés sur les champs de nœud (padding
  `0 9px 0 14px`, reset dans les champs exposés de cluster) ; `type="button"`
  explicite sur les boutons statiques ; infobulles cohérentes ; placeholders de
  recherche uniformisés avec `…` (`c21c70b`, `7a9d7ea` ; merge local `2cec99d`).
  Pas de PR amont ouverte (changement minime, décision utilisateur).

- Fichiers d'organisation maintenus sur la branche locale `main` du fork ;
  jamais inclus dans une branche/PR amont.
