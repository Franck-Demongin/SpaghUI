# TICKET-01 — Helpers partagés `http.js`/`format.js` et suppression des doublons

- PRD : `PRD-040-nex-agent-ui-refactor`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-040 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Centraliser les utilitaires dupliqués (`fetchJSON`, `postJSON`, `esc`,
`formatDuration`, `statsLine`, `appendStats`, `turnStatusText`) dans
`web/nex_agent/shared/http.js` et `format.js`, et supprimer les copies locales
sans changer l'UI.

## Périmètre

- `web/nex_agent/shared/http.js` :
  - `fetchJSON(path, options)` avec comportement d'erreur unique ;
    documenter/handler la tolérance historique `data.error && !("providers" in
    data)` de `index.js` si elle est encore requise par un appelant
    (option explicite ou fonction distincte, pas de divergence silencieuse) ;
  - `postJSON(path, body)`.
- `web/nex_agent/shared/format.js` :
  - `esc(value)` ;
  - `formatDuration(seconds)` (identique actuel) ;
  - `statsLine(stats, labels)` / `appendStats(container, stats, labels)` avec
    labels FR/EN fournis par l'atelier (ou constantes exportées) pour rendre
    exactement le texte actuel de Prompt/Code (FR) et Chat (EN) ;
  - `turnStatusText(turn, { localModel, labels })` préservant les libellés
    FR (Prompt/Code) et EN (Chat), y compris les phases
    `loading/starting_server/loading_model/thinking/tool/generating/stopping/
    awaiting_confirmation/compaction`.
- Remplacer les définitions locales dans `web/nex_agent/index.js`,
  `web/nex_agent/ateliers/chat.js`, `web/nex_agent/ateliers/code.js` par des
  imports ; supprimer les copies devenues mortes.
- Tests : tests Node unitaires des helpers (dont cas limites durée/tokens/
  statuts) ; tests statiques existants qui cherchaient ces fonctions dans
  `index.js`/`chat.js`/`code.js` migrés vers les nouveaux modules ; tests
  headless existants conservés.
- Mettre à jour le garde-fou structurel si nécessaire (nouveaux fichiers dans
  `nex_agent/shared/`).

Hors périmètre : extraction de l'atelier Prompt (T02), contrôleur session/tour
(T03), rendu messages (T04), tout changement de comportement ou de texte UI.

## Plan d'attaque

- Contexte / faits observés : `fetchJSON`/`postJSON`/`formatDuration`/
  `statsLine`/`appendStats`/`turnStatusText` existent en 3 exemplaires avec
  des variantes FR/EN et une tolérance d'erreur différente dans `index.js`.
- Étapes :
  1. Extraire les helpers avec API compatible et labels paramétrés.
  2. Remplacer dans les 3 fichiers, vérifier `node --check`.
  3. Ajouter les tests unitaires (prouver qu'ils échouent si un helper change
     de sortie) et migrer les assertions statiques de présence.
  4. Vérifier `grep` : plus de définition locale dupliquée hors tests.
- Vérification prévue : `node --check`, tests Node/headless,
  `custom_packs/tests` complet, revue des textes FR/EN à l'IRL.

## Critères d'acceptation

- [ ] PRD-040 validé par l'utilisateur (date) avant exécution.
- [ ] Helpers uniques dans `shared/http.js` et `shared/format.js`, plus de
      copies locales.
- [ ] Textes/libellés FR/EN strictement identiques ; tests unitaires ajoutés
      et tests existants migrés sans perte de couverture.
- [ ] Gates `custom_packs/tests`, `node --check` au vert ; traces et commit
      atomique `[PRD-040/TICKET-01]`.

## Notes / décisions

- Super autonome : livré et validé ; commit `366810c`.

- <Journal de reprise : traitement de la tolérance d'erreur, jeu de labels.>
