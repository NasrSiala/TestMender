# After Action Reviews — TestMender

Version de la suite : v1.0.0

Règle : un AAR à chaque point de contrôle de jalon (M1–M6), après une exécution de référence, un incident ou une synchronisation touchant ≥ 3 documents. Le jalon n'est pas approuvé sans son AAR. On commence toujours par les actions ouvertes de l'AAR précédent ; une action ouverte sur deux AAR est remontée à l'utilisateur.

## Journal des actions

| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

## Modèle

```markdown
## AAR-0N — MN <nom> — AAAA-MM-JJ
**Périmètre :** MN (TN.1–TN.x)  **Participants :** A, B
**Actions précédentes :** A-0(N-1).1 faite / ouverte (remontée)

| | Prévu | Réel | Preuve |
|---|---|---|---|
| Périmètre | US-… | … | PROGRESS.md AAAA-MM-JJ |
| NFR-… | cible | mesure | exécution R-… |
| Date | AAAA-MM-JJ | AAAA-MM-JJ | |

**Pourquoi l'écart**
- cause racine (document, processus ou estimation à changer)

**À garder**
- …

**À changer**
- …

**Actions**
| ID | Action | Responsable | Échéance | Atterrit dans | Statut |
|---|---|---|---|---|---|
| A-0N.1 | … | A | AAAA-MM-JJ | doc vX.Y.Z / T… / Q-… | open |
```
