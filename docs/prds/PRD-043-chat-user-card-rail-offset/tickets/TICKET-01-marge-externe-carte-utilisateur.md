# TICKET-01 — Remplacer le padding interne par une marge externe de carte utilisateur et réinitialiser les paddings

- PRD : `PRD-043-chat-user-card-rail-offset`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-043 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Dans l'atelier Chat, supprimer les paddings internes de dégagement du rail
(`22px`), décaler la carte utilisateur par une marge externe à droite
(`--nex-layout-rail-offset`) et rétablir les paddings standards du texte et de
la carte d'édition.

## Périmètre

- `custom_packs/nex/web/assets/nex-ui.css` :
  - supprimer `.nxa-atelier-messages .nxa-msg { padding-right: var(--nex-space-22); }` ;
  - dans `.nxa-msg.user.nxa-msg-editing`, supprimer `padding-right: var(--nex-space-22)` ;
  - ajouter la marge externe sur `.nxa-user-turn` :
    `margin-right: var(--nex-layout-rail-offset);` (couvre historique + édition).
- Tests :
  - `custom_packs/tests/test_nex_agent_ui_chat_parity.py` : migrer l'assertion
    de l'ancienne règle vers la nouvelle (marge externe `.nxa-user-turn`,
    absence de `padding-right:var(--nex-space-22)` sur `.nxa-atelier-messages
    .nxa-msg` et `.nxa-msg.user.nxa-msg-editing`) ;
  - `custom_packs/tests/nex_agent_chat_edit_check.mjs` : remplacer les attentes
    `paddingRight === "22px"` par le padding standard (`10px`) pour message
    utilisateur, assistant et carte en édition ; vérifier désormais la marge
    externe (`marginRight` ≈ 22px sur `.nxa-user-turn`) et le non-chevauchement
    carte/éditeur vs rail (gap ≥ 3px) ;
  - `custom_packs/tests/nex_agent_message_nav_check.mjs` : ajouter le contrôle
    géométrique carte utilisateur à gauche du rail (bord droit < rail.left − 2px) ;
  - conserver `test_nex_design_tokens.py` et les tests d'édition/action/rail au vert.
- Docs/traces : note de supersession de PRD-038 décision 12 dans PRD-043,
  `CHANGELOG.md`, `STATUS.md`, `docs/prds/README.md` ; runtime recopié
  (`custom_packs/nex` → `data/custom_nodes/nex`), diff vide.
- Gates : `custom_packs/tests` complet, `spaghui_app/tests`, `node --check`,
  `scripts/check_install.py --mode cuda --require-cuda`, lint brain ; recette
  IRL Chat (historique, édition, actions, rail, largeur étroite).

Hors périmètre : rail (position/apparence/logique), comportement d'édition,
Prompt/Code legacy, hôte, nouveaux tokens.

## Plan d'attaque

- Contexte / faits observés : `.nxa-atelier-messages .nxa-msg` et
  `.nxa-msg.user.nxa-msg-editing` portent `padding-right:22px` ; token
  `--nex-layout-rail-offset: 22px` existe déjà ; `.nxa-user-turn` enveloppe les
  cartes utilisateur (historique + édition).
- Étapes : modifier `nex-ui.css` (suppression des deux padding-right + marge
  externe), adapter/migrer les tests statiques et headless, vérifier la
  géométrie réelle (carte vs rail) et le padding calculé, documenter, recopier
  le runtime, passer les gates, demander la validation IRL.
- Vérification prévue : test headless qui échoue si le padding interne revient
  ou si la carte chevauche le rail ; assertions `paddingRight === "10px"` et
  marge externe ; suite complète.

## Critères d'acceptation

- [ ] PRD-043 validé par l'utilisateur (date) avant exécution.
- [ ] `nex-ui.css` : plus de `padding-right: var(--nex-space-22)` sur les
      messages/édition Chat ; marge externe `.nxa-user-turn` via token.
- [ ] Géométrie vérifiée (carte utilisateur/éditeur à gauche du rail, gap ≥ 3px ;
      assistant sans chevauchement) ; paddings texte/édition rétablis à `10px`.
- [ ] Tests migrés et gates complètes au vert ; runtime recopié ; docs à jour.
- [ ] Commit atomique `[PRD-043/TICKET-01]`.

## Notes / décisions

- Implémenté le 2027-01-02 : suppression de `.nxa-atelier-messages .nxa-msg { padding-right:... }` et du `padding-right` de `.nxa-msg.user.nxa-msg-editing` ; `.nxa-user-turn { margin-right: var(--nex-layout-rail-offset) }` ; cartes utilisateur `max-width:75%` (édition `width/max-width:75%`) ; hauteur des messages utilisateur historiques plafonnée à 7 lignes + `overflow-y:auto` ; tests statiques/headless migrés avec contrôles padding 10px, marge 22px, largeur 75 %, non-chevauchement rail et scroll interne ; `nexAgent` 0.2.1 ; runtime recopié. Validation IRL Chat OK le 2027-01-02 (« Validé »).
