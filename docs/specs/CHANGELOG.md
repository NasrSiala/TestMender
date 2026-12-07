# CHANGELOG de la suite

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
