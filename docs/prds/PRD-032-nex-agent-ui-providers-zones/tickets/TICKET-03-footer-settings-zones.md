# TICKET-03 — Footer Provider/model et Settings, zones finales et responsive

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : à faire
- Dépend de : T01, T02
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-032 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Rendre actives les icônes footer Provider/model et Settings (selon décision
PRD §5 point 5), finaliser les zones d'information de Chat et vérifier
sidebar ouverte/repliée.

## Périmètre

- Icône footer `Provider / model` : état actif/inactif (modèle disponible/
  prête) ; clic ouvre/déplie la sidebar et active la section Providers /
  Models ; tooltip = provider/model courant (sans secret) ; cohérente avec
  l'icône web tools et le footer 3 icônes.
- Icône footer `Settings` : selon décision utilisateur — Option A : ouvre une
  section Settings minimale en lecture seule (chemins `settings_path`, état
  providers/inventaire, état web tools, capacités globales, sans clés ni
  édition) ; Option B : reste placeholder inactive documentée.
- Zones finales : nettoyer toolbar principale de Chat (PRD-031), vérifier
  header/tabs/sidebar/footer/composer/statut/notifications ; sidebar fermée :
  icônes sections sous toggle, footer bas ; accordéon exclusif et animations
  conservés ; pas de zone vide/redondante.
- Tests statiques + headless (icônes footer actives/inactives, clic/ouverture
  section/Settings, tooltip sans secret, sidebar repliée, géométrie/animations,
  Prompt/Code intacts) ; docs/README/CHANGELOG/STATUS/runtime recopié et recette
  IRL en fin de PRD (ticket T04).

Hors périmètre : édition de config/clés, nouveaux fournisseurs, PRD-031
Sessions (dépendance séparée), migration Prompt/Code, cœur SpaghUI.

## Plan d'attaque

- Contexte / faits observés : footer `.nxa-atelier-sidebar-footer` 3 icônes
  (web tools fonctionnelle, provider/model et settings `inactive`), sections
  exclusives, shell config bar masquée Chat (T01), payload providers/status.
- Étapes : décider/brancher Settings (A/B) → activer icônes footer → nettoyer
  zones → tests headless.
- Vérification prévue : test qui échoue si l'icône Provider/model ne reflète
  pas l'état, si le clic n'active pas la bonne section, ou si Settings expose
  une clé/un secret.

## Critères d'acceptation

- [ ] PRD-032 validé par l'utilisateur avant exécution.
- [ ] Icônes footer Provider/model et Settings conformes à la décision §5 ;
      tooltips sans secret ; sidebar ouverte/repliée correcte.
- [ ] Zones d'information finales sans redondance ; Prompt/Code intacts.
- [ ] Tests statiques/headless ajoutés ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-032/TICKET-03]`.

## Notes / décisions

- La décision Settings (Option A vs B) doit être tranchée à la validation du
  PRD §5 point 5.
