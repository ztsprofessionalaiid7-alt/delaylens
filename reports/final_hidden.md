# Final hidden test (run once)

Model: D: gradient boosting. Threshold 0.0938 frozen on validation.

| measure | validation | hidden | change |
|---|---|---|---|
| late rate (all on-time PR-AUC) | 10.11% | 3.61% | -6.49 points |
| model PR-AUC | 0.2323 | 0.1019 | -0.1304 |
| simple rule PR-AUC | 0.1940 | 0.0488 | -0.1452 |
| recall | 37.02% | 36.46% | -0.57 points |
| precision | 25.81% | 11.40% | -14.41 points |
| orders flagged | 14.50% | 11.56% | -2.94 points |
| model cost | 8751 | 4040 | -4711 |
| all on-time cost | 10385 | 3360 | -7025 |

PR-AUC / late rate on validation: 2.30x

PR-AUC / late rate on hidden: 2.82x