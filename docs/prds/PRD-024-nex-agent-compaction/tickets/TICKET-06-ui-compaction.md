# TICKET-06 — UI : commande /compact, marqueur et état de compaction

- PRD : `PRD-024-nex-agent-compaction`
- Statut : à faire
- Dépend de : T03
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-024 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Exposer la compaction dans l'UI Prompt/Code : commande manuelle
`/compact [instructions]`, marqueur de compaction dans l'historique et état
en cours/échec.

## Périmètre

- Composer Prompt + Code : intercepter `/compact` et `/compact <instructions>`
  localement (jamais envoyé au modèle) ; appeler la route scoped ; feedback
  succès (tokens avant/après/réduction) ou erreur ; refus propre si tour actif.
- Historique : marqueur/carte non-modèle « Contexte compacté : X → Y tokens
  (≈ −Z %) » entre messages concernés (sans contenu modèle dans innerHTML ;
  textContent) ; ligne de stats/fenêtre inchangée ; état compaction visible
  dans la bottom bar pendant l'opération ; rafraîchissement session.
- Tests statiques/Node (interception commande, marqueur, états, absence
  d'envoi comme message) + `node --check`.

Hors périmètre : surcharge UI de fenêtre, toggle auto, refonte du layout.

## Plan d'attaque

- Contexte : UI Prompt `index.js` (composer/poll/status), Code `ateliers/code.js`,
  routes compact T03, `context-stats.js` ; précédents `/compact` PI.
- Étapes : validation commande → appel route → rendu marqueur/feedback →
  tests statiques/Node.
- Vérification prévue : tests UI statiques + Node + non-régression UI.

## Critères d'acceptation

- [ ] PRD-024 validé par l'utilisateur (date) avant exécution.
- [ ] `/compact [instructions]` fonctionne en Prompt et Code sans devenir un
      message ; feedback et marqueur historique corrects.
- [ ] Tests ajoutés ; gates `custom_packs/tests`, `spaghui_app/tests`,
      `node --check`.
- [ ] Commit atomique `[PRD-024/TICKET-06]`.

## Notes / décisions
