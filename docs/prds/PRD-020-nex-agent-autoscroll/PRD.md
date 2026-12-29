# PRD-020 — `nexAgent` : auto-scroll intelligent et badge « dernier message »

- Référence : PRD-020
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé (validé IRL 2026-12-29)
- Date d'ouverture : 2026-12-29
- Validé par l'utilisateur le : 2026-12-29
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-020/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé le 2026-12-29 ; exécution en mode autonome
> autorisée explicitement par l'utilisateur.

## 1. Contexte et objectif

Dans Prompt et Code, `renderMessages` force `scrollTop = scrollHeight` à chaque
mise à jour pendant la génération : l'utilisateur ne peut plus remonter dans le
fil pour relire un message antérieur tant que le modèle génère. C'est pratique
pour suivre les tokens, mais trop contraignant.

Objectif : comportement type `pi` —
- auto-scroll collé en bas **tant que l'utilisateur est en bas** ;
- si l'utilisateur remonte manuellement pendant la génération, l'auto-scroll se
  **désactive** (la position n'est plus modifiée) ;
- un **petit badge** apparaît en bas de la zone de messages pour « Rejoindre le
  dernier message » ; au clic, on redescend et l'auto-scroll est **réactivé** ;
- état indépendant par atelier (Prompt / Code) et par session.

## 2. Périmètre

### Inclus

- Helper/domaine partagé d'auto-scroll pour les deux ateliers :
  - seuil de proximité bas (~24–32 px) pour considérer « en bas » ;
  - sticky par défaut à l'ouverture / changement de session / nouveau message ;
  - détection fiable du scroll utilisateur (wheel/touch/scroll, sans boucle
    programmatique) désactivant sticky dès qu'on remonte au-delà du seuil ;
  - pendant sticky : suivi du bas à chaque nouveau contenu/token ; hors sticky :
    **aucun** déplacement forcé, conservation de la position de lecture ;
  - si l'historique est reconstruit (fin de tour/chargement session), préservation
    de la position relative quand sticky est false (pas de saut à 0) ;
  - badge discret en bas de la zone des messages quand sticky est false et que
    `scrollHeight > clientHeight` (ou nouveau contenu sous le viewport) ;
    libellé accessible type « ↓ Rejoindre le dernier message » ;
  - clic sur le badge → scroll en bas + sticky réactivé + badge masqué ;
  - remonter/redescendre manuellement jusqu'en bas réactive aussi sticky et
    masque le badge (comportement naturel type pi) ;
  - nettoyage des listeners/timers au dispose ; pas de fuite.
- Intégration Prompt et Code : chaque atelier garde son propre état de scroll et
  son propre badge (pas de partage d'état entre onglets).
- Tests : logique pure du helper (seuil/sticky/décision) en Node si extractible
  + tests statiques UI, `node --check` ; audit Playwright headless si disponible.

### Exclus (hors périmètre v1)

- Scroll infini / virtualisation des messages, compteur de nouveaux messages,
  marqueur de lecture.
- Refonte de l'affichage Thinking/tools (PRD-019).
- Changement backend/sessions/streaming.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/web/` (module partagé `web/shared/` + Prompt/Code)
  et tests ; JS vanilla ES modules, aucune dépendance.
- Le scroll programmatique (`scrollTop = scrollHeight` après rendu) ne doit pas
  être interprété comme un scroll utilisateur ; utiliser un flag/verrou ou
  comparer la distance avant/après.
- Les mises à jour de stream ne doivent pas voler le focus ni déplacer la vue
  quand sticky est false ; préserver le scroll lors des remplacements de nœuds
  d'historique.
- Accessibilité : badge `<button>` focusable, `aria-label`/texte clair, visible
  seulement quand pertinent ; ne masque pas la zone de saisie.
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py`.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Compteur « N nouveaux messages » dans le badge | reporté | v1 : simple invitation à rejoindre le dernier message |
| Bouton flottant permanent même quand aucun nouveau contenu | écarté | badge seulement hors sticky |
| Mémoriser la position de scroll par session | reporté | réinitialisation sticky en bas à chaque session |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Seuil « en bas » | tranché (cadrage) | 28 px (`DEFAULT_BOTTOM_THRESHOLD`), à ajuster pendant l'IRL. | 2026-12-29 |
| 2 | Désactivation | tranché (utilisateur) | Scroll vers le haut utilisateur désactive l'auto-scroll. | 2026-12-29 |
| 3 | Réactivation | tranché (utilisateur) | Clic sur badge en bas de carte ; remonter en bas manuellement réactive aussi. | 2026-12-29 |
| 4 | Périmètre UI | tranché (cadrage) | Comportement appliqué aux ateliers Prompt et Code (états indépendants). | 2026-12-29 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Auto-scroll sticky et badge dernier message](tickets/TICKET-01-autoscroll-badge.md) | — | terminé |
| T02 | [Docs, tests, runtime et IRL](tickets/TICKET-02-docs-tests-irl.md) | T01 | terminé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant exécution (date : 2026-12-29).
- [x] Tous les tickets validés (gate au vert, commit référencé).
- [x] Auto-scroll suit tant qu'on est en bas, se coupe au scroll haut, badge
      cliquable réactive et masque, position conservée hors sticky (tests Node/
      UI ; à confirmer visuellement en IRL).
- [x] Documentation mise à jour ; gates vertes ; runtime recopié ; validation
      IRL utilisateur confirmée le 2026-12-29.

## 7. Validation et clôture

- Implémentation livrée en mode autonome le 2026-12-29 : commit `7432427`
  (T01 auto-scroll/badge), puis T02 docs/runtime.
- Gates : `custom_packs/tests` 221/221 OK, `spaghui_app` 179/179 OK,
  `node --check` OK, `check_install.py --mode cuda --require-cuda` OK
  (RTX 5080, CUDA 13.2, tesseract absent non bloquant).
- Runtime recopié dans `data/custom_nodes/nex/` ; audit Playwright non exécuté.
- **Validé IRL par l'utilisateur le 2026-12-29** : « c'est bien réalisé et
  fonctionnel » (auto-scroll sticky, remontée manuelle, badge de retour).
- Point mineur signalé hors périmètre PRD-020 : ouverture des accordéons
  `Thinking` pendant un run parfois capricieuse (course course entre `toggle`
  asynchrone et reconstruction du live) → correction ciblée séparée.
- PRD clos.
