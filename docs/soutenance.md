# Soutenance — conducteur (8 minutes)

À répéter à voix haute avant la soutenance. Le chronométrage réel n'a pas été fait dans cette session.

| Temps | Dire |
|---|---|
| 0:00 | Le problème : après un changement, un test rouge est soit obsolète, soit la preuve d'un bug. « Faire passer les tests » peut masquer le bug. |
| 1:00 | ShopCart, écrit pour le projet, six paquets, tests JUnit. 32 cas : 14 tests obsolètes, 13 vrais bugs, 5 mixtes. κ ≈ 0,90. |
| 2:30 | Le pipeline : matérialiser, exécuter, contexte borné, LLM ou baseline ou multi-agents, oracle. La vérité terrain n'entre pas dans le prompt. |
| 4:30 | Les métriques : TRC à côté de TFR-M et TFR-W, avec l'intervalle de Wilson. Montrer le rapport hors ligne. |
| 6:00 | Limites : 3B `fs/v1` live TRC 1/32, TFR-M/W à 0 côté LLM (les FR du CLI viennent de la baseline) ; l'oracle peut rejeter une réparation équivalente ; étiquettes validées (D-11). |
| 7:20 | Démo : `scripts/demo.ps1` sur cette machine ; T6.3 (clone propre) encore à faire avant le tag. |

Questions probables : pourquoi ne pas comparer au diff de référence (ADR-05) ; pourquoi search/replace (ADR-04) ; pourquoi la critique ne juge pas (ADR-13).
