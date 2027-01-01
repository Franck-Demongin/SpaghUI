# TICKET-12 — Finitions Chat, tests de parité complémentaires, runtime et validation

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : T11
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation du PRD-029
> et accord explicite sur le retour IRL.

## Objectif (atomique)

Finaliser les détails visuels du Chat alignés sur les legacy, recopier le
runtime et livrer les traces/validations pour les tests IRL utilisateur.

## Périmètre

- Finitions Chat/gabarit : états vides/erreurs/statuts, alignement sidebar
  repliée, chips pièces jointes (image/texte) et boutons, ligne `tool_call:`,
  marqueurs de compaction, accessibilité (aria/roles/titres), cohérence
  visuelle du composer/bouton Envoyer/Arrêter et de la barre de statut.
- Tests : compléter `test_nex_agent_ui_chat_parity.py` (structure/DOM markers,
  sidebar repliée/état vide, chips), non-régression `custom_packs/tests` et
  `spaghui_app/tests`, `node --check`.
- Documentation : README pack (parité UI legacy), `CHANGELOG.md`, `STATUS.md`,
  PRD-029 (§5 retour IRL, §6 plan, §7 validation) ; consigner les résultats.
- Runtime : recopier `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide
  hors `__pycache__`) ; remettre la main pour tests IRL visuels (redémarrage).

Hors périmètre : cœur SpaghUI, Prompt/Code, nouveaux chantiers (PRD-030,
traduction legacy), push/PR sans accord.

## Critères d'acceptation

- [x] Finitions visuelles Chat/gabarit alignées sur les legacy, sans régression
      fonctionnelle.
- [x] Tests parité/finitions ajoutés/mis à jour ; gates complètes au vert.
- [x] Docs/PRD/tickets/STATUS à jour ; runtime recopié.
- [x] Tests IRL visuels remis à l'utilisateur ; commit
      `[PRD-029/TICKET-12]`.

## Notes / décisions

- **Amendement 2027-01-01 (capture IRL)** : défaut de hauteur `.nxa-pane-host`
  corrigé dans la coquille + `grid-template-rows:minmax(0,1fr)` dans le
  gabarit ; tests de régression ajoutés (`test_nex_agent_ui_shell.py`,
  `test_nex_agent_ui_chat_parity.py`) ; contrôle IRL visuel des trois onglets
  (Chat/Prompt/Code) à refaire après redémarrage.
- Finitions 2027-01-01 : toggle sidebar accessible (libellé/état `⟨`/`⟩`,
  styles de repli alignés sur `.nxa-code-bar`), titres des boutons New/Delete,
  tests de parité complétés. Gates : `custom_packs/tests` 417/417,
  `spaghui_app/tests` 183/183, `node --check` OK, `check_install.py --mode cuda
  --require-cuda` OK, lint brain 13 notes/0 erreur. Runtime recopié
  `custom_packs/nex/` → `data/custom_nodes/nex/` (diff vide hors `__pycache__`).
  Tests IRL visuels remis à l'utilisateur après redémarrage.
- **Validation IRL utilisateur 2027-01-01** : Chat propre et aligné (après
  correctif `.nxa-pane-host`) ; T12 clôturé, PRD-029 passé à `terminé`.

- Retour IRL 2027-01-01 : Chat fonctionnel (texte/image OK) ; UI à réaligner
  intégralement sur le langage visuel des ateliers legacy (T11/T12, pas un
  report).
