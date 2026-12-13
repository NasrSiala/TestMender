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

JDK 21 (`JAVA_HOME`), Git, Python ≥ 3.10. Le mode live demande Ollama (`http://localhost:11434`) et un GPU NVIDIA : le modèle doit tenir **entièrement** en mémoire GPU (ADR-15), sinon l'exécution s'arrête. Sur la machine de référence (RTX 2050, 4 Go), cela impose un modèle de 3 B paramètres.

```powershell
ollama pull qwen2.5-coder:3b-instruct-q4_K_M
ollama pull llama3.2:3b-instruct-q4_K_M
tmender doctor
tmender run --config configs/reference.yaml
```

`tmender doctor` charge chaque modèle et vérifie, via `GET /api/ps`, que 100 % de ses couches sont sur le GPU.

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
| `docs/specs` | Spécifications v1.3.0 |

## Limites

- Exécution live de référence : `R-20261213-181258-090664` (`qwen2.5-coder:3b-instruct-q4_K_M`, 64 tentatives). LLM : TRC 1/32, TFR-M 0, TFR-W 0. Un TRC bas n'est pas un bug du pipeline.
- Q-03 est close (D-10) : ShopCart validé par l'enseignant.
- T6.3 (clone propre Windows + WSL, mêmes métriques, NFR-02) n'est pas faite. Le cache LLM et `results/runs/` sont encore ignorés par git : un clone sans copie de ces dossiers ne peut pas rejouer.
- Le second modèle 3B (Q-11 / F-15) n'a pas été mesuré. La stratégie multi-agents n'a pas d'exécution live (A-01.1).

## Licence

Licence du code du projet : à fixer (Q-05). Le modèle Qwen2.5-Coder est distribué sous licence Apache 2.0 ; Llama 3.2 sous la licence communautaire Llama 3.2.
