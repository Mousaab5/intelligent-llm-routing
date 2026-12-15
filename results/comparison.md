# Paired SQL benchmark

Both prompt hashes reproduced. The 55 ordered IDs, model digests, dataset, generation settings, SQLite and Ollama versions match across runs.

## Results

| Model | Prompt | Matches | Accuracy | Errors | Ran but wrong | Missing table/column | Input tokens | Output tokens | Median seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen2.5:3b | v1 | 0/55 | 0.00% | 35 | 20 | 27 | 27262 | 5740 | 1.016 |
| qwen2.5:3b | v2 | 0/55 | 0.00% | 42 | 13 | 34 | 43757 | 6118 | 1.075 |
| qwen2.5:7b | v1 | 3/55 | 5.45% | 28 | 24 | 20 | 27262 | 5722 | 1.496 |
| qwen2.5:7b | v2 | 3/55 | 5.45% | 26 | 26 | 21 | 43757 | 6105 | 1.384 |

Token counts are totals reported by Ollama. Timing excludes SQL execution. Power conditions varied or were uncontrolled, so latency differences cannot be attributed to the prompt.

## qwen2.5:3b

- New matches by ID — none
- Lost matches by ID — none
- Retained matches by ID — none

| Group | Questions | v1 matches | v2 matches |
|---|---:|---:|---:|
| simple | 5 | 0 | 0 |
| moderate | 10 | 0 | 0 |
| challenging | 40 | 0 | 0 |

**v1** had 0 length stops. Errors grouped by SQLite message or evaluator rejection follow.

- no such column (27)
- unrecognized token (2)
- near "ALL" (1)
- Expected SELECT or WITH (1)
- near "PLAYER" (1)
- near "HAVING" (1)
- near "SEX" (1)
- no such function (1)

**v2** had 2 length stops. Errors grouped by SQLite message or evaluator rejection follow.

- no such column (31)
- no such table (3)
- incomplete input (2)
- interrupted (1)
- near "(" (1)
- no such function (1)
- unrecognized token (1)
- misuse of window function MIN() (1)
- near "," (1)

## qwen2.5:7b

- New matches by ID — 475
- Lost matches by ID — 297
- Retained matches by ID — 124, 125

| Group | Questions | v1 matches | v2 matches |
|---|---:|---:|---:|
| simple | 5 | 1 | 0 |
| moderate | 10 | 1 | 1 |
| challenging | 40 | 1 | 2 |

**v1** had 2 length stops. Errors grouped by SQLite message or evaluator rejection follow.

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

**v2** had 1 length stops. Errors grouped by SQLite message or evaluator rejection follow.

- no such column (17)
- no such table (4)
- near "JOIN" (2)
- misuse of aggregate (1)
- unrecognized token (1)
- misuse of aggregate function SUM() (1)

- With v1, at least one model matched on 3/55 (5.45%). This is a hindsight ceiling for choosing between the two saved outputs.
- With v2, at least one model matched on 3/55 (5.45%). This is a hindsight ceiling for choosing between the two saved outputs.

A match means equal sets of result rows on this snapshot. Order and multiplicity are ignored. See [experiment notes](../EXPERIMENT.md) for interpretation and [paired predictions](pairs.csv) for the actual SQL.
