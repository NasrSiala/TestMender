# CHANGELOG de la suite

## Implémentation — 2026-12-13
**Changement :** Q-03 et A-03.1 closes ; exécution live `reference` consignée.  **Décisions :** D-10, D-11.  **AAR :** AAR-09
- review.md : Q-03 → D-10 (ShopCart) ; A-03.1 → D-11 (32 étiquettes validées, inchangées) ; porte M2 close
- PROGRESS, README, analysis, soutenance : run `R-20261213-181258-090664` (TRC/TFR LLM vs baseline, latence 7,3 s / 19,0 s)
- aar.md : A-02.1, A-03.1, A-04.1, A-08.1, A-08.2 ; AAR-09 ; A-06.1 et T6.3 encore ouverts
- Plan §13, PRD §17 : Q-03 retirée des questions ouvertes

## Suite v1.3.0 — 2026-12-09
**Changement :** retour au modèle local Ollama, exécuté entièrement sur le GPU ; l'API (D-07, D-08) est abandonnée avant toute livraison.  **Demandé par :** utilisateur.  **Décision :** D-09
- PRD v1.3.0 : textes « API » revenus au modèle local ; contrainte §11 (RTX 2050, 4 Go, 100 % GPU) ; hypothèse §12 (modèle 3B)
- TRD v1.3.0 : pile (ADR-15, modèles 3B, `num_gpu`), plateformes, NFR-12 (exécution sur GPU) ajoutée ; NFR-06 et NFR-08 revenues à `localhost:11434` et `num_ctx`
- Architecture v1.3.0 : ADR-02 remplacé par ADR-15 ; ADR-14 retiré (jamais livré) ; ADR-13 sans mention de l'API
- System Design v1.3.0 : latence 3B sur RTX 2050 (hypothèse, T7.2), mémoire GPU, FM-19 ajouté ; coût revenu à l'énergie locale
- App Flow v1.3.0 : ST-02 (modèle 3B), ST-16 ajouté (modèle hors GPU)
- Plan v1.3.0 : M7 redéfini (T7.1 fait, T7.2, T7.3) ; SP-1 annoté
- Schéma, Design Brief v1.3.0 : textes « API » revenus à Ollama (`num_ctx`, `machine` avec GPU)
- review.md : D-09, I-19, I-20 (estimations multi-agents à recalculer), Q-10 close, Q-11 ouverte ; traçabilité : NFR-12, FM-19, ADR-15
- Code : `OllamaClient` restauré + `GpuRequired`, `doctor` (GPU, chargement, `/api/ps`), `require_gpu` ; `ApiClient` et `tests/test_api_client.py` supprimés ; `tests/test_gpu.py` (6 tests)
- AGENTS.md : règle « aucune API cloud » rétablie, règle GPU ajoutée ; README, PROGRESS, présentation mis à jour
- Identifiants des versions 1.2.x non réutilisés : FM-18, ST-15 et ADR-14 restent attachés à l'API retirée

## Suite v1.2.1 — 2026-12-09
**Changement :** fournisseur AgentRouter remplacé par Mistral La Plateforme (AgentRouter refuse les clients hors de sa liste d'outils de code).  **Demandé par :** utilisateur.  **Décision :** D-08
- PRD, TRD, Architecture, System Design, App Flow, Plan, traçabilité v1.2.1 : URL `https://api.mistral.ai/v1`, modèles `codestral-latest` et `mistral-small-latest`, ADR-14 amendé (contexte, champ de graine `api_seed_field`, alternatives rejetées)
- review.md : D-08, I-18, Q-10 reformulée
- Code : `ApiClient(seed_field=…)`, erreur Mistral `invalid_model` traitée comme modèle absent, `doctor` et configs pointent vers Mistral ; test ajouté (36 tests)
- AGENTS.md, README, PROGRESS, présentation et discours mis à jour
- Schéma, Design Brief : en-tête de version seulement (aucune mention du fournisseur, vérifié) ; aar.md (AAR-08 garde l'historique D-07)

## Suite v1.2.0 — 2026-12-09
**Changement :** le modèle local (Ollama, `qwen2.5-coder:7b`) est remplacé par un modèle appelé par API via la passerelle AgentRouter (compatible OpenAI).  **Demandé par :** utilisateur.  **Décision :** D-07  **AAR :** AAR-08
- PRD v1.2.0 : résumé, G-5, F-05, F-15, F-16, AC-16.1, §7 (API cloud retirée du hors-périmètre, modèles locaux et multi-fournisseurs ajoutés), §9, §11, §12, 3 risques (données chez un tiers, modèle retiré, quota), glossaire
- TRD v1.2.0 : pile (ADR-14), plateformes, codes de sortie, rôles, service externe AgentRouter, clé API et données envoyées (§12), NFR-06 réécrite, NFR-08 (`max_tokens`), tests, environnements, coûts, hypothèses, risques
- Architecture v1.2.0 : contexte, SVC-doctor, SVC-llm, IF-06 (`ApiClient`, nouvelles erreurs), IF-10, déploiement, ADR-02 remplacé, ADR-14 ajouté, ADR-08/10/13 précisés
- Schéma v1.2.0 : `options.max_tokens` à la place de `num_ctx`, `machine` sans GPU ni Ollama, transitions de `RunStatus`, validation de la réponse
- System Design v1.2.0 : latence API supposée 8 s / 25 s ; DF-01 ≈ 55 s (p95 ≈ 103 s) ; DF-06 ≈ 77 s (p95 ≈ 301 s) ; `full` ≈ 1,1 h, `agents` ≈ 1 h ; FM-01, FM-02, FM-05 réécrits ; FM-18 ajouté ; coût en tokens
- App Flow v1.2.0 : J-01 sans clé, ST-02 et ST-03 réécrits, ST-15 ajouté
- Plan v1.2.0 : M7 (T7.1 fait, T7.2, T7.3), T1.6 et T3.1 marquées remplacées, T4.9 sans énergie GPU, questions ouvertes
- review.md : D-07, Q-08 répondue, Q-10, I-17 ; traçabilité : ADR-14, T7.1, ligne F-15
- Hors suite : `AGENTS.md` (règle réseau et clé), `README.md`, `PROGRESS.md`, `docs/analysis.md` ; code : `ApiClient`, `doctor`, `cli`, `report`, configs, `tests/test_api_client.py`
- Non affectés sur le fond (vérifiés) : Design Brief (aucune mention du modèle ni du GPU ; version alignée)

## Suite — implémentation 2026-12-06
**Changement :** `docs/specs/schema/models.py` est exécuté et déplacé vers `src/testmender/models.py` (T2.1). Les contrats de champs ne changent pas. I-14, I-15 et I-16 sont ouverts dans `review.md`.

## Suite v1.1.0 — 2026-11-11
**Changement :** ajout d'une stratégie de réparation multi-agents (diagnostiqueur, réparateur, critique), priorité P2.  **Demandé par :** utilisateur.  **Décision :** D-05  **AAR :** AAR-01
- PRD v1.1.0 : F-18, US-17 (AC-17.1–17.6), 2 risques, 3 termes de glossaire ; §9 précise la durée multi-agents
- TRD v1.1.0 : traçabilité F-18, ligne de pile (sans framework d'agents), NFR-01 limitée, NFR-11, coût, tests ; I-10, I-11
- Architecture v1.1.0 : `MultiAgentStrategy` dans SVC-repair, validation des brouillons par SVC-pipeline, IF-05 et IF-08 précisées, ADR-13 ; I-11
- Schéma v1.1.0 : stratégie MULTI_AGENT, `AgentTrace`, `Draft`, `CriticReview`, `agent_role`/`agent_round`, rôle des gabarits, config `multi_agent`, politiques `MaPolicy`, `critic_stats`, règles d'issue pour les brouillons ; `schema/models.py` mis à jour (toujours non exécuté)
- System Design v1.1.0 : config `agents`, DF-06, estimations (≈ 112 s par tentative, ≈ 2 h pour `agents`, ≈ 2,4× le temps GPU), FM-17, tests, compromis
- App Flow v1.1.0 : option `--strategies MULTI_AGENT`, J-06, ST-07 précisé, ST-13, ST-14, FM-17
- Design Brief v1.1.0 : C-agent-timeline, C-draft-compare, notes S-12 et S-14
- Plan v1.1.0 : T4.10, T4.11, ordre de coupe (F-18 en premier), date limite de démarrage 2026-11-22, charge de B
- Correction avant publication : budget d'appels porté de 6 à 7 (I-12)
- Non affectés sur le fond : traçabilité (ligne F-18 ajoutée), README (feuille de route M4 complétée)

## Suite v1.0.0 — 2026-10-26
**Changement :** création de la suite de spécifications.  **Demandé par :** utilisateur.  **Décisions :** D-00 à D-04
- PRD v1.0.0 : F-01–F-17, US-01–US-16 ; périmètre validé (D-01) ; AC-04.3 et AC-06.1 réécrits (I-07), G-5 aligné sur NFR-02 (I-09)
- TRD v1.0.0 : pile Python + Java + Ollama, NFR-01 à NFR-10 ; NFR-06 précisée (I-06)
- Architecture v1.0.0 : 11 composants, IF-01 à IF-13, ADR-01 à ADR-12 ; séparation public / vérité terrain dans IF-02 et IF-13 (I-02, I-03, I-04)
- Schéma v1.0.0 : 9 entités fichiers, table de décision des issues, `schema/models.py` (non exécuté) ; I-01, I-05
- System Design v1.0.0 : DF-01 à DF-05, FM-01 à FM-16 ; états renommés ST-xx (I-08)
- App Flow v1.0.0 : S-01 à S-15, J-01 à J-05, ST-01 à ST-12
- Design Brief v1.0.0 : jetons clair/sombre, 12 composants C-*
- Plan v1.0.0 : M1–M6, T1.1–T6.6, agent files
