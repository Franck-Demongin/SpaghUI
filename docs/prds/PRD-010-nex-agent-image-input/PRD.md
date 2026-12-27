# PRD-010 — `nexAgent` : ingestion d'images dans la conversation (sélecteur éditeur + vision)

- Référence : PRD-010
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé
- Date d'ouverture : 2026-12-27
- Validé par l'utilisateur le : 2026-12-27
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-010/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-27, tous les
> tickets exécutés et validés ; PRD terminé.

## 1. Contexte et objectif

`nexAgent` (PRD-007 à PRD-009 terminés) sait discuter multi-tour, améliorer des
prompts (text, Ideogram 4.6 JSON, FIBO 2.0 VGL) et conserver des sessions dans
`data/nex_agent/sessions/`. Il ne peut pas encore recevoir d'image.

Objectif : fournir à l'agent **1 à 4 images par message** via un **sélecteur
d'image dans l'éditeur** (dialogue fichier du navigateur/OS, upload/glisser-
déposer), pour :
- modifier/corriger un prompt ou une image de départ dans une conversation qui
  perdure entre les générations ;
- réinjecter **manuellement** le résultat d'un rendu comme nouvelle pièce
  jointe (comparaison/correction) ;
- utiliser une image comme source d'inspiration.

Le rendu automatique des images du workflow n'est pas capturé : l'utilisateur
réinjecte le fichier de son choix via le sélecteur.

Faits/contraintes vérifiés :

- SpaghUI expose déjà le store d'assets : `POST /api/assets` (upload
  octet-stream, `data/assets/<sha256>.png` content-addressed),
  `GET /api/assets/<id>/preview|image|mask`, `POST /api/assets/pick` (dialogue
  natif **Tkinter**, non retenu ici). `nexLoader` en est le précédent UI.
- Sessions : JSON `data/nex_agent/sessions/` ; 50 sessions / 20 messages max ;
  messages `{role, content, reasoning?, stats?}` ; les attachements ne sont pas
  persistés aujourd'hui.
- Providers : `ChatMessage.content` est une chaîne ; `providers/client.py
  send_events` et `providers/ollama_native.py stream_ollama_native` rejettent
  explicitement les images (`"Les pièces jointes image ne sont pas prises en
  charge par ce PoC."`). `ollama_native.convert_messages` sait déjà convertir
  un contenu OpenAI `image_url` en `images` natif Ollama (base64). AI Studio
  fournit `core/images.py` (MIT, même auteur) : data URI, contenu multimodal
  OpenAI, attestations.
- Capacités : `providers/config.py::CapabilitiesSpec` contient
  `streaming/tools/usage/seed/temperature/thinking`, **pas de `vision`**.
- PolyStrata (vérifié dans `~/Dev/PolyStrata`) : `strata.py serve --profile
  CONFIG` n'a pas de drapeau `--vision` ; la vision se configure dans le run
  config du modèle (`"vision"` section, `strata launch --vision on|gpu|cpu|off`
  ou setup `--vision yes|no|gpu|cpu`), et le serveur ajoute `--vision` à
  l'engine si la section existe. Le serveur expose `modalities.vision` dans
  `/props`, `images` dans `/health`, `architecture.input_modalities` dans
  `/v1/models` ; il accepte les parts OpenAI `image_url` (base64/URL) via
  `strata-vision` et refuse les images si démarré sans le lecteur. Les profils
  locaux nemochonk et qwen4 iq4_xs ont une section `vision` (qwen4 iq4_xs GPU) ;
  le profil qwen4 q3_k_xl référence un `mmproj` absent.

## 2. Décisions de cadrage (validées par l'utilisateur le 2026-12-27)

| # | Sujet | Décision |
|---|---|---|
| 1 | Ingestion | **Sélecteur uniquement dans l'éditeur** : `<input type="file">` navigateur/OS (et glisser-déposer optionnel), upload via `POST /api/assets` ; **pas** de widget Tkinter `/api/assets/pick`, pas de port image sur le nœud en v1. |
| 2 | Quantité / historique | **1 à 4 images par message** ; **toutes conservées dans l'historique** de conversation (soumises à la limite existante de 20 messages/session). |
| 3 | Capacité vision | **Explicite et obligatoire** : chaque provider/modèle expose `vision` dans `/api/nex_agent/providers` ; badge UI ; la sélection d'un modèle sans vision produit un **message d'erreur bloquant** (impossible d'envoyer/jointre une image) et le serveur refuse aussi une requête avec images sur un modèle non vision. |
| 4 | Formats / normalisation | Formats image standards (PNG/JPEG/WebP acceptés ; décodage Pillow), **normalisation** (orientation EXIF, conversion RGB/RGBA → PNG/JPEG, redimensionnement) **sans contrainte de ratio** ; limites de **taille** et de **poids** max. Constantes retenues : côté max **2048 px**, poids max encodé **4 MiB** par image. |
| 5 | Périmètre v1 | Chat + persistance + réinjection manuelle uniquement ; capture automatique de rendus et port image nœud = plus tard. |

## 3. Périmètre

### Inclus

1. **Capacité vision des providers** (T01) : `CapabilitiesSpec.vision`,
   configuration explicite (`capabilities.vision` provider/modèle), sondes
   quand disponibles (`/props` `modalities.vision` pour PolyStrata, capacités
   Ollama/OpenCode, sinon déclaratif), payload `/providers`, badge UI, refus
   bloquant côté UI et serveur si modèle non vision.
2. **Transport multimodal + normalisation** (T02) : `ChatMessage`/`ChatSession`
   supportent les pièces jointes image ; payload OpenAI (`content` liste
   `text` + `image_url` data URI) pour `openai-chat`/`polystrata`/`opencode` ;
   payload Ollama natif (`images` base64 par message) ; suppression des rejets
   explicites du PoC ; normalisation asset (taille/poids, sans ratio) et data
   URI ; historique rejoué avec ses images ; module pack-local inspiré
   d'AI Studio `core/images.py` (MIT, notice).
3. **Sessions et tours** (T03) : `POST /api/nex_agent/chat` accepte
   `attachments: [{asset, label?}]` (1–4) ; validation asset `[a-f0-9]{64}`,
   vision obligatoire, chargement/normalisation, stockage des **métadonnées**
   (`asset`, `label`, dimensions) dans les messages utilisateur (jamais de
   base64 dans sessions/workflows) ; reconstruction d'historique avec images ;
   asset manquant = erreur explicite ; messages assistant inchangés.
4. **UI éditeur** (T04) : barre de pièces jointes au-dessus de la composition ;
   bouton « Ajouter une image » **sous le champ de saisie** ouvrant le sélecteur
   navigateur/OS (`input[type=file]`, `accept="image/*"`) + glisser-déposer ;
   barre de vignettes/retrait sous le champ ; limite 4 ; envoi avec message ;
   affichage des vignettes dans les messages utilisateur (historique rechargé
   inclus) ; badge `vision: yes/no` ; erreur bloquante persistante et envoi/
   ajout désactivés si modèle sélectionné sans vision ; bouton global/états
   existants non régressés.
5. **Prompt, docs, intégration et validation** (T05) : règle image en anglais
   dans `prompts/system/agent.md` (contexte visuel, image la plus récente pour
   une édition sauf indication contraire, ne rien inventer) ; README/settings
   example/CHANGELOG/STATUS ; runtime copié ; smoke headless ; IRL.

### Exclus (hors périmètre)

- Port image sur le nœud `nex_agent`, capture automatique des rendus du
  workflow, Tkinter `/api/assets/pick` dans la modale, vision dans les appels
  `repair`/`finalize`, OCR, analyse vidéo/audio, nouveaux profils de sortie,
  modification du cœur ou de PolyStrata, gestion du serveur SpaghUI par
  l'agent, suppression automatique des assets.

## 4. Contraintes techniques

- 100 % pack `custom_packs/nex/nex_agent/` + web + tests + docs ; runtime
  `data/custom_nodes/nex/` ; aucune modification du cœur.
- Réutiliser le store d'assets SpaghUI (`/api/assets`) et le stockage
  content-addressed ; validations d'ID strictes ; pas de base64 dans sessions
  ni workflows ; secrets inchangés.
- Provider multimodal : `capabilities.vision` explicite ; refus serveur si
  images sur modèle non vision ; erreurs provider lisibles ; pas de nouvel
  appel réseau dans les tests (mocks).
- Limites : 4 images/message, toutes conservées dans l'historique (limite
  20 messages/session) ; normalisation côté pack (Pillow déjà présent) :
  côté max **2048 px**, poids encodé max **4 MiB/image**, formats
  PNG/JPEG/WebP, sans contrainte de ratio.
- Tests `unittest` pack + cœur, JS check, smoke headless avec providers/LLM
  mockés ou sans réseau ; pas de GPU pour les tests ; gates `check_install`
  inchangées.
- Aucune gestion/relance du serveur SpaghUI par l'agent (l'utilisateur gère
  le redémarrage ; l'agent ne copie/ne redémarre que sur consigne).

## 5. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Port image sur `nex_agent` (source statique ou rendu après run) | backlog | Nécessite un accès fiable aux sorties/previews du workflow ou un hook cœur ; v1 = sélecteur. |
| Capture automatique d'un rendu dans la conversation | backlog | Nécessite bridge éditeur/MCP ; réinjection manuelle en v1. |
| Attestation d'images / pièces jointes dans `repair`/`finalize` | backlog | Les étapes internes restent texte pour l'instant. |
| Compression configurable (côté/poids) | backlog | Valeurs pack par défaut d'abord. |

## 6. Décisions et point ouvert

- **Décidé** : PolyStrata expose la vision via `/props` (`modalities.vision`),
  `/health` (`images`), `/v1/models` (`input_modalities`) ; `strata serve` n'a
  pas de flag `--vision`, la section `vision`/`strata launch --vision` du run
  config l'active. Politique : si serveur joignable `/props` fait foi ; sinon
  capacité déclarée `capabilities.vision` (défaut `false`) ; le pack ne modifie
  pas les profils PolyStrata.
- **Décidé** : modèle non vision = erreur bloquante à la sélection + refus
  serveur (les images existantes de l'historique restent visibles, l'envoi
  exige un modèle vision).
- **Décidé** : bornes de normalisation — côté max **2048 px**, poids encodé max
  **4 MiB/image**, PNG/JPEG/WebP acceptés, alpha → PNG sinon JPEG, aucune
  contrainte de ratio.
- **Décidé (emplacement UI)** : le bouton « Ajouter une image » et la barre de
  vignettes se placent **sous le champ de saisie** (colonne gauche de
  `.nxa-compose`), pas dans l'en-tête ; bouton d'envoi conservé à droite.

## 7. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Capacité vision explicite des providers](tickets/TICKET-01-capacite-vision.md) | — | validé |
| T02 | [Transport multimodal et normalisation](tickets/TICKET-02-transport-normalisation.md) | T01 | validé |
| T03 | [Sessions, tours et historique avec images](tickets/TICKET-03-sessions-tours-images.md) | T02 | validé |
| T04 | [Sélecteur et pièces jointes dans l'éditeur](tickets/TICKET-04-ui-selecteur-images.md) | T03 | validé |
| T05 | [Prompt image, docs, runtime, smoke et IRL](tickets/TICKET-05-prompt-integration-irl.md) | T01–T04 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-27).
- [x] 1–4 images par message, toutes conservées dans l'historique ; session
      rechargée avec vignettes ; asset manquant explicite (tests unitaires).
- [x] Capacité vision exposée par provider/modèle ; modèle non vision = erreur
      bloquante UI + refus serveur ; Probes PolyStrata/Ollama/OpenCode testés
      mockés.
- [x] Payloads OpenAI/Ollama natifs avec data URI/base64 ; rejeu historique
      complet ; normalisation taille/poids sans ratio ; tests Pack/cœur/JS.
- [x] Sélecteur navigateur/OS (pas Tkinter), pas de port nœud ; prompt
      `system/agent.md` mis à jour ; docs/runtime/smoke/IRL.

## 8. Validation et clôture

Validé et terminé le 2026-12-27 : T01–T05 livrés (capacité vision explicite,
transport multimodal + normalisation 2048 px/4 MiB, sessions/historique avec
images, sélecteur éditeur 1–4 images, blocage modèle non vision, prompt image
anglais), gates vertes (146 tests pack, 168 tests cœur, JS, check_install
CUDA), validation IRL utilisateur confirmée. Ajustement post-IRL : ellipsis des
noms de vignettes. Incident PolyStrata 4 images/VRAM : diagnostic côté profil
PolyStrata (`vision.gpu=false` recommandé), aucune modification du serveur par
l'agent.
