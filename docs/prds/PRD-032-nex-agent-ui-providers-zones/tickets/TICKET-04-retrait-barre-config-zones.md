# TICKET-04 — Bascule : retrait de la barre config, Thinking, zones et footer

- PRD : `PRD-032-nex-agent-ui-providers-zones`
- Statut : à faire
- Dépend de : T03
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : PRD-032 révisé validé avant exécution ; décision
> Thinking (PRD §5 point 6) tranchée avant ce ticket.

## Objectif (atomique)

Retirer la barre de configuration globale `.nxa-config` au profit du badge/menu,
rendre Thinking accessible selon la décision validée, nettoyer les zones/footer
et garantir la non-régression Prompt/Code legacy.

## Périmètre

- Masquer/retirer `.nxa-config` (gain de hauteur) ; conserver le flux de
  configuration session PRD-026 pour Chat/Prompt/Code ; gérer **Thinking** :
  proposition ligne compacte en pied de colonne droite du menu (ou autre
  décision validée) avec projection/synchronisation session et verrou tour
  actif.
- Nettoyage : supprimer l'icône footer placeholder `Provider / model`
  (proposition validée) ; conserver `Settings` placeholder inactif (sauf
  décision Option A) ; supprimer styles/mock restants ; vérifier alignement
  onglets/badge, hauteur gagnée, sidebar `Sessions`/web tools/footer.
- Prompt/Code legacy : profil Prompt conservé dans sa toolbar, contrôleurs
  config legacy retirés/synchronisés sans régression ; Prompt/Code non
  régressés visuellement/fonctionnellement.
- Tests headless/statiques : absence `.nxa-config`, Thinking accessible et
  projeté session, sélection menu, footer sans icône provider/model, Prompt/
  Code OK, géométrie modale ; `node --check`.

Hors périmètre : docs/runtime/IRL (T05), backend providers/sessions, cœur.

## Critères d'acceptation

- [ ] PRD-032 révisé validé par l'utilisateur avant exécution.
- [ ] Barre `.nxa-config` retirée, Thinking accessible selon décision, footer/
      zones nettoyés, Prompt/Code non régressés, tests OK ; commit atomique
      `[PRD-032/TICKET-04]`.
