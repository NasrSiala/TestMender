# PROGRESS — TestMender

Suite de spécifications : v1.3.0 (2026-12-09) · Code : jalons M1–M6 + T7.1 ; exécution live `reference` le 2026-12-13.

## État actuel
- **Jalon :** M6. Porte M2 close (D-10, D-11). Porte M6 : clone propre T6.3, puis tag.
- **Tâche suivante :** T6.3 (clone propre Windows + WSL, rejeu `R-20261213-181258-090664`) ; figer le cache dans git (A-06.1).

## Fait
- 2026-12-13 — T7.3 : `tmender run --config configs/reference.yaml` → `R-20261213-181258-090664` (LIVE, COMPLETED, 64 tentatives, ~14 min 22 s). Modèle `qwen2.5-coder:3b-instruct-q4_K_M`, `require_gpu: true`. LLM 32/32 JSON valides. `scripts/demo.ps1` OK en rejeu sur cette machine (pas un clone propre).
- 2026-12-13 — Q-03 : ShopCart validé par l'enseignant → D-10. A-03.1 : étiquettes des 32 cas validées (inchangées) → D-11.
- 2026-10-26 — Suite de spécifications v1.0.0.
- 2026-11-11 — Suite v1.1.0 (F-18).
- 2026-12-09 — D-09 : retour à Ollama, modèle entièrement sur le GPU (ADR-15) ; RTX 2050 4 Go → modèles 3B ; `ApiClient` supprimé ; `tests/test_gpu.py`. `pytest -q -m "not slow"` : 32 passed ; `ruff`, `lint-imports` verts.
- 2026-12-09 — D-08 (abandonné par D-09) : AgentRouter refuse TestMender (`401 unauthorized_client_error`, client hors liste) ; fournisseur remplacé par Mistral La Plateforme (`codestral-latest`, `random_seed`). `pytest -q -m "not slow"` : 36 passed.
- 2026-12-09 — D-07 (abandonné par D-09) : Ollama remplacé par une API compatible OpenAI (`ApiClient`, T7.1). `pytest -q -m "not slow"` : 35 passed ; `ruff` et `lint-imports` verts sur `src` et `tests`.
- 2026-12-06 — M1–M6 : ShopCart, 32 cas, pipeline, rapport, démo scriptée. `pytest` 26 passed. `mvnw -o test` ≈ 7–8 s. κ = 0,899.

## En cours
- T6.3, A-06.1 (versionner le run + `results/llm_cache`), tag `v1.0.0`.

## À faire (prochaines)
- T6.3 : clone propre Windows et WSL ; `demo` puis `--replay R-20261213-181258-090664` ; noter les temps (NFR-02).
- Versionner `results/runs/R-20261213-181258-090664` et `results/llm_cache` (aujourd'hui ignorés par git).
- T7.2 restant : `tmender doctor` (100 % GPU consigné) et second modèle `llama3.2:3b` (Q-11) ; A-01.1 (critique live).
- Tag `v1.0.0` seulement après T6.3 et accord (T6.6).

## Bugs connus
- —

## Dette technique
- `ruff check .` échoue sur `scripts/` (63 erreurs déjà présentes au commit `57245a3`, surtout E501) ; `src` et `tests` sont propres.
- I-14, I-15, I-16 dans `docs/specs/review.md`.
- Les deux colonnes d'annotation restent un protocole ; D-11 confirme les étiquettes finales, pas deux annotateurs indépendants à l'écriture.
- Couverture mesurée par les tests des modules critiques ; pas de seuil `--cov-fail-under` dans la commande du plan.

## Derniers résultats de vérification
- 2026-12-13 — Live `reference` : 64 tentatives. CLI : TRC 1/32, TFR-M 2/18, TFR-W 1/14 (agrégat ; voir le tableau Mesures pour LLM vs BASELINE).
- 2026-12-13 — `scripts/demo.ps1` : `doctor --mode replay` vert ; rapport régénéré pour `R-20261213-181258-090664`.
- 2026-12-06 — `ruff check` et `ruff format --check` : ok. `lint-imports` : 2 contrats tenus. `pytest -q` : 26 passed.
- 2026-12-06 — `sut/shopcart/mvnw.cmd -q -o test` : ok, environ 7–8 s (dépôt Maven déjà chaud).
- 2026-12-06 — 32/32 cas construits et patchs `src/` réappliqués sur un échantillon (C01, C08, C11, C18, C32, sentinelles C01 et C09).

## Mesures (à remplir)
| Mesure | Hypothèse (System Design §3) | Mesuré | Date |
|---|---|---|---|
| Appel LLM moyen / p95 | 20 s / 45 s (3B sur RTX 2050, D-09) | 7,3 s / 19,0 s (32 appels, `parsed_ok` 32/32) | 2026-12-13 |
| Exécution live `reference` (64 tentatives, 4 workers) | — | 14 min 22 s (`18:12:58` → `18:27:20` UTC) | 2026-12-13 |
| LLM `fs/v1` 3B | TRC / TFR-M / TFR-W | TRC 1/32 ; TFR-M 0/18 ; TFR-W 0/14 ; 35 586 tokens | 2026-12-13 |
| BASELINE | TRC / TFR-M / TFR-W | TRC 1/32 ; TFR-M 2/18 ; TFR-W 1/14 | 2026-12-13 |
| `mvnw -o -q test` | 8 s | ≈ 7–8 s | 2026-12-06 |
| Rejeu `reference` (clone propre) | ≈ 11 min, ≤ 15 min (NFR-02) | non mesuré (T6.3) | 2026-12-13 |

## Décisions prises pendant la construction
- D-05 (2026-11-11) : F-18 multi-agents en P2.
- D-06 (2026-12-06) : F-18 gardée dans le code. A-01.1 (critique réelle sur 3 cas) reste ouverte.
- D-09 (2026-12-09) : modèle local Ollama entièrement sur GPU ; remplace D-07/D-08 (API, abandonnés). Avant : modèle appelé par API via Mistral La Plateforme (`codestral-latest`, second modèle `mistral-small-latest`) ; remplace D-04 et ADR-02.
- D-10 (2026-12-13) : l'enseignant valide ShopCart comme SUT (Q-03).
- D-11 (2026-12-13) : relecture A-03.1, 32 étiquettes `truth.yaml` validées sans modification.

## Contraste du rapport (T4.6)
- [x] Pas de ressource externe (CSS, SVG et script dans la page).
- [x] Contraste ≥ 4,5:1 sur les paires testées, clair et sombre. `#9198a1` sur `#0d1117` est remplacé par `#c5cdd6`.
- [x] Focus clavier visible, lien d'évitement, bouton de thème.
- [x] Impression : sommaire masqué.
