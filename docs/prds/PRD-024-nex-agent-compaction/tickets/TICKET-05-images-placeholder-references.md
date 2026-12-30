# TICKET-05 — Images : références au résumé et placeholder hors-vision

- PRD : `PRD-024-nex-agent-compaction`
- Statut : à faire
- Dépend de : T02
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-024 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif

Appliquer la politique images PI : images conservées dans la projection active
puis sorties au résumé avec références assets, et placeholder hors-vision au
lieu du refus de session.

## Périmètre

- Compaction : les images des messages résumés ne sont plus envoyées au modèle
  (assets conservés dans `data/assets`) ; le résumé porte les références
  `asset`/label/étape (format T02) ; images des messages conservés inchangées.
- Runtime/vision : si l'historique contient des images et que le modèle ne
  supporte pas la vision → placeholder explicite `[image — asset <label>]`
  dans le message envoyé + avertissement UI (via payload/champ dédié) au lieu
  du refus actuel de la session ; refus conservé pour l'ajout de **nouvelles**
  pièces jointes non-vision ; images automatiquement restaurées si on rebascule
  sur un modèle vision.
- UI : avertissement visible (non bloquant) quand placeholder appliqué ;
  tests statiques/Node.
- Tests sans GPU : projection avec images/placeholder selon capacité vision,
  résumé références assets, bascule vision→non-vision→vision, refus nouvelles
  pièces jointes, non-régression PRD-010.

Hors périmètre : resize/format images (déjà fait), UI compaction globale (T06).

## Plan d'attaque

- Contexte : `runtime.py` `history_has_images`/`normalize_asset`, `images.py`,
  PRD-010 ; ETUDE-004 §2.5/§5 n° 3,8.
- Étapes : politique projection images → placeholder/avertissement →
  références résumé (avec T02) → tests UI/runtime.
- Vérification prévue : tests unitaires runtime/session + UI statique.

## Critères d'acceptation

- [ ] PRD-024 validé par l'utilisateur (date) avant exécution.
- [ ] Images sorties au résumé avec références asset/label/étape (pas de
      base64/asset perdu).
- [ ] Hors-vision : placeholder + avertissement UI, refus seulement nouvelles
      pièces jointes, retour auto en vision.
- [ ] Tests ajoutés ; gates `custom_packs/tests`, `spaghui_app/tests`,
      `node --check`.
- [ ] Commit atomique `[PRD-024/TICKET-05]`.

## Notes / décisions
