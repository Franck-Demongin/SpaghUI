# TICKET-01 — Barre d'actions des messages et copie user/LLM

- PRD : `PRD-035-nex-agent-chat-message-actions`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-035 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Remplacer le bouton `Copy` isolé des messages utilisateur par une barre
d'actions de message homogène dans Chat, avec copie presse-papiers accessible
pour les messages utilisateur et les réponses assistant (historique et live).

## Périmètre

- **Module partagé générique** `custom_packs/nex/web/nex_agent/shared/message-actions.js` : construction de la barre `.nxa-msg-actions`, boutons icônes (pack PRD-036) + tooltips/aria anglais, copie presse-papiers et feedback ; réutilisable par tous les ateliers.
- `custom_packs/nex/web/nex_agent/ateliers/chat.js` (premier câblage) : rendu
  de la barre sous `.nxa-user-turn` et `.nxa-msg.assistant` (historique,
  pending user, live streaming) ; bouton `Copy` user + assistant ; feedback
  `Copied` / erreur ; suppression de `.nxa-user-copy`. Prompt/Code legacy
  seront câblés quand leur architecture sera alignée.
- `custom_packs/nex/web/nex_agent/atelier-template.js` (ou CSS Chat) : styles
  discrets de la barre d'actions (alignement côté bulle, hover/focus couleur
  seule, pas de fond/bordure).
- `custom_packs/tests` : tests headless/statiques de rendu, copie
  user/assistant/live, feedback, erreur, clavier/focus, géométrie ; mise à jour
  des tests qui ciblent `.nxa-user-copy` (`nex_agent_chat_optimistic_check.mjs`,
  `test_nex_agent_ui_chat.py`, etc.).

Hors périmètre : édition utilisateur et backend (T02/T03), copie des blocs de
code, câblage Prompt/Code legacy (module partagé prêt pour eux).

## Plan d'attaque

- Contexte / faits observés : `appendUserCopy` crée un bouton texte
  `.nxa-user-copy` sous chaque bulle user ; les cartes assistant n'ont aucune
  action ; `copyTextToClipboard` et la notification d'erreur existent déjà ;
  le rendu assistant historique et `renderLive` ont chacun leur construction
  DOM.
- Étapes :
  1. Extraire un helper de barre d'actions (`messageActions` ou équivalent)
     paramétré par type de message et texte à copier ; bouton `Copy` avec
     `aria-label`/`title` anglais, libellé/feedback `Copied`, minuterie de
     restauration et notification en cas d'échec.
  2. Brancher la barre sur user (historique + pending) et assistant
     (historique + live) sans casser l'ordre DOM des ancres `.nxa-user-turn`
     ni les wrappers `.nxa-live`/segments ; pour le live, la source copiée est
     le contenu courant agrégé des segments de contenu (hors reasoning).
  3. Ajouter les styles discrets (alignement droite user / gauche assistant,
     boutons compacts, `background:transparent; border:0` au survol/focus pour
     neutraliser les règles cœur `button:hover`).
  4. Mettre à jour/ajouter les tests headless et statiques.
- Vérification prévue : tests Node/headless avec presse-papiers mocké
  (`execCommand`/clipboard), `node --check`, et non-régression rail/autoscroll.

## Critères d'acceptation

- [ ] PRD-035 validé par l'utilisateur (date) avant exécution.
- [ ] Chaque message user a `Edit` (désactivé/absent selon état T03) et `Copy` ;
      chaque réponse assistant a `Copy` ; même barre/mise en page adaptée au
      côté.
- [ ] Copie fidèle du contenu attendu (user et assistant Markdown, hors
      reasoning/stats), feedback `Copied` puis retour, erreur notifiée.
- [ ] Copie disponible sur historique, pending user et assistant live ; pas de
      régression navigation PRD-034 ni layout/responsive.
- [ ] Tests ajoutés/mis à jour + gates `custom_packs/tests` et `node --check`
      au vert.
- [ ] Traces mises à jour (`STATUS.md`, PRD, `CHANGELOG.md`) et commit
      atomique `[PRD-035/TICKET-01]`.

## Notes / décisions

- Module partagé `web/nex_agent/shared/message-actions.js` (barre `.nxa-msg-actions`, copie user/assistant/live, feedback, action Edit désactivable), icônes `copy.svg`/`edit.svg` + `icons.css` + catalogue, câblage Chat, tests Node/headless/statiques ; commit `1748877`.
