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
