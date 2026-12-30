# TICKET-01 — Backend : appartenance des sessions à l'atelier et mise à jour de configuration

- PRD : `PRD-026-nex-agent-session-ownership`
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-30

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant validation explicite du
> PRD-026.

## Objectif (atomique)

Permettre la mise à jour persistée de la configuration d'une session scopée par son atelier propriétaire, avec validation et verrou de tour actif.

## Périmètre

- `SessionStore` / `AgentRuntime` : opération de mise à jour de config
  (`provider/model/thinking/prompt_profile`), validation via les règles
  provider/modèle/thinking/profil existantes, sauvegarde immédiate, retour du
  record décoré complet.
- Vérification explicite que la session existe et appartient à l'atelier ciblé
  pour config/lecture/tour/compact/suppression/HITL (compléter les contrôles
  manquants côté runtime/store).
- Refus si un tour est actif sur cette session.
- Route scopée `POST /api/nex_agent/<atelier>/session/config` (corps
  `{session_id, provider, model, thinking, prompt_profile?}`, champs absents
  conservant la valeur courante si défini ainsi dans le plan).
- Tests sans GPU dédiés.

Hors périmètre : refonte UI, suppression des champs du nœud, changement du
contrat `/chat`, suppression des routes legacy (T02/T03).

## Plan d'attaque

- Contexte / faits observés : `start_turn`/`_commit_turn` sont aujourd'hui les
  seuls writers de config ; `save()` persiste le record complet ; les routes
  scopées existent dans `routes.py` mais aucune route de config ; `get`/`require`
  filtrent déjà par atelier, à vérifier sur tous les chemins.
- Étapes :
  1. Ajouter la méthode runtime de mise à jour config (session + atelier,
     validation provider/modèle/thinking/profil, refus si tour actif, save).
  2. Ajouter la route scopée et les erreurs HTTP explicites.
  3. Vérifier/compléter l'appartenance atelier sur toutes les opérations
     session.
  4. Écrire les tests : persistance JSON immédiate, validation, mauvais atelier,
     tour actif refusé, record décoré retourné.
- Vérification prévue : `test_nex_agent_session_config.py` (ou fichier voisin)
  échoue avant le code puis passe ; suite `custom_packs/tests`.

## Critères d'acceptation

- [x] PRD parent validé par l'utilisateur (2026-12-30) avant exécution.
- [x] La config modifiée est écrite dans le JSON de session et relue à l'identique.
- [x] Provider/modèle/thinking/profil invalides rejetés sans mutation.
- [x] Session d'un autre atelier rejetée ; tour actif rejeté.
- [x] La route retourne le record complet décoré.
- [x] Gate(s) du projet au vert : `custom_packs/tests`, `spaghui_app/tests`.
- [x] Tests ajoutés/mis à jour.
- [x] Traces mises à jour : `STATUS.md`, PRD (décisions/§), `CHANGELOG.md` si
      notable.
- [x] Commit atomique référencé `[PRD-026/TICKET-01]`.

## Notes / décisions

- Livré : `AgentRuntime.update_session_config` (validation provider/modèle/thinking/profil,
  appartenance atelier, refus tour actif, sauvegarde immédiate, record décoré),
  route `POST /api/nex_agent/<atelier>/session/config` (body partiel accepté).
- Tests : `test_nex_agent_session_config.py` (3 tests) ; `custom_packs/tests` 326/326.
