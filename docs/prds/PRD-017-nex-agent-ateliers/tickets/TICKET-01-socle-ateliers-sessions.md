# TICKET-01 — Socle ateliers, sessions et tours isolés

- PRD : `PRD-017-nex-agent-ateliers`
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-017 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Introduire le contrat d'atelier et isoler sessions, tours et événements par
atelier, avec migration des sessions existantes vers `prompt`.

## Périmètre

- Modèle d'atelier serveur (`prompt`, `code`) : identifiant, libellé, prompt
  système, allowlist/outils, politique d'approbation, schéma de session.
- Session : champ `atelier` (défaut `prompt`), stockage par atelier
  (`data/nex_agent/sessions/<atelier>/` ou équivalent validé), migration
  automatique/one-shot des anciennes sessions vers `prompt`.
- Runtime : tours, polling, arrêt et événements `tool_call`/`tool_result`
  scopés par atelier et session ; endpoints `/api/nex_agent/<atelier>/...`
  (ou champ atelier validé côté serveur) ; pas de fuite d'état entre ateliers.
- Audit minimal dans la session (appels d'outils, approbations, horodatage) ;
  compatibilité sessions existantes et `session_id` du nœud.
- Tests : création/listage/suppression de sessions par atelier, migration,
  impossibilité de lire/arrêter une session d'un autre atelier, non-régression
  routes Prompt.

Hors périmètre : exécution d'outils (T02), UI à onglets (T03), outils Code
(T04), provider/modèle par atelier.

## Plan d'attaque

- Contexte / faits observés : `sessions.py` stocke un JSON par session avec
  `id/provider/model/thinking/prompt_profile/messages` ; `runtime.py` garde les
  tours en mémoire par `turn_id` et lie chaque tour à une session ; `routes.py`
  expose `/api/nex_agent/*` sans notion d'atelier.
- Étapes :
  1. Définir le contrat d'atelier et le registre côté `nex_agent/ateliers/`.
  2. Ajouter `atelier` aux sessions, namespacer le stockage et migrer les
     anciennes sessions vers `prompt`.
  3. Scoper tours/polling/stop/sessions par atelier et valider côté serveur.
  4. Ajouter l'audit d'événements de session (compatible sessions existantes).
  5. Adapter routes/runtime sans changer le comportement Prompt par défaut.
- Vérification prévue : tests unitaires de migration, d'isolation entre
  ateliers et de non-régression des routes/sessions Prompt.

## Critères d'acceptation

- [x] PRD-017 validé par l'utilisateur (2026-12-29) avant exécution.
- [x] Sessions et tours isolés par atelier ; aucune session Prompt visible dans
      Code et inversement.
- [x] Anciennes sessions migrées vers l'atelier `prompt`.
- [x] Audit stocké sans secret et compatible avec les sessions existantes.
- [x] Tests ajoutés/mis à jour ; suites `custom_packs/tests` (182) au vert.
- [x] Traces PRD/ticket/STATUS/CHANGELOG mises à jour ; commit
      `[PRD-017/TICKET-01]`.

## Notes / décisions

- Décision PRD : ateliers = entités indépendantes pour l'état ; le code des
  briques reste partagé.
- Provider/modèle/thinking communs en v1.

- Implémentation : `ateliers/` (contrat + registres Prompt/Code), sessions namespacées (`sessions/code/`, legacy racine = Prompt), routes scopées `/api/nex_agent/<atelier>/...` + compatibilité routes historiques Prompt, audit de tour dans les sessions.
