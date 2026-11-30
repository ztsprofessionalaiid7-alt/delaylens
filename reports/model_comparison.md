# Validation comparison

Cost: missed late = 5, false alarm = 1
Late rate in validation: 10.11%

| model | PR-AUC | recall | precision | flagged | cost |
|---|---|---|---|---|---|
| A: all on-time | 0.1011 | 0.00% | 0.00% | 0.00% | 10385 |
| B: simple rule | 0.1940 | 26.53% | 22.82% | 11.75% | 9494 |
| C: logistic regression | 0.2102 | 45.84% | 22.06% | 21.00% | 8989 |
| D: gradient boosting | 0.2323 | 37.02% | 25.81% | 14.50% | 8751 |