# TICKET-03 — UI à onglets et préservation de l'atelier Prompt

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : T01, T02
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-017 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Transformer la modale en shell à onglets d'ateliers avec état indépendant par
onglet, en préservant intégralement le comportement de l'onglet Prompt.

## Périmètre

- Shell de modale `nex_agent` : en-tête commun provider/modèle/thinking/
  sessions, barre d'onglets Prompt/Code, panneaux spécifiques par atelier
  (modules JS séparés sous `web/nex_agent/ateliers/`).
- État propre à chaque onglet : sessions/historique, session active, messages,
  tour en cours/streaming, composer, bouton Envoyer/Arrêter (tour de chat, pas
  run workflow), pièces jointes, approbations en attente.
- Onglet Prompt : comportement actuel conservé à l'identique (profils de sortie,
  finalisation/validation, Copier/Utiliser, `source_prompt`/`instructions`,
  images/vision, sessions `prompt` migrées, ouverture auto au run).
- Rendu des appels/résultats d'outils et modale d'approbation (3 options/2
  options), diff/aperçu pour les écritures ; rafraîchissement par polling sans
  mélanger les tours des autres ateliers.
- Sélection/litrage des sessions par atelier ; migration UI des anciennes
  sessions Prompt.
- Tests statiques JS + `node --check` + tests existants UI/images/sessions.

Hors périmètre : panneau Code dédié et validation (T04), outils Prompt,
Workflow atelier.

## Plan d'attaque

- Contexte / faits observés : `index.js` construit une modale unique avec
  `.nxa-head`, `.nxa-config`, `.nxa-inputs`, `.nxa-msgs`, `.nxa-compose` et un
  état `state` unique ; les modules ES relatifs sont déjà importés
  (`../shared/render-source.js`).
- Étapes :
  1. Extraire les briques UI communes (header, sessions, messages, compose,
     modale d'approbation) et le shell à onglets.
  2. Déplacer l'UI/état Prompt dans son module d'atelier sans changer son
     comportement.
  3. Ajouter l'état indépendant et les appels API scopés par atelier, puis le
     rendu des événements d'outils/HITL.
  4. Tester la non-régression Prompt, le multi-onglets et `node --check`.
- Vérification prévue : tests statiques UI + non-régression des tests
  `nex_agent_ui_images`/sessions/Prompt ; smoke modale avec deux ateliers.

## Critères d'acceptation

- [x] PRD-017 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] La modale affiche les onglets Prompt/Code avec état, sessions, composer et
      bouton Envoyer/Arrêter indépendants.
- [x] Le comportement de l'onglet Prompt est inchangé (tests existants au vert).
- [x] Les appels d'outils et demandes d'approbation sont visibles et actionnables
      sans bloquer les autres onglets.
- [x] JS valide (`node --check`) ; tests ajoutés/mis à jour ; commit
      `[PRD-017/TICKET-03]`.

## Notes / décisions

- Décision PRD : les paramètres provider/modèle/thinking sont communs en v1.
- Décision PRD : l'onglet actif n'altère pas le contrat de sortie `prompt` du
  nœud (atelier Prompt).

- Implémentation : shell à onglets dans `index.js`, module `web/nex_agent/ateliers/code.js` avec état/sessions/composer/bouton/approbations indépendants, rendu des événements outils et cartes d'approbation ; onglet Prompt conservé.
