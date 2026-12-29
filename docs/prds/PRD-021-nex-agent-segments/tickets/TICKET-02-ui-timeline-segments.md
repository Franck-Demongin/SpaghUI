# TICKET-02 — UI Prompt/Code : timeline par segments

- PRD : `PRD-021-nex-agent-segments`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2026-12-29

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-021 soit
> passé à `validé` et que ce ticket soit validé par l'utilisateur.

## Objectif

Rendre les segments ordonnés dans les ateliers Prompt et Code (historique et
live), avec fallback agrégé pour les anciens messages.

## Périmètre

- **Helper/rendu partagé** : exposer/utiliser `segments` si présents ;
  **une seule carte `.nxa-msg.assistant` par message/tour** contient une
  timeline interne (`.nxa-segments`) ; chaque `{type:"reasoning", text}` →
  accordéon `Thinking` (helper `shared/thinking.js`, clé par index de segment),
  chaque `{type:"content", text}` → **bulle/sous-bloc Markdown distinct à
  l'intérieur de cette carte** (`renderAssistantMarkdown`, `final=true` en
  historique). Pas de cartes assistant multiples.
- **Prompt (`index.js`) et Code (`ateliers/code.js`)** :
  - historique : si `message.segments?.length`, rendre les segments dans
    l'ordre dans la carte unique ; sinon exactement l'affichage actuel (un
    Thinking + une bulle dans la même carte) ; ne rien changer aux messages
    user/pièces jointes ;
  - live : une seule carte assistant contient la timeline construite à partir
    de `turn.segments` (ou fallback `turn.reasoning`/`turn.content` si absent) ;
    mettre à jour le dernier segment en place pendant le stream, préserver
    l'état ouvert/fermé par clé `live:<turn_id>:s<index>` ;
  - conserver la ligne éphémère `tool_call: <nom>` + erreur de PRD-019, insérée
    entre les segments concernés dans la timeline de la carte (non persistée) et
    retirée en fin de tour ; carte d'approbation HITL inchangée ;
  - stats et pied `Copier`/`Utiliser` uniquement sur le dernier segment
    `content` (ou en bas de la carte si aucun contenu) ; `Copier`/`Utiliser`
    utilisent toujours le contenu agrégé `message.content`/`turn.content`.
  - styles CSS : réutiliser `.nxa-msg.assistant` (largeur fixe 86 %), espacement
    de la timeline `.nxa-live`/`.nxa-msgs` cohérent.
- Tests statiques UI Prompt/Code (segments, fallback, clés par segment, footer/
  stats dernier segment, tool flash/HITL conservés) + `node --check`.

Hors périmètre : marqueur outil en historique, stats par segment, backend,
auto-scroll PRD-020.

## Plan d'attaque

- Faits : `renderMessages` Prompt/Code parcourt `session.messages` et rend un
  accordéon + une bulle par message assistant ; `liveKey` reconstruit le live
  à chaque changement ; `appendThinking` gère déjà l'état ouvert par clé.
- Étapes :
  1. Définir un helper commun de normalisation/segmentation (fallback
     `[{type:"reasoning",text}, {type:"content",text}]`).
  2. Adapter `appendMessageNode`/`renderMessages` Prompt puis Code pour
     l'historique segmenté et le live (mise à jour du dernier segment).
  3. Placer la ligne éphémère et le footer/stats au bon endroit ; adapter CSS
     si nécessaire.
  4. Mettre à jour les tests statiques et vérifier `node --check`.
- Vérification prévue : tests statiques + suites existantes ; recette visuelle
  IRL T03.

## Critères d'acceptation

- [ ] PRD-021 et ce ticket validés par l'utilisateur (date).
- [ ] Un tour multi-étapes affiche plusieurs Thinking et bulles de contenu dans
      l'ordre, **dans une seule carte assistant**, en historique et en live ;
      ancien message = affichage actuel.
- [ ] État ouvert/fermé, ligne éphémère + erreur, HITL, stats et
      Copier/Utiliser restent fonctionnels.
- [ ] Tests statiques/gates au vert ; commit `[PRD-021/TICKET-02]`.
