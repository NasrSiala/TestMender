# TRD — TestMender

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: Q-06] |
| Statut | Validé |
| Version | v1.3.0 |
| Dernière mise à jour | 2026-12-09 |
| Version de la suite | v1.3.0 |
| Documents liés | [PRD](01-prd.md) · [Architecture](03-architecture.md) · [Schéma](04-backend-schema.md) · [System Design](05-system-design.md) · [App Flow](06-app-flow.md) · [Design Brief](07-design-brief.md) · [Plan](08-implementation-plan.md) |

## 1. Objet et périmètre

Ce document fixe la pile technique, les plateformes, les cibles non fonctionnelles (NFR), les conventions de la CLI et des fichiers, la sécurité et les environnements de TestMender. La structure interne est dans l'Architecture ; la tenue en charge et les pannes dans le System Design.

## 2. Traçabilité des exigences

| Fonctionnalité | Exigences techniques |
|---|---|
| F-01 SUT | §5 ShopCart, Java 21, JUnit 5, Maven Wrapper |
| F-02 Benchmark | §7 fichiers, ADR-03, ADR-09 |
| F-03 Exécution | Maven Surefire XML, NFR-05 |
| F-04 Contexte | NFR-08 budget de tokens |
| F-05 LLM | Ollama sur GPU obligatoire, qwen2.5-coder:3b, sorties structurées, ADR-15, ADR-04 |
| F-06 Bac à sable | NFR-05, §12 sécurité |
| F-07 Fausses réparations | ADR-05, PIT (F-14) |
| F-08 Métriques | NFR-03, §15 tests |
| F-09 Journal | NFR-04 |
| F-10 Rapport | Jinja2, ADR-11, NFR-06 |
| F-16 Rejeu | ADR-08, NFR-02, NFR-03 |
| F-17 Démo | NFR-02, NFR-09 |
| F-11–F-15 | Config `variants`, `reps`, `models`, `pit` |
| F-18 Multi-agents | Config `strategies: [MULTI_AGENT]`, `multi_agent` ; orchestration en Python simple, sans framework d'agents (ADR-13) ; NFR-04, NFR-11 |

## 3. Plateformes

| Plateforme | Niveau |
|---|---|
| Windows 11 (machine de référence, GPU NVIDIA RTX 2050, 4 Go) | Supportée, mode live (modèle sur GPU) + rejeu |
| Linux (Ubuntu 22.04+) | Supportée, mode rejeu ; live si Ollama installé |
| macOS | Au mieux, non testé |

## 4. Pile technique

| Couche | Choix | Version | ADR |
|---|---|---|---|
| Orchestrateur | Python | ≥ 3.10 | ADR-01 |
| CLI | Typer | 0.12+ | ADR-12 |
| Modèles de données / validation | Pydantic | v2 | ADR-06, ADR-12 |
| Client HTTP Ollama | httpx | 0.27+ | ADR-02 |
| Rapport | Jinja2 + CSS/SVG en ligne | 3.1+ | ADR-11 |
| Manifestes | PyYAML | 6+ | ADR-03 |
| Tests du pipeline | pytest, pytest-cov | 8+ | — |
| Qualité | ruff, import-linter | — | ADR-09 |
| Orchestration multi-agents (F-18) | Boucle Python dans `testmender.repair` ; aucune bibliothèque d'agents (LangGraph, AutoGen, CrewAI exclues) | — | ADR-13 |
| LLM | Ollama, modèle `qwen2.5-coder:3b-instruct-q4_K_M` (second modèle F-15 : `llama3.2:3b-instruct-q4_K_M`), `num_gpu` = 999 | Ollama ≥ 0.5 (sorties structurées, `/api/ps`) | ADR-15 (remplace ADR-02) |
| SUT | Java 21 (Temurin), JUnit 5.11, Maven Wrapper 3.9 | — | ADR-07 |
| Rapports de tests | Maven Surefire 3.x (XML) | — | ADR-07 |
| Mutation | PIT 1.17 + pitest-junit5-plugin | — | F-14 |
| VCS | Git ≥ 2.40 (sous-processus) | — | ADR-03 |

Pas de base de données : stockage en fichiers JSON/JSONL/YAML validés par JSON Schema (ADR-06).

## 5. Système sous test : ShopCart

Projet Maven `sut/shopcart`, Java 21, ~800 lignes de production, ~60 tests JUnit 5 (assertions JUnit uniquement, pas d'AssertJ, pour simplifier les heuristiques).

| Paquet | Contenu |
|---|---|
| `model` | `Product`, `Category`, `CartItem`, `Cart`, `Money` (BigDecimal, HALF_EVEN, 2 décimales) |
| `pricing` | `PricingService`, `DiscountRule` (pourcentage, X achetés = Y offerts), `PromoCode` |
| `tax` | `TaxCalculator` (taux par catégorie) |
| `inventory` | `Inventory`, `StockReservation` |
| `checkout` | `CheckoutService`, `Order`, `OrderStatus` (transitions) |
| `shipping` | `ShippingCalculator` (gratuit au-delà d'un seuil) |

La version de base (`baseline`) passe 100 % de ses tests. Chaque cas du benchmark est un patch appliqué sur cette base (ADR-03).

## 6. Résumé d'architecture

Pipeline en étapes : *matérialisation du cas → exécution des tests → contexte → stratégie de réparation (LLM, baseline ou multi-agents) → application en bac à sable → oracle → métriques → rapport*. Composants, interfaces et ADR : voir [Architecture](03-architecture.md).

## 7. Résumé du modèle de données

Fichiers : manifestes de cas publics (`benchmark/cases/`), vérité terrain séparée (`benchmark/truth/`), résultats par exécution (`results/runs/<run_id>/`), cache LLM (`results/llm_cache/`). Détail : [Schéma](04-backend-schema.md).

## 8. Conventions de la CLI et des fichiers (API publique)

TestMender n'expose pas d'API HTTP. Son interface publique est la CLI `tmender` et ses formats de fichiers.

- **Commandes** : `tmender <groupe> <verbe>` ; liste complète dans l'[App Flow](06-app-flow.md).
- **Configuration** : un fichier YAML (`configs/*.yaml`), toute option surchargeable en ligne de commande.
- **Codes de sortie** : `0` succès · `1` erreur d'utilisation · `2` échec de validation (benchmark invalide, cache manquant en rejeu) · `3` environnement (Ollama, JDK, Maven, Git absents ou injoignables) · `130` interruption (Ctrl+C, reprise possible).
- **Fichiers** : chaque fichier JSON/YAML porte `schema_version` ; JSON Schema publié dans `schemas/`. Les JSONL sont en mode ajout uniquement, une entrée par ligne, UTF-8.
- **Identifiants** : cas `C01`… ; exécution `R-AAAAMMJJ-HHMMSS-<6 hex>` ; tentative = `run_id/case_id/strategy/model/variant/rep` (déterministe).
- **Langue** : messages de la CLI et du rapport en français ; identifiants et énumérations en anglais.

## 9. Authentification et rôles

Outil local mono-utilisateur, sans authentification. Deux rôles d'usage, mêmes droits :

| Action | Étudiant opérateur | Enseignant évaluateur |
|---|---|---|
| Créer / valider des cas | oui | oui (non attendu) |
| Lancer en live (Ollama) | oui | oui si Ollama installé |
| Lancer en rejeu, générer le rapport | oui | oui |

L'équivalent d'un contrôle d'accès est l'**isolation de la vérité terrain** : les modules de contexte et LLM ne peuvent pas lire `benchmark/truth/` (ADR-09).

## 10. Services externes

| Service | Usage | Limite / coût | Défaillance | Plan de sortie |
|---|---|---|---|---|
| Ollama (local, `http://localhost:11434`) | `POST /api/chat`, `format` = JSON Schema | 1 requête à la fois (1 GPU) ; 0 € | FM-01, FM-02, FM-04, FM-05 | Interface `LlmClient` (IF-05) : autre serveur compatible |
| Maven Central | Résolution des dépendances, une seule fois (`doctor --prefetch`) | — | FM-10 | Dépôt `~/.m2` local, mode `-o` ensuite |

Aucun autre appel réseau.

## 11. Traitements de fond

Aucun service de fond. Exécution longue en premier plan avec reprise (`--resume`). Parallélisme interne décrit dans le System Design (ADR-10).

## 12. Sécurité et vie privée

- **Code généré par le LLM exécuté localement** : risque principal. Mesures : copie de travail jetable dans un répertoire temporaire ; modifications limitées à `src/main/java` et `src/test/java` du SUT ; analyse des modifications qui refuse les API interdites (`Runtime.exec`, `ProcessBuilder`, `java.net.*`, `System.exit`, `Files.delete*`, `java.lang.reflect`) → FORBIDDEN_API ; délai de 120 s par exécution Maven, arrêt de l'arbre de processus.
- **Aucune donnée personnelle** dans les prompts : le code du SUT est synthétique. Les noms des annotateurs ne figurent que dans `annotations.csv`.
- **Pas de secret** : aucune clé API (modèle local).
- **Fuite de la vérité terrain** vers le LLM : interdite (AC-03.2), contrôlée par import-linter et un test dédié.

## 13. Conformité

Sans objet (pas de données personnelles, pas de production). Licence des modèles : qwen2.5-coder sous licence Apache 2.0, à citer dans le README.

## 14. Exigences non fonctionnelles

| ID | Exigence | Cible | Conditions de mesure | Preuve |
|---|---|---|---|---|
| NFR-01 | Durée d'une tentative live (hors PIT), stratégies `LLM` et `BASELINE` | p95 ≤ 180 s | Machine de référence, config `reference`, 32 cas | System Design DF-01 ; T5.4 |
| NFR-02 | Démo en rejeu | Rapport depuis les résultats versionnés ≤ 1 min ; ré-validation complète de la config `reference` ≤ 15 min | 4 workers, 16 Go RAM, SSD | DF-02, DF-04 ; T5.5, T6.3 |
| NFR-03 | Déterminisme du rejeu | `metrics.json` identique octet pour octet à la référence | Même commit du pipeline | DF-02 ; T5.6 |
| NFR-04 | Journalisation des prompts | 100 % des appels LLM (y compris relances et cache) dans `prompts.jsonl` | Toute exécution | DF-01 ; T3.6 |
| NFR-05 | Isolation | 0 modification de `sut/` et `benchmark/` par une exécution ; délai 120 s par appel Maven | Toute exécution | FM-08, FM-09 ; T5.3 |
| NFR-06 | Hors ligne | Aucun appel réseau hors `localhost:11434` (seule exception : `tmender doctor --prefetch`, une fois, vers Maven Central) ; rapport HTML sans ressource externe | Toute exécution | T4.6 |
| NFR-07 | Qualité du pipeline | Couverture pytest ≥ 70 % sur `metrics`, `oracle`, `repair`, `runner`, `context` | `pytest --cov` | T5.1 |
| NFR-08 | Budget de contexte | Prompt ≤ 6 000 tokens ; `num_ctx` = 8 192 | Toute tentative | DF-01, FM-06 ; T3.4 |
| NFR-09 | Portabilité | Démo OK sous Windows 11 et Ubuntu 22.04 | Clone propre | T6.3 |
| NFR-10 | Reprise | Perte ≤ 1 tentative après un arrêt brutal (RPO) ; reprise par `--resume` | Arrêt forcé pendant une exécution | FM-12 ; T5.3 |
| NFR-11 | Durée d'une tentative live `MULTI_AGENT` (hors PIT) | p95 ≤ 360 s ; ≤ 7 appels d'agents par tentative | Machine de référence, config `agents`, 32 cas | System Design DF-06 ; T4.11 |
| NFR-12 | Exécution sur GPU | 100 % du modèle en mémoire GPU (`size_vram` = `size` dans `GET /api/ps`) pour toute tentative live ; sinon arrêt (exécution ABORTED), jamais de repli CPU | Toute exécution live | ADR-15, FM-19 ; T7.1, T7.2 |

Disponibilité et RTO : sans objet (outil local, pas de service).

## 15. Observabilité

Barre de progression en console ; `pipeline.log` par exécution (niveau INFO, DEBUG avec `-v`) ; durées par étape enregistrées dans chaque tentative ; tokens et latence par appel LLM.

## 16. Stratégie de test (du pipeline)

| Niveau | Contenu | Outil |
|---|---|---|
| Unitaire | métriques (valeurs calculées à la main), arbre de décision de l'oracle, application des modifications, analyse Surefire, construction du contexte, clé de cache | pytest |
| Intégration | 2 cas de test intégrés + LLM factice (`FakeLlmClient`) renvoyant des réponses préparées | pytest |
| Contrat | import-linter : `context` et `llm` n'importent pas `benchmark.groundtruth` | lint-imports |
| Bout en bout | 1 cas avec Ollama réel (marqueur `slow`) ; config `smoke` en rejeu | pytest, CLI |
| Pannes | FM-01, FM-03, FM-08, FM-11, FM-12 | pytest + scripts |

## 17. Environnements et livraison

| Environnement | Rôle |
|---|---|
| Dev (portables du binôme) | Développement, tests avec `FakeLlmClient` |
| Référence (portable GPU) | Produit l'exécution de référence et le cache versionnés |
| Évaluateur (toute machine) | Clone propre, rejeu, rapport |

Livraison = tag Git `v1.0.0` + rapport de référence dans `results/runs/<ref>/`. Pas de CI imposée ; les commandes de vérification sont dans le [Plan](08-implementation-plan.md).

## 18. Dépendances

JDK 21, Git ≥ 2.40, Python ≥ 3.10, Ollama ≥ 0.5 (mode live uniquement), ~2 Go d'espace disque libre.

## 19. Estimation des coûts

| Poste | Estimation |
|---|---|
| Équivalent cloud | calculé dans le rapport à partir des tokens et d'un prix par million de tokens paramétrable (indicatif) |
| Calcul GPU, expérience complète | ≈ 3 h (System Design §5) ; ≈ 0,4 kWh |
| Calcul local | Maven seulement ; plus de GPU requis |
| API | 0 € (modèle local) |
| Temps humain | dominé par la création des cas (≈ 30–45 min par cas, soit ~20 h pour 32 cas) |

## 20. Décisions de pile

ADR-01 (Python), ADR-02 (Ollama/Qwen), ADR-03 (cas en patchs), ADR-04 (format de modification), ADR-06 (fichiers), ADR-07 (Maven/Surefire), ADR-08 (cache), ADR-11 (HTML statique), ADR-12 (bibliothèques Python). Détails dans l'[Architecture](03-architecture.md#adr).

## 21. Hypothèses

- Le portable de référence a ≥ 16 Go de RAM [TBD: Q-09] ; sinon `workers: 2` (NFR-02 à re-mesurer).
- Ollama ≥ 0.5 respecte le paramètre `format` (JSON Schema) avec qwen2.5-coder:3b, et `GET /api/ps` donne `size` et `size_vram` du modèle chargé.

## 22. Risques

| Risque | Atténuation |
|---|---|
| Sorties structurées mal respectées par le modèle 7B | Validation Pydantic + 2 relances (FM-03) ; mesurer le taux INVALID_OUTPUT |
| Non-déterminisme GPU même à température 0 | Cache + rejeu (ADR-08) ; on ne promet le déterminisme qu'en rejeu |
| Lenteur de Maven sous Windows | Mode hors ligne, `-q`, sélection de tests, workers parallèles |

## 23. Questions ouvertes

Q-09 (RAM du portable de référence). Voir [review.md](review.md).

## 24. Glossaire

Voir le glossaire du [PRD](01-prd.md#16-glossaire).
