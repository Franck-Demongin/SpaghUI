# PRD-032 — `nexAgent` UI : badge provider/modèle et menu deux colonnes

- Référence : PRD-032
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé — validé IRL le 2027-01-01
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : 2027-01-01
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-032/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD révisé validé par l'utilisateur le 2027-01-01
> (Thinking dans son propre badge + menu des niveaux acceptés, menu `⋮` mock en
> fin de ligne pour les options futures, footer sans icône Provider/model,
> couleurs d'état validées, **mode autonome accordé**). Exécution T01→T05, un
> commit par ticket, gates au vert par ticket, arrêt au dernier ticket et remise
> de la main pour validation IRL. Le portage garde `.nxa-config` le temps du
> portage et commence par structure + CSS avant câblage des données.

## 1. Contexte et objectif

La barre de configuration globale `.nxa-config` (Provider / Model / Thinking)
occupe trop de hauteur en haut de l'éditeur et reste partagée par tous les
ateliers alors que la configuration appartient à la session (PRD-026). La
section sidebar `Providers / Models` ajoutée à PRD-029 était un **PoC** (champs
fictifs désactivés) : elle n'a pas vocation à rester.

Décisions utilisateur de révision :

- **supprimer** la section sidebar `Providers / Models` (mock) ;
- **ne pas déplacer** les réglages providers/modèles dans la sidebar : on doit
  voir d'un coup d'œil le couple provider/modèle sélectionné ;
- **utiliser la zone à droite des onglets** pour afficher l'état de l'atelier
  actif et la sélection/affichage des réglages providers/modèles ;
- afficher un **badge provider/modèle** : pastille ronde colorée d'état + nom
  `provider/modèle` sélectionné + chevron final indiquant que le badge est
  cliquable ;
- **badge Thinking séparé** à côté : niveau de thinking visible et modifiable,
  dynamique selon les capacités du modèle, avec menu des niveaux acceptés ;
- **menu d'options mock `⋮`** (trois points verticaux) en fin de ligne,
  emplacement réservé aux options futures (seed, température, contexte, etc.) ;
- **barre de sélection mutualisée** (module réutilisable) destinée aux autres
  ateliers ;
- pastille : **active** (serveur/modèle utilisable), **en attente**
  (démarrage, chargement d'un modèle), **kapout** (erreur réseau, problème de
  config, tout ce qui empêche l'utilisation) ;
- clic sur le badge → **menu dynamique à deux colonnes liées** : providers à
  gauche, modèles du provider sélectionné à droite ; sélection d'un couple
  provider/modèle, `Échap` ou clic en dehors ferment le menu ;
- **portage progressif** : conserver la barre de configuration actuelle tant
  que le nouveau badge/menu n'est pas câblé ; commencer par la structure + CSS
  avant de brancher les données.

Objectif vérifiable : supprimer le mock sidebar, ajouter la structure/CSS du
badge et du menu deux colonnes à droite des onglets, puis câbler les données
(état + projection session PRD-026), puis retirer la barre `.nxa-config` sans
régression Prompt/Code legacy ni perte d'accès aux réglages (Thinking à
trancher, §5).

## 2. Périmètre

### Inclus

1. **Structure + CSS et suppression du mock sidebar (T01)**
   - Supprimer la section sidebar `Providers / Models` et ses styles
     `.nxa-sidebar-mock-*` dans Chat (`chat.js` / `atelier-template.js`), mettre
     à jour les tests sidebar/parité existants ; `Sessions` reste la section
     principale de la sidebar Chat.
   - Coquille modale (`shell.js` + CSS/shell index.js) : introduire une barre
     d'onglets `.nxa-tabs-bar` contenant `.nxa-tabs` (onglets existants,
     `role=tablist`) à gauche et `.nxa-tabs-status` à droite ; créer un module
     **mutualisé** `selection-bar.js` (réutilisable par tous les ateliers)
     avec :
     - `.nxa-provider-badge` (`button`, `aria-haspopup="menu"`,
       `aria-expanded="false"`) avec `.nxa-provider-dot` (pastille ronde
       `data-state="active|waiting|error"`), `.nxa-provider-label`
       (provider/model), `.nxa-provider-chevron` (chevron final) ;
     - `.nxa-thinking-badge` (`button`, `aria-haspopup="menu"`,
       `aria-expanded="false"`) avec label dynamique du niveau courant et
       chevron, état désactivé si le modèle n'expose pas de thinking ;
     - `.nxa-options-menu-btn` mock en fin de ligne (`⋮` vertical, tooltip
       « More options (coming soon) », `aria-disabled`) ;
     - menus masqués (`hidden`, `role="menu"`) : `.nxa-provider-menu` à deux
       colonnes liées providers/modèles + `.nxa-thinking-menu` (niveaux
       acceptés), en-têtes/labels et états vides statiques.
   - CSS complet (badge compact aligné à droite des onglets, pastille
     3 états, chevron, menu deux colonnes, largeurs/hauteurs bornées, scroll
     interne des colonnes, responsive sidebar/fermeture, focus visible,
     `prefers-reduced-motion`), **sans câblage de données** et **sans masquer**
     la barre `.nxa-config` actuelle ni modifier le comportement des ateliers.
   - Tests statiques + headless de géométrie (badge dans la barre d'onglets sans
     casser l'alignement des onglets/panneaux, menu deux colonnes dans la
     modale, non-régression layout/sessions/Prompt/Code) ; `node --check`.
2. **Câblage badge : état + provider/modèle sélectionné (T02)**
   - Brancher le badge provider/modèle sur l'atelier actif et la session
     active (PRD-026) : label `provider/model` (ou défaut payload sans session),
     changement de badge au changement d'onglet/session/config ; ancienne barre
     `.nxa-config` conservée et synchronisée pendant le portage.
   - Brancher le badge **Thinking** : niveau courant visible (`default`/`off`/
     valeurs acceptées), dynamique selon `model.thinking` (valeurs acceptées,
     support, valeur indisponible) ; badge désactivé/`n/a` si le modèle
     n'expose pas de thinking ; mise à jour au changement provider/modèle/
     session.
   - Pastille d'état : dériver `active` / `waiting` / `error` (« kapout ») des
     données réelles (`/api/nex_agent/providers`, état provider/modèle,
     erreurs/config, tour actif) ; couleurs sémantiques proposées
     (`#7cc9ba` actif, `#f2c879` attente, `#fca5a5` erreur) + `aria-label`/
     tooltip explicite sans secret ; priorité erreur > attente > actif
     (mapping exact §5).
   - Menu : ouverture au clic/clavier sur le badge, `Échap`, clic en dehors,
     focus restitué ; chevron orienté/`aria-expanded` ; tests headless/offline
     (changement onglet/session, états actif/attente/erreur, config absente,
     tour actif, non-régression barre legacy).
3. **Menu deux colonnes liées et sélection provider/modèle (T03)**
   - Remplir les colonnes : providers (gauche, état/erreur éventuels, sélection
     courante) ; clic/flèches sur un provider met à jour la colonne modèles à
     droite **sans fermer** le menu ; modèles (droite : libellé/alias/
     provenance/état/erreur, sélection courante) ; sélection d'un modèle =
     choix du couple provider/modèle → applique la config à la session active
     via le flux PRD-026 (Chat et ateliers portés, verrou tour actif, retour
     à la valeur de session en cas d'erreur, sans secret) puis ferme le menu et
     restitue le focus au badge.
   - Menu **Thinking** : niveaux acceptés par le modèle courant (`Server
     default` + `model.thinking.values`, valeur indisponible si hors liste) ;
     sélection → applique `thinking` à la session active via PRD-026, ferme le
     menu et restitue le focus au badge ; badge absent/désactivé si non
     supporté ; ouverture/fermeture clic, `Échap`, clic dehors, clavier.
   - Navigation clavier complète (flèches/Home/End/Entrée/Échap, focus trap
     léger dans le menu), états provider vide/erreur/dégradé, modèle
     indisponible/failed, menu dynamique à deux colonnes liées (pas de modèles
     d'un autre provider), synchronisation avec la barre `.nxa-config` tant
     qu'elle est conservée.
   - Tests statiques + headless (ouverture/fermeture badge-Esc-clic dehors,
     colonne droite liée au provider, sélection couple met à jour la session et
     ferme, verrou tour actif, erreurs/états, clavier/a11y, non-régression
     Prompt/Code).
4. **Bascule : retrait de la barre `.nxa-config`, zones et Thinking (T04)**
   - Masquer/retirer la barre de configuration globale `.nxa-config` (gain de
     hauteur) une fois le badge/menu câblé ; traiter le **Thinking** (point
     ouvert §5 : proposition ligne compacte en pied de colonne droite du menu,
     ou autre emplacement validé) et vérifier la projection de config pour tous
     les ateliers (Chat/Prompt/Code) sans régression legacy (profil Prompt
     reste dans la toolbar legacy).
   - Nettoyage des zones : suppression de l'icône footer placeholder
     `Provider / model` (validée) ; icône `Settings` laissée en l'état
     (placeholder inactif) ; suppression des styles/champs mock restants ;
     barre de sélection mutualisée réutilisable (API module documentée) ;
     menu `⋮` mock conservé ; zones header/onglets/sidebar/panneau cohérentes
     et compactes.
   - Tests headless : hauteur gagnée/alignement onglets-badge, absence de
     `.nxa-config`, Thinking accessible, Prompt/Code non régressés, sidebar
     `Sessions`/web tools/footer intacts.
5. **Documentation, runtime et validation IRL (T05)**
   - README pack/`nex_agent`, `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md`,
     PRD/tickets ; runtime recopié (`custom_packs/nex` → `data/custom_nodes/nex`,
     diff vide hors `__pycache__`) ; gates complètes
     (`custom_packs/tests`, `spaghui_app/tests`, `node --check`,
     `check_install.py --mode cuda --require-cuda`, lint brain) ; recette
     headless/hors navigateur consignée ; validation IRL utilisateur remise
     (redémarrage + reload) ; aucun push.

### Exclus (hors périmètre)

- Modification du backend providers/sessions (PRD-026/027/028) sauf ajout
  strictement nécessaire ; édition de clés/secrets ou de `settings.toml` ;
  nouveaux fournisseurs LLM/web ; déplacement des réglages dans la sidebar
  (écarté par l'utilisateur) ; refonte générale de Prompt/Code legacy ; cœur
  SpaghUI ; push/PR amont.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/web/nex_agent/` (+ tests `custom_packs/tests`) ; JS
  vanilla, zéro dépendance, pas de build ; aucune modification du cœur.
- Portage : **T01 ne câble aucune donnée** et laisse la barre `.nxa-config`
  fonctionnelle ; T02/T03 branchent le badge/menu sans casser le flux legacy ;
  T04 retire la barre seulement après parité vérifiée.
- PRD-026 : la session reste la source de vérité (provider/model/thinking) ;
  projection et verrouillage tour actif ; pas de secret dans le DOM
  (`key_present` seul).
- Structure `.nxa-tabs-bar` : conserver `.nxa-tabs` (`role=tablist`) et les
  tests/selector existants ; le badge est hors du `tablist` (pas un onglet) ;
  focus clavier/`aria-*`, menu `role=menu`, `prefers-reduced-motion`.
- Gates : tests statiques/headless (Playwright skippable si absent),
  `node --check`, gates complètes en fin de PRD.

## 4. Architecture proposée

### 4.1 Zones

```text
.nxa-panel
├─ .nxa-head (titre, Refresh providers, Release local models, Close)
├─ .nxa-config                     ← conservée pendant le portage, retirée en T04
├─ .nxa-tabs-bar
│  ├─ .nxa-tabs[role=tablist]      ← Chat | Prompt | Code
│  └─ .nxa-tabs-status             ← zone droite
│     ├─ button.nxa-provider-badge (pastille + provider/model + chevron)
│     └─ .nxa-provider-menu[role=menu] (2 colonnes : providers | modèles)
└─ .nxa-pane-host
```

- Badge compact sur une ligne, aligné à droite de la barre d'onglets, toujours
  visible (ouverture/fermeture d'onglets, sidebar ouverte/repliée) ; le menu
  s'ouvre sous le badge, colonnes scrollables à hauteur bornée, largeur limitée
  à la modale.
- Footer sidebar Chat : web tools (fonctionnel), `Settings` (placeholder
  conservé), **sans** icône `Provider / model` placeholder (proposition, §5).

### 4.2 Badge et menu

- Pastille `.nxa-provider-dot` : ronde 8–10 px, états `active` (vert/teal
  `#7cc9ba`), `waiting` (ambre `#f2c879`), `error` (rouge `#fca5a5`), avec
  `title`/`aria-label` explicite ; label `provider/model` tronqué proprement ;
  chevron final `▾`/`▴` + `aria-expanded`.
- Menu deux colonnes liées : providers liste gauche (sélection courante,
  état/erreur) ; clic/flèches met à jour la colonne droite (modèles du provider
  sélectionné) sans fermer ; clic/Entrée sur un modèle applique le couple,
  ferme et rend le focus au badge ; `Échap`/clic extérieur ferment et rendent
  le focus ; pas de mélange de modèles entre providers.

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Section sidebar mock `Providers / Models` | tranché (utilisateur) | **Supprimer** le PoC sidebar ; garder provider/modèle visible dans la barre d'onglets. | 2027-01-01 |
| 2 | Emplacement badge/menu | tranché (utilisateur) | Zone **à droite des onglets** ; badge pastille + provider/model + chevron ; menu deux colonnes liées providers/modèles. | 2027-01-01 |
| 3 | Fermeture du menu | tranché (utilisateur) | Sélection d'un couple provider/modèle, `Échap`, clic en dehors. | 2027-01-01 |
| 4 | Portage | tranché (utilisateur) | Conserver la barre `.nxa-config` le temps du portage ; commencer par structure + CSS avant de câbler les données. | 2027-01-01 |
| 5 | Pastille d'état | tranché (utilisateur) | 3 états : `active` (`#7cc9ba`), `waiting` (`#f2c879`, démarrage/chargement), `error`/kapout (`#fca5a5`, réseau/config/modèle/clé inutilisable) ; priorité erreur > attente > actif ; `unverified`/`degraded` → attente, `failed`/erreur/absent → erreur. | 2027-01-01 |
| 6 | Thinking | tranché (utilisateur) | Badge séparé à côté de provider/modèle, niveau visible et modifiable, dynamique selon les capacités du modèle, menu des niveaux acceptés ; désactivé/`n/a` si non supporté. | 2027-01-01 |
| 7 | Options futures | tranché (utilisateur) | Menu mock `⋮` vertical en fin de ligne (seed, température, contexte, etc. plus tard) — placeholder inactif. | 2027-01-01 |
| 8 | Footer `Provider / model` placeholder | tranché (utilisateur) | Supprimer l'icône placeholder `Provider / model` ; conserver `Settings` placeholder inactif. | 2027-01-01 |
| 9 | Portée ateliers / mutualisation | tranché (utilisateur) | Barre de sélection **mutualisée** (`selection-bar.js`) réutilisée par les autres ateliers ; badge/menu reflètent l'atelier actif et sa session (Chat/Prompt/Code). | 2027-01-01 |
| 10 | Validation et mode | tranché (utilisateur) | PRD révisé validé le 2027-01-01 ; implémentation en **mode autonome** T01→T05. | 2027-01-01 |

**Points bloquants avant exécution** : aucun. **Non bloquants** :
libellés/tooltips exacts.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Structure + CSS : mock sidebar supprimé, barre mutualisée badge/menus](tickets/TICKET-01-structure-css-badge-menu.md) | — | validé |
| T02 | [Câblage badge provider/modèle, état et badge Thinking dynamique](tickets/TICKET-02-badge-etat-provider-modele.md) | T01 | validé |
| T03 | [Menus liés providers/modèles + Thinking et sélection session](tickets/TICKET-03-menu-deux-colonnes-selection.md) | T02 | validé |
| T04 | [Bascule : retrait `.nxa-config`, footer et mutualisation](tickets/TICKET-04-retrait-barre-config-zones.md) | T03 | validé |
| T05 | [Docs, tests, runtime et validation IRL](tickets/TICKET-05-docs-tests-irl.md) | T01→T04 | validé |

### Vérification finale du PRD

- [x] PRD révisé validé par l'utilisateur le 2027-01-01 (options Thinking/overflow/footer/couleurs, mode autonome).
- [x] Tous les tickets validés (gate au vert, commit référencé : T01 `4408cdb`,
      T02 `1371b38`, T03 `cf7e9a8`, T04 `6c38519`, T05 commit de clôture).
- [x] Mock sidebar supprimé ; badge pastille + provider/model + chevron à droite
      des onglets ; badge Thinking séparé dynamique + menu ; menu deux colonnes
      liées avec fermeture couple/Échap/clic dehors ; barre `.nxa-config`
      masquée sans régression Prompt/Code ; footer `Provider / model` retiré,
      `Settings` conservé ; mock `⋮` en place.
- [x] Non-régression : `custom_packs/tests` **475/475**, `spaghui_app/tests`
      **183/183**, `node --check` OK, `check_install.py --mode cuda
      --require-cuda` OK, lint brain **13 notes / 0 erreur**.
- [x] Docs/runtime/recette headless consignés ; **validation IRL utilisateur
      OK le 2027-01-01** (« Validé pour moi ») après correctifs statut local,
      brouillon/config session, spinner Chat et étapes démarrage serveur/
      chargement modèle ; push/PR : accord explicite requis (non effectué).

## 7. Validation et clôture

PRD révisé validé le 2027-01-01 (design utilisateur intégré, mode autonome).
**T01→T05 livrés** :

- T01 `4408cdb` : module mutualisé `selection-bar.js` (badges, menus, mock `⋮`),
  `.nxa-tabs-bar`/`.nxa-tabs-status`, suppression mock sidebar et styles.
- T02 `1371b38` : `selectionStatus` + câblage `updateSelectionBar` (paintConfig/
  syncControls), label provider/modèle, pastille, Thinking dynamique.
- T03 `cf7e9a8` : menus liés providers/modèles + Thinking, callbacks vers
  `handleSelectorChange(..., override)`/session PRD-026, fermeture/focus/clavier.
- T04 `6c38519` : `.nxa-config` masquée (`hidden`), icône footer Provider/model
  supprimée, Prompt/Code non régressés, tests.
- T05 : docs, runtime, gates et recette headless.

### Gates (2027-01-01)

- `custom_packs/tests` : **475/475** OK.
- `spaghui_app/tests` : **183/183** OK.
- `node --check` : OK (tous les JS `custom_packs/nex/web`).
- `scripts/check_install.py --mode cuda --require-cuda` : OK.
- Lint brain : 13 notes, 0 erreur.
- Runtime recopié `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`).

### Validation IRL (2027-01-01)

Validation IRL utilisateur **OK** (« Validé pour moi ») : barre `.nxa-config`
masquée, badge provider/modèle (pastille + label + chevron) à droite des
onglets, badge Thinking dynamique + menu, menu deux colonnes liées + Thinking
(sélection appliquée à la session, fermeture couple/`Échap`/clic dehors), mock
`⋮`, footer sans icône Provider/model, Prompt/Code intacts. Correctifs IRL
intégrés et validés : sélection optimiste + spinner pendant la mise à jour
(menu fermé immédiatement), menu idempotent (plus de double clic après
changement de provider), statut local/managed `degraded`/`unverified` =
accessible (orange réservé au chargement réel/pending, rouge = erreur), nouvelle
discussion conserve la sélection utilisateur tandis que le chargement d'une
session restaure ses réglages, spinner footer Chat visible pendant le chargement
avec étapes distinctes `Starting server…` puis `Loading model…`, masqué dès la
génération/à la fin. Gates finales : `custom_packs/tests` **479/479**,
`spaghui_app/tests` **183/183**, `node --check` OK, `check_install --mode cuda
--require-cuda` OK, lint brain 13 notes/0 erreur ; runtime recopié (diff vide).
**Améliorations UI hors PRD validées ensuite** : menu providers/modèles à
hauteur fixe 360 px (~3 lignes de plus), largeur 560 px, colonne providers fixe
214 px et colonne modèles flexible, icônes d'en-têtes Providers/Modèles, icônes
discrètes de capacités (tools/vision/thinking/local), deuxième ligne meta par
modèle (ctx, taille/params/quantisation si disponibles, état/erreur) ; bouton **Copy** sous
chaque message utilisateur du Chat (presse-papiers + fallback + feedback
`Copied`). Push `origin` volontairement différé (accord explicite requis).
