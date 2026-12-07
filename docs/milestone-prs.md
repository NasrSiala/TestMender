# Commandes Git par jalon

À lancer depuis la racine, dans l'ordre, en partant de `main` propre.
Ne pas les enchaîner dans l'autre sens : chaque branche part de la précédente.
Les portes M2 et M6 ne sont pas approuvées : les PR le disent.

Les fichiers partagés (`pipeline.py`, `cli.py`, `PROGRESS.md`) sont dans le jalon qui les introduit pour la première fois, dans leur état final.

## M1 — Mise en place

```powershell
git checkout main
git checkout -b m1-mise-en-place
git add pyproject.toml .gitignore .gitattributes sut src/testmender/__init__.py src/testmender/doctor.py docs/sut-proposal.md
git commit -m "T1.1: squelette Python, SUT ShopCart et diagnostic d'environnement."
git push -u origin HEAD
gh pr create --base main --title "M1 — mise en place" --body "## Summary`n- Squelette du paquet, ShopCart (Java 21, JUnit) et Maven Wrapper.`n- ``tmender doctor`` et proposition de SUT (Q-03 non envoyée).`n`n## Test plan`n- [ ] ``sut/shopcart/mvnw.cmd -q -o test```n- [ ] ``python -m pip install -e .[dev]```n- [ ] ``tmender doctor --mode replay``"
```

## M2 — Données et benchmark

```powershell
git checkout m1-mise-en-place
git checkout -b m2-benchmark
git add benchmark schemas src/testmender/models.py src/testmender/store.py src/testmender/runner.py src/testmender/benchmark scripts/build_cases.py scripts/case_defs_b.py scripts/case_engine.py docs/specs/schema/models.py
git commit -m "T2.1: schéma exécuté et 32 cas avec vérité terrain séparée."
git push -u origin HEAD
gh pr create --base m1-mise-en-place --title "M2 — benchmark" --body "## Summary`n- Schéma Pydantic déplacé et JSON Schema générés.`n- 32 cas (14 obsolètes, 13 bugs, 5 mixtes), κ = 0,899.`n- Porte humaine non close (Q-03).`n`n## Test plan`n- [ ] ``tmender cases validate`` sur un cas, puis sur les 32`n- [ ] ``tmender annotate kappa``"
```

## M3 — Parcours principal

```powershell
git checkout m2-benchmark
git checkout -b m3-parcours
git add src/testmender/context.py src/testmender/oracle.py src/testmender/pipeline.py src/testmender/metrics.py src/testmender/report.py src/testmender/cli.py src/testmender/llm src/testmender/repair src/testmender/templates prompts/zs prompts/fs/v1.j2 prompts/fs/v1.meta.yaml configs/reference.yaml configs/smoke.yaml docs/prompt-journal.md
git commit -m "T3.1: pipeline de réparation, oracle et rapport hors ligne."
git push -u origin HEAD
gh pr create --base m2-benchmark --title "M3 — parcours principal" --body "## Summary`n- Clients LLM (Ollama, cache, rejeu, factice), contexte borné, stratégies LLM et baseline.`n- Oracle et rapport HTML autonome.`n- Pas d'exécution live.`n`n## Test plan`n- [ ] pytest -q" 
```

## M4 — Fonctions secondaires

```powershell
git checkout m3-parcours
git checkout -b m4-secondaires
git add prompts/cot prompts/ma prompts/fs/v2.j2 prompts/fs/v2.meta.yaml configs/full.yaml configs/agents.yaml configs/models.yaml
git commit -m "T4.1: variantes de prompt, baseline, multi-agents et coûts."
git push -u origin HEAD
gh pr create --base m3-parcours --title "M4 — fonctions secondaires" --body "## Summary`n- ``cot/v1``, ``fs/v2``, ablation du message sur ``fs`` seulement (I-14).`n- Stratégie multi-agents bornée à 7 appels (F-18 gardée, D-06).`n- Configs ``full``, ``agents``, ``models``.`n`n## Test plan`n- [ ] ``pytest tests/test_llm_and_agents.py``"
```

## M5 — Qualité

```powershell
git checkout m4-secondaires
git checkout -b m5-qualite
git add tests
git commit -m "T5.1: tests de décision, de non-fuite et de pannes du client."
git push -u origin HEAD
gh pr create --base m4-secondaires --title "M5 — qualité" --body "## Summary`n- Table de décision, Wilson, κ, cache, budget multi-agents, non-fuite.`n- Pas de run ``full`` de nuit : pas de cache live à figer.`n`n## Test plan`n- [ ] ``ruff check .`` puis ``ruff format --check .```n- [ ] ``lint-imports```n- [ ] ``pytest -q``"
```

## M6 — Livraison

```powershell
git checkout m5-qualite
git checkout -b m6-livraison
git add README.md PROGRESS.md AGENTS.md docs/analysis.md docs/soutenance.md docs/dev-prompt-log.md docs/milestone-prs.md docs/specs/aar.md docs/specs/review.md docs/specs/CHANGELOG.md scripts/demo.ps1 scripts/demo.sh
git commit -m "T6.1: README, démo, analyse et AAR des jalons."
git push -u origin HEAD
gh pr create --base m5-qualite --title "M6 — livraison" --body "## Summary`n- README, scripts de démo, analyse sans chiffre de modèle inventé.`n- AAR M1–M6. Portes M2 et M6 non approuvées. Pas de tag ``v1.0.0``.`n`n## Test plan`n- [ ] ``scripts/demo.ps1`` sur un clone propre`n- [ ] Ouvrir le rapport s'il existe et vérifier qu'il ne charge rien hors de la page"
```
