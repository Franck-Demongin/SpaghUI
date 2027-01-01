# TICKET-08 — Gabarit commun d'atelier : sidebar, conversation, composer, slots

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T07
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Construire le gabarit commun d'atelier piloté par capacités (sidebar
escamotable, toolbar, conversation, composer, slots, notifications) destiné à
Chat, sans migrer Prompt/Code.

## Périmètre

- `custom_packs/nex/web/nex_agent/atelier-template.js` (nouveau) :
  - zones conditionnées par les **capacités** de l'atelier : sidebar
    escamotable (sessions/historique + slot `sidebar-extra`), `toolbar`, zone de
    conversation (liste de messages + slots `message-extensions`, auto-scroll et
    badge dernier message via `web/shared/autoscroll.js`, rendu
    Markdown/segments/thinking/stats via les modules `web/shared/` existants),
    composer (textarea auto-extensible + bouton unique Envoyer/Arrêter +
    emplacement pièces jointes + slot `composer-extra`), slot `actions`, hook
    notifications/statut (T04) ;
  - API de slots (`toolbar`, `sidebar-extra`, `message-extensions`,
    `composer-extra`, `actions`, `notifications`) : un module d'atelier
    s'enregistre avec capacités + handlers, le gabarit ne rend que les zones
    autorisées ;
  - helpers purs (modèle de rendu capacités → zones/slots, état sidebar
    ouvert/fermé) testables en Node sans DOM ; DOM construit par éléments +
    `textContent` pour tout contenu modèle.
- Styles pack-local du gabarit (réutiliser les classes/CSS existants quand
  c'est possible, sans casser `.nxa-pane-prompt`/`.nxa-pane-code`).
- Prompt/Code restent sur leur façade legacy (non consommateurs du gabarit en
  v1) ; aucun changement visuel.
- Tests : `custom_packs/tests/nex_agent_atelier_template.test.mjs` (helpers
  purs : capacités, slots, sidebar) + tests statiques (zones conditionnelles,
  accessibilité, absence de contenu modèle en `innerHTML`), `node --check`.

Hors périmètre : module Chat et flux réels (T09), migration de Prompt/Code,
nouvelles fonctionnalités dans Prompt/Code, modification du cœur.

## Plan d'attaque

- Contexte / faits observés : modules partagés déjà testés
  (`autoscroll.js`, `markdown.js`, `segments.js`, `thinking.js`,
  `context-stats.js`, `compaction.js`, `session-state.js`) ; `code.js` possède
  sa propre coquille (sélecteur `<select>`, explorer, viewer) non factorisée ;
  `index.js` contient le HTML/CSS Prompt (composer, `.nxa-msgs-wrap`,
  `.nxa-status`).
- Étapes : définir le modèle de rendu et l'API de slots → implémenter le
  gabarit DOM et les styles → helpers purs + tests → vérifier l'isolation des
  classes Prompt/Code existantes.
- Vérification prévue : test qui échoue si une zone interdite par capacités est
  rendue, si un slot non déclaré est monté, si la sidebar ne se replie pas, ou
  si un contenu modèle est injecté via `innerHTML`.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Gabarit piloté par capacités : sidebar escamotable, toolbar, conversation,
      composer + pièces jointes, notifications et les 6 slots documentés.
- [x] Helpers purs testés en Node sans DOM ; rendu DOM accessible et sûr
      (`textContent` pour le contenu modèle).
- [x] Prompt/Code inchangés (façade legacy) ; styles existants non régressés.
- [x] Tests statiques + Node ajoutés ; gates au vert ; `node --check` OK.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket.
- [x] Commit atomique référencé `[PRD-029/TICKET-08]`.

## Notes / décisions

- **Amendement UI 2027-01-01** : bouton toggle de sidebar rendu réellement
  carré 24×24 (`box-sizing:border-box`, padding 0, min-width/min-height) avec
  icône chevron SVG centrée (rotation 180° au repli) au lieu du glyphe texte ;
  transition du repli harmonisée par FLIP Web Animations sur le toggle et les
  icônes section/footer (mesure des positions avant/après, translation
  inversée 180 ms `cubic-bezier(.2,.7,.2,1)`), en plus de la transition de
  largeur, avec respect de `prefers-reduced-motion` ; sections de sidebar
  génériques
  (`template.addSidebarSection({id,label,icon,open})`) avec icône, accordéon
  sur le label (`aria-expanded`, corps masquable) et zone d'entrées ; Chat
  enregistre la première section « Sessions » (icône historique SVG) ;
  sidebar repliée : l'icône de section s'affiche sous le bouton de
  fermeture/ouverture (et le clic rouvre la sidebar) tandis que le footer reste
  réservé aux icônes d'état (web tools en bas). Test de géométrie headless
  étendu (icône sous le toggle, alignement footer, accordéon, zone messages).

- Les slots sont additifs : un futur atelier peut en ajouter sans modifier le
  gabarit (backlog PRD §4).
