# TICKET-02 — États, accessibilité et ergonomie de la section Sessions

- PRD : `PRD-031-nex-agent-chat-sessions-ui`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-031 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Compléter les états (vide/chargement/erreur), le clavier/accessibilité et le
comportement sidebar fermée/animations de la section Sessions.

## Périmètre

- États : vide (`No sessions yet.`), chargement initial, erreur de
  chargement/suppression avec message/toast ; désactivation cohérente pendant
  un tour ; état actif visible au lecteur d'écran (`aria-current`).
- Clavier/accessibilité : ordre de tabulation, labels/`aria-label` des actions
  et entrées, focus après création/suppression, pas de perte de focus ;
  compatibilité accordéon exclusif et `prefers-reduced-motion`.
- Sidebar fermée : l'icône Sessions rouvre la sidebar et déplie Sessions sans
  déclencher d'action destructive ; footer/icônes inchangés.
- Feedback : statut/notifications sans doublon (création, suppression, erreur).
- Tests : statiques + headless (états vide/erreur, clavier/aria, tour actif,
  sidebar repliée, focus) ; `node --check`.

Hors périmètre : renommage/recherche, providers/modèles (PRD-032), Prompt/Code.

## Plan d'attaque

- Contexte / faits observés : section Sessions actuelle, template sections
  exclusives/animations, notifications PRD-029, `turnBusy`/`starting`.
- Étapes : définir les états et messages → rendre accessible → tester headless
  → recette locale.
- Vérification prévue : test qui échoue si l'état vide/erreur n'est pas rendu,
  si les actions restent cliquables pendant un tour, ou si le focus est perdu
  après suppression.

## Critères d'acceptation

- [ ] PRD-031 validé par l'utilisateur avant exécution.
- [ ] États vide/chargement/erreur + tour actif gérés ; feedback non dupliqué.
- [ ] Accessibilité clavier/aria et comportement sidebar fermée validés.
- [ ] Tests headless/statiques ajoutés ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-031/TICKET-02]`.

## Notes / décisions

- Aucun changement backend attendu.
