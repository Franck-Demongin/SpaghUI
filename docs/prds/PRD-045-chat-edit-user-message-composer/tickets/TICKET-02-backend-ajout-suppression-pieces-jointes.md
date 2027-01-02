# TICKET-02 — Backend : accepter et valider les pièces jointes à l'édition

- PRD : `PRD-045-chat-edit-user-message-composer`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : PRD-045 validé le 2027-01-02 (mode autonomie).

## Objectif (atomique)

Étendre `edit_user_message` et la route `POST /api/nex_agent/<atelier>/session/edit`
pour accepter une liste optionnelle `attachments` (ajout/suppression dans la
limite 4), validée avant toute mutation, tout en conservant la sémantique
d'édition PRD-035.

## Périmètre

- `custom_packs/nex/nex_agent/session_ops.py` (`edit_user_message`) :
  - champ `attachments` optionnel : **absent** = pièces jointes de la cible
    recopiées (comportement PRD-035) ; **fourni** (liste, dont `[]`) = remplace
    la liste du message édité ;
  - validation avant mutation via la pipeline partagée
    (`validate_attachments` / `attachment_factory().adapt_all` ou équivalent
    existant) : liste de descripteurs valides, max 4, formats supportés
    (images PNG/JPEG/WebP via asset existant, textes `.txt/.md/.json/.csv/.yaml/.yml/.xml/.log`
    via `store_key` existant), refus PDF/binaires/inconnus, capacité `vision`
    (images refusées si modèle non-vision ; liste vide ou texte accepté) ;
    erreurs explicites en 400 sans mutation ;
  - métadonnées persistées cohérentes avec les messages existants (images :
    `asset`, `label`, dimensions/mime normalisés ; textes : `kind:"text"`,
    `store_key`, `label`, taille) — réutiliser la normalisation de
    `turn_runner`/`attachment_factory` et vérifier le replay/affichage ;
  - conserver : troncature depuis `entry_id`, nouveau message utilisateur avec
    nouvelles pièces, `start_turn` sur ce message, audit `edit_message`, titre
    inchangé, `updated_at`/cache de sessions, rollback si `start_turn` échoue,
    message édité conservé si la génération échoue ensuite ;
  - réponse `{session, turn}` inchangée ; session v2 inchangée.
- `custom_packs/nex/nex_agent/routes.py` (`/session/edit`) :
  - transmettre `attachments` au runtime uniquement si la clé est présente dans
    le body JSON (distinguer absent vs `[]`) ; body PRD-035 sans `attachments`
    reste valide ; erreurs 400 propres.
- Tests ciblés :
  - `custom_packs/tests/test_nex_agent_message_edit.py` : cas existants
    (compat sans `attachments`) + ajout/liste mixte, remplacement, suppression
    `[]`, limite 4, asset/store_key invalide, format PDF refusé, vision off
    avec image refusée / texte ou liste vide accepté, rollback démarrage,
    erreur génération conservant nouvelles pièces, audit/liste/cache, route
    forwards + absence de clé = préservation ;
  - `custom_packs/tests/test_nex_agent_attachments.py` /
    `test_nex_agent_chat_images.py` si la validation partagée est touchée ;
  - aucune régression des tests headless (non exécutés dans ce set ciblé).

Hors périmètre : UI (T01/T03), nouveau format/PDF, nettoyage des assets,
changement du schéma de session ou du protocole `/poll`/`/chat`, Prompt/Code
legacy.

## Plan d'attaque

- Contexte / faits observés : `edit_user_message` copie actuellement
  `target.get("attachments")`, valide provider/modèle/vision sur ces pièces,
  tronque, ajoute le message, audite et démarre le tour ; la route ne transmet
  pas `attachments` ; `start_turn`/`turn_runner` adapte déjà les descripteurs
  via `attachment_factory()`.
- Étapes : ajouter un sentinel/option pour distinguer absence et liste fournie
  ; valider/normaliser la liste avant troncature ; brancher route + persistance
  + démarrage ; étendre les tests backend ciblés.
- Vérification prévue (commandes ciblées) :
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_message_edit.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_attachments.py'`
  - `.venv/bin/python -m unittest discover -s custom_packs/tests -p 'test_nex_agent_chat_images.py'`
  - `.venv/bin/python scripts/check_status.py`

## Critères d'acceptation

- [x] PRD-045 validé par l'utilisateur le 2027-01-02.
- [x] `attachments` optionnel : absent = conservé (compat PRD-035), fourni =
      remplace (dont `[]`).
- [x] Validation avant mutation : max 4, types/extensions, assets/store_keys,
      PDF refusé, vision off ; erreur 400 sans changement de session.
- [x] Métadonnées persistées cohérentes et rejouées ; troncature, audit, titre,
      rollback et échec génération conformes PRD-035 ; réponse `{session, turn}`
      inchangée.
- [x] Tests backend ciblés au vert ; notes ticket + `STATUS.md` à jour.
- [x] Commit atomique référencé `[PRD-045/TICKET-02]`.

## Notes / décisions

- Implémenté le 2027-01-02 : sentinel `_ATTACHMENTS_UNSET` dans
  `edit_user_message` (champ absent = pièces de la cible conservées ; liste
  fournie dont `[]` = remplace), validation via la pipeline
  `attachment_factory().adapt_all` avant mutation (max 4, descripteurs,
  formats/PDF, vision) et persistance des métadonnées adaptées ; route
  `/session/edit` ne transmet `attachments` que si la clé est présente
  (compatibilité PRD-035) ; tests `test_nex_agent_message_edit.py` étendus
  (ajout mixte, suppression, validation fake + vraie factory, vision,
  rollback, erreur génération, route présent/absent/vide/invalide) ;
  `test_nex_agent_attachments.py` et `test_nex_agent_chat_images.py` au vert,
  `check_status.py` OK.
