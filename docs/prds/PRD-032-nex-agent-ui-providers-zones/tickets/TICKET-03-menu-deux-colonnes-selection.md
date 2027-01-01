# TICKET-03 — Menu deux colonnes liées et sélection du couple provider/modèle

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : validé
- Dépend de : T02
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-032 révisé validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Rendre le menu deux colonnes dynamique et lié : providers à gauche, modèles du
provider sélectionné à droite, sélection du couple met à jour la session active
et ferme le menu.

## Périmètre

- Ouvrir/fermer le menu depuis le badge (clic, Entrée/Espace/ArrowDown) ;
  fermeture sur sélection couple, `Échap`, clic en dehors ; focus restitué au
  badge ; `aria-expanded`/`role=menu`/navigation flèches/Home/End/Entrée.
- Colonne providers : liste depuis `/api/nex_agent/providers`, sélection
  courante, état/erreur/warning ; clic/flèches changent le provider sélectionné
  et rechargent la colonne modèles **sans fermer** le menu.
- Colonne modèles : modèles du provider sélectionné uniquement
  (libellé/alias/provenance/état/erreur, sélection courante) ; états
  vides/erreur ; clic/Entrée sur un modèle applique le couple provider/modèle
  à la session active via le flux PRD-026 (Chat + ateliers portés), verrou
  tour actif, restauration en cas d'erreur, sans secret, puis ferme et rend le
  focus ; synchronisation avec `.nxa-config` conservée.
- Menu Thinking : niveaux acceptés du modèle (Server default + valeurs),
  sélection → applique `thinking` à la session active, ferme et rend le focus ;
  badge désactivé si non supporté ; clic/Échap/clic dehors/clavier.
- Tests headless/offline : ouverture/3 fermetures, liaison colonnes sans
  fermeture, sélection couple + thinking → session mise à jour + fermeture +
  focus, modèle indisponible/failed, verrou tour actif, clavier/a11y,
  non-régression Prompt/Code ; `node --check`.

Hors périmètre : retrait `.nxa-config`/Thinking (T04), footer/Settings (T04),
docs/runtime/IRL (T05).

## Critères d'acceptation

- [x] PRD-032 révisé validé par l'utilisateur avant exécution.
- [x] Menu deux colonnes liées fonctionnel, fermeture couple/Échap/clic dehors,
      sélection couple met à jour la session active, clavier/a11y/tests OK ;
      commit atomique `[PRD-032/TICKET-03]`.

## Notes / décisions (exécution)

- `index.js` : `applySelectionBarConfig(state, changes)` route Thinking seul
  (`kind="thinking"`) ou couple provider/modèle (`kind="pair"`) vers
  `handleSelectorChange(state, kind, override)` (override fusionné avec la
  config de session, reset thinking si hors `model.thinking.values`, mise à jour
  Chat/Prompt/Code via PRD-026, restauration en cas d'erreur).
- Callbacks `onSelectProviderModel`/`onSelectThinking` branchés sur
  `createSelectionBar` ; menus liés (clic provider → colonne modèles mise à jour
  sans fermer, clic modèle → émet puis ferme et focus badge), Thinking
  (`Server default` + valeurs, désactivé si non supporté), `Échap`/clic dehors,
  clavier (ArrowDown/Right/Esc), modèles `failed` désactivés, option `disabled`
  ferme/empêche l'ouverture, bouton `⋮` mock `aria-disabled`.
- Tests : `nex_agent_selection_bar_check.mjs` étendu (ouverture/fermeture,
  liaison colonnes, callbacks pair/thinking, focus, clavier, mock options,
  disabled) + contrats statiques index (callbacks, override pair/thinking).
