# PRD-022 — `nexAgent` : badge HITL permanent et switch de session

- Référence : PRD-022
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : en cours — implémentation livrée, validation IRL en attente
- Date d'ouverture : 2026-12-29
- Validé par l'utilisateur le : 2026-12-29
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-022/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé le 2026-12-29 ; exécution en mode autonome
> autorisée explicitement par l'utilisateur.

## 1. Contexte et objectif

L'atelier Code expose `auto_approve_owned` (auto-validation des écritures dans
le sandbox pour la session), mais :

- le badge **« HITL : auto-session active »** n'apparaît que lorsque le flag est
  actif ; en mode strict, aucun indicateur n'est visible ;
- il n'existe **aucun moyen de désactiver** l'auto-session depuis l'UI : le flag
  ne peut être mis à `true` que par le choix d'approbation « Accepter et
  auto-valider pour la session », et aucune route ne permet de revenir à
  `false` ;
- le worker d'un tour en cours travaille sur une copie en mémoire du record de
  session : une modification du seul fichier JSON pourrait être écrasée au
  `save()` de fin de tour.

Objectif : afficher **en permanence** le statut HITL de la session dans les
ateliers qui disposent de la fonction HITL, et offrir un **switch mécanique**
entre les deux états existants (`strict` ↔ `auto-session`), avec la petite
croix `×` demandée en mode auto-session pour revenir en strict.

## 2. Périmètre

### Inclus

1. **Capacité HITL déclarée par atelier (T01)**
   - Ajouter une capacité explicite sur le contrat `Atelier` (ex. `hitl: bool =
     False` dans `base.py`, exposée dans `Atelier.payload()`), activée pour
     `CodeAtelier` (`hitl = True`) et laissée à `False` pour `PromptAtelier`.
   - Le badge HITL n'est rendu que pour un atelier dont la capacité HITL est
     présente ; en l'absence de capacité (Prompt aujourd'hui), **aucun badge**
     n'est affiché. Le mécanisme reste extensible aux futurs ateliers.
   - Les règles HITL existantes ne changent pas : l'auto-session ne couvre que
     les écritures dans le sandbox Code (`auto_approve_owned` +
     `inside_sandbox`) ; hors sandbox, confirmation toujours requise.
2. **Switch backend de session (T01)**
   - Route scopée `POST /api/nex_agent/<atelier>/session/hitl` avec
     `{"session_id": "...", "auto_approve_owned": true|false}` (ou `mode`
     équivalent) : applique mécaniquement l'un des **deux états uniques** aux
     sessions d'un atelier HITL :
     - `strict` : `auto_approve_owned = false` (toute création/édition demande
       confirmation) ;
     - `auto-session` : `auto_approve_owned = true` (modifications sandbox
       autorisées, hors sandbox toujours confirmé).
   - Valider session + atelier ; refuser un atelier sans capacité HITL ; aucun
     troisième état/configuration par chemin.
   - Persister immédiatement le flag dans la session et mettre à jour les
     records des tours actifs de cette session pour que le switch soit effectif
     dans le tour en cours et ne soit pas écrasé par le `save()` final.
   - Ajouter un événement d'audit `approval_mode` (`mode: strict|auto_session`,
     `atelier`) sans secret ; conserver l'audit existant `approval` (décision
     `once`/`session`/`auto`/`reject`).
   - Le choix d'approbation existant « Accepter et auto-valider pour la
     session » continue d'activer `auto-session` (même chemin de persistance).
3. **UI : badge permanent et contrôle (T02)**
   - Dans l'atelier Code (capacité HITL présente), le badge est visible en
     permanence dans la barre de l'atelier, y compris sans session :
     - strict : `HITL : strict` (style neutre), rappelant que chaque
       création/édition demande confirmation ;
     - auto-session : `HITL : auto-session active` (style ambre actuel) avec
       une petite croix accessible `×` (`aria-label` « Désactiver
       l'auto-validation de session » / title « Revenir au mode strict »).
   - Le badge/contrôle applique le switch mécanique entre les deux états via la
     route backend ; `×` en auto-session repasse en strict, et le switch permet
     aussi strict → auto-session (un clic, sans étape supplémentaire), avec
     `role="switch"`/`aria-checked` ou contrôle accessible équivalent.
   - Pendant la requête, le contrôle est désactivé ; en erreur, l'état reste
     cohérent et le statut affiche l'erreur. Sans session active, le badge
     affiche `HITL : strict` désactivé (le switch nécessite une session).
   - Tooltip permanente : l'auto-session ne couvre que les écritures sandbox ;
     hors sandbox, confirmation toujours requise.
   - Le badge se resynchronise depuis la session chargée/rafraîchie (reload,
     changement de session, nouvelle session → strict).
4. **Tests, docs, runtime et IRL (T03)**
   - Tests backend/runtime : capacité payload Code/Prompt, switch true↔false
     persisté et relu, refus Prompt/atelier sans HITL, session inconnue/autre
     atelier, tour actif voit le changement (pas d'écrasement au commit),
     audit `approval_mode`, non-régression HITL existant.
   - Tests UI statiques : badge permanent Code, absence Prompt, libellés/styles
     strict/auto, croix `×`, switch accessible, appels route, état désactivé
     sans session/requête, gestion erreur.
   - Docs/README (section HITL + audit + routes), CHANGELOG, STATUS,
     PRD/tickets, runtime recopié ; recette IRL (clic croix/switch, reload,
     session en cours, hors sandbox).

### Exclus (hors périmètre v1)

- Troisième état, granularité par outil/chemin ou mémorisation par utilisateur.
- Badge dans le header global ou dans un atelier sans fonction HITL.
- Modification des options d'approbation HITL (3 options possédées / 2 hors
  sandbox), de la blacklist ou du sandbox.
- Changement du prompt système ou des outils.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` (ateliers/runtime/routes/web) + tests ; JS
  vanilla ES modules, aucune dépendance, aucune modification du cœur.
- Sécurité : le switch ne doit pas créer de contournement hors sandbox ;
  l'auto-session reste limitée à `inside_sandbox` comme aujourd'hui. Le route
  ne doit accepter que les ateliers déclarant la capacité HITL.
- Persistance : utiliser `SessionStore.save` ; synchroniser les records actifs
  des tours de la session concernée pour un effet immédiat et durable.
- Accessibilité : contrôle focusable clavier, libellé/`aria-checked` explicites,
  croix avec `aria-label` ; pas de contenu modèle dans le DOM.
- Gates : `custom_packs/tests`, `spaghui_app/tests`,
  `node --check`, `check_install.py --mode cuda --require-cuda`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Badge dans le header global (tous ateliers) | reporté | v1 : lié à la capacité HITL de l'atelier |
| Badge dans Prompt | écarté | pas de fonction HITL aujourd'hui ; le contrat reste extensible |
| Mémorisation du mode par provider/modèle ou globale | reporté | v1 : flag de session uniquement |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Périmètre du badge | tranché (utilisateur) | Lié à la fonction HITL de l'atelier : affiché si capacité présente (Code), absent sinon (Prompt). | 2026-12-29 |
| 2 | États | tranché (utilisateur) | Deux états uniquement : `strict` / `auto-session` (modifs sandbox autorisées) ; un switch mécanique applique l'autre état. | 2026-12-29 |
| 3 | Croix | tranché (utilisateur) | En auto-session, petite croix `×` pour revenir en strict. | 2026-12-29 |
| 4 | Contrôle strict → auto | tranché (cadrage) | Même switch mécanique que la croix via le même endpoint ; activation aussi possible via l'option d'approbation existante. | 2026-12-29 |
| 5 | Tour en cours | tranché (cadrage) | Mettre à jour le record actif en plus du fichier JSON pour effet immédiat et durable. | 2026-12-29 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Capacité HITL et switch backend de session](tickets/TICKET-01-backend-capacite-switch.md) | — | terminé |
| T02 | [UI badge permanent, croix et switch](tickets/TICKET-02-ui-badge-switch.md) | T01 | terminé |
| T03 | [Docs, tests, runtime et IRL](tickets/TICKET-03-docs-tests-irl.md) | T02 | terminé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant exécution (date : 2026-12-29).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Code : badge permanent strict/auto, croix et switch fonctionnels,
      persistance/reload et tour actif cohérents ; Prompt : aucun badge (couvert
      par tests runtime/routes/UI ; à confirmer visuellement en IRL).
- [x] Hors sandbox toujours confirmé ; audit et HITL existants non régressés
      (tests de non-régression).
- [x] Documentation mise à jour ; gates vertes ; runtime recopié ;
      **validation IRL utilisateur en attente**.

## 7. Validation et clôture

- Implémentation livrée en mode autonome le 2026-12-29 : commits `00b650f`
  (T01 backend), `65f008e` (T02 UI), puis T03 docs/runtime.
- Gates : `custom_packs/tests` 227/227 OK, `spaghui_app/tests` 179/179 OK,
  `node --check` OK, `check_install.py --mode cuda --require-cuda` OK
  (RTX 5080, CUDA 13.2, tesseract absent non bloquant).
- Runtime recopié dans `data/custom_nodes/nex/` ; audit Playwright non exécuté.
- Recette IRL utilisateur à faire après redémarrage SpaghUI : badge Code strict
  au démarrage/nouvelle session, switch strict→auto et croix auto→strict,
  persistance après reload, effet immédiat pendant un tour, hors sandbox
  toujours confirmé, cohérence avec l'option d'approbation `session`, aucun
  badge dans Prompt. Clôture formelle après retour IRL.
