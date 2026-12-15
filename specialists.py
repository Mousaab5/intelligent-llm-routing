"""Phase 3.1. Reuse the historical V1 pilot and score three local specialists."""
import argparse
import json
import time
from statistics import median
from collections import Counter
import benchmark as b
from compare import check_run

TARGETS = {"coder3": "qwen2.5-coder:3b", "coder7": "qwen2.5-coder:7b", "sql7": "sqlcoder:7b"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    data = b.load()
    qs = {r["question_id"]: r for r in data}
    baseline, records, _ = check_run("pilot", b.prompt, qs)
    sample = b.select(data, 5)
    ids = baseline["ids"]
    assert ids == [r["question_id"] for r in sample]
    original = json.loads((b.OUT / "pilot.json").read_text())
    for prefix, model in TARGETS.items():
        name = "specialist_" + prefix
        if args.run:
            deadline = time.monotonic() + 3600
            while model not in {x["name"] for x in b.api("tags")["models"]}:
                if time.monotonic() > deadline:
                    raise TimeoutError("Waiting for " + model)
                time.sleep(10)
            b.run(sample, name, model_names=(model,))
        meta = json.loads((b.OUT / (name + ".json")).read_text())
        assert list(meta["models"]) == [model]
        for k in ("options","dataset","ids","prompts","sqlite"):
            assert meta[k] == original[k], k
        rows = b.read_lines(b.OUT / (name + ".jsonl"))
        assert [(r["model"],r["question_id"]) for r in rows] == [(model,i) for i in ids]
        records.extend(rows)
    lines = ["# Phase 3.1 | Can specialist models answer different questions?", "",
             "Each model saw the same 55 V1 prompts, verified by hash. The two original runs are historical. Ollama uses each model's native template. Timing is descriptive and excludes SQL execution. No prices are inferred.", "",
             "| Model | Matches | Accuracy | Failed SQL | Executed wrong | Median s | Input tokens | Output tokens |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    wins = {}
    details = []
    for model in (*b.MODELS, *TARGETS.values()):
        rr = [r for r in records if r["model"] == model]
        wins[model] = {r["question_id"] for r in rr if r["correct"]}
        n = len(wins[model])
        errors = Counter(r["error"].split(":")[0] for r in rr if "error" in r)
        e = sum(errors.values())
        lines.append(f"| {model} | {n}/55 | {n/55:.2%} | {e} | {55-e-n} | {median(r['seconds'] for r in rr):.3f} | {sum(r['input_tokens'] for r in rr)} | {sum(r['output_tokens'] for r in rr)} |")
        details.extend(["", "## " + model, "", f"- Matched IDs {sorted(wins[model])}",
                        f"- Output limit reached on {sum(r['stop']=='length' for r in rr)} predictions",
                        "- Errors grouped by message"])
        details.extend(f"  - {k} ({v})" for k,v in errors.most_common())
    union = set.union(*wins.values())
    best = max(map(len, wins.values()))
    lines.extend(["", f"At least one of the five models matched on {len(union)}/55 ({len(union)/55:.2%}). Perfect selection in hindsight would add {len(union)-best} to the match count over the strongest single model.",
                  "", "A match compares sets of rows on this data snapshot, ignoring order and duplicates. This is a development sample. Routing quality and savings are untested."])
    for i in ids:
        if i in union:
            lines.append(f"- Question {i} ({qs[i]['difficulty']}) matched by " + ", ".join(m for m in wins if i in wins[m]))
    report = "\n".join(lines+details)
    (b.OUT / "specialists.md").write_text(report+"\n",encoding="utf8")
    print(report)


if __name__ == "__main__":
    main()
