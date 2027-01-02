# TICKET-02 — Aligner les chaînes user-facing des nœuds sur l'anglais

- PRD : `PRD-042-nex-i18n-cartography`
- Statut : à faire
- Dépend de : T01
- Dernière maj : 2027-01-02

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que PRD-042 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Traduire en anglais les chaînes user-facing FR des nœuds `nex` (UI web JS et
erreurs API Python) en conservant comportement et contrats, et migrer les
tests qui les asservissent.

## Périmètre

- Web JS : labels/boutons/placeholders/aria/tooltips/statuts/confirmations de
  `web/nex_agent/**` et `web/nex_loader/**` (catalogue précis issu de T01).
- Python : messages user-facing/erreurs des providers, web tools, runtime
  (catalogue T01) ; conserver les identifiants techniques et codes de statut.
- Migration des tests statiques/headless/Python qui vérifient les chaînes FR
  exactes ; aucune perte d'assertion fonctionnelle.
- Mettre à jour la documentation utilisateur du pack qui cite des libellés
  d'UI si nécessaire.

Hors périmètre : extraction i18n/catalogues `.po` (T03), prompts système,
logs internes, hôte SpaghUI, READMEs de développement FR.

## Critères d'acceptation

- [ ] PRD-042 validé par l'utilisateur (date) avant exécution.
- [ ] Chaînes user-facing des nœuds en anglais, sans changement fonctionnel.
- [ ] Tests migrés sans perte de couverture ; gates `custom_packs/tests`,
      `spaghui_app/tests`, `node --check` au vert.
- [ ] Traces + commit atomique `[PRD-042/TICKET-02]`.
