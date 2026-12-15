# Experiment 2 — Does a worked example help Qwen generate SQLite?

## What changed

In [benchmark.py](benchmark.py), the original prompt remains the default. The runner now accepts a prompt function and a --prompt v2 switch. The new branch checks the exact ordered sample against the original manifest before generating. Its default output prefix is pilot_v2, keeping the pilot separate.

The original prompt asked for one read-only query, exact columns and SQL only. It included the schema, question and optional evidence without examples. [prompt_v2.py](prompt_v2.py) contains the complete new template.

| Observed issue | New instruction or example | What to check |
|---|---|---|
| References to missing columns or tables | Verify column ownership, alias names, spelling and join keys. Explain primary keys and arrows. | Count missing column and table errors |
| Unnecessary joins | Use the fewest tables needed. Show one single-table and one two-table example. | Review failed joins against the reference |
| Lost conditions or misinterpreted categories | Retain every condition and distinguish a text category from a missing value. | Inspect successful SQL for accidental matches |
| SQLite syntax and integer arithmetic | Show date extraction, decimal division, quoting and a denominator guard. | Review errors and incorrect values |
| No worked examples | Demonstrate counting filtered bins and ranking orchards by harvest weight. | Compare successes, regressions and token use |

The examples were written for this experiment. They use fictional tables. No BIRD reference SQL, result, difficulty label or question ID was supplied to the models. The evidence now appears before the question. No extra database samples, tools, repair attempts or model downloads were added. These changes were tested together, so we cannot isolate any one instruction's contribution.

## Procedure

1. Inspect the existing pilot, prompts and evaluator. Keep the old predictions and original template.
2. Add the separate prompt and the switch. Compile the edited Python before writing the runner.
3. Rebuild the same 55 IDs with seed 42 and verify their order. Keep the five questions per database, two local model digests, temperature 0, context 8192 and output cap 384. Use one warm-up per model and one generation per question, first 3B then 7B.
4. Reuse the reference audit and execute the reference again for each scored item. Use the unchanged read-only SQLite evaluator, 15-second progress limit and 50,000-row cap. A rejected or failed query receives zero. Executable SQL must return the same set of rows. This ignores duplicates and ordering. Matching a single snapshot cannot prove a query will generalize.
5. Save predictions as each request completes. The original run is historical. The two versions were not interleaved. Power and device load were uncontrolled, so timing is descriptive only.
6. Run [compare.py](compare.py) to verify model digests, environment, database checksums, sample order, input prompt hashes and completeness. Compare matches, losses, execution errors, token counts and median request time. The script requires the two complete runs.
7. Inspect [results/comparison.md](results/comparison.md), [the 110 paired records](results/pairs.csv) and [all 55 pairs of exact model inputs](results/prompts.jsonl). The CSV includes both SQL strings, the reference and any errors. It contains multiline fields. Use a CSV reader.

## Commands to reproduce or resume

From the local intelligent-llm-routing directory in PowerShell, with Ollama running and the original pilot in place:

```powershell
.\.venv\Scripts\python.exe benchmark.py --prompt v2
.\.venv\Scripts\python.exe compare.py
```

An existing matching run skips completed model/question pairs. Use a new output prefix for a genuinely independent repeat, for example:

```powershell
.\.venv\Scripts\python.exe benchmark.py --prompt v2 --name independent_repeat
```

The report script compares pilot with pilot_v2 only. The repeat command is illustrative and was not run. For the initial data setup see [ACTIONS.md](ACTIONS.md). For the detailed current command history see [COMMANDS.md](COMMANDS.md).

## Problems and responses

- A different sample or model version would compromise the comparison. Added the ordered ID check before inference and manifest checks for the report.
- A new template would collide with the pilot manifest. Kept v1 as the default and gave v2 a separate name.
- Windows reported battery power at 61% and the GPU showed 210 MHz at full utilization early in the repeat. The first prediction took 20.78 seconds versus 1.38 in the earlier run. Flagged this to the user. No machine settings were changed. Do not infer a prompt speed penalty from this run.
- The first 3B prediction for ID 25 reused an alias and joined with a self-comparison. SQLite interrupted the query. Kept the failure in the denominator rather than granting a retry. All observed SQL errors remain visible in the CSV. No manual SQL fixes were scored.
- The prompt was designed after reviewing the pilot. This is a development comparison. Independent validation on unseen questions is required for any claim of general improvement. No cost savings or production readiness can be inferred.

## Results and issues after execution

AC power returned during 3B generation. At 38 predictions Windows reported online power and 1380 MHz. No restart or selective retry occurred. Both runs are complete. The report confirmed 110 unique pairs and the expected prompt hashes.

- The extra 16,495 input tokens per model (+60.5%) earned no net matches. Keep the original default. The 3B model generated seven fewer executable answers and 7B generated two more. Neither model reduced the combined missing-table and missing-column count.
- 7B retained IDs 124 and 125. ID 124 uses an inner join instead of the reference left join and lacks a secondary tie breaker, so the snapshot match may not generalize.
- 7B lost ID 297. The old answer used only the date and happened to return the single expected note. The new one guessed 'fundraising proceeds' when the stored category was 'Fundraising' and returned zero rows.
- 7B gained ID 475. It returned five correct distinct elements while testing only the first bond endpoint. A read-only EXCEPT query found zero second-endpoint IDs absent from the first endpoint in this snapshot. The shortcut worked here but would fail on some other representations.
- Console separators looked garbled. The saved report uses UTF-8. Windows rejected the first combined documentation write before execution with error 206 (command too long). Split the command history into smaller writes. No benchmark data was affected.
- No additional models, retraining, paid services or GitHub operations were used. A future experiment could supply relevant categorical values. No such experiment was run.
