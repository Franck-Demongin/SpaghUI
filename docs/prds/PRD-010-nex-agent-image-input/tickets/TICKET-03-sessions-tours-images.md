# TICKET-03 — Sessions, tours et historique avec images

- PRD : PRD-010-nex-agent-image-input
- Statut : validé
- Dépend de : TICKET-02
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-010.

## Objectif (atomique)

Un tour de chat accepte 1–4 images jointes par asset, les persiste comme
métadonnées dans la session, et rejoue toutes les images de l'historique dans
les requêtes suivantes.

## Périmètre

- `routes.py` `/api/nex_agent/chat` : champ `attachments` = liste d'objets
  `{asset, label?}` (1–4) ; validation ID, asset existant, capacité vision du
  modèle/provider (refus explicite si non vision), erreurs 400 claires.
- `runtime.py` : normalisation/encodage des assets au moment du tour,
  construction du `ChatMessage` multimodal ; reconstruction de l'historique
  depuis les sessions en incluant les attachements de chaque message
  utilisateur ; toutes les images conservées tant que le message reste dans
  l'historique (20 messages max) ; aucune image dans `repair`/`finalize`.
- `sessions.py` : message utilisateur avec `attachments: [{asset, label,
  width, height, mime?}]` ; rétrocompatibilité messages sans champ ; aucune
  écriture base64 ; asset manquant → erreur explicite nommant l'asset.
- Tests sans réseau/GPU : 1/4 images acceptées, 0/5 refusées, modèle non vision
  refusé, asset invalide/absent, session persistée/rechargée avec métadonnées,
  rejeu historique (images des messages précédents présentes dans le payload),
  non-régression chat texte/tours/stop/stats.

Hors périmètre : UI (T04), normalisation (T02), port nœud/rendu auto.

## Plan d'attaque

- Faits : `start_turn` reconstruit `chat.history` avec `ChatMessage(role,
  content)` depuis sessions ; `_commit_turn` appelle `SessionStore.append_message`.
- Étapes :
  1. Étendre `SessionStore.append_message`/chargement des messages.
  2. Accepter/valider `attachments` côté route + runtime ; data URI à la volée.
  3. Rejouer l'historique avec images ; tests.
- Vérification prévue : `unittest` pack, sessions JSON inspectées.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] 1–4 images par message, toutes conservées et rejouées dans l'historique ;
      métadonnées seules en session ; asset manquant/invalide explicite.
- [ ] Modèle non vision refusé avant lancement du tour ; non-régression chat.
- [ ] Tests verts sans réseau ; gates pack + cœur.

## Notes / décisions

Implémenté : `attachments` 1–4 dans `/chat`/`start_turn`, validation asset et `vision_capable`, normalisation à la volée, métadonnées `{asset,label,width,height,mime}` dans les messages utilisateur (jamais base64), rejeu des images de tout l'historique, erreur asset manquant, tests `test_nex_agent_chat_images.py`.
