# TICKET-05 — UI Chat : disponibilité, états et notifications des outils web

- PRD : `PRD-030-nex-agent-web-tools`
- Statut : validé
- Dépend de : T02, T03, T04
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-030 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Afficher dans Chat l'état synthétique des outils web et notifier les
indisponibilités/erreurs, sans exposer de secret et sans carte de résultats.

## Périmètre

- Frontend `web/nex_agent/ateliers/chat.js` (+ template slot `sidebar-extra` ou
  zone discrète) : état `Web tools: ready/unavailable/not configured/missing
  key/error` à partir du payload statut T01 (sans secret) ; mise à jour au
  refresh providers/ouverture d'onglet ; toasts d'avertissement/erreur via le
  service de notifications PRD-029 (non bloquants).
- Pendant un tour : ligne éphémère `tool_call: web_search|web_fetch` déjà gérée
  par le rendu existant ; aucun changement des cartes/réponses d'outils (pas
  affichées) ; résultats web restent dans le contexte/audit.
- Chat fonctionne sans fournisseur configuré (notice non bloquante, pas
  d'erreur rouge persistante) ; Prompt/Code inchangés.
- Tests : statiques UI (états/absence de secret/notice), tests helpers éventuels
  Node, `node --check`, non-régression parité UI legacy Chat.

Hors périmètre : édition UI des endpoints/clés, panneau de citations/résultats,
Prompt/Code, cœur SpaghUI.

## Plan d'attaque

- Contexte / faits observés : `notifications.js`, `chat.js`, slot
  `sidebar-extra`, payload `/api/nex_agent/web_tools` (T01), `tool_warning`
  existant.
- Étapes : définir payload UI minimal → rendre l'état dans Chat → brancher
  toasts → tests statiques/Node.
- Vérification prévue : tests qui échouent si un secret apparaît dans le DOM,
  si l'absence de config bloque l'envoi, ou si l'état n'est pas mis à jour.

## Critères d'acceptation

- [x] PRD-030 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] État synthétique outils web visible dans Chat, sans secret ; toasts
      non bloquants ; Chat/Prompt/Code non régressés.
- [x] Tests statiques + `node --check` au vert ; parité UI legacy conservée.
- [x] Traces mises à jour ; commit atomique `[PRD-030/TICKET-05]`.

## Notes / décisions

- **Amendement IRL 2027-01-01** : le libellé texte `Web tools: ...` est
  remplacé par une **icône** (SVG globe) dans le footer de la sidebar
  (`.nxa-atelier-sidebar-footer`), état actif (vert) / inactif (gris) ; le
  tooltip/`aria-label` simplifié donne uniquement le provider par outil
  (`search: <provider> · fetch: <provider>`). Sidebar ouverte : icônes du footer
  alignées de gauche à droite ; sidebar repliée : alignées verticalement et
  centrées dans le footer collé en bas (`margin-top:auto`), l’espace haut
  restant réservé aux rubriques de la sidebar (slot `sidebar-extra` conservé,
  visible même replié). Toasts inchangés.
- **Amendement UI 2027-01-01** : sidebar animée (transition `flex-basis`/`width`
  180 ms, désactivée en `prefers-reduced-motion`), bouton toggle carré 24×24 px
  (padding 0, centrage flex), padding gauche du footer identique ouvert/replié
  (10 px) pour que l’icône web ne se déplace pas ; test de géométrie headless
  étendu (footer en bas ouvert/replié, icône x stable à ±1 px, toggle carré,
  zone messages conservée). Ajout de deux icônes placeholder inactives dans
  le footer (`Provider / model (coming soon)` et `Settings (coming soon)`) :
  alignées de gauche à droite barre ouverte, empilées verticalement barre
  fermée, mêmes couleurs/état inactif que l’icône web tools ; aucune action
  branchée pour l’instant.

- Implémenté : slot `sidebar-extra` de Chat avec `.nxa-web-tools-status`
  (`role=status`, `aria-live=polite`), résumé `ready/not configured/missing API
  key/invalid configuration/unavailable`, `key_present` booléen seulement,
  `refreshWebTools()` via `GET /api/nex_agent/web_tools` appelé à l'activation
  de Chat et après `refreshModal` ; toasts non bloquants (info pour
  `unconfigured`, warning/error sinon, silence si `ready`) ; `web_tool_warning`
  du tour notifié une fois ; aucune carte de résultats ajoutée.

- Décision utilisateur 2027-01-01 : Chat lit le statut via la route dédiée
  `GET /api/nex_agent/web_tools` (chargée en parallèle dans `refreshModal`),
  sans coupler ce statut à l'inventaire des providers LLM.
