# Switchboard | Local SQL model routing

**Decision.** Given a question and SQLite schema, which local model should draft the query? Replay the measured answers before trusting a routing rule. Start with [the decision record](results/decision.md), [all policies](results/evaluation.md) and [the 55-question pilot](results/specialists.md).

## Run on Windows

This project uses Python 3.11 and local Ollama. For a fresh clone, rebuild the databases and fitted router from the included benchmark predictions. The project excludes database files, Ollama weights, local logs and executable model artifacts. The replay dashboard and policy preview work without downloading the five LLMs. Install the models listed under [Reproducibility](#reproducibility) for live SQL drafts or to repeat inference.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe prepare.py
.\.venv\Scripts\python.exe train.py
~~~

Once the workspace is prepared, start both services from the project directory in PowerShell.

~~~powershell
.\start.ps1 -Open
~~~

The launcher starts FastAPI on [port 8765](http://127.0.0.1:8765/docs) and Streamlit on [port 8517](http://127.0.0.1:8517). It writes process IDs and logs in results. If the launcher is unavailable, run the services in separate terminals.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8765
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

**Policy replay** compares a held-out routing choice with the strongest fixed model on the displayed slice. A score floor or median latency gate can send requests to review. Look at coverage and total matches together. An all-review policy solves zero questions automatically.

**Model comparison** includes fixed models, the best training-fold model, the lowest training-fold median work, seeded random choice, a 15-word rule and four learned policies. All use full coverage for this table. **Inspect SQL** shows exactly what was generated. **Live router** uses the selected full-data classifier and the sidebar thresholds. Drafts are returned for human review. Free-form SQL never runs against the database. Only approved public database identifiers are accepted.

~~~powershell
$body = @{db_id='financial';question='How many rows are in loan?';floor=0.5;tolerance=0.05;limit=0} | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8765/route -Method Post -ContentType application/json -Body $body
~~~

Use /generate for an actual Ollama call. A null choice means review. A changed model digest causes a conflict instead of silent substitution. If the API is offline, the replay and comparison tabs still work. Restart the API after retraining. Keep services on loopback. Load only locally trusted joblib files.

## What the evidence means

- **BIRD** uses 55 fixed pilot questions, five per database, with 5 simple, 10 moderate and 40 challenging. The data and reference SQL come from [BIRD Mini-Dev](https://huggingface.co/datasets/birdsql/bird_mini_dev). See [the authors' card](data/source.md) for attribution and CC BY-SA 4.0 terms. Original databases can have their own terms.
- **Controlled** contains 88 additional questions created from eight SQL templates across the same 11 databases. The references are explicit in workload.py. These examples are intentionally easy to recognize. Never report the combined accuracy as BIRD performance. They provide a diagnostic for routine requests, not a proxy for production traffic.
- **Scoring** runs reference and generated SQL against read-only snapshots. Rejected statements and execution failures score zero. Equality of row sets ignores order and duplicates. Accidental matches are possible. Verify SQL before relying on it.
- **Prediction** uses 19 inputs derived from language, evidence length and schema structure. No reference, difficulty, source flag, output length or measured runtime for the current query enters the classifier. All five outcomes for a question are kept in the same fold. Logistic regression standardizes inside the fold. Forest, XGBoost and LightGBM use fixed configurations. Single-class training folds use a constant estimate. Predictions are uncalibrated.
- **Selection** removes models below the score floor and above the historical median time limit. Zero disables the time gate. Of the models within the tolerance of the highest eligible score, choose the smallest training-fold median work. Break ties by higher score, lower time and stable model order. No qualifying model means review. The default logistic policy was selected for transparency before the final five-model comparison.
- **Work** uses nominal model size in billions times total tokens. This approximate proxy omits input/output differences, caching, quantization, power, hardware, concurrency, model switching, review and routing overhead. Different tokenizers and prompt templates affect the comparison. Recorded wall time includes local generation requests and excludes database execution. Historical times came from different power and download conditions. Do not interpret the proxy as currency or promise a latency SLA.
- **Verification** uses leave-one-database-out predictions for offline decisions. Each live classifier is refit on all 143 questions. Use the classifier field (Logistic, Forest, XGBoost, LightGBM) in either API route. Examples share templates across folds. The pilot informed design. There is no independent production test set. The historical V2 experiment is excluded from training.

## Reproducibility

This machine uses a project virtual environment with access to previously installed Python 3.11 packages after network failures during clean installation. For a new machine install into a clean environment. SQLite and Ollama versions, prompt hashes, model digests and IDs are in the run manifests. Use a separate copy for independent full reruns. The existing benchmark resumes already completed items.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe prepare.py
ollama pull qwen2.5:3b
ollama pull qwen2.5:7b
ollama pull qwen2.5-coder:3b
ollama pull qwen2.5-coder:7b
ollama pull sqlcoder:7b
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe specialists.py --run
.\.venv\Scripts\python.exe workload.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe audit.py
.\.venv\Scripts\python.exe -m unittest -v test_project
~~~

When large registry pulls repeatedly fail, fetch_weights.py retrieves verified 4 MiB byte ranges, uploads the checked weight blobs to the local Ollama API and requests the remaining layers. The range cache is under data/weight_cache. The script excludes installed tags. It is an alternative to the two 7B specialist pulls. The original baseline and first specialist must already exist for workload.py alone.

For a local container alternative, run **docker compose up --build** after training. Compose uses read-only artifact mounts and loopback ports. Ollama on the host must be reachable from the containers for generation. Native Windows is the tested environment. Avoid running the container and native services simultaneously on the same ports.

## Files and history

- [Question-level predictions](results/predictions.csv) include per-model scores, outcomes, SQL and timing. [Sensitivity](results/sensitivity.csv) varies the tolerance and [coefficients](results/coefficients.json) show feature weights.
- [Original actions](ACTIONS.md), [prompt experiment](EXPERIMENT.md), [prompt command log](COMMANDS.md), [specialist recovery](PHASE_3_1.md), [completion log](COMPLETION.md) and [completion commands](RUNBOOK.md).
- No paid inference or remote publishing. The runnable prototype covers offline evaluation and local SQL drafts. RAG, repair loops and automated production deployment are outside this experiment.
