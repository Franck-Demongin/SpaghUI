# TICKET-02 — Backend : identifiants de message, troncature et édition atomique

- PRD : `PRD-035-nex-agent-chat-message-actions`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-035 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Exposer l'`entry_id` des messages utilisateur affichés et fournir une route
d'édition qui tronque canoniquement l'historique depuis ce message puis relance
une génération sur le contenu modifié, sans mutation en cas d'erreur de
validation.

## Périmètre

- `custom_packs/nex/nex_agent/context_projection.py` : ajouter un champ additif
  `entry_id` aux items `role=user` dérivés (identifiant de l'entrée canonique).
- `custom_packs/nex/nex_agent/sessions.py` : primitive de troncature depuis un
  `entry_id` utilisateur (retire cible + tout ce qui suit, compactages
  compris ; conserve l'antérieur), sans changer le schéma v2.
- `custom_packs/nex/nex_agent/runtime.py` : méthode d'édition/relance
  propriétaire de l'atelier avec gardes (session/atelier, cible user existante,
  message borné non vide, aucun tour actif, validation provider/modèle/vision),
  conservation des pièces jointes de la cible, persistance du message édité
  dans l'historique tronqué, démarrage du tour, audit `edit_message`,
  `updated_at`/cache via `save`.
- `custom_packs/nex/nex_agent/routes.py` : route **générique scopée atelier**
  `POST /api/nex_agent/<atelier>/session/edit` (body
  `{session_id, entry_id, message}` → `{session, turn}` avec erreurs HTTP
  cohérentes) ; Chat est le premier usage, aucun code spécifique Chat.
- `custom_packs/tests` : tests Python sans GPU (store/projection/runtime/route
  avec provider + turn runner mockés).

Hors périmètre : UI édition/copie (T01/T03), suppression des assets du disque,
changement de titre, Prompt/Code legacy, modification du protocole `/chat` et
`/poll`.

## Plan d'attaque

- Contexte / faits observés : `derive_display_messages` agrège les réponses
  assistant mais ne retourne pas d'id pour les messages user ; `SessionStore.save`
  dérive `messages`/`compactions`/`resources` et invalide le cache ;
  `AgentRuntime` garde déjà les tours actifs pour config/rename/delete ; les
  compactages sont des entrées de `record["entries"]` ; `start_turn` ajoute
  l'entrée user dans `_run_turn` (persistance au commit).
- Étapes :
  1. Exposer `entry_id` additif sur les messages user dérivés.
  2. Implémenter la troncature (retourne les entrées retirées ou métadonnées)
     et vérifier compactages avant/après cible.
  3. Implémenter l'édition runtime : validation complète avant mutation,
     troncature + réinsertion persistée du message user édité (contenu +
     pièces jointes de la cible), puis démarrage du tour sans duplication de
     l'entrée user ; en cas d'échec de démarrage après acceptation, conserver
     le message édité et l'historique tronqué ; erreurs de validation laissent
     la session intacte.
  4. Route API + tests des cas nominal et erreurs (cible invalide/assistant,
     tour actif, message vide/trop long, vision, rollback validation, échec
     génération, audit/cache/liste).
- Vérification prévue : tests unitaires Python ciblés puis gate
  `custom_packs/tests` ; aucun GPU requis (factory/turn runner mockés).

## Critères d'acceptation

- [ ] PRD-035 validé par l'utilisateur (date) avant exécution.
- [ ] `messages` dérivés exposent `entry_id` pour chaque message user sans
      casser les consommateurs existants.
- [ ] Troncature sûre : entrées cible et postérieures supprimées, compactages
      postérieurs supprimés, antérieurs conservés, `messages`/`compactions`/
      `resources` cohérents.
- [ ] Route d'édition : validations sans mutation, garde tour actif, pièces
      jointes conservées, titre inchangé, `{session, turn}` exploitable,
      message édité conservé si la génération échoue, audit/cache à jour.
- [ ] Tests ajoutés/mis à jour + gates `custom_packs/tests` au vert.
- [ ] Traces mises à jour et commit atomique `[PRD-035/TICKET-02]`.

## Notes / décisions

- `entry_id` additif dans `derive_display_messages`, `SessionStore.truncate_from_entry`, `AgentRuntime.edit_user_message` (validation/rollback, pré-insertion persistée, `start_turn` sans doublon via `_existing_user_entry_id`, audit `edit_message`, `{session, turn}`) et route générique `POST /api/nex_agent/<atelier>/session/edit` ; tests Python dédiés ; commit `2471a48`. Points à trancher à l'implémentation :
  forme exacte de la réponse `{session, turn}` et mécanisme d'insertion du
  message user édité sans doublon dans `_run_turn`.
