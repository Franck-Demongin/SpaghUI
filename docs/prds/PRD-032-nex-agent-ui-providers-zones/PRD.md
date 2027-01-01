# PRD-032 — `nexAgent` UI : providers/modèles, réglages et zones d'information

- Référence : PRD-032
- Nature : `feat` (destination : `docs/prds/`) — évolution locale du fork
- État : brouillon
- Date d'ouverture : 2027-01-01
- Validé par l'utilisateur le : — (en attente de validation explicite)
- Branche : aucune PR — implémentation locale directe sur `main` après validation
- Point de reprise global : `STATUS.md`

> Dossier : `PRD.md` + `tickets/TICKET-NN-<slug>.md`.
> Un ticket = une action atomique = un commit référencé `[PRD-032/TICKET-NN]`.
>
> **Gate PRD (C-003)** : ce PRD est une **proposition** (`brouillon`, tickets
> `à faire`). L'agent s'arrête après sa rédaction et attend la validation
> explicite de l'utilisateur avant toute branche, tout code ou tout commit de
> ticket.

## 1. Contexte et objectif

L'UI Chat a aujourd'hui des zones qui se recouvrent ou restent fictives :

- la **barre de configuration globale** de la modale (Provider / Model /
  Thinking, dans `shell.js`) est partagée par tous les ateliers, alors que la
  configuration appartient à la session (PRD-026) ; Chat n'affiche aucun
  statut/capacité/provider dans son panneau (ces infos existent surtout dans
  Prompt legacy : badges, warnings, erreurs) ;
- la sidebar Chat contient une section **mock « Providers / Models »**
  (champs fictifs désactivés) et le footer des icônes placeholder inactives
  **Provider / model** et **Settings** ;
- les informations pertinentes (provider/model possédé par la session,
  provenance/alias, état, capacités vision/tools/contexte, clé présente,
  inventaire dégradé/erreurs, web tools) sont dispersées ou absentes selon
  l'onglet ; l'utilisateur doit avoir des zones claires et non redondantes.

Objectif vérifiable : **définir et livrer les zones d'information et la
gestion UI des providers/modèles de Chat** (section Providers / Models
fonctionnelle, footer provider/model et Settings, barre globale réservée/
masquée selon l'atelier), en conservant la propriété de session PRD-026,
Prompt/Code legacy intacts et le socle providers PRD-027/028.

## 2. Périmètre

### Inclus

1. **Zones d'information et section Providers / Models fonctionnelle (T01)**
   - Définir les zones (voir §4.2 proposé) et implémenter la section
     `Providers / Models` de la sidebar Chat : Provider (liste + refresh ciblé
     `↻`), Model (libellé/alias/provenance/état), Thinking, capacités
     (vision/tools/contexte), état de clé (`key_present` uniquement), erreurs/
     warnings provider/modèle, blocage modèle indisponible.
   - Projection de la configuration de la session active (PRD-026) : chaque
     changement met à jour la session immédiatement, sélecteurs désactivés
     pendant un tour actif, retour aux valeurs de session en cas d'erreur ;
     sans session active, afficher les défauts du payload providers et créer
     la session avec cette config.
   - Supprimer les champs fictifs de la section mock ; la section devient la
     source UI de config provider/model/thinking pour Chat.
   - Barre de configuration globale : masquée pour Chat (les contrôles vivent
     dans la section) ; conservée telle quelle pour Prompt/Code legacy afin de
     ne pas les régresser ; comportement au changement d'onglet documenté.
2. **Statuts, erreurs, rafraîchissement et notifications (T02)**
   - Afficher les états d'inventaire provider (`ok/degraded/error/empty`),
     warnings, erreurs modèle, `settings_reload_pending`, clé présente ;
     rafraîchissement global (`Refresh providers`) et par provider (`↻`) ;
     messages explicites sans secret ; cohérence avec les toasts/notifications
     et le statut Chat ; pas de réseau supplémentaire au chargement hors
     payload existant.
   - Blocage explicite de l'envoi si modèle indisponible/en échec, aligné sur
     les règles Prompt/Code ; ne pas bloquer les modèles `unverified` hors
     ligne ; capacités/états mis à jour au changement de provider/modèle/
     session.
   - Tests offline/statiques + headless (projection session, verrou tour,
     erreurs/états, rafraîchissement, changement d'onglet).
3. **Footer Provider / model et Settings, zones d'information et responsive (T03)**
   - Icône footer `Provider / model` : état actif/inactif selon la session/
     modèle disponible, ouvre la sidebar/section Providers / Models (ou la
     déplie), tooltip = provider/model courant (sans secret) ; icône `Settings` :
     ouvre une section/zone Settings minimale (état providers/web tools, chemins
     de config, actions autorisées, sans édition de secrets/clés) ou reste
     placeholder inactif documenté si hors v1 (décision §5).
   - Définir les zones d'affichage finales (header, barre d'onglets, sidebar
     sections + footer, toolbar principale, messages, composer, statut, toasts)
     et supprimer les redondances/espaces vides ; sidebar fermée : icônes
     alignées, section active exclusive, footer bas.
   - Tests statiques + headless (icônes footer, ouverture de section, sidebar
     repliée, géométrie/animations, non-régression Prompt/Code) ; docs/runtime/
     IRL en fin de PRD.

### Exclus (hors périmètre)

- Migration/refonte de Prompt/Code vers le gabarit ou modification de leurs
  contrôles legacy ; édition de clés/secrets ou des endpoints web tools dans
  l'UI (config TOML/env) ; nouveaux fournisseurs LLM/web ; modification du cœur
  SpaghUI, des contrats providers/sessions ou du backend (sauf ajout additif
  strictement nécessaire, testé) ; PR amont.

## 3. Contraintes techniques

- 100 % `custom_packs/nex/web/nex_agent/` (+ tests `custom_packs/tests`) ; JS
  vanilla, zéro dépendance ; pas de modification du cœur.
- PRD-026 préservé : la session est la source de vérité de
  provider/model/thinking ; les sélecteurs sont une projection ; verrouillage
  pendant tour actif ; persistance inchangée.
- Payload `/api/nex_agent/providers` (PRD-027/028) et `/api/nex_agent/web_tools`
  consommés tels quels ou enrichis additivement ; aucun secret dans le DOM ;
  `key_present` uniquement.
- Prompt/Code legacy : DOM/classes/flux inchangés ; coexistence de la barre
  globale legacy et de la section Chat à gérer sans régression.
- Accessibilité/clavier, `aria-*`, `prefers-reduced-motion`, test headless
  Playwright (skippable si absent) ; gates habituelles.

## 4. Architecture et décisions proposées

### 4.1 Zones visées

1. **Header modale** : titre, actions globales (Refresh providers, Release
   local models, Close), onglets Chat/Prompt/Code.
2. **Sidebar Chat** : sections exclusives `Providers / Models` puis `Sessions`
   (+ futures) ; footer bas : Web tools (actif/inactif), Provider/model,
   Settings.
3. **Panneau principal Chat** : messages + composer + statut ; toolbar
   principale débarrassée des actions de session (PRD-031) ou réservée à des
   actions contextuelles documentées.
4. **Notifications** : toasts globaux non bloquants ; statut local du composer.

### 4.2 Gestion Providers / Models Chat

- Section `Providers / Models` = contrôles Provider/Model/Thinking + statut/
  capacités/erreurs/clés, projetés depuis la session active (ou défauts du
  payload sans session).
- Barre globale de `shell.js` masquée pendant Chat, conservée pour Prompt/Code.
- Footer : icône Provider/model reflète l'état disponible de la session
  (active/inactive) et ouvre la section ; Settings ouvre la section/zone
  Settings ou reste placeholder inactif (à trancher §5).

## 5. Décisions et points ouverts

| # | Sujet | Statut (tranché/ouvert) | Décision / proposition | Date |
|---|---|---|---|---|
| 1 | Barre config globale vs section | proposition | Masquer la barre globale pour Chat ; conserver Prompt/Code legacy inchangé. | 2027-01-01 |
| 2 | Contenu Providers / Models | proposition | Provider + refresh ciblé, Model avec libellé/alias/provenance/état, Thinking, capacités (vision/tools/contexte), clé présente, erreurs/warnings, blocage modèle indisponible. | 2027-01-01 |
| 3 | Projection session | tranché (PRD-026) | Sélecteurs = projection de `state.session` ; mise à jour immédiate ; verrou tour actif ; défauts payload sans session. | 2027-01-01 |
| 4 | Icône footer Provider/model | proposition | Active/inactive selon modèle disponible ; ouvre/déplie la sidebar et active la section Providers / Models ; tooltip provider/model courant sans secret. | 2027-01-01 |
| 5 | Icône footer Settings | ouvert | Option A : ouvre une section Settings minimale en lecture seule (chemins config, état providers/web tools, sans clés) ; Option B : reste placeholder inactive jusqu'à un PRD Settings dédié. | — |
| 6 | Toolbar principale Chat | proposition | Sans actions de session (PRD-031) ; supprimée/vidée sinon, réserve documentée pour actions futures. | 2027-01-01 |
| 7 | Validation et mode | ouvert | PRD `brouillon` : validation explicite requise avant ticket/code ; mode d'exécution à accorder séparément. | — |

**Points bloquants avant exécution** : validation du PRD, propositions 1–2,
4 et choix Settings (point 5). **Non bloquants** : libellés/tooltips exacts.

## 6. Plan d'attaque

| Ticket | Titre | Dépend de | Statut |
|---|---|---|---|
| T01 | [Zones d'information et section Providers / Models fonctionnelle](tickets/TICKET-01-providers-models-section.md) | — | à faire |
| T02 | [Statuts, erreurs, rafraîchissement et notifications providers](tickets/TICKET-02-statuts-erreurs-refresh.md) | T01 | à faire |
| T03 | [Footer Provider/model et Settings, zones finales et responsive](tickets/TICKET-03-footer-settings-zones.md) | T01, T02 | à faire |
| T04 | [Docs, tests, runtime et validation IRL](tickets/TICKET-04-docs-tests-irl.md) | T01→T03 | à faire |

### Vérification finale du PRD

- [ ] PRD validé par l'utilisateur avant l'exécution des tickets (date : …).
- [ ] Tous les tickets validés (gate au vert, commit référencé).
- [ ] Critères observés : section Providers / Models fonctionnelle et projetée
      sur la session, barre globale masquée pour Chat / legacy intacte,
      états/erreurs/clés/refresh visibles, footer Provider/model et Settings
      conformes aux zones définies, tests headless/statiques, IRL.
- [ ] Non-régression : `custom_packs/tests`, `spaghui_app/tests`,
      `node --check`, `check_install.py --mode cuda --require-cuda`, lint brain.
- [ ] Docs/runtime/recette IRL consignés ; push/PR : accord explicite requis.

## 7. Validation et clôture

Non commencé : PRD à l'état `brouillon`, aucun ticket exécuté, aucune branche,
aucun code ni runtime modifié. À compléter après validation explicite de
l'utilisateur et exécution des tickets.
