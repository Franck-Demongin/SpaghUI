# TICKET-05 — Pièces jointes : pipeline commun et adaptateurs texte

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Poser un pipeline de pièces jointes commun (interface, factory, registre) avec
adaptateur texte v1 et adaptateur image existant, stockage réutilisant le cœur
et métadonnées additives de session.

## Périmètre

- `custom_packs/nex/nex_agent/attachments.py` (nouveau, ou package) :
  - interface `AttachmentAdapter` (détection format, validation,
    normalisation) + `AttachmentFactory` + registre par extension/MIME ;
  - adaptateur texte v1 : `.txt`, `.md`, `.json`, `.csv`, `.yaml`, `.yml`,
    `.xml`, `.log` ; validation UTF-8, refus binaire/nul, taille ≤ 1 Mo,
    normalisation en texte avec en-tête nom/type, seuil de troncature explicite
    pour le contexte ;
  - adaptateur image : enveloppe le pipeline existant (`images.py`,
    PNG/JPEG/WebP, `data/assets`, max 4) sans le casser ;
  - refus explicite PDF et formats non supportés (message clair).
- Upload/lecture : réutiliser `POST /api/files` du cœur (`spaghui_app/media_files.py`,
  hash + extension dans `data/files`, ≤ 32 Mo) et la lecture via
  `media_files.upload_path` ; **aucune modification du cœur**. Validation de la
  clé et du nom de fichier côté pack.
- Session/contexte/runtime : métadonnées **additives** dans le record de session
  (clé store, nom, type, taille, texte adapté/référence) ; injection dans le
  contexte du message et références de ressources/compaction alignées sur le
  traitement des images (PRD-024/025) ; max 4 pièces jointes par message.
- Tests offline : sélection d'adaptateur, refus type/taille/PDF/binaire,
  upload hashé + relecture, métadonnées additives et sessions legacy tolérées,
  contexte texte + images existant, compaction/ressources.

Hors périmètre : UI composer/chips (T09), PDF/Office/archives, OCR, upload
audio/vidéo, modification de `spaghui_app/media_files.py`.

## Plan d'attaque

- Contexte / faits observés : `images.py` valide `data/assets` et normalise via
  Pillow ; `chat` route transmet déjà `attachments` au runtime
  (`routes.py:228`) ; `media_routes.py:78` expose `POST /api/files` (réponse
  `{"key": ...}`) et `media_files.upload_path(key)` vérifie le format de clé ;
  pipeline images actuel dans `runtime.py` (`attachments` du tour/historique).
- Étapes : définir l'interface et le registre → implémenter les adaptateurs →
  brancher l'upload/lecture cœur (sans le modifier) → intégrer métadonnées,
  contexte et ressources → tests.
- Vérification prévue : tests qui échouent si un PDF/binaire est accepté, si un
  fichier > 1 Mo passe, si les images historiques changent de forme, ou si une
  session sans pièces jointes n'est plus lisible.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] `AttachmentAdapter` + factory + registre opérationnels ; ajouter un
      format = nouvel adaptateur sans modifier le pipeline.
- [x] Texte v1 et images fonctionnent via le même pipeline ; PDF/binaires/trop
      gros refusés explicitement.
- [x] Stockage réutilise `POST /api/files`/`data/files` sans modification du
      cœur ; aucune clé/secret écrit dans sessions/logs.
- [x] Métadonnées de session additives, sessions legacy et pipeline image
      existant sans régression ; contexte/compaction cohérents.
- [x] Tests ajoutés ; gates `custom_packs/tests`, `spaghui_app/tests` au vert.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket.
- [x] Commit atomique référencé `[PRD-029/TICKET-05]`.

## Notes / décisions

- Formats texte exacts et seuil de troncature : proposition du PRD §5 point 5,
  ajustables sans changer l'interface.
