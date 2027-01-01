# PRD-031 — `nexAgent` Chat : finaliser la section Sessions et l'historique

- Référence : PRD-031
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : brouillon
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : — (en attente de validation explicite)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-031/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

PRD-029 a livré le socle d'ateliers, le gabarit et l'atelier Chat v1 ; les
amendements IRL ont ajouté la sidebar à sections exclusives (`Sessions` +
mock `Providers / Models`), l'icône historique, les animations et le footer
d'icônes. La section **Sessions** reste inachevée :

- elle affiche seulement une liste de boutons (provider/model + aperçu tronqué)
  avec l'état actif ; les actions **New session** et **Delete** sont encore
  dans la toolbar du panneau principal (slot `toolbar`), pas dans la section ;
- pas de date/heure relative ou absolue, pas de compteur de messages, pas
  d'état de chargement/erreur dédié, suppression sans état par entrée ni
  fallback explicite après suppression de la session active ;
- pas de recherche/filtre ni d'actions par entrée (hors périmètre v1 sauf
  décision) ; le libellé/icône de section existe mais la mécanique complète
  (actions, focus clavier, états, feedback) reste à faire ;
- la toolbar principale de Chat n'a plus de rôle clair une fois les actions
  déplacées (le nouvel atelier Chat doit garder des zones propres et non
  redondantes).

Objectif vérifiable : faire de la section **Sessions** le point unique de
gestion de l'historique de Chat (créer, sélectionner, supprimer, voir les
métadonnées utiles et les états) sans changer le contrat backend des sessions
(PRD-026/PRD-029) et sans régression Prompt/Code.

## 2. Périmètre

### Inclus

1. **Actions et métadonnées de la section Sessions (T01)**
   - Déplacer **New session** et **Delete** de la toolbar principale de Chat
     dans la section `Sessions` (en-tête/zone d'actions de la section), et
     vider/nettoyer la toolbar principale devenue sans contenu (ou la réserver
     à un usage futur documenté).
   - Liste : entrées avec provider/model, aperçu du dernier message, âge/date
     de dernière activité (`updated_at`), nombre de messages (`message_count`),
     état actif ; tri plus récent d'abord (déjà garanti par l'API) ; clic pour
     charger ; état `turn actif` => actions désactivées.
   - Sélection de la session active après création/suppression (fallback :
     première session restante ou aucune) ; persistance `localStorage`
     inchangée (`spaghui.nex-agent.session.chat.<nodeId>`).
   - Suppression avec confirmation, gestion d'erreur (toast/statut), et
     comportement explicite si suppression de la session active ou d'une autre
     entrée.
   - Aucune modification du contrat backend `/api/nex_agent/chat/sessions|session/new|session/delete`
     (métadonnées déjà exposées) ; si un champ manque, l'ajouter de façon
     additive et testée.
2. **États, accessibilité et ergonomie de la section (T02)**
   - États vides (`No sessions yet.`), chargement, erreur de lecture/suppression,
     désactivation pendant un tour, focus clavier/`aria-current`/`aria-expanded`
     cohérents avec l'accordéon exclusif existant.
   - Comportement sidebar fermée : l'icône Sessions rouvre la sidebar et
     déplie la section ; aucune action destructive depuis l'icône.
   - Feedback via statut Composer et/ou toasts (création, suppression, erreur) ;
     pas de doublon avec les notifications d'autres ateliers.
   - Tests statiques + headless (Playwright si disponible) : liste, création,
     suppression confirmée/annulée, session active, fallback, états vides/
     erreur, tour actif désactivé, sidebar repliée.
3. **Documentation, runtime et validation IRL (T03)**
   - README pack (section Sessions, actions, états), `CHANGELOG.md`,
     `STATUS.md`, PRD/tickets ; runtime recopié ; gates complètes ;
     recette IRL bornée utilisateur (créer/supprimer/switch de sessions,
     sidebar ouverte/fermée) et clôture.

### Exclus (hors périmètre)

- Renommage de sessions, tags/recherche/filtre avancé, épinglage, export ;
  archivage/legacy/réinjection (backlog ultérieur).
- Modification du stockage/schéma des sessions, de la compaction ou des
  routes backend existantes ; changement du comportement Prompt/Code.
- Refonte des providers/modèles ou des zones d'information (→ PRD-032).
- Cœur SpaghUI, dépendances, build JS, push/PR amont.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/web/nex_agent/` (Chat/template) + `custom_packs/tests` ;
  JS vanilla ES modules, pas de build, pas de nouvelle dépendance.
- Pas de changement cassant des contrats backend/sessions ; propriété de
  session et config PRD-026 inchangées ; Prompt/Code legacy inchangés.
- Accessibilité : boutons réels, `aria-current` sur la session active,
  confirmation de suppression, focus géré ; pas de contenu modèle en
  `innerHTML` (DOM + `textContent`).
- Sidebar : les actions de section ne doivent pas casser l'accordéon exclusif,
  les animations réduites (`prefers-reduced-motion`) ni le footer.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, lint brain ; tests headless
  skippables si Playwright absent.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Renommage des sessions | reporté | nécessite champ backend/additif |
| Recherche/filtre dans l'historique | reporté | à évaluer avec le volume de sessions |
| Actions par entrée au survol (supprimer/dupliquer) | reporté | v1 : action Delete de section |
| Export/import de conversation | reporté | hors v1 |

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Emplacement des actions New/Delete | proposition | Dans la section Sessions ; retirer la toolbar principale (ou la laisser vide/nettoyée). | 2027-01-01 |
| 2 | Métadonnées affichées | proposition | Provider/model, aperçu, date/heure relative (`updated_at`), nombre de messages, session active. | 2027-01-01 |
| 3 | Suppression | proposition | Confirmation ; suppression de la session active → fallback première session restante ou aucune ; erreur explicite. | 2027-01-01 |
| 4 | Renommage/recherche | écarté v1 | Backlog ; aucune modification backend en v1. | 2027-01-01 |
| 5 | Validation et mode | ouvert | PRD `brouillon` : validation explicite requise avant ticket/code ; mode d'exécution à accorder séparément. | — |

**Points bloquants avant exécution** : validation du PRD et des propositions
1 à 3. **Non bloquants** : format exact de date/heure, libellé des boutons.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Actions, métadonnées et cycle de la section Sessions](tickets/TICKET-01-sessions-actions-metadonnees.md) | — | à faire |
| T02 | [États, accessibilité et ergonomie de la section Sessions](tickets/TICKET-02-sessions-etats-accessibilite.md) | T01 | à faire |
| T03 | [Docs, runtime et validation IRL](tickets/TICKET-03-docs-tests-irl.md) | T01, T02 | à faire |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères observés : New/Delete dans Sessions, liste enrichie, session
      active/fallback, suppression confirmée, états vide/erreur/tour actif,
      sidebar repliée, Prompt/Code non régressés, tests headless.
- [ ] Non-régression : `custom_packs/tests`, `spaghui_app/tests`,
      `node --check`, `check_install.py --mode cuda --require-cuda`, lint brain.
- [ ] Docs/runtime/recette IRL consignés ; push/PR : accord explicite requis.

## 7. Validation et clôture

Non commencé : PRD à l'état `brouillon`, aucun ticket exécuté, aucune branche,
aucun code ni runtime modifié. À compléter après validation explicite de
l'utilisateur et exécution des tickets.
