# TICKET-NN — <titre court>

- PRD : <PRD-NNN-slug>
- Statut : à faire | en cours | validé | mergé
- Dépend de : <TICKET-NN ou —>
- Dernière maj : AAAA-MM-JJ

> **Prérequis (C-003)** : ne pas exécuter ce ticket (statut `en cours`, branche,
> code, commit) avant que son PRD soit passé à `validé` par accord explicite de
> l'utilisateur, sauf mode autonomie explicitement accordé. Statut initial :
> `à faire`.

## Objectif (atomique)

<Une phrase : le résultat vérifiable unique. Si la phrase contient « et »,
la tâche est probablement à découper.>

## Périmètre

- <ce que le ticket couvre>

Hors périmètre : <ce que le ticket exclut explicitement>

## Plan d'attaque

<!-- Obligatoire pour toute tâche non triviale (cf. CONVENTIONS.md C-002) :
     faits collectés, options envisagées, étapes, vérification prévue.
     Supprimer la mention "non triviale" seulement si le ticket est trivial. -->

- Contexte / faits observés :
- Étapes :
- Vérification prévue (tests ciblés du périmètre — commandes exactes —, test qui
  peut échouer, smoke, preuve) :

## Critères d'acceptation

- [ ] PRD parent validé par l'utilisateur (date) avant exécution.
- [ ] <critère vérifiable et observable>
- [ ] Gate ciblée du ticket au vert : <commandes exactes du périmètre>
      (batterie complète réservée au ticket de finalisation du PRD ou si
      contrat partagé touché)
- [ ] Tests ajoutés/mis à jour (ou justification explicite s'il n'y en a pas)
- [ ] Traces mises à jour : `STATUS.md`, PRD (décisions/§), `CHANGELOG.md` si
      notable, `brain/` si connaissance durable
- [ ] Commit atomique référencé `[PRD-NNN/TICKET-NN]`

## Notes / décisions

<!-- Journal de reprise : arbitrages, choix techniques, références consultées,
     ce qui reste à faire si le ticket est interrompu. C'est cette section qui
     permet de reprendre le ticket à froid, dans une nouvelle session. -->
