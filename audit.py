"""Paired descriptive sensitivity analysis and snapshot integrity checks."""
import json
import csv
from collections import Counter
import numpy as np
import benchmark as b
from evaluate import replay
from router import DEFAULT, METHODS

def summary(rows):
    names=[a["model"] for a in rows[0]["answers"]]
    dbs=sorted(set(r["db_id"] for r in rows))
    assert len(dbs)==11
    assert len(rows)==143 and len(names)==5
    for r in rows:
        assert [a["model"] for a in r["answers"]]==names
        assert all(set(a["scores"])==set(METHODS) for a in r["answers"])
        for a in r["answers"]:
            if a["correct"]:
                assert b.execute(r["db_id"],r["SQL"])==b.execute(r["db_id"],a["sql"])
    print("Rechecked every match against the SQLite files.")
    lines=["# Routing decision record","",
           "The default is logistic regression with a five-point tolerance and both gates off. Each fold holds out one database. The fixed comparator is chosen in hindsight by most matches within the slice, with mean work as tie-breaker. The fold-trained comparator in [evaluation](evaluation.md) avoids that retrospective choice.",""]
    frontier=[]
    for label in ("BIRD","Controlled","Combined"):
        group=[r for r in rows if label=="Combined" or r["source"]==label]
        idx=min(range(len(names)),key=lambda j:(-sum(r["answers"][j]["correct"] for r in group),
                                                 sum(r["answers"][j]["work"] for r in group)))
        ref=[r["answers"][idx] for r in group]
        ml=[replay(r,DEFAULT) for r in group]
        delta=np.array([int(a["correct"])-int(z["correct"]) for a,z in zip(ml,ref)])
        by_db=np.array([np.mean([d for d,r in zip(delta,group) if r["db_id"]==db]) for db in dbs])
        rng=np.random.default_rng(42)
        low,high=np.percentile(rng.choice(by_db,size=(5000,len(dbs))).mean(axis=1)*100,[2.5,97.5])
        baseline=sum(a["work"] for a in ref)
        change=(sum(a["work"] for a in ml)/baseline-1)*100
        union=sum(any(a["correct"] for a in r["answers"]) for r in group)
        print(label,names[idx],int(delta.sum()),round(change,1),[round(low,2),round(high,2)])
        lines += [f"## {label}", "",
                  f"- Fixed reference **{names[idx]}** matched {sum(a['correct'] for a in ref)}/{len(group)}. Logistic routing matched {sum(a['correct'] for a in ml)}/{len(group)}.",
                  f"- The router gained {sum(delta==1)} matches and lost {sum(delta==-1)}. Accuracy changed by {delta.mean()*100:+.1f} percentage points. A descriptive database bootstrap gives a 95% interval from {low:+.1f} to {high:+.1f} points.",
                  f"- The estimated work proxy changed by {change:+.1f}%. The highest possible match count from these recorded answers is {union}.",
                  "- Model selections — "+", ".join(f"{k} ({v})" for k,v in Counter(a['model'] for a in ml).items()),""]
        for method in METHODS:
            for tol in [0,.025,.05,.1,.2,.5,1.]:
                chosen=[replay(r,method,tol) for r in group]
                frontier.append(dict(slice=label,classifier=method,tolerance=tol,requests=len(group),
                                     matches=sum(a["correct"] for a in chosen),
                                     work=sum(a["work"] for a in chosen),fixed=names[idx],fixed_work=baseline))
    lines += ["## Interpretation","",
              "The intervals resample 11 held-out database blocks 5,000 times with seed 42. They describe variability in the recorded paired differences. They do not refit classifiers or reselect the reference. Folds share training rows, and these databases are not a random production sample.",
              "", "The [tolerance sweep](sensitivity.csv) is exploratory. No setting in that file has been validated on a new workload. For a release decision, define a minimum quality requirement and measure power or billed cost on representative unseen questions first."]
    (b.OUT/"decision.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    with (b.OUT/"sensitivity.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(frontier[0]))
        w.writeheader()
        w.writerows(frontier)


if __name__=="__main__":
    summary(json.loads((b.OUT/"replay.json").read_text("utf8")))
