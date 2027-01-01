# TICKET-01 — Zones d'information et section Providers / Models fonctionnelle

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : à faire
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-032 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Rendre fonctionnelle la section sidebar `Providers / Models` de Chat (provider,
model, thinking projetés sur la session), supprimer les champs fictifs et
masquer la barre de configuration globale pour Chat tout en préservant Prompt/
Code legacy.

## Périmètre

- `chat.js` / `atelier-template.js` : remplacer le contenu mock par les
  contrôles Provider, Model, Thinking (et refresh provider ciblé) issus du
  payload `/api/nex_agent/providers` ; projection `state.session` PRD-026 ;
  sans session afficher les défauts et créer avec cette config ; verrouillage
  pendant un tour actif ; erreurs de config → valeurs de session restaurées.
- `index.js` / `shell.js` : masquer la barre `.nxa-config` globale lorsque
  l'atelier actif est Chat ; la conserver inchangée pour Prompt/Code ; gérer
  les changements d'onglet et la synchronisation des contrôles legacy sans
  régression.
- Tests : statiques + headless (contrôles Chat alimentés par payload/session,
  changement provider/modèle/thinking met à jour la session, verrou tour,
  barre globale absente en Chat/présente en Prompt/Code, Prompt/Code intacts).

Hors périmètre : états/erreurs avancés (T02), footer/Settings (T03), renommage/
recherche sessions (PRD-031), backend providers.

## Plan d'attaque

- Contexte / faits observés : `shell.js` barre config globale, `index.js`
  `paintConfig`/`handleSelectorChange`/`activeAtelierSession`, `chat.js` section
  mock Providers/Models, payload providers PRD-027/028.
- Étapes : définir les contrôles de section → brancher la projection session →
  masquage barre globale par atelier → tests.
- Vérification prévue : test qui échoue si Chat modifie une autre session, si
  les contrôles ne suivent pas `state.session`, si la barre globale reste
  visible en Chat, ou si Prompt/Code perdent leurs contrôles.

## Critères d'acceptation

- [ ] PRD-032 validé par l'utilisateur avant exécution.
- [ ] Section Providers / Models fonctionnelle (provider/model/thinking/
      refresh) projetée sur la session ; plus de champs fictifs.
- [ ] Barre globale masquée pour Chat, conservée pour Prompt/Code legacy.
- [ ] Tests statiques/headless ajoutés ; gates au vert.
- [ ] Traces mises à jour ; commit atomique `[PRD-032/TICKET-01]`.

## Notes / décisions

- Point 5 du PRD (Settings) hors de ce ticket.
