# TICKET-02 — Espace legacy des sessions existantes

- PRD : `PRD-029-nex-agent-ateliers-socle-chat`
- Statut : validé
- Dépend de : —
- Dernière maj : 2027-01-01

> **Prérequis (C-003)** : ne pas exécuter ce ticket avant que le PRD-029 soit
> passé à `validé` par accord explicite de l'utilisateur.

## Objectif (atomique)

Déplacer les conversations existantes dans un espace `legacy` hors du core
`nexAgent` (invisible des listes/routes/sessions) et conserver la possibilité
d'un repli ou d'une réinjection ultérieure.

## Périmètre

- Définition de l'emplacement legacy : `data/nex_agent/legacy/sessions/`
  (hors de la racine `data/nex_agent/sessions/` du core) ; conservation des
  sous-dossiers par atelier et des fichiers JSON v2 intacts (aucune
  transformation de contenu).
- Fonction/script pack-local idempotent (ex.
  `custom_packs/nex/nex_agent/legacy_sessions.py`) :
  - déplace tout le contenu existant de `data/nex_agent/sessions/` (sessions
    `prompt`, `code`, et éventuels fichiers/dossiers legacy) vers
    `data/nex_agent/legacy/sessions/` ;
  - ne supprime rien et n'écrase jamais un fichier déjà présent dans `legacy`
    en cas de collision (refus/rapport explicite, destination préservée) ;
  - relancer le script ne fait rien si la source est déjà vide ; rapport
    lisible (fichiers déplacés, ignorés) ;
  - procédure de restauration documentée (déplacer un dossier/fichier de
    `legacy/sessions/` vers `sessions/`).
- Core `nexAgent` : vérifier que `SessionStore` et les routes
  `/api/nex_agent/<atelier>/*` ne lisent **jamais** `data/nex_agent/legacy/`
  (racine de stockage inchangée, aucun atelier `legacy` exposé).
- Exécution locale bornée : migrer les conversations actuelles de
  `data/nex_agent/sessions/` vers `legacy` lors de l'exécution du ticket
  (données runtime ignorées par git), sans toucher aux configs `settings.toml`
  ni aux modèles fournis.
- Tests offline (dossiers temporaires) : migration complète, idempotence,
  collision sans écrasement, invisibilité dans `SessionStore.list`/routes,
  restauration relue correctement.

Hors périmètre : réinjection des conversations legacy dans le nouvel
écosystème (hors v1, backlog), compatibilité/fallback automatique dans le core,
migration de `settings.toml`/ressources/modèles, suppression de données.

## Plan d'attaque

- Contexte / faits observés : `custom_packs/nex/nex_agent/sessions.py`
  `default_sessions_dir()` pointe `data/nex_agent/sessions` et isole par
  sous-dossier `<atelier>` ; les données locales contiennent des sessions
  `prompt`/`code` réelles (hors git).
- Étapes : définir constantes/chemins legacy → implémenter la migration
  idempotente + rapport → tests temporaires → exécuter la migration locale →
  vérifier listes/routes vides côté core et fichiers legacy intacts.
- Vérification prévue : test qui échoue si un fichier est écrasé en cas de
  collision, si `legacy` apparaît dans une liste de sessions ou si une
  deuxième exécution déplace/altère quoi que ce soit ; vérification locale des
  compteurs avant/après et de l'intégrité JSON.

## Critères d'acceptation

- [x] PRD-029 validé par l'utilisateur le 2027-01-01 avant exécution.
- [x] Conversations existantes déplacées dans `data/nex_agent/legacy/sessions/`
      sans perte ni transformation ; original dans `sessions/` vide pour les
      ateliers migrés.
- [x] `SessionStore`/routes ne voient pas `legacy` ; aucun atelier `legacy`
      exposé dans `/api/nex_agent/providers`.
- [x] Script idempotent, sans écrasement en cas de collision, avec procédure de
      restauration documentée.
- [x] Tests ajoutés ; gates au vert ; données de config/modèles intactes.
- [x] Traces mises à jour : `STATUS.md`, PRD-029/ticket, README pack
      (emplacement legacy + restauration), `CHANGELOG.md` si notable.
- [x] Commit atomique référencé `[PRD-029/TICKET-02]`.

## Notes / décisions

- Exécuté le 2027-01-01 sur les données locales : 75 fichiers déplacés de
  `data/nex_agent/sessions/` vers `data/nex_agent/legacy/sessions/` (0
  collision, 0 erreur, 75 JSON valides, store actif vide).

- Décision utilisateur du 2027-01-01 (§5 point 2) : les conversations
  actuelles ne sont plus une contrainte du core ; `legacy` sert de repli et de
  vivier pour une réinjection ultérieure éventuelle.
