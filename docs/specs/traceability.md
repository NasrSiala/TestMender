# Matrice de traçabilité — TestMender

Version de la suite : v1.3.0 · Dernière mise à jour : 2026-12-09

| Fonctionnalité | Récit | Priorité | Critères | Écrans | Entités | Composants | Flux | API / NFR | Composants UI | Tâches | Statut |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F-01, F-02 | US-01 | P0 | AC-01.1–01.4 | S-02, S-03, S-04, S-05, S-10 | E-case, E-truth, E-annotation | SVC-benchmark, SVC-runner | DF-03 | IF-01, IF-02, IF-03 | C-cli-table | T1.2, T1.5, T2.1–T2.9 | ready |
| F-03 | US-02 | P0 | AC-02.1–02.3 | S-06 | E-attempt (TestExecution) | SVC-runner | DF-01 (étape 2) | IF-03, IF-11, NFR-05 | C-cli-progress | T2.4 | ready |
| F-04 | US-03 | P0 | AC-03.1–03.4 | S-12 | E-attempt (context) | SVC-context | DF-01 (étape 3) | IF-04, NFR-08 | C-diff-view | T3.4 | ready |
| F-05 | US-04 | P0 | AC-04.1–04.4 | S-06, S-12 | E-llm_call, E-prompt_template, E-cache_entry | SVC-llm, SVC-repair | DF-01 (étapes 4–5) | IF-05, IF-06, IF-10 | C-prompt-view | T3.1, T3.3, T3.5 | ready |
| F-06 | US-05 | P0 | AC-05.1–05.3 | S-12 | E-attempt (ApplyResult) | SVC-repair, SVC-runner | DF-01 (étapes 6–7) | IF-07, NFR-05 | C-diff-view | T3.5, T5.3 | ready |
| F-07 | US-06 | P0 | AC-06.1–06.4 | S-12, S-13 | E-attempt (Validation), E-truth | SVC-oracle | DF-01 (étapes 7–8) | IF-08 | C-status-badge, C-data-table | T3.7, T4.8 | ready |
| F-08 | US-07 | P0 | AC-07.1–07.3 | S-07, S-11 | E-metric_set | SVC-metrics | DF-04 | IF-13, NFR-03 | C-metric-tile, C-confusion-matrix | T3.9, T5.1, T5.6 | ready |
| F-09 | US-08 | P0 | AC-08.1–08.3 | S-09, S-12 | E-llm_call, E-prompt_template | SVC-llm, SVC-report | DF-01 (étape 5), DF-04 | NFR-04 | C-prompt-view | T3.3, T3.6, T4.1 | ready |
| F-10 | US-09 | P0 | AC-09.1–09.2 | S-08, S-11, S-12, S-13 | E-metric_set, E-attempt | SVC-report | DF-04 | NFR-06 | C-toc, C-data-table, C-callout | T3.10, T4.6 | ready |
| F-16 | US-10 | P0 | AC-10.1–10.3 | S-06 (ST-05) | E-cache_entry | SVC-llm | DF-02 | IF-06, NFR-03, ADR-08 | C-cli-error | T3.2, T5.6, T5.7 | ready |
| F-17 | US-11 | P0 | AC-11.1–11.2 | S-01, S-15, S-11 | E-run | SVC-cli, SVC-doctor | DF-02, DF-04 | NFR-02, NFR-09 | C-cli-table | T1.3, T5.5, T6.1–T6.3 | ready |
| F-11 | US-12 | P1 | AC-12.1–12.2 | S-06, S-14 | E-prompt_template, E-metric_set | SVC-llm, SVC-metrics, SVC-report | DF-01 | — | C-bar-chart-ci | T4.1, T4.5 | ready |
| F-12 | US-13 | P1 | AC-13.1 | S-14 | E-attempt | SVC-repair | DF-05 | — | C-bar-chart-ci | T4.2 | ready |
| F-13 | US-14 | P1 | AC-14.1 | S-14 | E-metric_set | SVC-pipeline, SVC-metrics | DF-01 | — | C-bar-chart-ci | T4.3 | ready |
| F-14 | US-15 | P1 | AC-15.1 | S-12, S-14 | E-attempt (pit) | SVC-oracle, SVC-runner | DF-01 (étape 7) | IF-11 | C-data-table | T4.4 | ready |
| F-15 | US-16 | P2 | AC-16.1 | S-14 | E-metric_set | SVC-llm, SVC-metrics | DF-01 | IF-10 | C-bar-chart-ci | T4.7 | drafted (Q-08) |
| F-18 | US-17 | P2 | AC-17.1–17.6 | S-06, S-12, S-14 (ST-13, ST-14) | E-attempt (AgentTrace, Draft), E-llm_call (agent_role), E-prompt_template (role), E-metric_set (policy, critic_stats) | SVC-repair, SVC-pipeline, SVC-oracle, SVC-metrics, SVC-report | DF-06 | IF-05, IF-06, IF-08, NFR-04, NFR-11, ADR-13 | C-agent-timeline, C-draft-compare, C-bar-chart-ci | T4.10, T4.11 | ready |

**Éléments sans récit, rattachés à une NFR** : SVC-doctor (NFR-09, NFR-02) ; FM-01…FM-16 (NFR-05, NFR-10) ; FM-17 (US-17, NFR-11) ; FM-19, ADR-15, T7.1–T7.3 (NFR-12) ; T5.2–T5.4 (NFR-01, NFR-07) ; T6.4–T6.5 (grille d'évaluation : esprit critique) ; C-callout « Limites » (G-2).
