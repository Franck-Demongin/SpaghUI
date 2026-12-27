# PRD-011 — `nexAgent` : bouton « Ajouter le rendu » (résultat image du dernier workflow)

- Référence : PRD-011
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : terminé
- Date d'ouverture : 2026-12-27
- Validé par l'utilisateur le : 2026-12-27
- Branche : aucune PR — implémentation locale directe sur `main` (précédent
  pack `nex`)
- Point de reprise global : `STATUS.md` (racine du dépôt)

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-011/TICKET-NN]`.
>
> **Gate PRD (C-003)** : PRD validé par l'utilisateur le 2026-12-27, tous les
> tickets exécutés et validés ; PRD terminé.

## 1. Contexte et objectif

PRD-010 a ajouté le sélecteur d'images dans l'éditeur `nexAgent` (1–4 images
par message, stockées comme assets, historique conservé). Aujourd'hui, pour
réinjecter le rendu d'un workflow, il faut exporter le PNG puis le sélectionner
manuellement.

Objectif : ajouter à côté de **« + Ajouter une image »** (sous le champ de
saisie) un bouton **« Ajouter le rendu »**, actif dès qu'un **résultat image du
dernier run du workflow actif** est présent dans l'éditeur. Un clic importe ce
rendu dans le store d'assets et l'ajoute comme pièce jointe, exactement comme
une image choisie manuellement — sans export/import manuel.

Faits observés dans le cœur SpaghUI (aucune modification du cœur prévue) :

- Les résultats image des runs sont publiés par `RunOutputs`/`run-results.js`
  dans `activeTab.previews` (entrées `{url, size, batch?, cached?}` pour les
  nœuds `editor="preview"`, ex. `output`/« Prévisualisation »), et le résultat
  affiché dans `activeTab.viewer` (`{url, image: true, node?, ...}`).
- Les previews sont restaurées depuis le cache serveur au rechargement de
  l'onglet (`restoreCachedPreviews` / `/api/previews/<cacheId>/<node>/...`).
- Le store d'assets SpaghUI (`POST /api/assets`) accepte un blob
  octet-stream et renvoie `{asset, width, height}` ; c'est déjà utilisé par
  T04 de PRD-010 pour l'upload des images.
- La modale `nexAgent` est une extension web du pack ; elle accède déjà aux
  globals de l'éditeur comme les autres extensions web du pack (`nex_loader`).
- Aucun changement backend n'est nécessaire a priori : le rendu est récupéré
  côté UI puis uploadé dans `data/assets` et passe par le flux `attachments`
  existant (validation vision, normalisation 2048 px/4 MiB, persistance
  session).

## 2. Périmètre

### Inclus

1. **Bouton « Ajouter le rendu »** (T01) :
   - placé directement à côté de **« + Ajouter une image »** sous le champ de
     saisie de la modale ;
   - visible en permanence, **désactivé** avec un titre explicite quand aucun
     rendu image n'est disponible (« Aucun rendu image disponible — lancez le
     workflow ») ;
   - **actif** quand un résultat image du dernier run du workflow actif est
     présent (preview ou viewer de l'onglet courant) ;
   - désactivé aussi selon les règles existantes : 4 images déjà jointes,
     modèle sans vision, upload/validation en cours.
2. **Définition du rendu courant** (T01) :
   - onglet **actif** uniquement ; jamais un résultat d'un autre onglet ni une
     image d'un ancien job d'un autre workflow ;
   - candidats : entrées image de `activeTab.previews` (`url`, hors
     comparaison/valeur texte) appartenant au graphe courant ; priorité à
     l'entrée correspondant à `activeTab.viewer` si elle est une image de ce
     graphe, sinon la dernière entrée image des previews ; fallback
     `activeTab.viewer` si `viewer.image` et nœud du graphe courant ;
   - preview de batch/cache acceptée telle qu'affichée (image courante) ;
   - mise à jour de l'état actif pendant que la modale est ouverte (poll léger
     ou événement éditeur) afin qu'un run terminé active le bouton sans
     rouvrir la modale.
3. **Action d'ajout** (T01) :
   - clic → récupération des octets de l'image du rendu (blob URL ou URL
     `/api/previews/...`), `POST /api/assets`, ajout à `state.attachments`
     (même barre de vignettes/retrait, même limite 4, même envoi `attachments`
     et même historique que les images sélectionnées) ;
   - libellé de vignette : `rendu.png` (ou `rendu-<n>.png` si conflit) ;
   - si le rendu est déjà présent dans les pièces jointes (même asset),
     feedback explicite sans doublon ;
   - échec de lecture/upload : message d'erreur explicite, aucune pièce jointe
     ajoutée.
4. **Tests, docs, runtime et validation** (T02) : tests JS/headless (bouton
   désactivé sans rendu, actif après run/preview, upload asset, vignette,
   retrait, envoi multi-tour, limite 4, modèle non vision, onglet sans rendu),
   doc README/CHANGELOG/STATUS, runtime copié, smoke/IRL utilisateur.

### Exclus (hors périmètre)

- Modification du cœur SpaghUI ; nouveau endpoint backend (sauf besoin
  découvert à l'implémentation) ; capture automatique multi-images/multi-runs
  ou historique de rendus ; port image sur le nœud ; sélection manuelle parmi
  plusieurs rendus (v1 = règle déterministe ci-dessus) ; capture des nodes
  `save_image` sans preview/viewer ; gestion du serveur SpaghUI par l'agent.

## 3. Contraintes techniques

- 100 % pack `nex` (`web/nex_agent/index.js`, tests, docs) ; aucune
  modification du cœur ; réutiliser `POST /api/assets`, le flux `attachments`
  et `uploadFiles`/`renderAttachments` de PRD-010.
- Aucun base64 dans sessions/workflows ; le rendu devient un asset normal
  comme une image sélectionnée.
- Le rendu doit rester disponible via les URLs de preview de l'éditeur
  (blob local ou `/api/previews/...`) ; ne pas dupliquer le cache preview.
- Pas de fuite/intervalle orphelin : tout poll/événement ajouté est nettoyé à
  la fermeture/cleanup de la modale.
- Tests sans GPU/réseau (JS check, test statique, smoke headless avec DOM/API
  mockés ou serveur déjà géré par l'utilisateur) ; pas de relance du serveur
  par l'agent.

## 4. Décisions et points ouverts

| # | Sujet | Statut | Décision / proposition |
|---|---|---|---|
| 1 | Emplacement | tranché (utilisateur) | Bouton supplémentaire à côté de « Ajouter une image », sous le champ de saisie. |
| 2 | Activation | tranché (utilisateur) | Actif si un rendu image est présent (résultat image du dernier workflow roulé) ; sinon désactivé. |
| 3 | Portée du rendu | proposition | Onglet/workflow actif uniquement ; résultats `preview`/`viewer` du dernier run ; pas de capture des `save_image` sans preview ; règle de choix déterministe si plusieurs previews. |
| 4 | Comportement après ajout | proposition | Même flux que « Ajouter une image » : upload asset, vignette sous le champ, envoi avec message, limite 4 partagée, vision obligatoire, historique conservé. |
| 5 | Backend | proposition | Aucun nouvel endpoint : récupération frontend du blob/preview + `POST /api/assets` existant. |

## 5. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Bouton « Ajouter le rendu » et ajout comme pièce jointe](tickets/TICKET-01-bouton-rendu.md) | — | validé |
| T02 | [Tests, documentation, runtime et validation IRL](tickets/TICKET-02-tests-docs-irl.md) | T01 | validé |

### Vérification finale du PRD

- [x] PRD validé par l'utilisateur avant l'exécution des tickets (date : 2026-12-27).
- [x] Bouton « Ajouter le rendu » à côté de « Ajouter une image », inactif sans
      rendu, actif avec preview/viewer du dernier run de l'onglet actif
      (implémenté, à valider en smoke/IRL).
- [x] Clic : asset créé, vignette ajoutée, retrait possible, envoi avec message
      et historique multi-tour, limite 4/vision respectées (implémenté + test
      statique ; smoke/IRL à faire).
- [x] Aucun rendu d'un autre onglet ; aucun crash si preview absente/expirée ;
      tests JS/headless/gates verts ; docs/runtime à jour ; IRL validé.

## 6. Validation et clôture

Validé et terminé le 2026-12-27 : T01–T02 livrés (bouton « Ajouter le rendu »
à côté de « Ajouter une image », détection preview/viewer du dernier run de
l'onglet actif, polling modale, upload asset et pièce jointe comme une image
normale, déduplication/limite/vision partagées), gates vertes (147 tests pack,
168 tests cœur, JS, check_install CUDA), validation IRL utilisateur confirmée.
Aucun backend/cœur modifié ; serveur non géré par l'agent.
