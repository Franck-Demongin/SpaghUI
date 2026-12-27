# TICKET-02 — Hiérarchie et composition des instructions

- PRD : PRD-009-nex-agent-prompts-cleanup
- Statut : à faire
- Dépend de : TICKET-01
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-009.

## Objectif (atomique)

Composer les prompts selon la hiérarchie validée : **socle agent** (toujours)
→ **instructions utilisateur** → **instructions de sortie spécifiques** →
**source_prompt** comme données ; les prompts d'étape repair/cleanup sont des
messages d'instruction séparés ; l'historique reste hors system prompt.

## Périmètre

- `system/agent.md` : socle incontournable (identité, langue de conversation,
  anglais pour le prompt généré, discipline de sortie brute sans commentaire/
  fence/guillemets), overridable via les fichiers utilisateur.
- `outputs/*.md` : uniquement les instructions propres au format/modèle ;
  plus aucun socle dans les outputs.
- `tasks/repair.md` / `tasks/cleanup.md` : prompts d'étape externalisés avec
  placeholders bornés (`{{previous}}`, `{{errors}}`, `{{schema}}`), envoyés
  comme message d'instruction des appels internes, hors historique persisté.
- Composition (`compose_system_prompt` ou équivalent) : ordre fixe, sections
  délimitées, `source_prompt` présenté comme données sans autorité ; résolution
  des conflits explicite (format/validateur > tâche > instructions utilisateur
  > socle) ; vide = défauts inchangés sur le fond.
- Branchement chat, réparation et préparation au nettoyage ; payload UI des
  outputs depuis le manifeste.
- Tests : ordre des couches, présence/absence instructions/source, conflits de
  format tranchés par le validateur, placeholders et contenus spéciaux,
  non-fuite des prompts d'étape dans l'historique.

Hors périmètre : choix du nettoyage LLM (T03), UI (T04), nouveaux outputs.

## Plan d'attaque

- Faits : `compose_system_prompt` concatène profil + `Additional
  instructions:` + `Prompt to improve:` ; `repair_prompt_text` a son gabarit ;
  les prompts actuels mélangent socle et format.
- Étapes :
  1. Rédiger les `.md` socle/outputs/tâches et leurs délimiteurs.
  2. Implémenter la composition hiérarchique sûre.
  3. Brancher chat/réparation/cleanup ; mettre à jour README.
  4. Tests dédiés.
- Vérification prévue : `unittest` pack/cœur, inspection du system prompt.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] Hiérarchie socle → instructions utilisateur → output spécifique →
      source (données) appliquée et documentée ; tâches séparées de
      l'historique.
- [ ] Conflits de format tranchés par le validateur ; gabarits 100 %
      externalisés ; contenus utilisateur délimités sans injection.
- [ ] Tests verts sans GPU ; gates pack + cœur.
- [ ] Traces : ticket, PRD, `STATUS.md` ; commit `[PRD-009/TICKET-02]`.

## Notes / décisions

À remplir à l'exécution.
