# Local SQL routing | Development evaluation

One database held out per fold. Each offline prediction uses only the other ten databases for fitting. The threshold allows five percentage points below the best estimated score. All policies serve every question here. No confidence or latency gate is applied to the comparison.

Work = nominal model size in billions × (input tokens + output tokens). This is a proxy for relative computation, not a financial or energy measurement. The selector uses training-fold median work per model. Tables show realized work. Runtime measurements come from separate runs under differing conditions.

## BIRD (55 questions)

At least one model matched on 5/55. This is the ceiling for these saved predictions.

| Policy | Served | Matches | Accuracy % | Work / served | Median s |
|---|---|---|---|---|---|
| qwen2.5:3b | 55 | 0 | 0 | 1800.1 | 1.016 |
| qwen2.5:7b | 55 | 3 | 5.45 | 4198.0 | 1.496 |
| qwen2.5-coder:3b | 55 | 0 | 0 | 1730.2 | 0.68 |
| qwen2.5-coder:7b | 55 | 4 | 7.27 | 4084.4 | 1.333 |
| sqlcoder:7b | 55 | 0 | 0 | 4911.1 | 1.546 |
| Best on training folds | 55 | 1 | 1.82 | 3430.9 | 1.226 |
| Lowest median work | 55 | 0 | 0 | 1742.9 | 0.709 |
| Random (fixed) | 55 | 3 | 5.45 | 3605.7 | 1.315 |
| 15-word rule | 55 | 2 | 3.64 | 4076.5 | 1.489 |
| Logistic | 55 | 0 | 0 | 2862.5 | 0.978 |
| Forest | 55 | 2 | 3.64 | 2927.5 | 0.909 |
| XGBoost | 55 | 2 | 3.64 | 2680.6 | 0.892 |
| LightGBM | 55 | 1 | 1.82 | 2199.8 | 0.818 |

## Controlled (88 questions)

At least one model matched on 84/88. This is the ceiling for these saved predictions.

| Policy | Served | Matches | Accuracy % | Work / served | Median s |
|---|---|---|---|---|---|
| qwen2.5:3b | 88 | 71 | 80.68 | 1369.6 | 0.184 |
| qwen2.5:7b | 88 | 63 | 71.59 | 3219.9 | 0.406 |
| qwen2.5-coder:3b | 88 | 76 | 86.36 | 1366.0 | 0.181 |
| qwen2.5-coder:7b | 88 | 73 | 82.95 | 3215.2 | 0.344 |
| sqlcoder:7b | 88 | 41 | 46.59 | 4135.7 | 0.545 |
| Best on training folds | 88 | 73 | 82.95 | 2662.6 | 0.272 |
| Lowest median work | 88 | 74 | 84.09 | 1367.4 | 0.181 |
| Random (fixed) | 88 | 65 | 73.86 | 2551.1 | 0.302 |
| 15-word rule | 88 | 73 | 82.95 | 1852.5 | 0.187 |
| Logistic | 88 | 74 | 84.09 | 2036.6 | 0.211 |
| Forest | 88 | 73 | 82.95 | 1826.5 | 0.181 |
| XGBoost | 88 | 71 | 80.68 | 1772.6 | 0.192 |
| LightGBM | 88 | 72 | 81.82 | 1908.9 | 0.209 |

## Combined (143 questions)

At least one model matched on 89/143. This is the ceiling for these saved predictions.

| Policy | Served | Matches | Accuracy % | Work / served | Median s |
|---|---|---|---|---|---|
| qwen2.5:3b | 143 | 71 | 49.65 | 1535.2 | 0.272 |
| qwen2.5:7b | 143 | 66 | 46.15 | 3596.1 | 0.585 |
| qwen2.5-coder:3b | 143 | 76 | 53.15 | 1506.0 | 0.278 |
| qwen2.5-coder:7b | 143 | 77 | 53.85 | 3549.5 | 0.545 |
| sqlcoder:7b | 143 | 41 | 28.67 | 4433.9 | 0.934 |
| Best on training folds | 143 | 74 | 51.75 | 2958.1 | 0.476 |
| Lowest median work | 143 | 74 | 51.75 | 1511.8 | 0.285 |
| Random (fixed) | 143 | 68 | 47.55 | 2956.7 | 0.458 |
| 15-word rule | 143 | 75 | 52.45 | 2707.8 | 0.576 |
| Logistic | 143 | 74 | 51.75 | 2354.3 | 0.357 |
| Forest | 143 | 75 | 52.45 | 2250.0 | 0.377 |
| XGBoost | 143 | 73 | 51.05 | 2121.8 | 0.334 |
| LightGBM | 143 | 73 | 51.05 | 2020.8 | 0.326 |

## Limitations

Controlled questions share eight patterns across databases. Cross-validation measures transfer to other databases with familiar patterns. It does not establish performance on unseen types of questions. The BIRD pilot was inspected during prompt development. Both slices are exploratory. The combined mix is arbitrary.

A matching row set may hide an ordering, duplicate or logical error. A query that executes can still give a wrong answer. The live score is a model estimate, not a correctness guarantee. The hindsight ceiling is not an available policy. No production savings are established.
