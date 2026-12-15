# Phase 3.1 | Can specialist models answer different questions?

Each model saw the same 55 V1 prompts, verified by hash. The two original runs are historical. Ollama uses each model's native template. Timing is descriptive and excludes SQL execution. No prices are inferred.

| Model | Matches | Accuracy | Failed SQL | Executed wrong | Median s | Input tokens | Output tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:3b | 0/55 | 0.00% | 35 | 20 | 1.016 | 27262 | 5740 |
| qwen2.5:7b | 3/55 | 5.45% | 28 | 24 | 1.496 | 27262 | 5722 |
| qwen2.5-coder:3b | 0/55 | 0.00% | 31 | 24 | 0.680 | 27262 | 4458 |
| qwen2.5-coder:7b | 4/55 | 7.27% | 17 | 34 | 1.333 | 27262 | 4830 |
| sqlcoder:7b | 0/55 | 0.00% | 46 | 9 | 1.546 | 31298 | 7289 |

At least one of the five models matched on 5/55 (9.09%). Perfect selection in hindsight would add 1 to the match count over the strongest single model.

A match compares sets of rows on this data snapshot, ignoring order and duplicates. This is a development sample. Routing quality and savings are untested.
- Question 49 (simple) matched by qwen2.5-coder:7b
- Question 124 (moderate) matched by qwen2.5:7b, qwen2.5-coder:7b
- Question 125 (challenging) matched by qwen2.5:7b, qwen2.5-coder:7b
- Question 297 (simple) matched by qwen2.5:7b
- Question 384 (moderate) matched by qwen2.5-coder:7b

## qwen2.5:3b

- Matched IDs []
- Output limit reached on 0 predictions
- Errors grouped by message
  - no such column (27)
  - unrecognized token (2)
  - near "ALL" (1)
  - Expected SELECT or WITH (1)
  - near "PLAYER" (1)
  - near "HAVING" (1)
  - near "SEX" (1)
  - no such function (1)

## qwen2.5:7b

- Matched IDs [124, 125, 297]
- Output limit reached on 2 predictions
- Errors grouped by message
  - no such column (18)
  - no such table (2)
  - near "Type" (1)
  - near "Grade" (1)
  - misuse of aggregate (1)
  - wrong number of arguments to function COUNT() (1)
  - near "ALL" (1)
  - near "order" (1)
  - unrecognized token (1)
  - near "DAY" (1)

## qwen2.5-coder:3b

- Matched IDs []
- Output limit reached on 1 predictions
- Errors grouped by message
  - no such column (22)
  - no such function (2)
  - no such table (2)
  - near "Grade" (1)
  - near "AS" (1)
  - Row limit (1)
  - near "INNER" (1)
  - ambiguous column name (1)

## qwen2.5-coder:7b

- Matched IDs [49, 124, 125, 384]
- Output limit reached on 0 predictions
- Errors grouped by message
  - no such column (10)
  - near "Type" (1)
  - no such function (1)
  - misuse of aggregate function SUM() (1)
  - ambiguous column name (1)
  - no such table (1)
  - misuse of aggregate function COUNT() (1)
  - near "DAY" (1)

## sqlcoder:7b

- Matched IDs []
- Output limit reached on 3 predictions
- Errors grouped by message
  - no such column (18)
  - Expected SELECT or WITH (8)
  - no such table (7)
  - near "FROM" (3)
  - unrecognized token (2)
  - near "ILIKE" (2)
  - incomplete input (1)
  - near "ilike" (1)
  - no such function (1)
  - ambiguous column name (1)
  - DISTINCT is not supported for window functions (1)
  - near "IgA" (1)
