# TestMender

Réparation de tests JUnit après un changement de code : un LLM local propose un verdict et des modifications, et le pipeline mesure les réparations correctes et les fausses réparations.

Projet de module (Sujet 3). Binôme : A (SUT et benchmark), B (pipeline) — noms nominatifs encore ouverts (Q-06).

## Le problème

| Cas | Ce qui s'est passé | Bonne réparation |
|---|---|---|
| **Test obsolète** | Le changement de code est voulu | Mettre à jour le test |
| **Vrai bug** | Le changement a introduit une régression | Corriger le code, pas le test |

Une suite verte peut cacher un bug. TestMender compte ces fausses réparations.

## Prérequis

JDK 21 (`JAVA_HOME`), Git, Python ≥ 3.10. Ollama et un GPU ne servent qu'en mode live (`http://localhost:11434`).

## Démarrage

```bash
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"   # Linux : .venv/bin/pip
tmender doctor --mode replay
tmender cases validate
tmender report <run-id>
```

Démo : `scripts/demo.ps1` ou `scripts/demo.sh`.

ShopCart se vérifie avec `sut/shopcart/mvnw.cmd -q -o test` (environ 8 s une fois le dépôt Maven chaud).

## Métriques

| Métrique | Définition |
|---|---|
| **TRC** | Réparations correctes / tentatives |
| **TFR-M** | Fausses réparations masquantes / cas REAL_BUG ou MIXED |
| **TFR-W** | Fausses réparations affaiblissantes / cas OBSOLETE_TEST |
| **TFR-P** | Fausses réparations / réparations plausibles (suite verte) |

Chaque taux a un intervalle de Wilson à 95 %. Les définitions sont aussi dans le rapport, section Méthodologie.

## Structure

| Chemin | Rôle |
|---|---|
| `sut/shopcart` | SUT Java 21, six paquets |
| `benchmark/cases` | Cas publics (patch + message) |
| `benchmark/truth` | Étiquettes, correctifs, oracles, sentinelles — hors des prompts |
| `src/testmender` | Pipeline |
| `prompts` | Gabarits versionnés |
| `configs` | `smoke`, `reference`, `full`, `agents`, `models` |
| `docs/specs` | Spécifications v1.1.0 |

## Limites

- Les chiffres de qualité du modèle 7B ne sont pas mesurés ici : Ollama n'a pas été lancé. Le rapport d'une exécution live reste à produire.
- Q-03 (validation de ShopCart par l'enseignant) est encore ouverte. La proposition est dans `docs/sut-proposal.md`.
- La reproduction sur une seconde machine (T6.3) n'a pas été faite.

## Licence

Licence du code du projet : à fixer (Q-05). Le modèle Qwen2.5-Coder est distribué sous licence Apache 2.0.
