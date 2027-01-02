# PRD-043 — `nexAgent` Chat : dégagement du rail par décalage de la carte utilisateur

- Référence : PRD-043
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : brouillon
- Date d'ouverture : 2027-01-02
- Validé par l'utilisateur le : AAAA-MM-JJ
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-043/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

Micro-ajustement UI de la nouvelle structure d'atelier (Chat actuellement),
après usage réel : le dégagement du rail de navigation verticale par padding
**interne** aux cartes de message n'est pas satisfaisant.

Faits observés (2027-01-02 / code actuel) :

- Le rail vertical `.nxa-msg-nav` est positionné à droite dans `.nxa-msgs-wrap`
  (`right: 6px`, boutons 24×24, largeur occupée 24 px, `z-index: 3`).
- Depuis PRD-038 (décision 12), le dégagement est fait **à l'intérieur** des
  cartes :
  - `web/assets/nex-ui.css` : `.nxa-atelier-messages .nxa-msg { padding-right:
    var(--nex-space-22); }` — s'applique à **tous** les messages Chat
    (utilisateur et assistant), ce qui décale le texte et rétrécit le contenu
    interne ;
  - `web/assets/nex-ui.css` : `.nxa-msg.user.nxa-msg-editing { …
    padding-right: var(--nex-space-22); }` — même dégagement sur la carte
    d'édition.
- La carte utilisateur est alignée à droite par `.nxa-user-turn { display:grid;
  justify-items:end; … }` / `.nxa-user-turn .nxa-msg.user { justify-self:end; }` ;
  le calcul d'origine était : 24 px rail + 6 px offset − 12 px padding
  messages + 4 px marge = **22 px**.
- Un token existe déjà pour cet offset mais n'est pas utilisé :
  `--nex-layout-rail-offset: 22px` dans `web/assets/tokens.css`.
- Tests concernés à adapter : `custom_packs/tests/test_nex_agent_ui_chat_parity.py`
  (assertion de l'ancienne règle), `custom_packs/tests/nex_agent_chat_edit_check.mjs`
  (assertions `paddingRight === "22px"` pour messages normaux, assistant et
  éditeur), plus un contrôle de géométrie à ajouter dans les checks headless
  rail/édition.

**Objectif unique** : remplacer le padding interne de dégagement par un
**décalage externe de la carte utilisateur** (marge à droite pour libérer la
bande du rail) et **réinitialiser les paddings internes** du texte et de la
carte d'édition (retour au padding standard `.nxa-msg`), sans toucher au rail
ni au comportement.

## 2. Périmètre

### Inclus

1. **Suppression des paddings internes de dégagement** :
   - retirer `.nxa-atelier-messages .nxa-msg { padding-right: var(--nex-space-22); }`
     (les messages utilisateur **et** assistant Chat retrouvent le padding
     standard `.nxa-msg` : `8px 10px`) ;
   - retirer `padding-right: var(--nex-space-22)` de
     `.nxa-msg.user.nxa-msg-editing` (l'éditeur retrouve le padding standard de
     la carte ; le textarea `.nxa-msg-edit-input` conserve son propre padding
     `6px 8px`).
2. **Décalage externe de la carte utilisateur** :
   - appliquer la marge externe sur le conteneur de tour utilisateur
     `.nxa-user-turn` (couvre la carte historique **et** la carte en édition,
     qui vivent toutes deux dans `.nxa-user-turn`) :
     `margin-right: var(--nex-layout-rail-offset);` (22 px, token existant) ;
   - vérifier la géométrie : bord droit de la carte utilisateur ≤ bord gauche
     du rail − 4 px (avec `--nex-layout-rail-offset: 22px`, le calcul
     `wrap.right − 12 (padding msgs) − 22 = wrap.right − 34` vs rail
     `wrap.right − 6 − 24 = wrap.right − 30` donne 4 px de marge) ;
   - les cartes assistant ne sont pas décalées (largeur 86 % les tient
     naturellement à l'écart du rail dans la largeur nominale ; à vérifier en
     headless).
3. **Tests et garde-fous** :
   - migrer `test_nex_agent_ui_chat_parity.py` (ne plus asserter l'ancienne
     règle de padding interne ; asserter la nouvelle marge externe et absence
     de `padding-right:22px`) ;
   - adapter `nex_agent_chat_edit_check.mjs` : padding droit calculé normal
     (`10px`) pour message utilisateur, assistant et carte d'édition ; ajouter
     un contrôle de non-chevauchement carte/éditeur vs rail (gap ≥ ~3–4 px) ;
   - ajouter/compléter le check headless de navigation
     (`nex_agent_message_nav_check.mjs`) : la carte utilisateur reste à gauche
     du rail avec le décalage externe ;
   - conserver les gates `test_nex_design_tokens.py` (aucun littéral, token
     utilisé) et la suite complète au vert.
4. **Documentation, runtime, gates, validation IRL** : noter la supersession de
   PRD-038 décision 12 (PRD-043), `CHANGELOG.md`, `STATUS.md`,
   `docs/prds/README.md`, runtime recopié, gates complètes, recette visuelle
   Chat (historique, édition, actions, rail, responsive étroit).

### Exclus (hors périmètre)

- Modification du rail lui-même (position `right:6px`, 24 px, apparence,
  opacité, logique de masquage/navigation) ou du comportement d'édition,
  d'actions, de pièces jointes ou d'autoscroll.
- Changement du padding standard `.nxa-msg` (`8px 10px`) ni du textarea
  d'édition (`6px 8px`).
- Prompt/Code legacy (panes hors `.nxa-atelier-messages`) et hôte SpaghUI.
- Nouveaux tokens ou changement de valeur de `--nex-layout-rail-offset`.

## 3. Contraintes techniques

- CSS pack uniquement (`custom_packs/nex/web/assets/nex-ui.css`), via tokens
  `--nex-*` (pas de littéral).
- Aucun changement de DOM/JS attendu pour le Chat (le wrappeur
  `.nxa-user-turn` existe déjà pour l'historique et l'édition) ; si un edge case
  (message utilisateur hors wrapper) apparaît, le traiter sans changer la
  structure globale.
- Les tests headless calculent des géométries réelles dans Firefox : prévoir
  une tolérance ~1 px et vérifier aussi la largeur 86 % des cartes assistant.
- Gates de référence : `custom_packs/tests` 530+, `spaghui_app/tests` 183,
  `node --check`, `check_install.py --mode cuda --require-cuda`, lint brain.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Réduire `--nex-layout-rail-offset` à 18px (collé au rail) | différé | 22px conserve 4px de respiration ; à ajuster visuellement pendant l'IRL. |
| Appliquer un décalage identique aux cartes assistant | différé | Non nécessaire sauf régression visuelle constatée en étroit. |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Sens du décalage | ouvert | **Proposition** : marge **externe à droite** sur `.nxa-user-turn` (`margin-right: var(--nex-layout-rail-offset)`), qui décale la carte vers l'intérieur/gauche pour libérer le rail à droite. Interprétation à confirmer (formulation « carte décalée à droite ») — si tu visais un déplacement vers la droite du viewport, préciser la cible. | 2027-01-02 |
| 2 | Valeur de l'offset | ouvert | **Proposition** : réutiliser `--nex-layout-rail-offset: 22px` (token existant, calcul = 24 rail + 6 offset − 12 padding + 4 marge = 22). | 2027-01-02 |
| 3 | Périmètre cartes | ouvert | **Proposition** : cartes **utilisateur uniquement** (historique + édition via `.nxa-user-turn`) ; cartes assistant et legacy Prompt/Code inchangées. | 2027-01-02 |
| 4 | Paddings internes | ouvert | **Proposition** : suppression des deux règles `padding-right:22px` ; retour au padding standard `.nxa-msg` (`8px 10px`) pour texte et carte d'édition. | 2027-01-02 |
| 5 | Exécution | ouvert | **Proposition** : PRD validé puis T01 en direct sur `main` (micro-ajustement) + validation IRL Chat. | 2027-01-02 |

**Points bloquants avant exécution** : validation du PRD et arbitrage 1–3
(surtout le sens du décalage).

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Remplacer le padding interne par une marge externe de carte utilisateur et réinitialiser les paddings](tickets/TICKET-01-marge-externe-carte-utilisateur.md) | — | à faire |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant exécution (date : …).
- [ ] Aucune règle `padding-right:22px` de dégagement restante dans l'atelier
      Chat ; padding standard rétabli sur texte et édition.
- [ ] Carte utilisateur décalée par marge externe, sans chevauchement avec le
      rail (géométrie vérifiée en headless).
- [ ] Tests migrés, gates complètes au vert, runtime recopié.
- [ ] Validation IRL Chat (historique, édition, actions, rail, étroit).

## 7. Validation et clôture

<À remplir après validation et exécution.>
