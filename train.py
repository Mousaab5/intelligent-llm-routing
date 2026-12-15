"""Leave one complete database out. Outcomes stay paired across all models."""
import csv
import json
import hashlib
from pathlib import Path
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.metrics import brier_score_loss
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
import benchmark as b
from workload import PREFIX, cases
from router import features, estimate, structure, METHODS, DEFAULT, FEATURES, select


def learner(method):
    if method=="Logistic":
        return make_pipeline(StandardScaler(), LogisticRegression(C=.25,max_iter=1000))
    if method=="Forest":
        return RandomForestClassifier(n_estimators=100,min_samples_leaf=4,random_state=42,n_jobs=1)
    if method=="XGBoost":
        return XGBClassifier(n_estimators=45,max_depth=3,learning_rate=.08,random_state=42,n_jobs=1)
    if method=="LightGBM":
        return LGBMClassifier(n_estimators=45,num_leaves=6,min_child_samples=8,learning_rate=.08,
                              verbosity=-1,random_state=42,n_jobs=1)
    raise ValueError(method)


def load_runs(partial=False):
    bird=b.select(b.load(),5)
    extra=cases()
    expected=bird+extra
    selected = dict(PREFIX)
    if partial:
        selected = {k:m for k,m in PREFIX.items()
                    if (b.OUT/f"controlled_{k}.jsonl").exists()
                    and len(b.read_lines(b.OUT/f"controlled_{k}.jsonl"))==len(extra)}
        assert set(selected) >= {"base3","base7","coder3"}
    names=list(selected.values())
    rows=[]
    fingerprints={}
    for key,model in selected.items():
        for name,items in [(("pilot" if key.startswith("base") else "specialist_"+key),bird),
                           ("controlled_"+key,extra)]:
            meta=json.loads((b.OUT/(name+".json")).read_text())
            prompts=[b.prompt(q,structure(q["db_id"])) for q in items]
            digest=hashlib.sha256(json.dumps(prompts).encode()).hexdigest()
            assert meta["prompts"]==digest and meta["options"]==b.OPTIONS
            assert meta["dataset"]==b.QUESTIONS_SHA
            assert meta["models"][model]==fingerprints.setdefault(model,meta["models"][model])
            part=[r for r in b.read_lines(b.OUT/(name+".jsonl")) if r["model"]==model]
            assert [r["question_id"] for r in part]==meta["ids"]==[q["question_id"] for q in items]
            assert all(r["db_id"]==q["db_id"] and r["difficulty"]==q["difficulty"] for r,q in zip(part,items))
            rows.extend(part)
    assert len(set(q["question_id"] for q in expected))==143
    return expected,names,rows,fingerprints


def train(partial=False):
    qs,names,rows,digests=load_runs(partial)
    x=np.array([features(q) for q in qs])
    groups=np.array([q["db_id"] for q in qs])
    n,k=len(qs),len(names)
    def matrix(fn):
        return np.array([fn(r) for r in rows]).reshape(k,n).T
    y=matrix(lambda r:int(r["correct"]))
    seconds=matrix(lambda r:r["seconds"])
    work=matrix(lambda r:float(estimate(r["model"])*(r["input_tokens"]+r["output_tokens"]))
                if r["input_tokens"] is not None else np.nan)
    observed=work.copy()
    scores={m:np.zeros((n,k)) for m in METHODS}
    expected=np.zeros((n,k))
    latency=np.zeros((n,k))
    best=np.zeros(n,dtype=int)
    for tr,te in LeaveOneGroupOut().split(x,groups=groups):
        assert not set(groups[tr]) & set(groups[te])
        expected[te]=np.nanmedian(observed[tr],axis=0)
        work[te]=np.where(np.isnan(observed[te]), expected[te], observed[te])
        latency[te]=np.median(seconds[tr],axis=0)
        best[te]=int(np.argmax(y[tr].sum(axis=0)))
        for method in METHODS:
            for j in range(k):
                target=y[tr,j]
                if len(np.unique(target))==1:
                    scores[method][te,j]=target[0]
                else:
                    fitted=learner(method).fit(x[tr],target)
                    scores[method][te,j]=fitted.predict_proba(x[te])[:,1]
    results=[]
    for i,q in enumerate(qs):
        answers=[]
        for j,m in enumerate(names):
            r=rows[j*n+i]
            answers.append(dict(model=m,sql=r["sql"],correct=r["correct"],error=r.get("error"),
                        seconds=r["seconds"],work=float(work[i,j]),predicted_work=expected[i,j],
                        estimated_seconds=latency[i,j],input_tokens=r["input_tokens"],output_tokens=r["output_tokens"],
                        scores={method:float(scores[method][i,j]) for method in METHODS}))
        results.append(dict(**q,source="BIRD" if i<55 else "Controlled",best_train=int(best[i]),answers=answers))
    (b.OUT/"replay.json").write_text(json.dumps(results,ensure_ascii=False),encoding="utf8")
    with (b.OUT/"predictions.csv").open("w",encoding="utf-8-sig",newline="") as f:
        fields="question_id db_id source question difficulty model correct error seconds input_tokens output_tokens work predicted_work estimated_seconds".split()
        writer=csv.DictWriter(f,fieldnames=fields+list(METHODS)+["sql","reference"])
        writer.writeheader()
        for q in results:
            for a in q["answers"]:
                merged={**q,**a}
                writer.writerow({**{f:merged[f] for f in fields},**a["scores"],"sql":a["sql"],"reference":q["SQL"]})
    live={m:[learner(m).fit(x,y[:,j]) for j in range(k)] for m in METHODS}
    fitted=live[DEFAULT]
    bundle=dict(names=names,models=live,digests=digests,cost=np.nanmedian(observed,axis=0).tolist(),
                latency=np.median(seconds,axis=0).tolist(),dbs=sorted(set(groups.tolist())))
    joblib.dump(bundle,b.OUT/"router.joblib")
    coeff={m:dict(zip(FEATURES,c[-1].coef_[0])) for m,c in zip(names,fitted)}
    (b.OUT/"coefficients.json").write_text(json.dumps(coeff,indent=2))
    metrics={m:float(brier_score_loss(y.ravel(),p.ravel())) for m,p in scores.items()}
    (b.OUT/"brier.json").write_text(json.dumps(metrics,indent=2))
    print("Paired outcomes",len(rows),"databases",len(bundle["dbs"]),"Brier",metrics)
    from evaluate import report
    report(results)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--partial",action="store_true",help="Use completed arms while downloads run")
    train(parser.parse_args().partial)
