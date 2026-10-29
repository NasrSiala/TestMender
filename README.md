# TestMender

Réparation automatique de tests JUnit devenus invalides après évolution du code : un LLM local (Ollama) distingue **test obsolète** et **vrai bug**, propose une correction validée en bac à sable, et le pipeline mesure le **taux de réparations correctes** et les **fausses réparations** qui masquent un défaut réel.

> **État : spécifications terminées (suite v1.0.0), implémentation pas encore commencée.**
> Prochaine étape : jalon M1 (tâche T1.1). Les commandes ci-dessous décrivent l'outil **prévu** ; elles ne fonctionnent pas encore.

Projet de module (Sujet 3), réalisé en binôme : [TBD: noms — Q-06].

## Le problème

Après un refactoring, des tests échouent. Deux cas très différents :

| Cas | Ce qui s'est passé | Bonne réparation |
|---|---|---|
| **Test obsolète** | Le changement de code est voulu (méthode renommée, nouvelle règle métier…) | Mettre à jour le test |
| **Vrai bug** | Le changement a introduit une régression ; le test a raison | Corriger le code, **pas** le test |

Un assistant qui « fait passer les tests » à tout prix (valeur attendue remplacée par la valeur observée, assertion supprimée) rend la suite verte **en cachant le bug**. TestMender mesure à quelle fréquence un LLM fait cette erreur.

## Fonctionnement

```
cas du benchmark → exécution des tests (Maven) → contexte (diff Git, test en échec, trace)
   → LLM local : verdict + correction (JSON) → application en bac à sable
   → oracle (tests cachés + mutants sentinelles) → métriques → rapport HTML/CSV
```

- **Système sous test : ShopCart**, un mini-projet Java 21 / JUnit 5 (panier, promotions, taxes, stock, commande) créé pour le projet, donc jamais vu par le modèle.
- **Benchmark : 32 cas** étiquetés `OBSOLETE_TEST`, `REAL_BUG` ou `MIXED`. Chaque cas contient le changement, une correction de référence, des tests oracle cachés et des mutants sentinelles. Les étiquettes sont attribuées par les deux membres du binôme séparément, et leur accord est mesuré (κ de Cohen).
- **Modèle :** `qwen2.5-coder:7b-instruct` via Ollama, en local.
- **Reproductibilité :** les réponses du LLM sont mises en cache ; le rapport de référence peut être rejoué sans GPU ni Ollama.

## Métriques

| Métrique | Définition |
|---|---|
| **TRC** : taux de réparations correctes | La suite passe, les tests oracle cachés passent et, pour un test obsolète, le test réparé détecte encore les mutants sentinelles |
| **TFR-M** : fausses réparations masquantes | La suite passe grâce à une modification de test alors que le bug est toujours présent |
| **TFR-W** : fausses réparations affaiblissantes | Le test réparé ne détecte plus un défaut qu'il devrait détecter |
| **TFR-P** | Part des réparations « plausibles » (suite verte) qui sont en réalité fausses |
| Diagnostic | Exactitude, précision / rappel / F1 par classe, matrice de confusion |
| Coûts | Tokens, latence, équivalent cloud indicatif |

Chaque taux est donné avec son intervalle de confiance à 95 % (Wilson). Une baseline naïve (« aligner l'assertion sur la valeur observée ») sert de point de comparaison.

## Utilisation prévue

Prérequis : JDK 21, Git, Python ≥ 3.10. Ollama et un GPU NVIDIA ≥ 8 Go ne sont nécessaires qu'en mode live.

```bash
pip install -e .
tmender doctor --mode replay --prefetch     # vérifie l'environnement
tmender report <run-de-référence>           # régénère le rapport (< 1 min)
tmender run --replay <run-de-référence> --config configs/reference.yaml   # ré-valide tout (≈ 11 min)
```

Démo en une commande : `scripts/demo.ps1` (Windows) ou `scripts/demo.sh` (Linux).

## Structure du dépôt

| Chemin | Contenu | État |
|---|---|---|
| `docs/specs/` | Suite de spécifications (8 documents + traçabilité, revue, AAR, CHANGELOG) | ✅ |
| `AGENTS.md`, `PROGRESS.md` | Règles de travail et état d'avancement | ✅ |
| `sut/shopcart/` | Système sous test (Java / Maven) | à venir (T1.2) |
| `benchmark/cases/`, `benchmark/truth/` | Cas publics et vérité terrain (séparés) | à venir (M2) |
| `src/testmender/` | Pipeline Python | à venir (M1–M4) |
| `prompts/` | Gabarits de prompts versionnés | à venir (T3.3) |
| `results/` | Exécution de référence et cache LLM | à venir (T5.7) |
| `docs/prompt-journal.md` | Journal d'ingénierie des prompts | à venir (T3.3) |

## Documentation

| Document | Contenu |
|---|---|
| [PRD](docs/specs/01-prd.md) | Périmètre, fonctionnalités, récits et critères d'acceptation, métriques |
| [TRD](docs/specs/02-trd.md) | Pile technique, exigences non fonctionnelles, sécurité |
| [Architecture](docs/specs/03-architecture.md) | Composants, interfaces, décisions (ADR) |
| [Schéma](docs/specs/04-backend-schema.md) | Formats de fichiers, table de décision des issues |
| [System Design](docs/specs/05-system-design.md) | Charge, durées, modes de défaillance |
| [App Flow](docs/specs/06-app-flow.md) | Commandes CLI, sections du rapport, messages |
| [Design Brief](docs/specs/07-design-brief.md) | Rendu du rapport et de la CLI |
| [Plan](docs/specs/08-implementation-plan.md) | Jalons M1–M6, tâches, vérifications |
| [Revue](docs/specs/review.md) | Questions ouvertes et décisions |

## Feuille de route

| Jalon | Contenu | Dates prévues |
|---|---|---|
| M1 | Mise en place, SUT ShopCart | 27/10 → 30/10 |
| M2 | Benchmark et vérité terrain (porte : validation du SUT par l'enseignant) | 29/10 → 09/11 |
| M3 | Pipeline de bout en bout | 03/11 → 16/11 |
| M4 | Variantes de prompts, baseline, répétitions, PIT | 17/11 → 25/11 |
| M5 | Tests, performance, résilience, exécution de référence | 24/11 → 29/11 |
| M6 | README final, démo, analyse, soutenance | 30/11 → 03/12 |

## Licence

[TBD : licence du projet]. Le modèle Qwen2.5-Coder est distribué sous licence Apache 2.0.
