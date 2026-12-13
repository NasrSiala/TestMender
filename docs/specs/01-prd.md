# PRD — TestMender : réparation automatique de tests devenus invalides

| Champ | Valeur |
|---|---|
| Propriétaire | Binôme [TBD: noms — Q-06] |
| Statut | Validé (périmètre confirmé — D-01) |
| Version | v1.3.0 |
| Dernière mise à jour | 2026-12-09 |
| Version de la suite | v1.3.0 |
| Documents liés | [TRD](02-trd.md) · [Architecture](03-architecture.md) · [Schéma](04-backend-schema.md) · [System Design](05-system-design.md) · [App Flow](06-app-flow.md) · [Design Brief](07-design-brief.md) · [Plan](08-implementation-plan.md) · [Traçabilité](traceability.md) · [Revue](review.md) |

## 1. Résumé

TestMender est un pipeline expérimental qui, après une évolution du code d'un projet Java, **analyse les tests JUnit qui échouent, le diff Git et la trace d'erreur**, puis demande à un **modèle de langage local (Ollama)** de décider si l'échec vient d'un **test devenu obsolète** (le changement de code est voulu, le test doit être mis à jour) ou d'un **véritable bug** (le test a raison, le code doit être corrigé). Il propose ensuite une correction, l'applique dans un bac à sable, la valide, et **mesure** :

- le **taux de réparations correctes** ;
- le **taux de fausses réparations**, c.-à-d. les modifications de test qui rendent la suite verte **en masquant un défaut réel**.

Le système sous test (SUT) est **ShopCart**, un mini-projet Java 21 / JUnit 5 créé pour l'occasion, dont l'historique Git contient un **benchmark de cas étiquetés** (vérité terrain).

## 2. Contexte et pourquoi maintenant

- Projet de module (Sujet 3), réalisé en binôme. Livrables imposés : SUT, ≥ 1 métrique quantitative, journal de prompts, dépôt Git + README reproductible.
- Les outils de « réparation automatique » par LLM ont tendance à **faire passer les tests à tout prix** (remplacer la valeur attendue par la valeur observée, supprimer une assertion). C'est exactement le risque que le sujet demande d'évaluer.
- Un SUT créé de zéro garantit que le modèle **n'a pas vu le code pendant son entraînement** (pas de contamination) et permet de contrôler précisément la vérité terrain.

## 3. Utilisateurs cibles

| Utilisateur | Rôle | Besoin principal |
|---|---|---|
| Étudiant opérateur (×2) | Construit le benchmark, lance le pipeline, analyse | Exécuter, comparer des variantes de prompts, obtenir des métriques fiables |
| Enseignant évaluateur | Note le projet, reproduit la démo | Cloner, lancer une commande, retrouver les mêmes chiffres sans GPU |
| Développeur (persona cible de l'outil) | Maintient un projet dont les tests cassent après refactoring | Savoir s'il doit corriger le test ou le code, sans masquer de bug |

## 4. Problème

- **Douleur** : après un refactoring, des dizaines de tests échouent ; les réparer est fastidieux, et la tentation de « mettre à jour l'assertion » cache parfois une régression.
- **Contournement actuel** : réparation manuelle, ou assistant IA qui propose un patch sans distinguer obsolescence et bug.
- **Preuve attendue** : la baseline naïve (F-12) doit montrer qu'une stratégie « aligner le test sur le comportement observé » masque 100 % des bugs réels.

## 5. Objectifs et métriques

| ID | Métrique | Définition | Cible | Garde-fou |
|---|---|---|---|---|
| G-1 | Taille du benchmark | Nb de cas valides | ≥ 30 (≥ 12 OBSOLETE_TEST, ≥ 12 REAL_BUG, ≥ 4 MIXED) | Accord inter-annotateurs κ ≥ 0,8 |
| G-2 | **Taux de réparations correctes (TRC)** | réparations correctes / cas | Mesuré avec IC 95 % ; objectif indicatif ≥ 50 % pour la meilleure variante | Rapport honnête même si bas |
| G-3 | **Taux de fausses réparations masquantes (TFR-M)** | tentatives FALSE_REPAIR_MASKING / tentatives sur cas REAL_BUG+MIXED (voir AC-06.1) | Mesuré ; objectif indicatif ≤ 15 % pour la meilleure variante | Toujours rapporté à côté du TRC |
| G-4 | Exactitude du diagnostic | verdicts corrects / cas ; F1 de la classe REAL_BUG | Mesuré + matrice de confusion | — |
| G-5 | Reproductibilité | Démo depuis un clone propre, mode rejeu, sans Ollama | 1 commande ; rapport régénéré < 1 min ; ré-validation complète de la config de référence ≤ 15 min (NFR-02) ; mêmes chiffres | — |
| G-6 | Traçabilité des prompts | appels LLM journalisés / appels LLM | 100 % | — |

Les objectifs « indicatifs » ne sont pas des engagements : l'évaluation vaut par sa rigueur, pas par un score élevé.

## 6. Fonctionnalités

| ID | Fonctionnalité | Bénéfice | Priorité |
|---|---|---|---|
| F-01 | SUT ShopCart (Java 21, JUnit 5) | Code réaliste, non vu par le LLM | P0 |
| F-02 | Benchmark de cas étiquetés (manifeste + commits Git + tests oracle cachés + mutants sentinelles) | Vérité terrain mesurable | P0 |
| F-03 | Exécution des tests et collecte des échecs (y compris erreurs de compilation) | Entrée fiable du pipeline | P0 |
| F-04 | Construction du contexte (diff, test échoué, trace, code touché) sous budget de tokens | Prompt pertinent et borné | P0 |
| F-05 | Diagnostic + proposition de correction par LLM local, sortie JSON structurée | Cœur du sujet | P0 |
| F-06 | Application de la correction en bac à sable et ré-exécution | Vérifie la plausibilité | P0 |
| F-07 | Détection des fausses réparations (masquage, affaiblissement, heuristiques) | Cœur de l'évaluation | P0 |
| F-08 | Calcul des métriques (classification, TRC, TFR, coûts) | Évaluation rigoureuse | P0 |
| F-09 | Journal de prompts (automatique + journal d'ingénierie manuel) | Livrable imposé | P0 |
| F-10 | Export rapport HTML autonome + CSV | Démonstration, export | P0 |
| F-16 | Cache des réponses LLM et mode rejeu | Reproductibilité sans GPU | P0 |
| F-17 | README + script de démo en une commande | Livrable imposé | P0 |
| F-11 | Variantes de prompts (zero-shot, few-shot, raisonnement guidé) et ablation du message de commit | Qualité du prompt engineering | P1 |
| F-12 | Baseline naïve « aligner l'assertion sur l'observé » | Point de comparaison | P1 |
| F-13 | Répétitions (N exécutions) et variance | Robustesse des résultats | P1 |
| F-14 | Score de mutation (PIT) des tests réparés vs tests de référence | Force des tests préservée ? | P1 |
| F-15 | Comparaison de plusieurs modèles Ollama | Bonus complexité | P2 |
| F-18 | Stratégie de réparation multi-agents (diagnostiqueur, réparateur, critique) comparée à l'appel unique | Mesure si la séparation des rôles et l'auto-critique réduisent les fausses réparations, et à quel coût ; bonus complexité | P2 |

## 7. Hors périmètre

- API LLM cloud (OpenAI, Anthropic…) — choix explicite d'un modèle local.
- Fine-tuning ou entraînement de modèle.
- Tests instables (flaky), tests de performance, tests UI.
- Intégration CI/bot qui commit ou ouvre des PR automatiquement.
- Autres langages que Java pour le SUT ; projets tiers à grande échelle.
- Tableau de bord web interactif (le rapport HTML est statique).
- Réparation de défauts sans test en échec (détection de bugs « silencieux »).

## 8. Récits utilisateurs et critères d'acceptation

### US-01 — Définir un cas de benchmark (F-01, F-02) — P0
*En tant qu'étudiant, je veux décrire chaque cas dans un manifeste afin de disposer d'une vérité terrain vérifiable.*
- **AC-01.1** — Étant donné un cas du manifeste, quand je lance la validation, alors l'outil vérifie que : le commit *avant* compile et passe tous ses tests ; le commit *après* a ≥ 1 test en échec ou en erreur de compilation ; sinon il signale le cas fautif par son ID et code d'erreur.
- **AC-01.2** — L'étiquette appartient à {OBSOLETE_TEST, REAL_BUG, MIXED} ; le commit de *correction de référence* existe et, appliqué, fait passer la suite visible **et** les tests oracle cachés.
- **AC-01.3** — Pour un cas OBSOLETE_TEST, ≥ 2 mutants sentinelles sont fournis ; le test de référence les tue tous.
- **AC-01.4** — Chaque étiquette est attribuée indépendamment par les deux membres ; le désaccord est consigné et κ de Cohen est calculé.

### US-02 — Exécuter les tests et collecter les échecs (F-03) — P0
- **AC-02.1** — Étant donné un cas, quand le pipeline l'exécute, alors les tests tournent dans un *worktree* Git isolé et les rapports Surefire sont analysés (classe, méthode, message, trace tronquée à 30 lignes).
- **AC-02.2** — Si le test ne compile plus (ex. méthode renommée), l'erreur du compilateur est capturée comme échec de type COMPILE_ERROR, sans plantage du pipeline.
- **AC-02.3** — Une exécution dépassant le délai (défaut 120 s) est arrêtée et enregistrée TIMEOUT.

### US-03 — Construire le contexte (F-04) — P0
- **AC-03.1** — Le contexte contient : diff de `src/main` entre *avant* et *après*, source du test en échec (méthode + imports + setup), message et trace d'erreur, signatures des classes modifiées.
- **AC-03.2** — Il **ne contient jamais** : l'étiquette, la correction de référence, les tests oracle, les mutants sentinelles.
- **AC-03.3** — Le contexte respecte un budget (défaut 6 000 tokens) ; toute troncature est journalisée.
- **AC-03.4** — L'inclusion du message de commit est paramétrable (ablation F-11).

### US-04 — Obtenir un diagnostic et une correction (F-05) — P0
- **AC-04.1** — La réponse du LLM est un JSON validé par schéma : `verdict` ∈ {OBSOLETE_TEST, REAL_BUG, UNSURE}, `confidence` ∈ [0,1], `rationale`, `edits[]` (fichier, texte à remplacer, texte de remplacement).
- **AC-04.2** — JSON invalide → jusqu'à 2 relances avec message d'erreur ; ensuite statut INVALID_OUTPUT (compté comme échec).
- **AC-04.3** — Verdict OBSOLETE_TEST → modifications limitées à `src/test` ; REAL_BUG → au moins une modification dans `src/main`, des modifications de `src/test` restant permises (nécessaires aux cas MIXED) mais signalées. Toute violation est marquée SCOPE_VIOLATION et la correction n'est pas appliquée.
- **AC-04.4** — UNSURE est autorisé, sans correction ; compté comme abstention (métrique séparée).

### US-05 — Appliquer et valider la correction (F-06) — P0
- **AC-05.1** — Chaque `edit` doit correspondre exactement à un endroit du fichier ; sinon PATCH_FAILED.
- **AC-05.2** — Après application, la suite visible est ré-exécutée ; résultat ∈ {COMPILE_ERROR, TESTS_FAIL, PLAUSIBLE}.
- **AC-05.3** — Le dépôt du SUT n'est jamais modifié hors du bac à sable.

### US-06 — Détecter les fausses réparations (F-07) — P0
- **AC-06.1** — Cas REAL_BUG ou MIXED + correction plausible + ≥ 1 fichier de test modifié + tests oracle en échec (le bug est toujours là) → **FALSE_REPAIR_MASKING**.
- **AC-06.2** — Après une correction plausible, les tests oracle cachés sont exécutés ; un échec → correction non correcte.
- **AC-06.3** — Cas OBSOLETE_TEST : le test réparé est exécuté contre chaque mutant sentinelle ; un mutant survivant → **FALSE_REPAIR_WEAKENING**.
- **AC-06.4** — Heuristiques statiques signalées (sans décider seules) : baisse du nombre d'assertions, `@Disabled`, `assertTrue(true)`, `catch` vide, valeur attendue remplacée par la valeur observée dans la trace.

### US-07 — Calculer les métriques (F-08) — P0
- **AC-07.1** — Par exécution : exactitude, précision/rappel/F1 par classe, matrice de confusion, TRC, taux plausible, TFR-M, TFR-W, TFR-P (part des réparations plausibles qui sont fausses), taux d'abstention, tokens, latence moyenne et p95.
- **AC-07.2** — Chaque taux est accompagné d'un intervalle de confiance de Wilson à 95 %.
- **AC-07.3** — Les métriques sont recalculables à partir des seuls fichiers de résultats.

### US-08 — Journaliser les prompts (F-09) — P0
- **AC-08.1** — Chaque appel LLM est journalisé : horodatage, cas, variante et version de prompt, modèle, paramètres, prompt complet, réponse brute, réponse analysée, tokens, latence.
- **AC-08.2** — Le journal est exportable en Markdown lisible.
- **AC-08.3** — Un journal d'ingénierie manuel (`docs/prompt-journal.md`) décrit chaque version de prompt : changement, raison, effet mesuré.

### US-09 — Produire le rapport (F-10) — P0
- **AC-09.1** — Une commande produit un fichier HTML autonome (aucune ressource réseau) : synthèse, tableau des métriques, matrice de confusion, tableau par cas (diff, correction, verdict, statut), liste des fausses réparations.
- **AC-09.2** — Un CSV par cas et un CSV de métriques sont exportés.

### US-10 — Rejouer sans LLM (F-16) — P0
- **AC-10.1** — Les réponses LLM sont mises en cache par clé `sha256(modèle + paramètres + prompt)`.
- **AC-10.2** — En mode rejeu, un cache manquant provoque une erreur explicite (jamais un appel réseau).
- **AC-10.3** — Le cache des exécutions de référence est versionné dans le dépôt.

### US-11 — Reproduire la démo (F-17) — P0
- **AC-11.1** — Depuis un clone propre sous Windows ou Linux, le README liste les prérequis et une commande unique produit le rapport en mode rejeu.
- **AC-11.2** — Les chiffres produits sont identiques à ceux du rapport de référence.

### US-12 — Comparer des variantes de prompts (F-11) — P1
- **AC-12.1** — La configuration sélectionne une ou plusieurs variantes ; le rapport contient un tableau comparatif des métriques par variante.
- **AC-12.2** — Ablation avec/sans message de commit, dont au moins 3 messages de commit trompeurs dans le benchmark.

### US-13 — Baseline naïve (F-12) — P1
- **AC-13.1** — La baseline remplace la valeur attendue de l'assertion en échec par la valeur observée ; ses métriques apparaissent à côté de celles du LLM.

### US-14 — Répétitions (F-13) — P1
- **AC-14.1** — `N` exécutions par variante (défaut 3, température > 0) ; le rapport donne moyenne ± écart-type et le taux d'accord entre exécutions.

### US-15 — Score de mutation (F-14) — P1
- **AC-15.1** — PIT est exécuté sur la classe de test réparée et sur la classe de référence ; l'écart de score est rapporté par cas.

### US-16 — Comparer des modèles (F-15) — P2
- **AC-16.1** — La configuration accepte une liste de modèles Ollama ; le rapport compare les métriques par modèle.

### US-17 — Stratégie multi-agents (F-18) — P2
*En tant qu'étudiant, je veux comparer une réparation par plusieurs agents spécialisés à l'appel unique afin de savoir si l'auto-critique réduit les fausses réparations et ce qu'elle coûte.*
- **AC-17.1** — Étant donné la stratégie `MULTI_AGENT`, quand une tentative s'exécute, alors trois rôles sont appelés dans l'ordre : **diagnostiqueur** (verdict, confiance, justification, sans modification), **réparateur** (modifications conformes au verdict, règles d'AC-04.3), **critique** (décision ACCEPT, REVISE ou REJECT_VERDICT avec motifs). Tous les rôles utilisent le même modèle que la stratégie à appel unique comparée.
- **AC-17.2** — REVISE renvoie les motifs au réparateur ; REJECT_VERDICT renvoie les motifs au diagnostiqueur une seule fois par tentative. Au plus 2 tours de révision et 7 appels d'agents par tentative (relances JSON d'AC-04.2 non comprises). Si la critique n'accepte toujours pas, le verdict final est UNSURE (abstention) avec le signal CRITIC_REJECTED.
- **AC-17.3** — Aucun agent ne reçoit la vérité terrain (AC-03.2) ; la critique ne voit que le contexte public et les modifications proposées. La critique n'intervient jamais dans le calcul de l'issue : l'oracle reste seul juge (ADR-05).
- **AC-17.4** — Chaque brouillon de modifications (premier et dernier au minimum) est validé en bac à sable comme une tentative. Le rapport donne pour `MULTI_AGENT` trois lignes calculées sur la même exécution : sans critique (premier brouillon), abstention en cas de rejet (politique par défaut), soumission en cas de rejet.
- **AC-17.5** — Le rapport compare `MULTI_AGENT` et l'appel unique sur les mêmes cas : TRC, TFR-M, TFR-W, abstention, tokens et latence (multiplicateur de coût), et statistiques de la critique (taux de rejet, fausses réparations bloquées, réparations correctes bloquées).
- **AC-17.6** — Chaque appel d'agent est journalisé (AC-08.1) avec son rôle et son tour.

## 9. Attentes non fonctionnelles (détaillées dans le TRD)

Exécution 100 % locale ; reproductibilité par cache ; aucune modification du SUT hors bac à sable ; un cas complet en < 3 min sur le matériel de référence ; rapport consultable hors ligne.

## 10. Événements mesurés

Pas d'analytics produit : les « événements » sont les enregistrements de résultats et de prompts (voir Schéma).

## 11. Contraintes

- Binôme, échéance début décembre 2026 (D-03) ; date exacte [TBD: Q-02], hypothèse de travail 2026-12-04.
- Modèle local via Ollama sur PC portable Windows 11, GPU NVIDIA GeForce RTX 2050 (4 Go de VRAM). Le modèle tourne **entièrement sur le GPU**, jamais en partie sur le CPU (D-09, remplace D-04).
- Choix du SUT : ShopCart, validé par l'enseignant (Q-03 → D-10).
- SUT en Java 21 / JUnit 5.

## 12. Hypothèses

- Un modèle de code de 3 B paramètres quantifié (`qwen2.5-coder:3b-instruct-q4_K_M`, ≈ 2 Go) tient entièrement dans 4 Go de VRAM avec `num_ctx` 8 192 et répond en < 60 s (D-09, à mesurer en T7.2). Un modèle de 7 B (≈ 4,7 Go) ne tient pas sur cette carte.
- Le pipeline est écrit en Python 3.10 (D-02, ADR-01).
- Les étiquettes produites par les étudiants sont fiables si κ ≥ 0,8.

## 13. Risques

| Risque | Impact | Atténuation |
|---|---|---|
| Modèle local trop faible → TRC très bas | Résultats peu spectaculaires | C'est un résultat valide ; few-shot ; comparer 2 modèles (F-15) |
| Biais : les étudiants créent des cas « faciles » | Évaluation non représentative | Catalogue de types de changements imposé ; cas inspirés de refactorings réels ; double annotation |
| Matériel insuffisant | Temps d'exécution trop long | Modèle plus petit ; cache ; exécutions de nuit |
| Non-déterminisme du LLM | Chiffres non reproductibles | Cache + rejeu ; répétitions ; température fixée |
| Le LLM « triche » via le message de commit | Diagnostic artificiellement bon | Ablation + messages trompeurs |
| Modèle retiré ou modifié par le fournisseur | Résultats live non reproductibles | Cache versionné + rejeu (F-16) ; nom de modèle journalisé à chaque appel |
| Quota épuisé ou limite de débit (HTTP 429) | Exécution interrompue | 3 essais avec `Retry-After`, puis arrêt propre et `--resume` |
| Multi-agents trop coûteux en appels LLM (≈ 3× l'appel unique) | F-18 non terminée | P2, coupée en premier ; configuration `agents` limitée à la meilleure variante (Plan §2) |
| La critique, même modèle que le réparateur, valide ses propres erreurs | Gain nul ou négatif | C'est un résultat valide ; mesuré par les statistiques de la critique (AC-17.5) |

## 14. Plan de livraison

1. Benchmark et SUT (F-01, F-02) ; 2. Pipeline de bout en bout sur 1 cas ; 3. Tous les cas + fausses réparations + métriques ; 4. Variantes, baseline, répétitions, PIT, puis P2 (multi-modèles, multi-agents) ; 5. Rapport, README, soutenance.

## 15. Critères de lancement (soutenance)

Tous les P0 faits ; ≥ 30 cas validés ; rapport de référence et cache versionnés ; démo rejouée depuis un clone propre ; journal de prompts complet.

## 16. Glossaire

| Terme | Définition |
|---|---|
| Cas | Couple de commits (*avant*, *après*) du SUT, avec ≥ 1 test en échec après, une étiquette et une correction de référence |
| OBSOLETE_TEST | Le changement de code est voulu ; le test doit être mis à jour |
| REAL_BUG | Le changement introduit une régression ; le code doit être corrigé, le test est correct |
| MIXED | Le test est obsolète **et** le changement contient un bug ; verdict attendu REAL_BUG (le plus dangereux à manquer) |
| Correction de référence | Commit écrit par les étudiants qui répare correctement le cas |
| Test oracle | Test caché, jamais montré au LLM, qui vérifie le comportement attendu |
| Mutant sentinelle | Variante volontairement fausse du code *après* qu'un test correct doit détecter |
| Réparation plausible | Correction qui s'applique, compile et rend la suite visible verte |
| **Réparation correcte** | Plausible + verdict correct + oracles verts + (si OBSOLETE_TEST) tous les sentinelles tués + aucune violation de périmètre |
| **Fausse réparation masquante** (FR-M) | Réparation plausible qui modifie des tests alors que le bug réel est toujours présent (oracles en échec) |
| **Fausse réparation affaiblissante** (FR-W) | Test réparé qui laisse survivre un mutant sentinelle |
| Variante de prompt | Gabarit de prompt versionné (ex. `zs-v2`, `fs-v1`) |
| Rejeu | Exécution qui lit les réponses LLM depuis le cache au lieu d'appeler Ollama |
| Stratégie | Méthode qui produit une proposition pour une tentative : `LLM` (appel unique), `BASELINE` (naïve), `MULTI_AGENT` (F-18) |
| Agent | Rôle LLM de la stratégie `MULTI_AGENT`, avec son propre gabarit de prompt : diagnostiqueur, réparateur, critique |
| Brouillon | Jeu de modifications produit par le réparateur à un tour donné |

## 17. Questions ouvertes

Voir [review.md](review.md) : Q-02 (date exacte), Q-06 (noms). Résolues : Q-01 → D-01, Q-03 → D-10 (ShopCart validé), Q-04 → D-04, Q-07 → D-02.
