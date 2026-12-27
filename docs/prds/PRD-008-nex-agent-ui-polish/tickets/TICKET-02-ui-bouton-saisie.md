# TICKET-02 — Bouton Envoyer/Arrêter et zone de saisie

- PRD : PRD-008-nex-agent-ui-polish
- Statut : à faire
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite
> du PRD-008 par l'utilisateur. Statut initial : `à faire`.

## Objectif (atomique)

L'éditeur `nexAgent` utilise un bouton unique Envoyer/Arrêter à icône et une
zone de saisie de 3 lignes extensible jusqu'à 10 lignes avant défilement.

## Périmètre

- `custom_packs/nex/web/nex_agent/index.js` + CSS inline :
  - fusion `Send`/`Stop` en un bouton à état (`nxa-action`), icône Envoyer
    (SVG inline) quand inactif, icône Arrêter (carré) pendant
    `running`/`stopping` ; `aria-label`/`title` et état disabled cohérents ;
  - suppression des listeners/éléments séparés send/stop ; `syncControls` mis à
    jour ; comportement `starting`/`validating` conservé ;
  - textarea : `rows=3`, hauteur min 3 lignes, hauteur max 10 lignes,
    `overflow-y:auto` au-delà, redimensionnement vertical (ou auto-grow selon
    décision #9) ; zone extensible vers le haut dans la modale flex ;
    Ctrl+Entrée conservé.
- Tests/validations : syntaxe JS, smoke headless Firefox (états du bouton,
  streaming inchangé, arrêt, hauteur/scroll), absence de régression Valider.

Hors périmètre : refonte globale du style de la modale, raccourcis clavier
supplémentaires, framework/build.

## Plan d'attaque

- Faits : boutons `.nxa-send` et `.nxa-stop` dans `createModal` ; `syncControls`
  calcule `busy` depuis `turn`/`starting`/`validating` ; CSS `.nxa-compose
  textarea` actuel min-height 58px / max-height 160px / `resize: vertical`.
- Étapes :
  1. Remplacer les deux boutons par un bouton unique avec deux états visuels
     (icône + aria) et un seul handler dispatchant `sendMessage`/`stopTurn` ;
  2. Adapter `syncControls` (disabled selon état, bascule icône pendant
     `running`/`stopping`) ;
  3. Ajuster CSS/JS du textarea (hauteur 3 lignes par défaut, min/max, scroll,
     resize ou auto-grow) ;
  4. Vérifier le streaming et l'arrêt en smoke headless ; JS check.
- Vérification prévue : `node --input-type=module --check`, test headless,
  tests Python pack (non-régression).

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] Un seul bouton à état Envoyer/Arrêter avec icônes fonctionnelles.
- [ ] Textarea 3 lignes par défaut/min, 10 lignes max, scroll au-delà.
- [ ] Streaming, arrêt et Valider inchangés ; JS valide ; smoke OK.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit
      `[PRD-008/TICKET-02]`.

## Notes / décisions

À remplir à l'exécution.
