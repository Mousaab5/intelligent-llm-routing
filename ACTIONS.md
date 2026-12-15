# Intelligent LLM Routing | Review checkpoint 1

**Question** Can we reduce model usage while keeping the quality of answers to business questions? The first experiment measures how often each model can answer the same questions using SQLite. It does not estimate money saved.

## Actions in order

1. Checked the local Ollama service at http://127.0.0.1:11434/api/tags. It already had qwen2.5:3b and qwen2.5:7b. No model downloads or paid inference.
2. Created a separate local project next to burstgpt-capacity-planning. Created a Python 3.11 virtual environment with only the standard library. No remote repository operations.
3. Downloaded the [BIRD Mini-Dev SQLite questions](https://huggingface.co/datasets/birdsql/bird_mini_dev) and the dataset card to data/questions.jsonl and data/source.md. The card credits the BIRD authors and lists CC BY-SA 4.0. The revision observed was 5b256b5a9c17478f06ed6912612e9a14d17065c8. The download uses main and checks the file hash, so a future change will require review.
4. Wrote [prepare.py](prepare.py). It reads the 11 database names, checks the [official SQLite image tags](https://hub.docker.com/r/3036197201/bird-mini-dev-sqlite), downloads only the individual database layers, checks their SHA-256 digests and copies the SQLite files. [databases.lock.json](databases.lock.json) records the tags, layer digests and database hashes. The data takes about 1.49 GB.
5. Wrote [benchmark.py](benchmark.py). Lines 27–40 check the input hashes, 500 unique question IDs, nonempty questions and reference SQL. The original distribution is 8 simple, 32 moderate and 460 challenging.
6. Selected 55 questions with seed 42 in select() on line 41. Each database gets five questions, including one from each available difficulty group before filling remaining slots. The sample contains 5 simple, 10 moderate and 40 challenging questions. This deliberately changes the mix, so the pilot is not an estimate of performance on the 500.
7. Built the schema from column names and key relationships. The prompt on line 96 includes the schema, user question and BIRD evidence. It excludes the reference query and difficulty. Each model gets the same prompt, temperature 0, seed 42 and a 384-token output limit.
8. Ran all 55 pilot reference queries successfully. The evaluator on line 81 opens local SQLite files read-only, restricts statements, sets a 15-second progress timeout and limits returned rows to 50,000. It compares sets of rows, ignoring order and duplicates. Matching on one snapshot cannot prove two queries are equivalent.
9. Started the paired pilot in run() on line 142. Each model gets one warm-up. Each prediction is appended to [results/pilot.jsonl](results/pilot.jsonl) with SQL, correctness, errors, token counts and local request seconds. The manifest in [results/pilot.json](results/pilot.json) records model digests, sample IDs, prompt hash and settings. Timing excludes database execution. No price assumptions were used.
10. Started a separate reference-only check across all 500 questions. [results/reference.jsonl](results/reference.jsonl) contains unique row counts or errors. This check overlaps part of the pilot, which may affect timing. It does not invoke an LLM. Reference failures are excluded from scoring and cached, so inspect them before reusing the audit.

## What to inspect first

- Read one record from data/questions.jsonl. Question 49 asks for borderless cards. The reference filters on borderColor = 'borderless'. The 3B model used borderColor IS NULL. Its SQL ran and returned the wrong set. Checking only SQL syntax would miss this failure.
- Read prompt(), execute() and run() in that order. Look for possible scoring errors before drawing conclusions from the pilot.
- The 3B model scored 0/55. Of those, 35 were rejected or failed to execute and 20 executed with different results. Keep these initial results as a baseline. No router has been trained.

## Commands for reference

These are for review. The runs have already been launched. Avoid running a second copy while the first is writing results.

```powershell
# Initial setup from the projects directory
New-Item -ItemType Directory intelligent-llm-routing
Set-Location intelligent-llm-routing
py -3.11 -m venv .venv
Invoke-RestMethod http://127.0.0.1:11434/api/tags
# After saving the scripts
.\.venv\Scripts\python.exe prepare.py
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe benchmark.py --per-db 0 --audit-only
```

## Review boundary

Pause here for code review. No full model run, feature engineering, learned routing, cost optimization or dashboard has been started.

## Completed runs

- The pilot finished with 110 predictions for 55 distinct questions. Qwen 2.5 7B matched 3/55 (5.5%), with 28 execution or validation failures and 24 mismatches. The matches were questions 124, 125 and 297, all with nonempty reference results. Qwen 2.5 3B matched 0/55.
- The full reference audit finished with 499 successes out of 500. Question 40 was interrupted by the time limit. It was outside the pilot. No retry has been run.
- With only three questions solved by either model, even choosing the right model with hindsight would yield 3/55 on this sample. Review the evaluation and model errors before investing in a router.

## Checkpoint 2 — Prompt comparison

Tested a two-example prompt against the original historical baseline. See [experiment notes](EXPERIMENT.md), [PowerShell commands](COMMANDS.md), [results](results/comparison.md) and [paired SQL](results/pairs.csv). Both models kept the same match count. The original prompt remains the default.

## Phase 3.1
See [specialist experiment and recovery history](PHASE_3_1.md).

## Final local prototype

See [the decision brief](DECISION.md), [startup guide](README.md), [completion notes](COMPLETION.md) and [command history](RUNBOOK.md).

## Interactive dashboard update

- Updated app.py and added dashboard_views.py. The replay uses stored outcomes. Auto-play advances every four seconds. The sidebar offers presets and a fixed comparison model. The sensitivity chart applies the current gates and allows CSV export.
- Added paired model comparisons, SQL search, outcome filtering, candidate explanations and session history with SQL downloads. Live generation uses the existing local API.
- The first Streamlit test failed when reconstructing the segmented control. Changed the chart selector to a toggle. All seven project tests passed. The additional Streamlit interaction check exercised the four presets, replay navigation, auto-play, empty searches, preview, generation and history clearing.
- With all workloads selected, Efficiency reproduced 77/143 and Quality reproduced 80/143. These exploratory policies use the same evaluation sample. The live loan-count check returned SELECT COUNT(*) FROM loan.

PowerShell checks from the project directory

~~~powershell
.\.venv\Scripts\python.exe -m py_compile dashboard_views.py
.\.venv\Scripts\python.exe -m unittest -q test_project
.\start.ps1
Invoke-RestMethod http://127.0.0.1:8517/_stcore/health
~~~
