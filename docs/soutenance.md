# Soutenance — conducteur (8 minutes)

À répéter à voix haute avant la soutenance. Le chronométrage réel n'a pas été fait dans cette session.

| Temps | Dire |
|---|---|
| 0:00 | Le problème : après un changement, un test rouge est soit obsolète, soit la preuve d'un bug. « Faire passer les tests » peut masquer le bug. |
| 1:00 | ShopCart, écrit pour le projet, six paquets, tests JUnit. 32 cas : 14 tests obsolètes, 13 vrais bugs, 5 mixtes. κ ≈ 0,90. |
| 2:30 | Le pipeline : matérialiser, exécuter, contexte borné, LLM ou baseline ou multi-agents, oracle. La vérité terrain n'entre pas dans le prompt. |
| 4:30 | Les métriques : TRC à côté de TFR-M et TFR-W, avec l'intervalle de Wilson. Montrer le rapport hors ligne. |
| 6:00 | Limites : pas de chiffre live du 7B dans ce dépôt ; l'oracle peut rejeter une réparation équivalente ; les étiquettes sont humaines. |
| 7:20 | Démo prévue : `scripts/demo.ps1`, rejeu sans GPU une fois une exécution de référence versionnée. |

Questions probables : pourquoi ne pas comparer au diff de référence (ADR-05) ; pourquoi search/replace (ADR-04) ; pourquoi la critique ne juge pas (ADR-13).
