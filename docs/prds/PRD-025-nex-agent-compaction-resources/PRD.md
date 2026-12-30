# PRD-025 — `nexAgent` : récupération des ressources référencées après compaction

- Référence : PRD-025
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork, suite de PRD-024
- État : brouillon
- Date d'ouverture : 2026-12-30
- Validé par l'utilisateur le : — (obligatoire avant tout ticket `en cours`, code/commit)
- Branche : aucune PR — implémentation locale directe sur `main`
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-025/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après rédaction et attend la validation explicite
> de l'utilisateur avant toute branche, tout code ou tout commit de ticket.

## 1. Contexte et objectif

PRD-024 a livré la compaction façon PI : les entrées brutes sont conservées,
les images sorties du contexte restent dans `data/assets` et sont référencées
dans le résumé (`<image-assets>` asset/label), les fichiers lus/modifiés et les
étapes dans `<read-files>`/`<modified-files>`/`<steps>`, et les sorties
d'outils complètes dans `data/nex_agent/tool_outputs/`. Mais une ressource
compactée (image notamment) n'est **plus exploitable par l'agent** : elle est
visible dans l'historique UI mais absente de la projection envoyée au modèle.

Objectif : rendre les ressources référencées par la compaction **récupérables à
la demande**, de façon générique et extensible (images, fichiers texte/CSV,
artefacts de sorties d'outils, futures sources), sans casser la logique de
compaction ni la fenêtre de contexte.

## 2. Périmètre

### Inclus

1. **Références de ressources typées et suivi de projection (T01)**
   - Étendre les `details`/résumé de compaction (déjà `image_assets`,
     `read_files`, `modified_files`, `steps`) avec une liste/généralisation de
     références typées stables : `asset` (image, asset/label/étape),
     `file` (chemin), `tool_output` (fichier complet sauvegardé par T04),
     extensible à d'autres types (`csv`, `text`, …).
   - Exposer dans la session API/UI quelles références sont **actives** dans
     la projection ou **compactées** (liées à une entrée résumée / au résumé),
     pour permettre les actions ciblées et éviter les doublons.
   - Support session v2 additif : `pinned_resources` (références épinglées par
     session) sans casser les sessions PRD-024 existantes.
2. **Réinjection ponctuelle et épingle backend (T02)**
   - **Réinjection ponctuelle** : réutiliser une ressource référencée (asset
     image, fichier/artefact) pour le prochain message/tour sans la dupliquer
     (asset déjà dans `data/assets` ; pour une image, elle redevient une pièce
     jointe du composer via le flux existant, avec les contrôles vision
     habituels).
   - **Épingle persistante** : marquer/démarquer une ressource (`pin`/`unpin`)
     pour qu'elle survive aux compactions : injectée dans la projection comme
     bloc de contexte dédié après le résumé (image matérialisée en data URI si
     modèle vision, sinon placeholder `[image — asset <label>]` ; fichier/texte
     référencé par chemin/label), jamais incluse dans le span résumé.
   - Routes scopées `POST /api/nex_agent/<atelier>/session/resources/restore`
     et `/pin` (ou équivalent), validation asset/fichier/existence/blacklist,
     audit `resource` (`restore`/`pin`/`unpin`), plafonds bornés (nombre/type).
   - Interaction budget/compaction : les ressources épinglées comptent dans la
     fenêtre (peuvent déclencher la compaction) ; la compaction ne les résume
     pas ; garde-fou si épingles seules > seuil (erreur/avertissement propre,
     pas de boucle).
   - Tests sans GPU : références typées, projection avec épingle vision/non
     vision, restauration ponctuelle, compaction répétée préservant les
     épingles, audit/validation/plafonds.
3. **UI Prompt/Code (T03)**
   - Historique/marqueur de compaction : action **« Réinjecter »** sur une
     ressource compactée (image : ajout au composer comme pièce jointe sans
     re-upload ; fichier/texte : référence réutilisable) et contrôle
     **« Épingler / Dépingle »** avec état visible (badge/icône) ; liste des
     ressources épinglées dans la session.
   - Avertissements : modèle non-vision (placeholder pour épingle/restauration
     selon la politique PRD-024) ; coût contexte/compaction signalé si
     l'épingle pousse une compaction.
   - Accessibilité/clavier, DOM sûr (`textContent`), tests statiques/Node.
4. **Outil `read_resource` pour l'atelier Code (T04)**
   - Outil lecture seule `read_resource(ref)` résolvant une référence typée du
     résumé/session (`file`, `tool_output`, `asset` texte/métadonnées) avec les
     mêmes règles blacklist/bornes/troncature + fichier complet que les outils
     existants ; permet de relire un CSV/texte/fichier ou une sortie d'outil
     référencée par label/ref stable même si le chemin n'est plus dans le
     contexte.
   - **Images via outil** : non incluses en v1 (les messages `tool` multimodaux
     ne sont pas standardisés OpenAI/Ollama) → retourne métadonnées/placeholder
     et renvoie vers la réinjection UI ; extension ultérieure si un transport
     multimodal fiable est disponible.
   - Non disponible dans l'atelier Prompt (pas d'outils par conception) ; les
     images Prompt passent par la réinjection/épingle UI.
5. **Docs, tests, runtime et recette IRL (T05)**
   - README/CHANGELOG/STATUS/PRD/tickets, runtime recopié, gates complètes.
   - Recette IRL avec modèles adaptés (Basalt local + cloud) : compaction
     Prompt avec image → réinjection ponctuelle puis épingle visible après
     nouvelle compaction/reload ; CSV/texte/fichier épinglé/récupéré ; Code
     `read_resource` sur sortie d'outil/CSV ; non-vision placeholder ;
     régressions PRD-023/024.
   - Réserve : ne pas conclure depuis `gemma4:e4b` ; valider avec modèles
     adaptés.

### Exclus (hors périmètre v1)

- Résultat d'outil multimodal (image dans un message `tool`) tant que les
  transports/provider ne le supportent pas uniformément.
- Outils dans l'atelier Prompt (réinjection/épingle UI uniquement).
- Réinjection automatique de toutes les ressources compactées (coût contexte) ;
  seules les actions explicites (ponctuel/épingle) le font.
- Sources externes/réseau (URL distante, MCP, etc.) : références extensibles
  mais résolution v1 limitée aux assets/fichiers/artefacts locaux existants.
- Changement de la politique de compaction PRD-024 (seuil 90 %, keep 20 %,
  format de résumé) hors bloc épingle/références.
- Réécriture des prompts Code/validateur JSON.

## 3. Contraintes techniques

- 100 % dans `custom_packs/nex/` + tests ; zéro dépendance ; UI vanilla ES
  modules ; aucune modif cœur.
- Sécurité : résolution limitée aux références connues (assets via
  `data/assets`, chemins via blacklist, artefacts sous `data/nex_agent/tool_outputs`),
  pas de traversée/URL arbitraire ; sortie outil bornée/tronquée + fichier
  complet comme T04.
- Budget : les épingles/réf ponctuelles entrent dans la mesure contexte
  (`stats.context`, seuil 90 %) ; pas de boucle compaction ↔ épingle ; plafond
  de ressources épinglées (défaut à trancher, ex. 8 assets/16 refs) et échec
  propre si le bloc épinglé dépasse le seuil.
- Compatibilité sessions PRD-024 (champs additifs ; pas de migration
  obligatoire).
- Gates : `custom_packs/tests`, `spaghui_app/tests`, `node --check`,
  `check_install.py --mode cuda --require-cuda`, hook brain.

## 4. Backlog du PRD

| Proposition | Statut | Note |
|---|---|---|
| Outil multimodal image (`tool` résultat image) | reporté | dépend du support provider/transport uniforme |
| Découverte automatique/auto-réinjection des références | écarté v1 | coût contexte et boucle compaction |
| Références externes (URL/MCP/objets distants) | reporté | extensibilité prévue par le typage des refs |
| Recherche/résumé des ressources épinglées | reporté | v1 : injection directe bornée |
| Outils dans l'atelier Prompt | écarté | réinjection/épingle UI |

## 5. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Principe | tranché (utilisateur) | Récupération des ressources référencées après compaction via références typées + actions explicites ; lié à PRD-024. | 2026-12-30 |
| 2 | Références | tranché (cadrage) | Généraliser `asset`/`file`/`tool_output` (+ CSV/texte) dans `details`/résumé ; exposer actif vs compacté dans l'API session. | 2026-12-30 |
| 3 | Accès images Prompt | tranché (cadrage) | Pas d'outil ajouté à Prompt : réinjection ponctuelle + épingle via UI/backend. | 2026-12-30 |
| 4 | Outil Code | tranché (cadrage) | `read_resource(ref)` lecture seule pour texte/CSV/fichiers/artefacts ; images via outil hors v1. | 2026-12-30 |
| 5 | Épingle | proposition | Épingle persistante (`pinned_resources`) injectée après le résumé, jamais résumée, comptée dans la fenêtre ; plafond configurable. | 2026-12-30 |
| 6 | Réinjection ponctuelle | proposition | Le prochain message réutilise l'asset/référence via le flux pièce jointe existant (pas de duplication asset) ; contrôles vision habituels. | 2026-12-30 |
| 7 | Plafonds | à trancher | Nombre max d'épingles (ex. 8 images / 16 refs) et comportement si bloc épinglé > seuil : erreur claire, pas de boucle. | — |
| 8 | UI emplacement | proposition | Actions sur l'historique/marqueur de compaction + liste des épingles dans la session ; badge compacté/épinglé. | 2026-12-30 |
| 9 | Rétro-compat PRD-024 | tranché (cadrage) | Champs additifs ; sessions PRD-024 lisibles sans migration. | 2026-12-30 |

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Références de ressources typées et suivi actif/compacté](tickets/TICKET-01-references-ressources.md) | — | à faire |
| T02 | [Réinjection ponctuelle et épingle backend/projection](tickets/TICKET-02-restauration-epinglage-backend.md) | T01 | à faire |
| T03 | [UI ressources compactées : réinjecter, épingler, état](tickets/TICKET-03-ui-ressources.md) | T02 | à faire |
| T04 | [Outil Code `read_resource(ref)` (texte/CSV/artefacts)](tickets/TICKET-04-tool-read-resource.md) | T01 | à faire |
| T05 | [Docs, tests, runtime et recette IRL modèles adaptés](tickets/TICKET-05-docs-tests-irl.md) | T02, T03, T04 | à faire |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant exécution (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères observés IRL : image compactée réinjectée ponctuellement puis
      épinglée et conservée après nouvelle compaction/reload ; fichier/CSV/
      artefact récupéré (UI et/ou `read_resource`) ; placeholder non-vision ;
      aucune régression PRD-023/024.
- [ ] Docs/runtime à jour ; intégration `main` locale après accord explicite.

## 7. Validation et clôture

En attente de validation du PRD par l'utilisateur. Aucun code, aucune branche,
aucun commit de ticket avant celle-ci.
