# Plan d'implémentation — TestMender

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: Q-06] — notés **A** (SUT + benchmark) et **B** (pipeline) |
| Statut | Validé |
| Version | v1.3.0 |
| Dernière mise à jour | 2026-12-09 |
| Version de la suite | v1.3.0 |
| Documents liés | [PRD](01-prd.md) · [TRD](02-trd.md) · [Architecture](03-architecture.md) · [Schéma](04-backend-schema.md) · [System Design](05-system-design.md) · [App Flow](06-app-flow.md) · [Design Brief](07-design-brief.md) · [Traçabilité](traceability.md) · [Revue](review.md) · [AAR](aar.md) |

## 1. Documents sources et ordre de priorité en cas de conflit

PRD > TRD > Architecture > Schéma > System Design > App Flow > Design Brief > ce plan. Tout conflit est consigné dans `review.md` (I-xx) avant d'écrire du code.

## 2. Périmètre

Tous les P0 (F-01 à F-10, F-16, F-17) en M1–M3 et M5–M6 ; P1 (F-11 à F-14) en M4 ; P2 (F-15, F-18) seulement si T4.1–T4.5 sont terminés : F-18 démarre au plus tard le 2026-11-22, sinon elle est coupée ; F-15 au plus tard le 2026-11-25.
**Coupables en cas de retard** (dans cet ordre) : F-18 → F-15 → F-14 (PIT) → répétitions réduites à 2 (F-13) → variante `cot` (F-11). Jamais coupables : F-07, F-08, F-16, F-17.

## 3. Règles d'engagement (agent ou humain)

- **À lire d'abord** : `AGENTS.md`, `PROGRESS.md`, la tâche et les ID qu'elle cite.
- **Garde de périmètre** : ne rien construire hors d'une tâche ; une découverte qui change le périmètre remonte au PRD (avec accord) avant toute modification.
- **S'arrêter et demander** si : une tâche contredit un document ; une règle de dépendance de l'Architecture §6 devrait être violée ; un test de non-fuite échoue ; un choix de pile non couvert par un ADR apparaît ; une métrique est redéfinie.
- **Secrets** : aucun requis ; ne jamais en ajouter.
- **Git** : une branche par tâche `t<id>-<slug>` ; commits petits, message `T3.5: …` ; ne jamais réécrire l'historique de `main` ; ne jamais committer `results/runs/*` sauf l'exécution de référence (T5.7).
- **Vérité terrain** : ne jamais coller le contenu de `benchmark/truth/` dans un prompt, y compris pendant le développement assisté par IA (journalisé dans `docs/dev-prompt-log.md`).
- **AAR** : à chaque jalon, écrire l'AAR dans `docs/specs/aar.md` avant de demander l'approbation ; vérifier d'abord les actions ouvertes de l'AAR précédent.

## 4. Commandes de vérification

| Nom | Commande |
|---|---|
| `V-lint` | `ruff check . && ruff format --check .` |
| `V-arch` | `lint-imports` |
| `V-unit` | `pytest -q -m "not slow"` |
| `V-cov` | `pytest -q -m "not slow" --cov=testmender --cov-report=term-missing` |
| `V-sut` | `cd sut/shopcart && ./mvnw -q -o test` (Windows : `mvnw.cmd`) |
| `V-bench` | `tmender cases validate` |
| `V-smoke` | `tmender run --config configs/smoke.yaml --replay <run smoke>` |
| `V-iso` | `git status --porcelain sut benchmark` (doit être vide après une exécution) |
| `V-all` | `V-lint && V-arch && V-unit && V-sut` |

## 5. Explorations (spikes)

| ID | Question | Durée max | Sortie |
|---|---|---|---|
| SP-1 | qwen2.5-coder:7b (remplacé par 3b, D-09) respecte-t-il `format` (JSON Schema) sur 5 prompts réalistes ? latence ? | 2 h | note dans `PROGRESS.md` ; ajuste §3 du System Design si besoin (T1.6) |
| SP-2 | Durée réelle de `mvnw -o -q test` sur ShopCart sous Windows | 1 h | idem (T1.2) |

## 6. Jalons

| Jalon | Dates (hypothèse : remise 2026-12-04) | Qui | Porte humaine |
|---|---|---|---|
| M1 Mise en place | 27/10 → 30/10 | A + B | — |
| M2 Données et benchmark | 29/10 → 09/11 (cas C13–C32 jusqu'au 16/11) | A (B : T2.1, T2.2, T2.4) | **Oui** : vérité terrain + κ + Q-03 |
| M3 Parcours principal | 03/11 → 16/11 | B (A : cas) | — |
| M4 Fonctions secondaires (P1/P2) | 17/11 → 25/11 | A + B | — |
| M5 Qualité, charge, résilience | 24/11 → 29/11 | A + B | — |
| M6 Livraison | 30/11 → 03/12 | A + B | **Oui** : démo en clone propre |

## 7. Tâches

Taille : S ≤ 2 h, M ≤ 1 j, L ≤ 3 j.

### M1 — Mise en place
| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|
| T1.1 | Squelette du dépôt : `pyproject.toml` (Typer, Pydantic, httpx, Jinja2, PyYAML ; pytest, ruff, import-linter), arborescence `src/testmender/*` vide selon Architecture §5, contrats import-linter (couches + non-fuite), `.gitignore`, `AGENTS.md`, `PROGRESS.md` | ADR-01, ADR-09, ADR-12 | `V-lint`, `V-arch`, `V-unit` passent (0 test OK) | V-all | — | M |
| T1.2 | SUT ShopCart de base : 6 paquets (TRD §5), ~800 lignes, ~60 tests JUnit 5, Maven Wrapper, Surefire, plugin PIT ; SP-2 | F-01 | `V-sut` vert ; durée mesurée notée | V-sut | — | L |
| T1.3 | `tmender doctor` (S-01) + `--prefetch` ; ST-01 à ST-04 | IF-12, FM-02, FM-10, FM-13 | contrôles OK sur la machine de référence ; messages conformes à l'App Flow §9 | V-unit | T1.1 | M |
| T1.4 | Envoyer la proposition de SUT à l'enseignant (Q-03) | PRD §1, TRD §5 | **fait 2026-12-13** : réponse consignée en D-10 | — | — | S |
| T1.5 | Catalogue des types de changements et guide d'écriture des cas (`benchmark/catalogue.md`) : répartition cible 14 OBSOLETE_TEST / 13 REAL_BUG / 5 MIXED, ≥ 3 messages trompeurs | Schéma §6, G-1 | catalogue relu par A et B | — | — | S |
| T1.6 | SP-1 : test d'Ollama + sorties structurées | ADR-02 | note de latence et de conformité JSON | — | — | S |

### M2 — Données et benchmark (porte humaine)
| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|
| T2.1 | Déplacer `docs/specs/schema/models.py` dans `src/testmender/models.py` ; générer `schemas/*.schema.json` ; tests de validation (cas valides/invalides) | Schéma §5–§6 | **schéma exécuté** ; tests verts | V-unit | T1.1 | M |
| T2.2 | `benchmark.public` / `groundtruth` / `materialize` (IF-01, IF-02) : dépôt Git temporaire avec commits `before`/`after` | ADR-03, ADR-09 | test : `git diff before after` = `after.patch` ; `context` ne peut pas importer `groundtruth` | V-unit, V-arch | T2.1 | M |
| T2.3 | Outils de création `case new` / `case capture` (S-02, S-03) | J-02 | création de C01 de bout en bout | V-unit | T2.2 | M |
| T2.4 | `runner` (IF-03) : Maven avec délai, arrêt de l'arbre (Windows/Linux), analyse Surefire XML et erreurs de compilation | AC-02.1–02.3, FM-08 | tests sur rapports XML fictifs + test réel de délai | V-unit | T1.2 | M |
| T2.5 | `cases validate` (S-04, DF-03) et `cases list` (S-05) | AC-01.1–01.3, Schéma §13 | C01 valide ; cas cassé volontairement → ✗ avec le bon contrôle | V-bench | T2.3, T2.4 | M |
| T2.6 | Cas C01–C12 (5 OBSOLETE_TEST, 5 REAL_BUG, 2 MIXED) avec oracles et sentinelles | T1.5 | `V-bench` 12/12 | V-bench | T2.5 | L |
| T2.7 | Double annotation aveugle de C01–C12 + `annotate kappa` (S-10) | AC-01.4 | κ calculé ; désaccords résolus et justifiés dans `truth.yaml` | — | T2.6 | M |
| T2.8 | **Porte M2** : revue de la vérité terrain par A + B ; Q-03 résolue ; AAR-02 | — | **fait 2026-12-13** : Q-03 → D-10, étiquettes → D-11 | — | T2.7, T1.4 | S |
| T2.9 | Cas C13–C32 (9 OBSOLETE_TEST, 8 REAL_BUG, 3 MIXED) + annotation | T1.5 | `V-bench` 32/32 ; κ ≥ 0,8 (G-1) | V-bench | T2.8 | L |

### M3 — Parcours principal
| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|
| T3.1 | `OllamaClient` (IF-06, IF-10) : `format` JSON Schema, options, délais, 3 essais | ADR-02, FM-01, FM-04, FM-05 | test avec serveur HTTP factice ; 1 test `slow` réel | V-unit | T1.1 | M |
| T3.2 | `CachedClient`, `ReplayClient`, `FakeLlmClient` (ADR-08) | DF-02, §6 System Design | clé stable (test d'or) ; `CacheMiss` en rejeu | V-unit | T3.1 | M |
| T3.3 | Gabarits `zs/v1` et `fs/v1` (2 exemples tirés de cas **hors benchmark**) + schéma de réponse ; entrée v1 dans `docs/prompt-journal.md` | US-04, US-08 AC-08.3 | gabarits rendus sur C01 ; aucun exemple issu de C01–C32 | V-unit | T3.2 | M |
| T3.4 | `context` (IF-04) : diff `src/main`, test en échec, trace, signatures, budget 6 000 tokens, troncature ordonnée ; `test_no_leak` | AC-03.1–03.4, NFR-08, FM-06, FM-15 | test : aucun contenu de `truth/` dans un prompt rendu pour les 12 premiers cas | V-unit, V-arch | T2.2, T2.4 | M |
| T3.5 | `repair` : `LlmStrategy` (relances ≤ 2), application search/replace, contrôle de périmètre, API interdites (IF-05, IF-07) | AC-04.1–04.4, AC-05.1, ADR-04, FM-03, FM-07, FM-09 | tests pour chaque statut | V-unit | T3.3, T3.4 | M |
| T3.6 | Journal des prompts `prompts.jsonl` + `journal export` (S-09) | US-08, NFR-04 | 100 % des appels (y compris relances et cache) journalisés, test de comptage | V-unit | T3.5 | S |
| T3.7 | `oracle` (IF-08) : suite, oracles, sentinelles, heuristiques (Flag), table de décision du Schéma §8 | US-06, ADR-05 | un test par ligne de la table de décision | V-unit | T2.4, T3.5 | M |
| T3.8 | `pipeline` : orchestration, file bornée + pool (ADR-10), écriture JSONL atomique, `--resume`, progression ST-07, ST-03/05/06 | DF-01, §7–§8 System Design, NFR-10 | `run` sur C01–C03 avec `FakeLlmClient` ; reprise après arrêt | V-unit | T3.6, T3.7 | L |
| T3.9 | `metrics` (IF-13) + `eval` (S-07) : taux, Wilson, matrice, F1, κ | US-07, Schéma §8 | tests avec valeurs calculées à la main | V-cov | T3.8 | M |
| T3.10 | Rapport minimal (S-08, S-11, S-12, S-13) + CSV | US-09, Design Brief §14, §19 | rapport ouvert hors ligne pour une exécution de C01–C03 | V-unit | T3.9 | M |
| T3.11 | Première exécution live `reference` sur les cas disponibles ; mesurer les débits (System Design §3) ; AAR-03 | NFR-01 | exécution COMPLETED ; temps notés dans `PROGRESS.md` | V-iso | T3.10, T2.9 | S |

### M4 — Fonctions secondaires
| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|
| T4.1 | Variante `cot/v1` ; ablation du message de commit (`include_commit_message: [true,false]`) ; itération `fs/v2` à partir de l'analyse des échecs M3 ; journal d'ingénierie | US-12, F-11 | config `full` exécutable ; entrées v2 dans le journal avec effet mesuré | V-unit | T3.11 | M |
| T4.2 | `NaiveBaselineStrategy` (DF-05) | US-13 | tentatives baseline dans `reference` | V-unit | T3.8 | S |
| T4.3 | Répétitions (`reps`, `seed + rep`) + `rep_agreement` | US-14 | métrique calculée sur 3 répétitions | V-unit | T3.9 | S |
| T4.4 | PIT sur classe réparée vs référence (`--pit`) | US-15 | `pit_delta_mean` dans `metrics.json` | V-unit | T3.7 | M |
| T4.5 | Section Comparaisons (S-14) : C-bar-chart-ci, coûts, `--compare` | US-12–US-16, Design Brief §18 | rapport avec ≥ 2 configurations | V-unit | T4.1–T4.3 | M |
| T4.6 | Conformité du rapport : aucune ressource externe (NFR-06), contrastes AA dans les 2 thèmes, clavier, impression | Design Brief §20, §23 | liste de contrôle cochée dans `PROGRESS.md` | — | T4.5 | S |
| T4.7 | (P2) Second modèle (Q-08) | US-16 | config `models` exécutée | — | T4.5 | S |
| T4.8 | Revue humaine d'un échantillon de 20 tentatives (dont toutes les FR) pour estimer les erreurs de l'oracle | ADR-05 | taux de désaccord oracle/humain dans `docs/analysis.md` | — | T3.11 | M |
| T4.9 | Coûts : tokens, latence, équivalent cloud paramétrable, énergie | TRD §19, System Design §15 | section coûts du rapport | V-unit | T4.5 | S |
| T4.10 | (P2) `MultiAgentStrategy` (B) : gabarits `ma/v1` (diag, repair, critic) + schémas `Diagnosis`, `RepairDraftResponse`, `CriticReview` ; boucle bornée (DF-06) ; validation du premier et du dernier brouillon ; politiques `MaPolicy` et `critic_stats` dans `metrics` ; entrée `ma/v1` dans `docs/prompt-journal.md` | US-17, ADR-13, Schéma §5 et §8, FM-17 | tests avec `FakeLlmClient` scripté par rôle : chaque décision de la critique, budget de 7 appels, retour unique au diagnostiqueur, abstention sur rejet ; `test_no_leak` étendu aux trois rôles | V-unit, V-arch | T3.8, T3.9, T4.1 | M |
| T4.11 | (P2) Config `configs/agents.yaml` exécutée de nuit ; chronométrage NFR-11 ; bloc « Appel unique vs multi-agents » (S-14) et C-agent-timeline, C-draft-compare (S-12) | US-17, NFR-11, DF-06, Design Brief §14 et §19 | exécution COMPLETED et versionnée avec son cache ; p95 noté dans `PROGRESS.md` | V-iso | T4.10, T4.5 | S |

### M5 — Qualité, charge, résilience
| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|
| T5.1 | Couverture ≥ 70 % sur `metrics`, `oracle`, `repair`, `runner`, `context` | NFR-07 | `V-cov` | V-cov | M4 | M |
| T5.2 | Test d'intégration de bout en bout avec `FakeLlmClient` sur 2 cas de test intégrés | TRD §16 | vert en < 2 min | V-unit | T3.8 | S |
| T5.3 | Tests de pannes : FM-01, FM-03, FM-08, FM-09, FM-11, FM-12 ; contrôle d'isolation | System Design §14, NFR-05, NFR-10 | tous verts ; `V-iso` vide | V-unit, V-iso | T3.8 | M |
| T5.4 | Chronométrage live sur 32 cas | NFR-01 | p95 ≤ 180 s, ou écart consigné + ADR-02 revu | — | T2.9, T3.11 | S |
| T5.5 | Chronométrage du rejeu `reference` | NFR-02 | rapport ≤ 1 min ; rejeu ≤ 15 min | — | T5.7 | S |
| T5.6 | Double rejeu → `metrics.json` identiques | NFR-03 | `diff` vide | — | T5.7 | S |
| T5.7 | Expérience `full` de nuit (+ `models` si T4.7, + `agents` si T4.11 ne l'a pas déjà figée) ; figer l'exécution de référence ; `cache export` ; committer | System Design §4, AC-10.3 | exécutions COMPLETED, versionnées | V-iso | T4.1–T4.4 | M |

### M7 — Modèle local entièrement sur GPU (D-09, ajouté en v1.3.0)
| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|
| T7.1 | `num_gpu` = 999, contrôle `/api/ps` (`GpuRequired`), `doctor` GPU (`nvidia-smi`) et chargement, `require_gpu`, modèles 3B dans les configs | ADR-15, NFR-12, FM-19 | `tests/test_gpu.py` vert — **fait 2026-12-09** | `pytest -m "not slow"` | — | S |
| T7.2 | `ollama pull` des deux modèles ; `tmender doctor` ; 5 prompts réels | NFR-12, NFR-01, Q-11 | `doctor` : 100 % sur le GPU ; latence et taux de JSON valide notés dans `PROGRESS.md` ; System Design §3, DF-06 et NFR-11 recalculés (I-20) | `tmender doctor` | T7.1 | S |
| T7.3 | Exécution de référence live avec le modèle 3B | F-16, NFR-03 | **run live fait** `R-20261213-181258-090664` ; cache **pas encore versionné** (A-06.1) | `tmender run --config configs/reference.yaml` | T7.2 | M |

### M6 — Livraison (porte humaine)
| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|
| T6.1 | README : objectif, prérequis, démarrage rapide, démo, structure, définitions des métriques, limites, licence du modèle | US-11, F-17 | relu par le binôme | — | T5.7 | M |
| T6.2 | `scripts/demo.ps1` et `scripts/demo.sh` (S-15) avec comparaison automatique des métriques | J-01, AC-11.2 | exécutés avec succès | — | T6.1 | S |
| T6.3 | Reproduction en clone propre sur une 2e machine (Windows) et sous Linux/WSL ; chronométrage | NFR-02, NFR-09 | métriques identiques ; temps notés | — | T6.2 | S |
| T6.4 | `docs/analysis.md` : résultats, erreurs de l'IA (exemples de FR), limites de l'oracle, coûts, éthique (code généré exécuté, confiance excessive, biais des étiquettes) | grille d'évaluation 25 % + 15 % | relu | — | T5.7, T4.8 | M |
| T6.5 | Support de soutenance | T6.4 | répétition chronométrée | — | T6.4 | M |
| T6.6 | **Porte M6** : tag `v1.0.0` ; AAR-06 final | — | approbation | — | T6.3–T6.5 | S |

| ID | Tâche | Entrées | Sortie / définition de terminé | Vérif. | Dép. | Taille |
|---|---|---|---|---|---|---|

## 8. Point de contrôle de jalon

Avant de demander l'approbation : (1) `V-all` vert avec la sortie collée dans `PROGRESS.md` ; (2) critères d'acceptation des récits du jalon vérifiés un par un ; (3) `PROGRESS.md` à jour ; (4) problèmes consignés dans `review.md` ; (5) **AAR écrit dans `aar.md`** ; (6) approbation du binôme (et de l'utilisateur pour M2, M6).

## 9. Retour arrière par jalon

| Jalon | Retour arrière |
|---|---|
| M1–M3 | `git revert` des commits de la tâche ; aucune donnée persistante hors Git |
| M2 | un cas invalide est retiré (`RETIRED.md`), jamais modifié silencieusement après une exécution versionnée |
| M4 | une variante de prompt défaillante reste dans le journal, marquée « abandonnée » |
| M5–M6 | l'exécution de référence précédente reste versionnée ; on revient à son commit |

## 10. Calendrier

Voir §6. Charge estimée : A ≈ 45 h (SUT 8 h, 32 cas × 40 min ≈ 21 h, annotation 4 h, analyse/soutenance 12 h) ; B ≈ 50 h (pipeline 35 h, tests 8 h, rapport 7 h), + ≈ 10 h si F-18 (T4.10 ≈ 8 h, T4.11 ≈ 2 h).

## 11. Risques

| Risque | Signal | Réponse |
|---|---|---|
| Écriture des cas plus lente que prévu | < 12 cas au 09/11 | réduire à 30 cas (minimum G-1), coupes §2 |
| Débits réels du LLM 2× plus lents | T3.11 | 2 répétitions ; `full` sur 2 nuits |
| Refus du SUT par l'enseignant (Q-03) | réponse à T1.4 | AAR immédiat ; changement de SUT via le processus de synchronisation |

## 12. Hypothèses

Remise le 2026-12-04 (Q-02) ; ~10 h/semaine/personne.

## 13. Questions ouvertes

Q-02, Q-05, Q-06, Q-09, Q-11 — voir [review.md](review.md). Q-03 → D-10.
