# PROGRESS — TestMender

Suite de spécifications : v1.1.0 (2026-11-11) · Code : jalons M1–M6 implémentés le 2026-12-06, portes humaines non closes.

## État actuel
- **Jalon :** M6 rédigé. Les portes M2 (Q-03, relecture des étiquettes) et M6 (démo en clone propre, tag) attendent une personne.
- **Tâche suivante :** A-02.1 envoyer la proposition de SUT ; A-04.1 exécution live `reference`.

## Fait
- 2026-10-26 — Suite de spécifications v1.0.0.
- 2026-11-11 — Suite v1.1.0 (F-18).
- 2026-12-06 — M1–M6 : ShopCart, 32 cas, pipeline, rapport, démo scriptée. `pytest` 26 passed. `mvnw -o test` ≈ 7–8 s. κ = 0,899.

## En cours
- Q-03, exécution live, tag `v1.0.0`.

## À faire (prochaines)
- Envoyer `docs/sut-proposal.md`.
- `tmender run --config configs/reference.yaml` avec Ollama.
- Clone propre (T6.3) puis tag après accord.

## Bugs connus
- —

## Dette technique
- I-14, I-15, I-16 dans `docs/specs/review.md`.
- Les deux colonnes d'annotation ne sont pas deux personnes distinctes.
- Couverture mesurée par les tests des modules critiques ; pas de seuil `--cov-fail-under` dans la commande du plan.

## Derniers résultats de vérification
- 2026-12-06 — `ruff check` et `ruff format --check` : ok. `lint-imports` : 2 contrats tenus. `pytest -q` : 26 passed.
- 2026-12-06 — `sut/shopcart/mvnw.cmd -q -o test` : ok, environ 7–8 s (dépôt Maven déjà chaud).
- 2026-12-06 — 32/32 cas construits et patchs `src/` réappliqués sur un échantillon (C01, C08, C11, C18, C32, sentinelles C01 et C09).

## Mesures (à remplir)
| Mesure | Hypothèse (System Design §3) | Mesuré | Date |
|---|---|---|---|
| Appel LLM moyen / p95 | 20 s / 45 s | non mesuré (pas d'Ollama) | 2026-12-06 |
| `mvnw -o -q test` | 8 s | ≈ 7–8 s | 2026-12-06 |
| Rejeu `reference` | ≈ 11 min | non mesuré | 2026-12-06 |

## Décisions prises pendant la construction
- D-05 (2026-11-11) : F-18 multi-agents en P2.
- D-06 (2026-12-06) : F-18 gardée dans le code. A-01.1 (critique réelle sur 3 cas) reste ouverte.

## Contraste du rapport (T4.6)
- [x] Pas de ressource externe (CSS, SVG et script dans la page).
- [x] Contraste ≥ 4,5:1 sur les paires testées, clair et sombre. `#9198a1` sur `#0d1117` est remplacé par `#c5cdd6`.
- [x] Focus clavier visible, lien d'évitement, bouton de thème.
- [x] Impression : sommaire masqué.
