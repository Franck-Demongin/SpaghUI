# TICKET-01 — Actions, métadonnées et cycle de la section Sessions

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Regrouper dans la section Sessions les actions New/Delete et enrichir la liste
(métadonnées, session active, fallback après suppression) sans changer le
contrat backend.

## Périmètre

- `custom_packs/nex/web/nex_agent/ateliers/chat.js` + `atelier-template.js`
  (API d'actions de section si besoin) :
  - déplacer `New session` / `Delete` du slot `toolbar` vers la section
    `Sessions` (zone d'actions dédiée dans le corps/entête de section) ;
    nettoyer la toolbar principale de Chat devenue vide ;
  - entrées de liste : provider/model, aperçu, âge/date lisible
    (`updated_at`), compteur de messages (`message_count`), session active
    (`aria-current`/classe active) ; clic pour charger ;
  - création : nouvelle session active + rafraîchissement liste ;
  - suppression : confirmation, désactivation pendant un tour, suppression
    effective, fallback première session restante ou aucune, feedback ;
  - persistance `localStorage` PRD-026 inchangée ; aucun changement des routes
    `/api/nex_agent/chat/sessions|session/new|session/delete`.
- Tests : statiques + headless (liste, clic, création, suppression, fallback,
  tour actif) ; `node --check`.

Hors périmètre : renommage/recherche, états/accessibilité avancés (T02),
providers/modèles (PRD-032), Prompt/Code.

## Plan d'attaque

- Contexte / faits observés : `chat.js` `renderSidebar`, `newSession`,
  `deleteSession`, `refreshSessions`, `loadSession` ; template sections
  exclusives ; API sessions retourne id/provider/model/updated_at/message_count/
  preview.
- Étapes : définir la zone d'actions de section → déplacer les actions →
  enrichir le rendu des entrées → gérer création/suppression/fallback →
  tests statiques/headless.
- Vérification prévue : test headless qui échoue si New/Delete restent dans la
  toolbar principale, si la suppression ne met pas à jour la liste/fallback,
  ou si les actions sont actives pendant un tour.

## Critères d'acceptation

- [ ] PRD-031 validé par l'utilisateur avant exécution.
- [ ] New/Delete dans la section Sessions ; toolbar principale nettoyée.
- [ ] Entrées enrichies (provider/model, aperçu, date, compteur, actif) ;
      suppression confirmée + fallback ; tour actif désactive les actions.
- [ ] Contrat backend inchangé ; Prompt/Code intacts.
- [ ] Tests ajoutés/mis à jour ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-031/TICKET-01]`.

## Notes / décisions

- À confirmer à la validation : emplacement exact des actions dans la section
  et format de date/heure.
