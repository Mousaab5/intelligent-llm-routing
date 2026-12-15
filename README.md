# Switchboard | Local LLM routing for text-to-SQL

Switchboard chooses which local model should draft SQL for a natural-language question. It estimates each candidate’s chance of returning the reference result, then selects the lowest estimated work among candidates that satisfy the routing policy.

**Five local LLMs · 143 questions · 11 SQLite databases · 715 benchmark outcomes**

## Dashboard

**Policy replay** steps through recorded requests and shows the selected model and SQL outcome. Use the sidebar presets and tolerance controls to explore quality, estimated work and coverage.

![Policy replay showing a BIRD question, the selected model and the recorded outcome](docs/screenshots/policy-replay.jpg)

| Compare models | Inspect SQL |
| --- | --- |
| See which questions both models match and where their results differ. | Inspect the reference and generated queries, including mismatches. |
| ![Qwen Coder 3B and 7B head-to-head results](docs/screenshots/model-comparison.jpg) | ![Reference and generated SQL in the question inspector](docs/screenshots/sql-inspector.jpg) |

The **Live router** tab previews the scores for a new request. With Ollama running, it can send the request to the chosen model and return a SQL draft for review.

## Results

| Policy | BIRD / 55 | Controlled / 88 | Total / 143 | Estimated work units |
| --- | ---: | ---: | ---: | ---: |
| Always Qwen Coder 3B | 0 | 76 | 76 | 215,364 |
| Always Qwen Coder 7B | 4 | 73 | 77 | 507,584 |
| Random Forest, 0-point tolerance | 4 | 76 | 80 | 446,409 |
| Random Forest, 2.5-point tolerance | 3 | 74 | 77 | 367,258 |

The exploratory 2.5-point policy used **27.6% less estimated work** than fixed Qwen Coder 7B with the same combined match count. It lost one BIRD match and gained one controlled match. Work units multiply nominal model size in billions by input plus output tokens. The experiment did not measure billing, energy, or production savings.

To reproduce this view, choose **Combined → Efficiency** in the sidebar. The preset uses **Forest**, **2.5 percentage points** of tolerance, and disabled score and time gates. Select **BIRD** and **Controlled** separately to inspect the trade-off. Only 5 of 55 BIRD questions had a matching answer from any candidate. Coder 3B was the strongest fixed choice on the controlled questions.

[Decision brief](DECISION.md) · [Full policy evaluation](results/evaluation.md) · [Question-level predictions](results/predictions.csv)

## Run locally

From the project directory in PowerShell, set up Python 3.11, retrieve the benchmark databases, and rebuild the router from the committed predictions.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe prepare.py
.\.venv\Scripts\python.exe train.py
.\start.ps1 -Open
~~~

Streamlit runs at [localhost:8517](http://127.0.0.1:8517) and FastAPI publishes [interactive API docs](http://127.0.0.1:8765/docs). Replay and model-selection previews use saved benchmark data and fitted classifiers. For live SQL generation, install [Ollama](https://ollama.com/) and pull the model tags.

~~~powershell
ollama pull qwen2.5:3b
ollama pull qwen2.5:7b
ollama pull qwen2.5-coder:3b
ollama pull qwen2.5-coder:7b
ollama pull sqlcoder:7b
~~~

The API checks the selected model’s digest against the benchmark manifest. A changed tag can require restoring the benchmarked version or evaluating the new version. For validation, run `.\.venv\Scripts\python.exe -m unittest -v test_project`.

## How it works

~~~mermaid
flowchart LR
    A[Question and SQLite schema] --> B[19 features available before inference]
    B --> C[Success score for each LLM]
    C --> D[Score and latency rules]
    D --> E[Lowest estimated work within tolerance]
    D --> F[Human review when no model qualifies]
    E --> G[Ollama SQL draft]
~~~

- **Benchmark** uses 55 BIRD Mini-Dev questions and 88 controlled questions from eight templates. The evaluator compares generated and reference SQL result sets on read-only SQLite snapshots. This comparison ignores row order and duplicate counts. [Dataset attribution](data/source.md)
- **Router** compares logistic regression, random forest, XGBoost, and LightGBM using leave-one-database-out validation. Work and latency estimates for each held-out fold come from its training databases. [Training](train.py) · [Selection rule](router.py)
- **Serving** uses Streamlit for policy replay, SQL inspection, and live requests. FastAPI exposes a routing preview and calls one selected LLM to draft SQL. [Dashboard](app.py) · [API](api.py)

The controlled templates repeat across databases, and the highlighted tolerance was chosen after exploring the evaluation. An independent workload is needed to assess generalization to unfamiliar requests.

## Experiment and recovery notes

[Prompt experiment](EXPERIMENT.md) · [Specialist benchmark](results/specialists.md) · [Troubleshooting](COMPLETION.md) · [Command history](RUNBOOK.md)

To add screenshots later, save them under `docs/screenshots/` and reference the file with Markdown such as `![Policy replay](docs/screenshots/policy-replay.jpg)`. Stage the images and README in the same commit so GitHub can resolve the relative paths.
