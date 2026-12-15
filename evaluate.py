"""Replay recorded outputs. A policy cannot see labels or measured times at decision time."""
import json
from statistics import mean, median
from random import Random
import benchmark as b
from router import METHODS, DEFAULT, select


def replay(q, method, tolerance=.05, floor=0., limit=0.):
    a=q["answers"]
    i=select([r["scores"][method] for r in a],[r["predicted_work"] for r in a],
             [r["estimated_seconds"] for r in a],tolerance,floor,limit)
    return None if i is None else a[i]


def metrics(rows, label):
    valid=[r for r in rows if r is not None]
    return {"Policy":label,"Served":len(valid),"Matches":sum(r["correct"] for r in valid),
            "Accuracy %":round(100*mean(r["correct"] for r in valid),2) if valid else None,
            "Work / served":round(mean(r["work"] for r in valid),1) if valid else None,
            "Median s":round(median(r["seconds"] for r in valid),3) if valid else None}


def compare(rows,tolerance=.05):
    names=[a["model"] for a in rows[0]["answers"]]
    stats=[metrics([r["answers"][i] for r in rows],m) for i,m in enumerate(names)]
    stats.append(metrics([r["answers"][r["best_train"]] for r in rows],"Best on training folds"))
    stats.append(metrics([min(r["answers"],key=lambda x:x["predicted_work"]) for r in rows],"Lowest median work"))
    stats.append(metrics([Random(r["question_id"]+42).choice(r["answers"]) for r in rows],"Random (fixed)"))
    stats.append(metrics([r["answers"][0 if len(r["question"].split())<=15 else 1] for r in rows],"15-word rule"))
    stats.extend(metrics([replay(r,m,tolerance) for r in rows],m) for m in METHODS)
    return stats


def report(rows):
    lines=["# Local SQL routing | Development evaluation","",
           "One database held out per fold. Each offline prediction uses only the other ten databases for fitting. The threshold allows five percentage points below the best estimated score. All policies serve every question here. No confidence or latency gate is applied to the comparison.","",
           "Work = nominal model size in billions × (input tokens + output tokens). This is a proxy for relative computation, not a financial or energy measurement. The selector uses training-fold median work per model. Tables show realized work. Runtime measurements come from separate runs under differing conditions.",""]
    for label in ["BIRD","Controlled","Combined"]:
        group=[q for q in rows if label=="Combined" or q["source"]==label]
        stats=compare(group)
        oracle=sum(any(a["correct"] for a in q["answers"]) for q in group)
        lines.extend([f"## {label} ({len(group)} questions)","",
                      f"At least one model matched on {oracle}/{len(group)}. This is the ceiling for these saved predictions.","",
                      "| "+" | ".join(stats[0])+" |","|"+"---|"*len(stats[0])])
        lines.extend("| "+" | ".join(map(str,r.values()))+" |" for r in stats)
        lines.append("")
        print(label,[(s["Policy"],s["Matches"],s["Work / served"]) for s in stats])
    lines.extend(["## Limitations","",
                  "Controlled questions share eight patterns across databases. Cross-validation measures transfer to other databases with familiar patterns. It does not establish performance on unseen types of questions. The BIRD pilot was inspected during prompt development. Both slices are exploratory. The combined mix is arbitrary.",
                  "", "A matching row set may hide an ordering, duplicate or logical error. A query that executes can still give a wrong answer. The live score is a model estimate, not a correctness guarantee. The hindsight ceiling is not an available policy. No production savings are established."])
    (b.OUT/"evaluation.md").write_text("\n".join(lines)+"\n",encoding="utf8")
