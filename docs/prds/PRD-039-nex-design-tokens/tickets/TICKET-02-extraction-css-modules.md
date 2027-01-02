# TICKET-02 — Extraire les blocs CSS des modules JS vers `nex-ui.css` + chargement partagé

- PRD : `PRD-039-nex-design-tokens`
- Statut : validé
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Super autonome (2027-01-02)** : PRD-039 auto-validé pour enchaînement
> des 3 PRDs ; validation définitive après IRL et accord explicite.

## Objectif (atomique)

Sortir les 7 blocs `style.textContent` des modules JS du pack vers
`web/assets/nex-ui.css` chargé par un helper partagé, avec rendu identique et
tests statiques migrés.

## Périmètre

- Créer `custom_packs/nex/web/assets/nex-ui.css` avec les 7 blocs déplacés,
  en sections commentées par propriétaire (node card, shell modale, atelier
  template, sélection, messages/pièces jointes, notifications, loader) ; le
  contenu démarre **à l'identique** (la migration tokens est T03).
- Créer `custom_packs/nex/web/shared/styles.js` :
  - `ensurePackStyles(documentRef = document)` idempotent, injecte des `<link
    rel="stylesheet">` vers `assets/tokens.css` puis `assets/nex-ui.css`
    (résolution par `import.meta.url`, même motif que `web/shared/icons.js`) ;
  - tolérant aux faux documents des tests headless (pas de crash si `head`
    ou `createElement` absents).
- Remplacer `ensureStyle()`/`style.textContent` dans
  `nex_agent/index.js`, `atelier-template.js`, `selection-bar.js`,
  `notifications.js`, `shared/message-attachments.js`,
  `shared/message-actions.js`, `nex_loader/index.js` par l'appel au helper.
- Adapter le garde-fou de structure `test_nex_web_structure.py` (nouveaux
  fichiers autorisés `web/assets/tokens.css`, `web/assets/nex-ui.css`,
  `web/shared/styles.js`).
- Migrer les tests statiques/headless qui asservissent le CSS embarqué
  (~60 fichiers lecteurs de sources JS) vers la lecture de `nex-ui.css` /
  `tokens.css` ; conserver chaque assertion de sens (sélecteurs/propriétés
  attendus), ne pas supprimer de couverture.
- Vérifier `node --check` et tests headless (les faux documents ne chargent pas
  de CSS : s'assurer que les tests ne dépendent plus de `style.textContent`).

Hors périmètre : remplacement des valeurs par des tokens (T03), thème/bascule
(T04), refactoring de la logique JS (PRD-040).

## Plan d'attaque

- Contexte / faits observés : 7 modules injectent leur CSS ; les tests lisent
  souvent le source JS (`INDEX.read_text()`) et cherchent des extraits CSS ;
  le helper d'icônes fournit déjà le motif `<link>` idempotent.
- Étapes :
  1. Copier chaque bloc CSS dans `nex-ui.css` (sections + commentaires
     d'origine), supprimer l'injection JS et brancher `ensurePackStyles()`.
  2. Créer `styles.js` et vérifier l'idempotence + compatibilité faux DOM.
  3. Recenser les tests qui échouent et migrer leur lecture vers les fichiers
     CSS (facteur commun de lecture `WEB / "assets" / "nex-ui.css"`).
  4. Passer `test_nex_web_structure.py` et `node --check` sur tous les JS.
- Vérification prévue : `custom_packs/tests` complet au vert ; test dédié
  vérifiant qu'aucun `style.textContent` n'existe plus dans `web/` (hors
  commentaires) ; revue visuelle IRL sombre sans changement.

## Critères d'acceptation

- [ ] PRD-039 validé par l'utilisateur (date) avant exécution.
- [ ] `nex-ui.css` contient tout le CSS pack, les 7 modules JS n'injectent
      plus de `<style>`.
- [ ] `web/shared/styles.js` idempotent, compatible tests headless.
- [ ] Tests statiques/headless migrés sans perte d'assertion ; gates
      `custom_packs/tests` + `node --check` au vert.
- [ ] Traces et commit atomique `[PRD-039/TICKET-02]`.

## Notes / décisions

- Autonome (super autonome) : livré et validé ; commit `d4fea58`.

- <Journal de reprise : ordre des sections, tests migrés, écarts constatés.>
