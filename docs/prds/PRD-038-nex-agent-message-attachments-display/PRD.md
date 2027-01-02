# PRD-038 — `nexAgent` Chat : affichage des pièces jointes dans les messages

- Référence : PRD-038
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-02
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : AAAA-MM-JJ
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-038/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD `brouillon` avec tickets `à faire` ; l'agent
> s'arrête après le cadrage et attend la validation explicite de l'utilisateur
> avant toute branche, tout code et tout commit de ticket.

## 1. Contexte et objectif

Dans Chat, les pièces jointes d'un message sont actuellement rendues **en ligne
dans la bulle** par `messageAttachments()` (`.nxa-msg-attachments`) : vignettes
d'images cliquables et chips de fichiers texte, sous le texte du message
(`chat.js`). Cela encombre les cartes, surtout avec plusieurs pièces jointes,
et se mélange au contenu du message.

L'utilisateur demande une présentation compacte et homogène : une **icône
« pièces jointes »** dans la barre d'actions du message (à gauche de `Copy` et
`Edit`), avec un **petit badge circulaire coloré** indiquant le nombre de
pièces jointes ; un **pop-up** liste les pièces jointes, avec **vignettes
d'images et zoom** pour les regarder confortablement sans ouvrir de fichier, et
un **placeholder « rectangle blanc »** pour les documents (les vignettes par
type de fichier viendront plus tard).

Objectif unique : **remplacer l'affichage inline des pièces jointes dans les
messages Chat par une icône/badge + popover de liste, avec zoom image et
placeholder document, sans changer la composition ni le stockage des pièces
jointes.**

## 2. Périmètre

### Inclus

1. **Icône, badge et popover des pièces jointes (T01)**
   - Module partagé générique `web/nex_agent/shared/message-attachments.js`
     (réutilisable par tous les ateliers) + intégration dans
     `message-actions.js` / Chat : bouton icône `paperclip` (nouvel asset
     `web/assets/icons/paperclip.svg` + `.nxi-paperclip` dans `icons.css` +
     catalogue) placé **à gauche** des actions `Copy`/`Edit` dans
     `.nxa-msg-actions`, uniquement si le message possède au moins une pièce
     jointe.
   - **Badge** : petit disque circulaire coloré (accent du thème
     `var(--accent,#84efd5)`, texte sombre) en surimpression du coin du bouton,
     affichant le nombre de pièces jointes (1 à 4).
   - **Popover** : liste des pièces jointes du message, ancrée au bouton
     (portail `position:fixed` hors du scroller pour ne pas être rognée),
     clampée dans le viewport et sans recouvrir la barre de navigation ;
     ouverture/fermeture au clic, une seule popover ouverte à la fois, fermeture
     au clic extérieur / `Échap`, accessible (`aria-expanded`,
     `aria-controls`, `role="dialog"`/liste, focus).
   - **Contenu de la liste** :
     - **images** (`asset`) : vignette `GET /api/assets/<asset>/preview`
       (miniature encadrée) + nom/label ;
     - **documents** (fichiers texte : `store_key`, `label`, `kind="text"`) :
       **placeholder rectangle blanc** (rectangle blanc simple, dimensions
       vignette standard) + nom/label + métadonnées utiles si disponibles
       (type/taille) ; aucune action d'ouverture/téléchargement en v1 ;
     - état vide impossible (popover seulement si ≥ 1 pièce jointe), erreur de
       vignette image remplacée par le placeholder/document.
   - **Remplacement dans les messages** : suppression de l'affichage inline
     `.nxa-msg-attachments` dans les bulles/cartes Chat (historique user et
     assistant, message user en attente, vue d'édition) ; les pièces jointes ne
     sont plus affichées qu'en icône/badge + popover ; les chips du **composer**
     (avant envoi) et Prompt/Code legacy restent inchangés.
   - **Édition** : en mode édition, l'icône/badge pièces jointes (même popover)
     reste accessible à gauche des boutons `Cancel`/`Save & regenerate` (les
     pièces jointes restent en lecture seule, PRD-035).
   - Tests headless/statiques : bouton présent/absent selon pièces jointes,
     badge/count, ordre gauche de Copy/Edit, popover ouverte/fermée, liste
     images/documents, placeholder blanc, suppression des vignettes inline,
     popover non rognée/positionnée, non-régression actions/copie/édition/rail.

2. **Zoom images et accessibilité (T02)**
   - Clic (ou Entrée/Espace) sur une vignette image de la popover : ouvre une
     **visionneuse agrandie** (overlay modal/lightbox) affichant l'image en
     grand via `GET /api/assets/<asset>/image` (fit viewport, max ~90vw/85vh),
     nom de fichier, bouton fermer ; clic sur l'image ou bouton dédié pour
     basculer zoom ajusté / taille réelle (scroll si nécessaire) ;
     `Échap`/clic fond ferment la visionneuse et restituent le focus sur la
     vignette/popover ; « sans ouvrir » = aucun nouvel onglet ni téléchargement.
   - Accessibilité clavier complète : focus initial popover, navigation
     Tab/Échap, `aria-label`/tooltips anglais (`Show attachments`,
     `Show attachments (N)`), `aria-expanded`, titres/labels des items,
     visionneuse `role="dialog"` `aria-modal="true"` focus trap/Échap, focus
     restitué ; `prefers-reduced-motion`.
   - Responsive/étroit : popover et visionneuse restent dans le viewport, ne
     masquent ni composer ni rail ; sidebar ouverte/repliée ; tests headless
     géométrie/overflow/clavier + non-régression complète.

3. **Documentation, runtime, gates et validation IRL (T03)**
   - Docs README pack/`nex_agent` (icône/badge, popover, visionneuse, formats,
     limites documents v1), `web/assets/icons/README.md`/catalogue si nouvelle
     icône, `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`, PRD/tickets ;
     runtime recopié (`custom_packs/nex/` → `data/custom_nodes/nex/`, diff vide
     hors `__pycache__`).
   - Gates complètes : `custom_packs/tests`, `spaghui_app/tests`,
     `node --check`, `scripts/check_install.py --mode cuda --require-cuda`,
     lint brain ; recette headless consignée ; validation IRL utilisateur ;
     aucun push.

### Exclus (hors périmètre)

- Modifications backend/session/stockage des pièces jointes : on consomme les
  métadonnées existantes (`asset`, `label`, `kind`, `store_key`, `mime`,
  `size`) et les endpoints cœur `/api/assets/<asset>/preview|image` ; pas de
  nouvelle route ni de nouvel adapter de fichier.
- Vignettes spécifiques par type de document (PDF, Markdown, CSV, etc.) :
  placeholder rectangle blanc en v1 (backlog).
- Ouverture/téléchargement/édition des documents, aperçu texte dans la popover,
  édition/ajout/suppression de pièces jointes sur un message existant (v2),
  téléchargement ou copie de fichier.
- Affichage des pièces jointes dans Prompt/Code legacy ; composer (chips avant
  envoi) inchangé ; navigateur de médias/visionneuse d'assets du cœur.
- Cœur SpaghUI, dépendances, build, push/PR amont.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/` + `custom_packs/tests` ; JS vanilla sans build,
  Python stdlib-only, aucune modification cœur ; assets icône via PRD-036.
- Module shared interne `web/nex_agent/shared/message-attachments.js` +
  extension additive de `message-actions.js` (option `attachments`), afin de
  rester générique aux ateliers ; aucun chemin inline d'icône.
- Popover en portail `document.body` (`position:fixed`) avec position calculée
  depuis le bouton et clamp viewport ; nettoyage listeners/observers au
  dispose/fermeture ; ne pas casser le rail PRD-034 ni le sticky/autoscroll.
- Métadonnées images : `asset` (URL preview/image encodée) ; documents :
  `store_key`/`label` (placeholder blanc, pas de lecture fichier côté client).
  Les pièces jointes restent conservées à l'édition (PRD-035) et lors du
  rendu des messages en attente/historique.
- English-first pour les nouveaux libellés ; accessibilité clavier/focus/
  `aria-*` ; `prefers-reduced-motion` ; tests headless Playwright skippables
  si absent (`NODE_PATH=$(npm root -g)`), harnais simulant les règles cœur
  (dont `button:hover`) quand nécessaire.
- Gates de référence : `custom_packs/tests` (504 actuellement),
  `spaghui_app/tests` (183), `node --check` tous JS,
  `check_install.py --mode cuda --require-cuda`, lint brain 13 notes/0 erreur.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Vignettes par type de document (PDF, Markdown, CSV, etc.) | différé | Placeholder rectangle blanc en v1 ; adapter par type plus tard. |
| Aperçu texte / téléchargement des documents | différé | Pas de route cœur de lecture fichier ; hors affichage v1. |
| Édition des pièces jointes d'un message (ajout/suppression) | différé | Suite PRD-035 v2. |
| Zoom avancé (pincement, molette, pan) | différé | Fit + taille réelle suffisent en v1 ; à réévaluer IRL. |
| Affichage pièces jointes dans Prompt/Code legacy | différé | Module partagé prêt pour câblage ultérieur. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre | proposé (à valider) | Affichage des pièces jointes dans les messages Chat en v1 (user/assistant/pending/édition) ; module partagé réutilisable ; composer et Prompt/Code legacy inchangés. | 2027-01-02 |
| 2 | Emplacement/icône | proposé (à valider) | Nouvelle icône `paperclip` dans le pack PRD-036, bouton dans `.nxa-msg-actions` à gauche de `Copy`/`Edit`, uniquement si le message a des pièces jointes ; badge circulaire accent affichant le nombre. | 2027-01-02 |
| 3 | Popover | proposé (à valider) | Portail fixed ancré au bouton, une seule ouverte, fermeture clic extérieur/Échap, liste des pièces jointes (image = vignette `preview`, document = rectangle blanc + label), popover non rognée par le scroller. | 2027-01-02 |
| 4 | Zoom images | proposé (à valider) | Clic vignette → visionneuse agrandie `image` (fit viewport, toggle taille réelle/zoom, fermeture Échap/fond/bouton, focus restitué), sans nouvel onglet ni téléchargement. | 2027-01-02 |
| 5 | Documents | proposé (à valider) | Placeholder rectangle blanc + nom/label (+ type/taille si dispo), aucune action d'ouverture en v1 ; vignettes par type en backlog. | 2027-01-02 |
| 6 | Affichage inline | proposé (à valider) | Suppression des vignettes/chips inline `.nxa-msg-attachments` dans les messages Chat ; chips du composer conservées ; édition : icône/badge accessible dans les actions de l'éditeur. | 2027-01-02 |
| 7 | Mode d'exécution | tranché (utilisateur) | Mode autonome accordé ; exécution T01→T03 livrée, arrêt au dernier ticket pour validation IRL. | 2027-01-02 |
| 9 | Amendements IRL (badge lisible, header viewer) | tranché (utilisateur) | Badge 14px (`top:-3px; right:-4px`, ring sombre) lisible et légèrement chevauchant l'icône ; en-tête du visualiseur : nom de la pièce jointe à gauche, contrôles `< n/total >` + taille réelle/fit + fermer concentrés à droite. | 2027-01-02 |
| 10 | Switcher taille réelle/fit en icônes | tranché (utilisateur) | Bouton icône 24×24 à largeur fixe (aucun flirk) avec assets `actual-size`/`fit` et tooltips/aria `Actual size`/`Fit image`, au lieu d'un libellé texte. | 2027-01-02 |
| 11 | Switcher et documents | tranché (utilisateur) | Le switcher taille réelle/fit reste **toujours affiché à position/largeur fixes** (aucun déplacement des flèches/compteur/fermer) ; il est actif pour les images et **inactif (`disabled`)** pour les documents ou une image indisponible, avec tooltip explicite. | 2027-01-02 |
| 12 | Dégagement du rail hors édition | tranché (utilisateur) | Tous les messages Chat hors édition réservent `padding-right:22px` sur leur contenu (même calcul que l'édition : 24px rail + 6px offset - 12px padding messages + 4px marge), sans modifier la carte ; le mode édition conserve le même dégagement. *(Remplacé par PRD-043 : marge externe de la carte utilisateur, paddings internes réinitialisés.)* | 2027-01-02 |
| 8 | Amendements IRL (badge, fallback, docs/navigation) | tranché (utilisateur) | Badge compteur réduit/décalé hors de l'icône ; placeholder rectangle blanc de fallback masqué hors erreur ; documents texte affichés dans la même visionneuse via `GET /api/nex_agent/attachment?store_key=…` (lecture validée, pas de PDF/binaire) avec navigation pièce jointe précédente/suivante (boutons `chevron-left`/`chevron-right`, compteur `n / total`, flèches ←/→, focus restitué). | 2027-01-02 |

**Points bloquants avant exécution** : validation explicite du cadrage.
**Non bloquants** : couleur exacte du badge (accent par défaut proposé),
libellé tooltip exact, taille des vignettes.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Icône, badge, popover des pièces jointes et suppression inline](tickets/TICKET-01-icone-popover-attachments.md) | — | validé (`762abec`) |
| T02 | [Zoom images, accessibilité, responsive et tests](tickets/TICKET-02-zoom-a11y-responsive.md) | T01 | validé (`4bb088f`) |
| T03 | [Docs, runtime, gates et validation IRL](tickets/TICKET-03-docs-tests-irl.md) | T01, T02 | validé (commit T03) |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [x] Tous les tickets validés (T01 `762abec`, T02 `4bb088f`, T03 commit docs/runtime).
- [x] Icône/badge + popover opérationnels, vignettes inline retirées des
      messages, images zoomables, documents en placeholder blanc.
- [x] Accessibilité/clavier/responsive et non-régression actions/copie/édition/
      rail/autoscroll/composer.
- [x] Gates complètes au vert : `custom_packs/tests` **506/506**,
      `spaghui_app/tests` **183/183**, `node --check`, `check_install.py --mode
      cuda --require-cuda`, lint brain 13 notes/0 erreur.
- [ ] Docs/`STATUS.md`/`CHANGELOG.md`/catalogue/runtime à jour ; validation IRL
      utilisateur en attente ; push/PR : accord explicite requis (non effectué).

## 7. Validation et clôture

Implémentation livrée le 2027-01-02 en mode autonome (T01→T03) : asset
`paperclip`, `web/nex_agent/shared/message-attachments.js` (bouton/badge,
popover portail, liste images/documents, fallback, visionneuse zoom),
extension `message-actions.js`, intégration Chat (remplacement des vignettes
inline, éditeur), catalogue/assets, docs, tests Node/headless/Python
(**506/506**), gates cœur **183/183**, `node --check`, `check_install --mode
cuda --require-cuda`, lint brain 13/0 ; runtime recopié.

### Validation IRL (2027-01-02)

Validation IRL utilisateur **OK** (« Validé ! ») après la série d'amendements :
badge 14px décalé et lisible, fallback rectangle blanc masqué hors erreur,
documents texte dans la visionneuse (`GET /api/nex_agent/attachment`) avec
navigation précédente/suivante (`chevron-left`/`chevron-right`, compteur,
flèches clavier), en-tête nom à gauche et contrôles à droite, switcher
taille réelle/fit en icônes 24×24 fixes actif/inactif sans déplacement,
`padding-right:22px` de dégagement du rail hors édition. Commits : T01
`762abec`, T02 `4bb088f`, T03 `dee9a39`, amendements `81b97db`, `b12e442`,
`3545544`, `38d47da`, `58cd29c`, `9d4d5a3`. Gates finales : `custom_packs/tests`
**509/509**, `spaghui_app/tests` **183/183**, `node --check` OK,
`check_install --mode cuda --require-cuda` OK, lint brain 13 notes/0 erreur ;
runtime recopié. Push `origin` volontairement différé (accord explicite
requis).
