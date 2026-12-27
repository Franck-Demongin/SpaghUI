# TICKET-01 — Capacité vision explicite des providers

- PRD : PRD-010-nex-agent-image-input
- Statut : validé
- Dépend de : —
- Dernière maj : 2026-12-27

> **Prérequis (C-003)** : ne pas exécuter avant validation du PRD-010.

## Objectif (atomique)

Chaque provider/modèle expose une capacité `vision` booléenne explicite
(config, sonde quand elle existe, défaut `false`), visible dans le payload
`/api/nex_agent/providers` et dans l'UI ; un modèle sans vision est détectable
avant tout envoi.

## Périmètre

- `providers/config.py` : `CapabilitiesSpec.vision: bool = False` ; accepter
  `vision` dans `CAPABILITY_KEYS` / `settings.toml` (provider et
  `models.<nom>.capabilities`) ; validation bool ; `providers_payload` et
  `ModelDescriptor.as_dict()` exposent `vision`.
- `providers/adapters.py` : `describe_vision`/probe :
  - PolyStrata : `/props` → `modalities.vision` si serveur joignable, sinon
    `/health` → `images`, sinon capacité déclarée (défaut `false`) — sans
    lancer de serveur pour l'inventaire ; ne pas modifier les profils
    PolyStrata ;
  - Ollama : `vision` dans les capabilities `/api/tags` si présent, sinon
    déclaré ;
  - OpenCode : capability `vision` du catalogue console si présente, sinon
    déclaré ;
  - `openai-chat` : déclaré uniquement.
- `settings.example.toml` / README : exemple `capabilities.vision = true`.
- Tests sans réseau/GPU : parsing config, défaut false, override
  provider/modèle, sondes mockées PolyStrata `/props`/`/health`, payload et
  badge UI ; test UI statique/headless du message bloquant.

Hors périmètre : transport d'images (T02), upload/sessions (T03), UI complète
(T04).

## Plan d'attaque

- Faits : `CapabilitiesSpec` sans vision ; `renderBadges` affiche déjà
  streaming/tools/usage/seed/temperature/thinking/key.
- Étapes :
  1. Étendre config + descripteurs + payload.
  2. Implémenter sondes/override par adaptateur.
  3. Ajouter badge UI et état bloquant pour modèle sans vision.
  4. Tests dédiés.
- Vérification prévue : `unittest` pack/cœur, JS check.

## Critères d'acceptation

- [ ] PRD validé et tickets vérifiés (date).
- [ ] `vision` explicite dans `/providers` pour chaque provider/modèle ;
      défaut `false` ; sondes mockées PolyStrata/Ollama/OpenCode.
- [ ] UI : badge `vision: yes/no` et message d'erreur bloquant lors de la
      sélection d'un modèle sans vision.
- [ ] Tests verts sans réseau ; gates pack + cœur + JS.

## Notes / décisions

Implémenté : `CapabilitiesSpec.vision` (défaut false, config provider/modèle), descripteurs `/providers`, badge UI `vision`, sondes Ollama (`/api/tags`), PolyStrata (`/props.modalities.vision`, `/health.images`, fallback profil `vision` + mmproj), OpenCode (catalogue `capabilities.vision`), `openai-chat` déclaratif ; `factory.vision_capable` ; tests ajoutés.
