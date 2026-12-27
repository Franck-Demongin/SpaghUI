# TICKET-02 — Transport multimodal et normalisation des images

- PRD : PRD-010-nex-agent-image-input
- Statut : validé
- Dépend de : TICKET-01
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-010.

## Objectif (atomique)

Les providers transportent des images dans les messages (OpenAI `image_url`
data URI et Ollama natif `images` base64), et les images d'assets SpaghUI sont
normalisées en taille/poids sans contrainte de ratio.

## Périmètre

- `providers/contracts.py` : support des pièces jointes dans `ChatMessage`
  (contenu multimodal ou champ `images`), `to_payload()` OpenAI-compatible ;
  `ChatSession.messages_payload` conserve l'historique multimodal.
- `providers/client.py` (`send_events`) : supprimer le rejet explicite des
  images ; construire les parts `{"type":"text"}` + `{"type":"image_url"}`
  (data URI) pour `openai-chat`/`polystrata`/`opencode`.
- `providers/ollama_native.py` : supprimer le rejet explicite ; s'appuyer sur
  `convert_messages` pour envoyer `images: [base64...]` par message.
- Module pack-local `images.py` (inspiré AI Studio `core/images.py`, MIT,
  notice si repris) : validation ID asset `[a-f0-9]{64}`, lecture asset
  SpaghUI, formats PNG/JPEG/WebP, orientation EXIF, normalisation RGB/RGBA,
  redimensionnement côté max 2048 px sans contrainte de ratio, poids encodé
  max 4 MiB (boucle qualité/redimensionnement si nécessaire), encodage data
  URI ; aucun base64 écrit sur disque.
- Tests sans réseau/GPU : payload OpenAI et Ollama natif mocké (assert data
  URI/base64), normalisation (paysage/portrait/carré, poids, alpha, EXIF,
  formats refusés), non-régression texte seul, historique multimodal.

Hors périmètre : persistance session/tours (T03), UI (T04), `repair`/`finalize`
avec images.

## Plan d'attaque

- Faits : `send_events` et `stream_ollama_native` lèvent sur `images` ;
  `ollama_native.convert_messages` gère déjà `image_url` → `images`.
- Étapes :
  1. Étendre contrats + payloads OpenAI/Ollama.
  2. Implémenter normalisation/data URI pack-locale.
  3. Brancher les adaptateurs et tests.
- Vérification prévue : `unittest` pack, payloads JSON inspectés.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] OpenAI-compatible : parts `text` + `image_url` data URI ; Ollama natif :
      `images` base64 ; plus de rejet PoC.
- [ ] Normalisation sans contrainte de ratio, bornes taille/poids respectées,
      formats standards gérés, erreurs explicites.
- [ ] Tests verts sans réseau ; gates pack + cœur.

## Notes / décisions

Implémenté : `ChatMessage.images` + contenu multimodal OpenAI (client) et `images` natif Ollama ; module `images.py` (assets `[a-f0-9]{64}`, PNG/JPEG/WebP, EXIF, max 2048 px, max 4 MiB, alpha→PNG sinon JPEG, sans ratio, data URI) ; tests `test_nex_agent_images.py` (7 tests).
