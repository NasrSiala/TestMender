# PROGRESS — TestMender

Suite de spécifications : v1.0.0 (2026-10-26) · Remise : début décembre 2026 (hypothèse 2026-12-04)

## État actuel
- **Jalon :** M1 en cours. T1.2 terminée.
- **Tâches M1 encore à valider selon ce journal :** T1.1 et T1.3–T1.6.

## Fait
- 2026-12-06 — T2.2 terminée. Lecture des cas publics et des corrigés, dépôts Git temporaires before/after, application des correctifs et sentinelles. 21 tests Python réussis, contrats d’import respectés, ShopCart validé hors ligne.
- 2026-10-26 — Suite de spécifications v1.0.0 (8 documents, traçabilité, revue, AAR, CHANGELOG).
- 2026-12-06 — T1.2 terminée. ShopCart validé sous Java 21 avec Maven hors ligne. Mesure SP-2 consignée.
-2026-12-06 — T2.1 : modèles intégrés, 9 schémas JSON vérifiés
## En cours
- T1.3 — Mode replay validé. En live, le diagnostic détecte correctement l’absence du modèle de référence.

## À faire (prochaines)
- T1.1 et T1.3–T1.6 (M1)

## Bugs connus
- —

## Dette technique


## Derniers résultats de vérification
- 2026-12-06 — ShopCart sous Windows : 64 tests JUnit réussis hors ligne, 0 échec, 0 erreur, 0 test ignoré.
- 2026-12-06 — T1.3 : 7 tests Python réussis, Ruff validé et 64 tests ShopCart réussis hors ligne.

## Mesures (à remplir)
| Mesure | Hypothèse (System Design §3) | Mesuré | Date |
|---|---|---|---|
| Appel LLM moyen / p95 | 20 s / 45 s | | |
| `mvnw -o -q test` | 8 s | 4,46 s | 2026-12-06 |
| Rejeu `reference` | ≈ 11 min | | |

## Décisions prises pendant la construction
- —
