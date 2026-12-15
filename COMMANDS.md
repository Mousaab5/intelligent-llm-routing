# PowerShell command record — prompt experiment

Windows PowerShell commands were run in separate sessions with PowerShell 7, not Bash. The first command started in the burstgpt-capacity-planning workspace. Every subsequent block starts there and changes directory. The commands below are a record, not a script to execute from top to bottom. The one-time source edit checks that it has not already been applied. Use EXPERIMENT.md for repeat runs.

Scope covers the v2 experiment from inspection through the comparison and documentation. The first six commands were transcribed from this session's tool calls. Later commands were captured when issued. Repeated checks appear in order. Waiting for or reading a running process uses the tool's session polling feature and sends no new shell command. This record excludes the transport of its own Markdown body. The final block shows how this record was written and verified, with its own body represented by a placeholder.

For earlier sessions see ACTIONS.md. That is a summary and reproduction guide. No complete earlier terminal transcript is available here. Earlier known issues included the missing database files in the question download (retrieved from official image layers), isolated network access to Ollama (used local approved execution), and a reference timeout on ID 40 (outside the pilot). The output of every SQL generation is retained in the JSONL files, including failed queries.

## Command 1

````powershell
Get-Location
Get-ChildItem ../intelligent-llm-routing/results
Get-Content ../intelligent-llm-routing/benchmark.py | Select-Object -Last 100
````

## Command 2

````powershell
Set-Location ../intelligent-llm-routing
Get-Content benchmark.py -TotalCount 75
Get-Content results/pilot.json -TotalCount 16
````

## Command 3

````powershell
Set-Location ../intelligent-llm-routing
@'
"""Few-shot SQL prompt. Examples use fictional tables unrelated to the benchmark."""
def prompt_v2(row, structure):
    return f"""You are a SQLite expert. Translate the request into one executable SQLite query.
Return only SQL starting with SELECT or WITH. No Markdown, explanation or comments.

Silently check before answering:
- Match every requested output and filter to an actual column of its table. Use exactly the listed spelling, including spaces. Use backticks for identifiers with spaces or punctuation and single quotes for text values.
- PK marks a primary key. An arrow shows a foreign key relationship. Use the fewest tables needed. Verify each alias and JOIN key against the schema.
- Preserve all conditions, dates, ties and ordering. Return only requested columns in the requested order. A named category is a value, not NULL.
- Use SQLite syntax: strftime('%Y', date_column) for ISO years, 1.0 * numerator / NULLIF(denominator, 0) for ratios. Avoid integer division.

Practice examples (fictional schema only):
bins(bin_id PK, zone, stock count)
Q: How many bins in zone East have no stock?
SQL: SELECT COUNT(*) FROM bins WHERE zone = 'East' AND `stock count` = 0;

orchards(id PK, name), harvest(orchard_id, kg, picked_on)
Q: Which orchard name had the largest total harvest by weight in 2021? Give one.
SQL: SELECT o.name FROM orchards AS o JOIN harvest AS h ON h.orchard_id = o.id WHERE strftime('%Y', h.picked_on) = '2021' GROUP BY o.id, o.name ORDER BY SUM(h.kg) DESC LIMIT 1;

Use ONLY the following schema for the real request:
{structure}

Evidence: {row.get('evidence') or 'None supplied'}
Question: {row['question']}
SQL:
"""
'@ | Set-Content -Encoding utf8 -LiteralPath prompt_v2.py

@'
from pathlib import Path
p = Path("benchmark.py")
s = p.read_text()
assert "prompt_v2" not in s
s = s.replace("def run(rows, name):","def run(rows, name, prompt_fn=prompt):").replace("json.dumps([prompt(r,", "json.dumps([prompt_fn(r,").replace("generate(model, prompt(row,", "generate(model, prompt_fn(row,")
s = s.replace('parser.add_argument("--name", default="pilot")','parser.add_argument("--name")\n    parser.add_argument("--prompt", choices=["v1", "v2"], default="v1")')
s = s.replace('    checks = audit(sample)', '''    prompt_fn = prompt
    if args.prompt == "v2":
        from prompt_v2 import prompt_v2
        prompt_fn = prompt_v2
        baseline = json.loads((OUT / "pilot.json").read_text())
        if baseline["ids"] != [r["question_id"] for r in sample]:
            raise ValueError("Expected the exact pilot sample in the same order")
    name = args.name or ("pilot_v2" if args.prompt == "v2" else "pilot")
    checks = audit(sample)''').replace(']], args.name)', ']], name, prompt_fn)')
assert ']], name, prompt_fn)' in s
compile(s,str(p),'exec')
p.write_text(s)
'@ | .\.venv\Scripts\python.exe -
if ($LASTEXITCODE -eq 0) { .\.venv\Scripts\python.exe benchmark.py --prompt v2 }
````

## Command 4

````powershell
Set-Location ../intelligent-llm-routing
Get-ChildItem results | Select-Object Name,Length
Get-Content results/pilot_v2.jsonl -Tail 1
Get-Content benchmark.py -Tail 22
````

## Command 5

````powershell
Set-Location ../intelligent-llm-routing
Get-Content results/pilot_v2.jsonl -Tail 1
nvidia-smi --query-gpu=memory.free,utilization.gpu --format=csv
````

## Command 6

````powershell
Set-Location ../intelligent-llm-routing
Get-Content results/pilot_v2.jsonl -Tail 1
Get-Content results/pilot_v2.json -First 15
````

## Command 7

````powershell
Set-Location ../intelligent-llm-routing
nvidia-smi --query-gpu=power.draw,clocks.sm,utilization.gpu,temperature.gpu,memory.used --format=csv
Get-Content results/pilot_v2.jsonl | Measure-Object -Line
Get-Content results/pilot_v2.jsonl -Tail 1
````

## Command 8

````powershell
Set-Location ../intelligent-llm-routing
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.SystemInformation]::PowerStatus | Format-List
Get-Content results/pilot_v2.jsonl | Measure-Object -Line
````

## Command 9

````powershell
Set-Location ../intelligent-llm-routing
nvidia-smi --query-gpu=power.draw,clocks.sm,utilization.gpu --format=csv
.\.venv\Scripts\python.exe -B -c "import benchmark as b,collections; rs=b.read_lines(b.OUT/'pilot_v2.jsonl');print(len(rs),collections.Counter((r['model'],r['correct']) for r in rs),[r['seconds'] for r in rs[-5:]])"
````

## Command 10

````powershell
Set-Location ../intelligent-llm-routing
nvidia-smi --query-gpu=power.draw,clocks.sm,utilization.gpu --format=csv
.\.venv\Scripts\python.exe -B -c "import benchmark as b,collections; rs=b.read_lines(b.OUT/'pilot_v2.jsonl');print(len(rs),collections.Counter((r['model'],r['correct']) for r in rs),[r['seconds'] for r in rs[-5:]])"
````

## Command 11

````powershell
Set-Location ../intelligent-llm-routing
@'
"""Compare the existing paired predictions. No inference, writes only reports."""
import csv
import hashlib
import json
from statistics import median
from collections import Counter
import benchmark as b
from prompt_v2 import prompt_v2


def check_run(name, fn, questions):
    meta = json.loads((b.OUT / (name + ".json")).read_text())
    ids = meta["ids"]
    assert len(ids) == len(set(ids)) == 55
    assert meta["dataset"] == b.QUESTIONS_SHA
    schemas = {questions[i]["db_id"]: None for i in ids}
    for db in schemas:
        schemas[db] = b.schema(db)
    prompts = [fn(questions[i], schemas[questions[i]["db_id"]]) for i in ids]
    digest = hashlib.sha256(json.dumps(prompts).encode()).hexdigest()
    assert digest == meta.pop("prompts"), "Prompt has changed"
    rows = b.read_lines(b.OUT / (name + ".jsonl"))
    assert [(r["model"], r["question_id"]) for r in rows] == [
        (m, i) for m in b.MODELS for i in ids], "Incomplete or duplicate predictions"
    for r in rows:
        q = questions[r["question_id"]]
        assert r["difficulty"] == q["difficulty"] and r["db_id"] == q["db_id"]
    return meta, rows, prompts


def status(r):
    return "match" if r["correct"] else "error" if "error" in r else "mismatch"


def report():
    questions = {r["question_id"]: r for r in b.load()}
    a, old, p1 = check_run("pilot", b.prompt, questions)
    z, new, p2 = check_run("pilot_v2", prompt_v2, questions)
    assert a == z, "Different run configuration"
    fields = ("sql", "correct", "error", "unique_rows", "seconds", "input_tokens",
              "output_tokens", "stop", "load_s")
    details = []
    for x, y in zip(old, new):
        q = questions[x["question_id"]]
        row = {k: q[k] for k in ("question_id", "db_id", "difficulty", "question", "evidence")}
        row.update(model=x["model"], reference_sql=q["SQL"],
                   transition=status(x) + " -> " + status(y))
        for prefix, r in [("v1_", x), ("v2_", y)]:
            row.update({prefix + k: r.get(k, "") for k in fields})
        details.append(row)
    with (b.OUT / "pairs.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(details[0]))
        writer.writeheader()
        writer.writerows(details)
    with (b.OUT / "prompts.jsonl").open("w", encoding="utf8") as f:
        for i, x, y in zip(a["ids"], p1, p2):
            print(json.dumps(dict(question_id=i, v1=x, v2=y)), file=f)

    lines = ["# Paired SQL benchmark", "",
             "Both prompt hashes reproduced. The 55 ordered IDs, model digests, dataset, generation settings, SQLite and Ollama versions match across runs.",
             "", "## Results", "",
             "| Model | Prompt | Matches | Accuracy | Errors | Ran but wrong | Missing table/column | Input tokens | Output tokens | Median seconds |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for model in b.MODELS:
        for label, rows in [("v1", old), ("v2", new)]:
            rr = [r for r in rows if r["model"] == model]
            c = Counter(map(status, rr))
            missing = sum(r.get("error", "").startswith(("no such column", "no such table")) for r in rr)
            lines.append(f"| {model} | {label} | {c['match']}/55 | {c['match']/55:.2%} | "
                         f"{c['error']} | {c['mismatch']} | {missing} | "
                         f"{sum(r['input_tokens'] for r in rr)} | {sum(r['output_tokens'] for r in rr)} | "
                         f"{median(r['seconds'] for r in rr):.3f} |")
    lines += ["", "Token counts are totals reported by Ollama. Timing excludes SQL execution. Power conditions varied or were uncontrolled, so latency differences cannot be attributed to the prompt.", ""]
    for model in b.MODELS:
        lines.extend(["## " + model, ""])
        pairs = [(x,y) for x,y in zip(old,new) if x["model"] == model]
        for label, before, after in [("New matches",False,True), ("Lost matches",True,False),
                                     ("Retained matches",True,True)]:
            ids = [str(x["question_id"]) for x,y in pairs if (x["correct"],y["correct"]) == (before,after)]
            lines.append(f"- {label} by ID — " + (", ".join(ids) or "none"))
        lines.extend(["", "| Group | Questions | v1 matches | v2 matches |","|---|---:|---:|---:|"])
        for d in ("simple","moderate","challenging"):
            group = [(x,y) for x,y in pairs if x["difficulty"] == d]
            lines.append(f"| {d} | {len(group)} | {sum(x['correct'] for x,y in group)} | {sum(y['correct'] for x,y in group)} |")
        for label, rr in [("v1", [x for x,y in pairs]), ("v2", [y for x,y in pairs])]:
            errors = Counter(r["error"].split(":")[0] for r in rr if "error" in r)
            lines += ["", f"**{label}** had {sum(r['stop']=='length' for r in rr)} length stops. Errors grouped by SQLite message or evaluator rejection follow.", ""]
            lines.extend(f"- {k} ({n})" for k,n in errors.most_common())
        lines.append("")
    for label, rr in [("v1",old),("v2",new)]:
        n = len({r["question_id"] for r in rr if r["correct"]})
        lines.append(f"- With {label}, at least one model matched on {n}/55 ({n/55:.2%}). This is a hindsight ceiling for choosing between the two saved outputs.")
    lines += ["", "A match means equal sets of result rows on this snapshot. Order and multiplicity are ignored. See [experiment notes](../EXPERIMENT.md) for interpretation and [paired predictions](pairs.csv) for the actual SQL."]
    result = "\n".join(lines) + "\n"
    (b.OUT / "comparison.md").write_text(result, encoding="utf8")
    print(result)


if __name__ == "__main__":
    report()
'@ | Set-Content -Encoding utf8 -LiteralPath compare.py
.\.venv\Scripts\python.exe -B -c "import compare as c; b=c.b; qs={r['question_id']:r for r in b.load()}; a,_,_=c.check_run('pilot',b.prompt,qs); z=c.json.loads((b.OUT/'pilot_v2.json').read_text()); z.pop('prompts');assert a==z; print('Configuration and v1 hash verified')"
````


## Command 12

````powershell
Set-Location ../intelligent-llm-routing
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.SystemInformation]::PowerStatus | Select-Object PowerLineStatus,BatteryLifePercent
nvidia-smi --query-gpu=power.draw,clocks.sm,utilization.gpu --format=csv
.\.venv\Scripts\python.exe -B -c "import benchmark as b,collections; rs=b.read_lines(b.OUT/'pilot_v2.jsonl');print(len(rs),collections.Counter((r['model'],r['correct']) for r in rs),[r['seconds'] for r in rs[-5:]])"
````

## Command 13

````powershell
Set-Location ../intelligent-llm-routing
@'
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
'@ | Set-Content -Encoding utf8 -LiteralPath EXPERIMENT.md
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.SystemInformation]::PowerStatus | Select-Object PowerLineStatus,BatteryLifePercent
nvidia-smi --query-gpu=power.draw,clocks.sm,utilization.gpu --format=csv
.\.venv\Scripts\python.exe -B -c "import benchmark as b,collections; rs=b.read_lines(b.OUT/'pilot_v2.jsonl');print(len(rs),collections.Counter((r['model'],r['correct']) for r in rs),[r['seconds'] for r in rs[-5:]])"
````

## Command 14

````powershell
Set-Location ../intelligent-llm-routing
@'
import benchmark as b, collections
for name in ["pilot","pilot_v2"]:
    rows=b.read_lines(b.OUT/(name+".jsonl"))
    for m in b.MODELS:
        rr=[r for r in rows if r["model"]==m]
        print(name,m,len(rr),collections.Counter(r.get("error","executed").split(":")[0] for r in rr))
        print([(r["question_id"],r["sql"][:220]) for r in rr if r["correct"]])
'@ | .\.venv\Scripts\python.exe -B -
````

## Command 15

````powershell
Set-Location ../intelligent-llm-routing
nvidia-smi --query-gpu=power.draw,clocks.sm,utilization.gpu --format=csv
.\.venv\Scripts\python.exe -B -c "import benchmark as b,collections; rs=b.read_lines(b.OUT/'pilot_v2.jsonl');print(len(rs),collections.Counter((r['model'],r['correct']) for r in rs),[r['seconds'] for r in rs[-5:]])"
````

## Command 16

````powershell
Set-Location ../intelligent-llm-routing
.\.venv\Scripts\python.exe compare.py
@'
import csv
rows=list(csv.DictReader(open("results/pairs.csv",encoding="utf-8-sig")))
assert len(rows)==110
for r in rows:
    if r["v1_correct"]=="True" or r["v2_correct"]=="True":
        print(r["question_id"],r["transition"],r["question"],r["reference_sql"],r["v2_sql"])
'@ | .\.venv\Scripts\python.exe -B -
````

## Command 17

````powershell
Set-Location ../intelligent-llm-routing
@'
import benchmark as b
q={r["question_id"]:r for r in b.read_lines(b.DATA/"questions.jsonl")}
for i in (475,297):
    print(i,b.execute(q[i]["db_id"],q[i]["SQL"]))
    for name in ("pilot","pilot_v2"):
        r=next(x for x in b.read_lines(b.OUT/(name+".jsonl")) if x["model"]==b.MODELS[1] and x["question_id"]==i)
        print(name,r["sql"],r["unique_rows"])
print(b.execute("toxicology","SELECT count(*) FROM (SELECT atom_id2 FROM connected EXCEPT SELECT atom_id FROM connected)"))
'@ | .\.venv\Scripts\python.exe -B -
````

## Command 18

````powershell
Set-Location ../intelligent-llm-routing
@'

## Results and issues after execution

AC power returned during 3B generation. At 38 predictions Windows reported online power and 1380 MHz. No restart or selective retry occurred. Both runs are complete. The report confirmed 110 unique pairs and the expected prompt hashes.

- The extra 16,495 input tokens per model (+60.5%) earned no net matches. Keep the original default. The 3B model generated seven fewer executable answers and 7B generated two more. Neither model reduced the combined missing-table and missing-column count.
- 7B retained IDs 124 and 125. ID 124 uses an inner join instead of the reference left join and lacks a secondary tie breaker, so the snapshot match may not generalize.
- 7B lost ID 297. The old answer used only the date and happened to return the single expected note. The new one guessed 'fundraising proceeds' when the stored category was 'Fundraising' and returned zero rows.
- 7B gained ID 475. It returned five correct distinct elements while testing only the first bond endpoint. A read-only EXCEPT query found zero second-endpoint IDs absent from the first endpoint in this snapshot. The shortcut worked here but would fail on some other representations.
- Console separators looked garbled. The saved report uses UTF-8. Windows rejected the first combined documentation write before execution with error 206 (command too long). Split the command history into smaller writes. No benchmark data was affected.
- No additional models, retraining, paid services or GitHub operations were used. A future experiment could supply relevant categorical values. No such experiment was run.
'@ | Add-Content -Encoding utf8 -LiteralPath EXPERIMENT.md
@'

## Checkpoint 2 — Prompt comparison

Tested a two-example prompt against the original historical baseline. See [experiment notes](EXPERIMENT.md), [PowerShell commands](COMMANDS.md), [results](results/comparison.md) and [paired SQL](results/pairs.csv). Both models kept the same match count. The original prompt remains the default.
'@ | Add-Content -Encoding utf8 -LiteralPath ACTIONS.md
$record = '<Markdown before Command 12>'
Set-Content -LiteralPath COMMANDS.md -Value $record -Encoding utf8
````

## Command 19

````powershell
Set-Location ../intelligent-llm-routing
$record = '<Markdown starting at Command 12>'
Add-Content -LiteralPath COMMANDS.md -Value $record -Encoding utf8
Get-ChildItem COMMANDS.md,EXPERIMENT.md,results/comparison.md,results/prompts.jsonl,results/pairs.csv | Select-Object Name,Length
(Get-Content COMMANDS.md | Select-String '^## Command ').Count
(Get-Content results/prompts.jsonl).Count
(Get-Content results/comparison.md -Raw).Contains([char]0x2014)
````

