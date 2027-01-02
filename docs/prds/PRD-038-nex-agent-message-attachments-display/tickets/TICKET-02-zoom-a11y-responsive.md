# TICKET-02 — Zoom images, accessibilité, responsive et tests

- PRD : `PRD-038-nex-agent-message-attachments-display`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-038 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Ajouter la visionneuse agrandie des images depuis la popover de pièces jointes
et verrouiller clavier/accessibilité/responsive par des tests headless.

## Périmètre

- `message-attachments.js` : clic vignette image → overlay/lightbox
  `role="dialog"` `aria-modal="true"` affichant `GET /api/assets/<asset>/image`
  (fit viewport ~90vw/85vh), nom de fichier, bouton fermer, clic image/bouton
  pour basculer ajusté / taille réelle (scroll), `Échap`/clic fond ferment la
  visionneuse et restituent le focus (vignette/popover), aucun nouvel onglet.
- Accessibilité clavier : focus initial popover, navigation Tab, Échap,
  `aria-expanded`/`aria-controls`, labels/tooltips anglais, focus trap dans la
  visionneuse, `prefers-reduced-motion`, fermeture cohérente.
- Responsive/étroit : ancrage/clamp popover, visionneuse dans le viewport sans
  masquer composer/rail, sidebar ouverte/repliée ; tests géométrie.
- Tests headless/statiques : ouverture/fermeture/zoom image, clavier/focus,
  aria, responsive, absence de régression popover/liste/actions/rail.

Hors périmètre : zoom avancé (molette/pincement/pan), vignettes par type de
document, docs/runtime/gates (T03), backend.

## Critères d'acceptation

- [x] PRD-038 validé par l'utilisateur (2027-01-02) avant exécution.
- [ ] Clic vignette ouvre la visionneuse grand format avec zoom ajusté/taille
      réelle, fermeture Échap/fond/bouton, focus restitué, pas de nouvel onglet.
- [ ] Clavier/aria/focus trap et responsive validés en headless ; aucune
      régression popover/actions/rail/composer.
- [ ] Tests ajoutés/mis à jour + gates ciblées/full au vert ; commit atomique
      `[PRD-038/TICKET-02]`.

## Notes / décisions

- Visionneuse zoom `role="dialog"` `aria-modal`, fit/taille réelle, `Échap`/backdrop/fermer, focus trap et restitution, responsive viewport étroit, fallback erreur ; tests headless/statiques complétés ; commit `4bb088f`.
