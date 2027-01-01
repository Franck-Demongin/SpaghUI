# TICKET-04 — Bascule : retrait de la barre config, Thinking, zones et footer

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : validé
- Dépend de : T03
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-032 révisé validé le 2027-01-01 (mode autonome).

## Objectif (atomique)

Retirer la barre de configuration globale `.nxa-config` au profit du badge/menu,
rendre Thinking accessible selon la décision validée, nettoyer les zones/footer
et garantir la non-régression Prompt/Code legacy.

## Périmètre

- Masquer/retirer `.nxa-config` (gain de hauteur) ; conserver le flux de
  configuration session PRD-026 pour Chat/Prompt/Code ; Thinking déjà porté
  par son badge/menu (T02/T03) ; vérifier la barre mutualisée
  `selection-bar.js` réutilisable et documenter son API.
- Nettoyage : supprimer l'icône footer placeholder `Provider / model`
  (validée) ; conserver `Settings` placeholder inactif ; menu mock `⋮`
  conservé ; supprimer styles/mock restants ; vérifier alignement
  onglets/badge, hauteur gagnée, sidebar `Sessions`/web tools/footer.
- Prompt/Code legacy : profil Prompt conservé dans sa toolbar, contrôleurs
  config legacy retirés/synchronisés sans régression ; Prompt/Code non
  régressés visuellement/fonctionnellement.
- Tests headless/statiques : absence `.nxa-config`, Thinking accessible et
  projeté session, sélection menu, footer sans icône provider/model, Prompt/
  Code OK, géométrie modale ; `node --check`.

Hors périmètre : docs/runtime/IRL (T05), backend providers/sessions, cœur.

## Critères d'acceptation

- [x] PRD-032 révisé validé par l'utilisateur avant exécution.
- [x] Barre `.nxa-config` retirée, Thinking accessible selon décision, footer/
      zones nettoyés, Prompt/Code non régressés, tests OK ; commit atomique
      `[PRD-032/TICKET-04]`.

## Notes / décisions (exécution)

- `.nxa-config` masquée (`hidden` dans `shell.js` + `.nxa-config[hidden] {
  display:none; }`) : gain de hauteur, contrôles legacy conservés cachés pour
  la synchronisation Prompt/Code et la compatibilité PRD-026 ; Thinking porté
  par son badge/menu T02/T03.
- Footer sidebar Chat : icône placeholder `Provider / model` supprimée
  (`chat.js`), `Settings` placeholder conservé ; layout check ajusté à 2 icônes.
- Barre de sélection mutualisée `selection-bar.js` (API `update`, callbacks,
  helpers `selectionStatus`) sans dépendance atelier ; tests statiques/headless
  + non-régression Prompt/Code/géométrie (31 tests ciblés OK).
