# Evaluation results

Evaluation compares Z3 output with the labelled pairs in `data/cases.json`.

- Cases: 3
- Expected conflicts: 6
- Detected conflicts: 6
- TP / FP / FN: 6 / 0 / 0
- Precision: 1.000
- Recall: 1.000
- F1: 1.000
- Unsat-core statement and rule coverage: 1.000
- Review-priority top-1: 1/1 labelled case(s)

## By case

| Case | Expected | Detected | TP | FP | FN |
|---|---:|---:|---:|---:|---:|
| missing_laptop_basic | 1 | 1 | 1 | 0 | 0 |
| missing_laptop_three_witnesses | 2 | 2 | 2 | 0 | 0 |
| museum_after_hours | 3 | 3 | 3 | 0 | 0 |

> The ranking is a review-priority heuristic based on conflict degree. It does not estimate truthfulness or identify a liar.
> This is a small synthetic evaluation on three hand-labelled fictional cases; these metrics do not establish performance on real testimony.
