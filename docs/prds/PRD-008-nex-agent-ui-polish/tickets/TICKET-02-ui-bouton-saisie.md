# TICKET-02 — Bouton unique Envoyer/Arrêter et zone de saisie

- PRD : PRD-008-nex-agent-ui-polish
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-008
> et vérification des tickets par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

L'éditeur `nexAgent` dispose d'un bouton unique Envoyer/Arrêter à icône et
d'une zone de saisie de 3 lignes par défaut, extensible verticalement jusqu'à
10 lignes avant défilement.

## Périmètre

- `custom_packs/nex/web/nex_agent/index.js` (CSS inline + DOM) :
  - **bouton unique** `.nxa-action` remplaçant `.nxa-send` et `.nxa-stop` :
    - état repos : icône Envoyer (SVG inline, avion en papier/flèche),
      `aria-label="Envoyer"`, title « Envoyer (Ctrl+Entrée) » ; clic →
      `sendMessage(state)` ;
    - état tour actif (`running`/`stopping`) : icône Arrêter (carré SVG),
      `aria-label="Arrêter"`, title « Arrêter la génération » ; clic →
      `stopTurn(state)` (désactivé tant que `stopping`) ;
    - états `starting`/`validating` : bouton désactivé, icône Envoyer ;
    - mise à jour centralisée dans `syncControls(state)` (ne pas dupliquer la
      logique dans les handlers) ; bouton **Valider** séparé conservé.
  - **textarea** `.nxa-input` :
    - `rows="3"` ; hauteur min = 3 lignes (`min-height` calculé sur
      `line-height` + padding/bordure), valeurs par défaut/modifiables ;
    - hauteur max = 10 lignes (`max-height`), puis `overflow-y:auto` ;
    - poignée de redimensionnement verticale (`resize: vertical`) ;
      agrandissement vers le haut dans la modale (panneau flex en bas) ;
    - Ctrl+Entrée conserve l'envoi (uniquement si bouton actif) ;
    - pas de changement de comportement du streaming ni du polling.
- Tests/validations : `node --input-type=module --check` ; smoke headless
  Firefox contre le serveur local (bouton unique présent, bascule icône/aria
  pendant un tour, clic Arrêter fonctionnel, streaming inchangé, hauteur
  textarea dans les bornes 3→10 lignes, scroll au-delà) ; tests Python pack
  (non-régression).

Hors périmètre : refonte du style général de la modale, raccourcis clavier
supplémentaires, framework/build Node, changement du flux Valider.

## Plan d'attaque

- Faits observés :
  - `createModal` crée `.nxa-send` et `.nxa-stop` avec deux listeners ;
    `syncControls` calcule `turnBusy = turn.status in {running, stopping}` et
    `busy = turnBusy || starting || validating`.
  - CSS actuel `.nxa-compose textarea` : `min-height:58px; max-height:160px;
    resize:vertical` ; pas de `rows` explicite.
- Étapes :
  1. Remplacer les deux boutons par un seul bouton avec deux SVG inline
     (icônes), état piloté par `dataset.state`/`hidden` et `aria-label`.
  2. Un seul listener : si tour actif → `stopTurn`, sinon `sendMessage` ;
     adapter `syncControls` pour disabled/état icône (y compris `stopping`).
  3. Fixer `rows="3"`, CSS min/max sur 3/10 lignes (`line-height` explicite,
     `overflow-y:auto`, `resize:vertical`) ; vérifier l'ergonomie de
     l'agrandissement vers le haut dans la modale.
  4. Smoke headless + JS check + tests Python.
- Vérification prévue : JS check, smoke headless, gates pack.

## Critères d'acceptation

- [x] PRD parent validé et tickets vérifiés par l'utilisateur (2026-12-27).
- [x] Un seul bouton dans la barre de composition ; icône/label bascule
      Envoyer ↔ Arrêter selon l'état ; aucun double envoi/arrêt.
- [x] `stopping`/`starting`/`validating` correctement gérés (disabled).
- [x] Textarea 3 lignes par défaut/min, 10 lignes max, scroll au-delà,
      redimensionnable verticalement.
- [x] Streaming, arrêt et Valider non régressés ; JS valide ; smoke OK.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-008/TICKET-02]`.

## Notes / décisions

Ajustements post-test utilisateur (2026-12-27) : la zone de saisie passe en
**auto-grow** (3 lignes min, grandit avec le contenu jusqu'à 10 lignes puis
`overflow-y:auto`, `resize:none`) au lieu du resize manuel ; bascule des icônes
corrigée via `toggleAttribute("hidden")` (SVGElement `.hidden` JS n'écrit pas
l'attribut : l'icône Envoyer restait affichée) ; bloc d'entrées rendu
**repliable** (`<details>` réduit par défaut, compteur d'entrées actives) ;
badges allégés (9 px, fond transparent, bord discret) avec 8 px d'espacement
au-dessus.

- Bouton unique `.nxa-action` (SVG inline Envoyer/Arrêter) : `syncControls`
  pilote `dataset.state`, `aria-label`/title, icônes visibles et disabled ;
  clic dispatch `sendMessage`/`stopTurn` selon l'état ; `stopTurn` passe
  localement le tour en `stopping` (bouton désactivé) et restaure en cas
  d'erreur ; Ctrl+Entrée bloqué si tour actif/starting/validating.
- Textarea : `rows=3`, `line-height:18px`, min 72px (3 lignes), max 198px
  (10 lignes), `overflow-y:auto`, `resize:vertical`.
- Smoke headless Firefox (serveur de test 8190) : 1 bouton (0 legacy), état
  send→stop→send, icônes/aria basculés, clic Arrêter → `Stopped.`, hauteurs
  calculées 72→198px, `overflow:auto`, `resize:vertical`, champs d'entrées
  présents. JS `node --input-type=module --check` OK ; tests pack 99/99.
