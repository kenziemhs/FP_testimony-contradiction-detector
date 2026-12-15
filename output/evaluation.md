# Evaluation results

Labelled fictional cases: 5

| Measure | Precision | Recall | F1 |
|---|---:|---:|---:|
| Conflict pairs detected | 1.00 | 1.00 | 1.00 |
| False claims identified | 1.00 | 1.00 | 1.00 |

Witness verdict accuracy: 17/17

| Case | Conflicts TP/FP/FN | False claims TP/FP/FN | Verdicts correct |
|---|---|---|---|
| missing_laptop_basic | 1/0/0 | 1/0/0 | 2/2 |
| missing_laptop_three_witnesses | 2/0/0 | 1/0/0 | 3/3 |
| museum_after_hours | 4/0/0 | 2/0/0 | 4/4 |
| red_jacket_mall | 6/0/0 | 3/0/0 | 5/5 |
| quiet_evening | 0/0/0 | 0/0/0 | 3/3 |

> The cases and labels were written by the group, so these numbers show the rules work as designed,
> not accuracy on real testimony. A verdict is an inference from the given evidence and weights, not proof.
