# Completion command record

PowerShell 7 invocations in order. The environment starts each shell in burstgpt-capacity-planning. The project directory change is included. The log writer expands saved source bodies and restores earlier variants. Session polling adds no shell commands. This file is a history. Use README.md for reruns.

## Command 1

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-ChildItem -Name
Get-Content results/retry.log -Tail 8
Get-ChildItem results | Select-Object Name,Length
Get-ChildItem "$HOME/.ollama/models/manifests/registry.ollama.ai/library" -Recurse -File | ForEach-Object FullName
.\.venv\Scripts\python.exe -m pip list
py -3.11 -m pip list | Select-String "streamlit|pandas|learn|uvicorn|fastapi|lightgbm|xgboost|plotly|scipy|shap|optuna|mlflow"
Get-Content benchmark.py
~~~~~

## Command 2

~~~~~powershell
Set-Location ../intelligent-llm-routing
ollama list
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.SystemInformation]::PowerStatus | Format-List
Get-ChildItem .. -Directory | Select-Object -ExpandProperty Name
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check --retries 2 streamlit fastapi uvicorn scikit-learn pandas plotly xgboost lightgbm httpx > results/install.log 2>&1
Get-Content results/install.log -Tail 4
~~~~~

## Command 3

~~~~~powershell
Get-ChildItem .. -Directory | Select-Object -ExpandProperty Name
Get-ChildItem .venv/Lib/site-packages -Directory | Where-Object Name -Match 'streamlit|sklearn|numpy|fastapi|uvicorn|pandas|plotly|xgboost'
Get-Content ../intelligent-llm-routing/.venv/pyvenv.cfg
Get-Content ../intelligent-llm-routing/results/install.log -Tail 4
~~~~~

## Command 4

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/install.log -Tail 8
Get-Content results/retry.log -Tail 5
Get-ChildItem "$HOME/AppData/Local/Programs/Python/Python311/Lib/site-packages" -Directory | Where-Object Name -Match 'streamlit|sklearn|numpy|fastapi|uvicorn|pandas|plotly|xgboost|scipy'
Get-ChildItem "$HOME/.ollama/models/manifests/registry.ollama.ai/library" -Recurse -File | ForEach-Object FullName
Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.SystemInformation]::PowerStatus | Format-List
~~~~~

## Command 5

~~~~~powershell
Set-Location ../intelligent-llm-routing
& "$HOME/AppData/Local/Programs/Python/Python311/python.exe" -c "import importlib.metadata as m;print([(d.name,d.version) for d in m.distributions() if d.name.lower() in 'streamlit fastapi uvicorn plotly scikit-learn pydantic lightgbm xgboost starlette numpy pandas httpx'.split()])"
Get-Content prepare.py -First 26
Get-Content results/pilot.json -First 16
~~~~~

## Command 6

~~~~~powershell
Set-Location ../intelligent-llm-routing
ollama list
@'
import urllib.request as u,json
for model in ["qwen2.5-coder","sqlcoder"]:
    root="https://registry.ollama.ai/v2/library/"+model
    try:
        m=json.load(u.urlopen(root+"/manifests/7b",timeout=20))
        layer=m["layers"][0]
        print(layer)
        f=u.urlopen(u.Request(root+"/blobs/"+layer["digest"],headers={"Range":"bytes=0-1048575"}),timeout=20)
        print(f.status,f.headers.get("Content-Range"),f.read(4))
    except Exception as e:print(type(e),str(e)[:70])
'@ | .\.venv\Scripts\python.exe -
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check --no-deps --timeout 50 lightgbm==4.6.0
~~~~~

## Command 7

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
"""Resume official weight downloads in verified ranges, then ask Ollama for the remaining layers."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import http.client
import json
import subprocess
import time
import urllib.request as u
from pathlib import Path
import benchmark as b
from prepare import sha

CACHE = b.DATA / "weight_cache"
CACHE.mkdir(exist_ok=True)
CHUNK = 4 * 1024**2


def install(name):
    if name+":7b" in [x["name"] for x in b.api("tags")["models"]]:
        return
    root = "https://registry.ollama.ai/v2/library/" + name
    layer = json.load(u.urlopen(root+"/manifests/7b",timeout=60))["layers"][0]
    digest, size = layer["digest"], layer["size"]
    assert digest.startswith("sha256:") and len(digest)==71 and digest[7:].isalnum()
    url = root+"/blobs/"+digest
    file = CACHE/digest[7:]
    state = file.with_suffix(".ranges")
    done = set(map(int,state.read_text().split())) if state.exists() and file.exists() else set()
    if not file.exists():
        with file.open("wb") as out:
            out.truncate(size)

    def part(i):
        start = i*CHUNK
        end = min(size,start+CHUNK)-1
        req = u.Request(url,headers={"Range":f"bytes={start}-{end}"})
        for attempt in range(12):
            try:
                with u.urlopen(req,timeout=60) as r:
                    if r.headers.get("Content-Range") != f"bytes {start}-{end}/{size}":
                        raise ValueError("Range mismatch")
                    body = r.read(CHUNK+1)
                    if len(body)!=end-start+1:
                        raise ValueError("Short response")
                with file.open("r+b") as out:
                    out.seek(start)
                    out.write(body)
                return i
            except Exception as e:
                if attempt in (1,5,11):
                    print(name,i,type(e).__name__,attempt+1,flush=True)
                if attempt==11:
                    raise RuntimeError("Resume after checking connectivity") from None
                time.sleep(min(30,2**attempt))

    total = (size+CHUNK-1)//CHUNK
    with ThreadPoolExecutor(6) as pool, state.open("a") as f:
        jobs=[pool.submit(part,i) for i in range(total) if i not in done]
        for future in as_completed(jobs):
            i=future.result()
            done.add(i)
            print(i,file=f,flush=True)
            if len(done)%50==0:
                print(name,len(done),total,flush=True)
    if sha(file)!=digest[7:]:
        state.write_text("")
        raise ValueError("SHA-256 mismatch, reset range list")
    print("Verified",name,digest,flush=True)
    con=http.client.HTTPConnection("127.0.0.1",11434,timeout=600)
    with file.open("rb") as f:
        con.request("POST","/api/blobs/"+digest,f,{"Content-Length":str(size)})
        response=con.getresponse()
        if response.status not in (200,201):
            raise ValueError(response.status)
    con.close()
    subprocess.run(["ollama","pull",name+":7b"],check=True,stderr=subprocess.DEVNULL)
    print("Installed",name,flush=True)


if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        jobs=[pool.submit(install,n) for n in ("qwen2.5-coder","sqlcoder")]
        for job in as_completed(jobs):
            job.result()
'@ | Set-Content -Encoding utf8 -LiteralPath fetch_weights.py
& "$HOME/AppData/Local/Programs/Python/Python311/python.exe" -m venv --system-site-packages .venv
.\.venv\Scripts\python.exe -u fetch_weights.py *> results/download.log
Get-Content results/download.log -Tail 8
~~~~~

## Command 8

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
@'
import benchmark as b
for p in b.DATA.glob("*.sqlite"):
    print(p.stem)
    print(", ".join(l.split("(")[0] for l in b.schema(p.stem).splitlines() if not l.startswith(" ")))
import sklearn,fastapi,xgboost,lightgbm,streamlit,httpx,plotly
print('imports passed')
'@ | .\.venv\Scripts\python.exe -B -
~~~~~

## Command 9

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
@'
import benchmark as b
for db,t in zip(sorted(x.stem for x in b.DATA.glob("*.sqlite")),["schools","cards","users","customers","Player","loan","drivers","income","superhero","Patient","atom"]):
 print(db,next(l for l in b.schema(db).splitlines() if l.startswith(t+"("))[:460])
'@ | .\.venv\Scripts\python.exe -B -
~~~~~

## Command 10

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
"""Controlled workload. Questions and references are templates, outcomes are real executions."""
import hashlib
import json
import time
import subprocess
import sys
import benchmark as b
from compare import check_run
from specialists import TARGETS

# Table, categorical dimension, comparable value. All names come from public schemas.
SPECS = {
    "california_schools": ("schools", "County", "OpenDate"),
    "card_games": ("cards", "borderColor", "convertedManaCost"),
    "codebase_community": ("users", "Location", "Reputation"),
    "debit_card_specializing": ("customers", "Segment", "CustomerID"),
    "european_football_2": ("Player", "height", "weight"),
    "financial": ("loan", "status", "amount"),
    "formula_1": ("drivers", "nationality", "dob"),
    "student_club": ("income", "source", "amount"),
    "superhero": ("superhero", "gender_id", "height_cm"),
    "thrombosis_prediction": ("Patient", "SEX", "Birthday"),
    "toxicology": ("atom", "element", "atom_id"),
}
PREFIX = {"base3": b.MODELS[0], "base7": b.MODELS[1], **TARGETS}


def cases():
    rows = []
    for db, (t, d, v) in SPECS.items():
        tasks = [
            (f"How many rows are in {t}?", f"SELECT COUNT(*) FROM {t}"),
            (f"List the distinct {d} values in {t}, excluding nulls.", f"SELECT DISTINCT {d} FROM {t} WHERE {d} IS NOT NULL"),
            (f"What is the maximum {v} in {t}?", f"SELECT MAX({v}) FROM {t}"),
            (f"How many records in {t} have a missing {d}?", f"SELECT COUNT(*) FROM {t} WHERE {d} IS NULL"),
            (f"Show {d} and the record count for each {d} in {t}, including the null group.", f"SELECT {d}, COUNT(*) FROM {t} GROUP BY {d}"),
            (f"In {t}, which non-null {d} occurs most often? Give only its value. Break ties by ascending {d}.", f"SELECT {d} FROM {t} WHERE {d} IS NOT NULL GROUP BY {d} ORDER BY COUNT(*) DESC, {d} ASC LIMIT 1"),
            (f"Which non-null {d} values appear at least five times in {t}? Return only {d}.", f"SELECT {d} FROM {t} WHERE {d} IS NOT NULL GROUP BY {d} HAVING COUNT(*) >= 5"),
            (f"For each non-null {d} in {t} with at least two distinct {v} values, return {d} and the minimum {v}.", f"SELECT {d}, MIN({v}) FROM {t} WHERE {d} IS NOT NULL GROUP BY {d} HAVING COUNT(DISTINCT {v}) >= 2"),
        ]
        for i,(question, sql) in enumerate(tasks):
            rows.append(dict(question_id=1000+len(rows), db_id=db, question=question,
                             SQL=sql, evidence="", difficulty="direct" if i<4 else "grouped"))
    return rows


if __name__=="__main__":
    data=b.load()
    meta,_,_=check_run("pilot",b.prompt,{q["question_id"]:q for q in data})
    sample=b.select(data,5)
    assert meta["ids"]==[q["question_id"] for q in sample] and meta["options"]==b.OPTIONS
    extra=cases()
    for q in extra:
        if not b.execute(q["db_id"],q["SQL"]):
            raise ValueError(q)
    (b.OUT/"controlled.jsonl").write_text("".join(json.dumps(q)+"\n" for q in extra),encoding="utf8")
    print("Verified 88 nonempty references and original V1 prompts",flush=True)
    done=set()
    while len(done)<len(PREFIX):
        installed={x["name"] for x in b.api("tags")["models"]}
        for key,model in PREFIX.items():
            if key in done or model not in installed:
                continue
            if key in ("coder7","sql7"):
                b.run(sample,"specialist_"+key,model_names=(model,))
            b.run(extra,"controlled_"+key,model_names=(model,))
            done.add(key)
            print("Completed",model,flush=True)
        if len(done)<len(PREFIX):
            if "--wait" not in sys.argv:
                break
            time.sleep(15)
    if len(done)==len(PREFIX):
        subprocess.run([sys.executable,"specialists.py"],check=True)
'@ | Set-Content -Encoding utf8 -LiteralPath workload.py
.\.venv\Scripts\python.exe -u workload.py --wait *> results/workload.log
Get-Content results/workload.log -Tail 6
~~~~~

## Command 11

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
.\.venv\Scripts\python.exe -c "import workload as w;print([(r['question_id'],r['db_id']) for r in w.cases() if not w.b.execute(r['db_id'],r['SQL'])])"
~~~~~

## Command 12

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
"""Controlled workload. Questions and references are templates, outcomes are real executions."""
import hashlib
import json
import time
import subprocess
import sys
import benchmark as b
from compare import check_run
from specialists import TARGETS

# Table, categorical dimension, comparable value. All names come from public schemas.
SPECS = {
    "california_schools": ("schools", "County", "OpenDate"),
    "card_games": ("cards", "borderColor", "convertedManaCost"),
    "codebase_community": ("users", "Location", "Reputation"),
    "debit_card_specializing": ("customers", "Segment", "CustomerID"),
    "european_football_2": ("Player", "height", "weight"),
    "financial": ("loan", "status", "amount"),
    "formula_1": ("drivers", "nationality", "dob"),
    "student_club": ("income", "source", "amount"),
    "superhero": ("superhero", "gender_id", "height_cm"),
    "thrombosis_prediction": ("Patient", "SEX", "Birthday"),
    "toxicology": ("atom", "element", "atom_id"),
}
PREFIX = {"base3": b.MODELS[0], "base7": b.MODELS[1], **TARGETS}


def cases():
    rows = []
    for db, (t, d, v) in SPECS.items():
        tasks = [
            (f"How many rows are in {t}?", f"SELECT COUNT(*) FROM {t}"),
            (f"List the distinct {d} values in {t}, excluding nulls.", f"SELECT DISTINCT {d} FROM {t} WHERE {d} IS NOT NULL"),
            (f"What is the maximum {v} in {t}?", f"SELECT MAX({v}) FROM {t}"),
            (f"How many records in {t} have a missing {d}?", f"SELECT COUNT(*) FROM {t} WHERE {d} IS NULL"),
            (f"Show {d} and the record count for each {d} in {t}, including the null group.", f"SELECT {d}, COUNT(*) FROM {t} GROUP BY {d}"),
            (f"In {t}, which non-null {d} occurs most often? Give only its value. Break ties by ascending {d}.", f"SELECT {d} FROM {t} WHERE {d} IS NOT NULL GROUP BY {d} ORDER BY COUNT(*) DESC, {d} ASC LIMIT 1"),
            (f"Which non-null {d} values appear at least five times in {t}? Return only {d}.", f"SELECT {d} FROM {t} WHERE {d} IS NOT NULL GROUP BY {d} HAVING COUNT(*) >= 5"),
            (f"For each non-null {d} in {t} with at least two records, return {d} and the minimum {v}.", f"SELECT {d}, MIN({v}) FROM {t} WHERE {d} IS NOT NULL GROUP BY {d} HAVING COUNT(*) >= 2"),
        ]
        for i,(question, sql) in enumerate(tasks):
            rows.append(dict(question_id=1000+len(rows), db_id=db, question=question,
                             SQL=sql, evidence="", difficulty="direct" if i<4 else "grouped"))
    return rows


if __name__=="__main__":
    data=b.load()
    meta,_,_=check_run("pilot",b.prompt,{q["question_id"]:q for q in data})
    sample=b.select(data,5)
    assert meta["ids"]==[q["question_id"] for q in sample] and meta["options"]==b.OPTIONS
    extra=cases()
    for q in extra:
        if not b.execute(q["db_id"],q["SQL"]):
            raise ValueError(q)
    (b.OUT/"controlled.jsonl").write_text("".join(json.dumps(q)+"\n" for q in extra),encoding="utf8")
    print("Verified 88 nonempty references and original V1 prompts",flush=True)
    done=set()
    while len(done)<len(PREFIX):
        installed={x["name"] for x in b.api("tags")["models"]}
        for key,model in PREFIX.items():
            if key in done or model not in installed:
                continue
            if key in ("coder7","sql7"):
                b.run(sample,"specialist_"+key,model_names=(model,))
            b.run(extra,"controlled_"+key,model_names=(model,))
            done.add(key)
            print("Completed",model,flush=True)
        if len(done)<len(PREFIX):
            if "--wait" not in sys.argv:
                break
            time.sleep(15)
    if len(done)==len(PREFIX):
        subprocess.run([sys.executable,"specialists.py"],check=True)
'@ | Set-Content -Encoding utf8 -LiteralPath workload.py
.\.venv\Scripts\python.exe -u workload.py --wait *> results/workload_run.log
Get-Content results/workload_run.log -Tail 6
~~~~~

## Command 13

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 14

~~~~~powershell
Set-Location ../intelligent-llm-routing
.\.venv\Scripts\python.exe -B -c "import benchmark as b;print([(p.name,len(rs:=b.read_lines(p)),sum(r['correct'] for r in rs)) for p in b.OUT.glob('controlled_*.jsonl')])"
Get-Content results/download.log -Tail 4
Get-Content results/controlled_base3.jsonl -First 1
~~~~~

## Command 15

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 16

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
"""Only pre-generation information enters the router."""
from functools import lru_cache
import re
import numpy as np
import benchmark as b

FEATURES = ("words","characters","evidence_words","schema_characters","tables","joins_available",
            "literal_numbers","mentions","count","extreme","group","distinct","filter","ratio",
            "temporal","ordering","negation","logical","comparative")
PATTERNS = [r"count|how many|number of", r"highest|lowest|minimum|maximum|largest|smallest",
            r"each|group|per|every", r"unique|distinct", r"where|with|whose|having|at least",
            r"percentage|share|ratio|percent|rate|average",r"year|date|month|before|after|during",
            r"order|ascending|descending|top|first|last|most|latest",r"not|without|missing|null|never",
            r"and|or|both",r"above|below|greater|more|less|than|over|under"]
METHODS = ("Logistic","Forest","XGBoost","LightGBM")
DEFAULT = "Logistic"


@lru_cache(maxsize=16)
def structure(db):
    return b.schema(db)


def features(q):
    text=q["question"].lower()
    s=structure(q["db_id"])
    mentions=set(re.findall(r"\w+",text)) & set(re.findall(r"\w+",s.lower()))
    return [len(text.split()),len(text),len((q.get("evidence") or "").split()),len(s),
            sum(not x.startswith(" ") for x in s.splitlines()),s.count(" -> "),
            len(re.findall(r"\d+",text)),len(mentions)] + [
            len(re.findall(r"\b(?:"+p+r")\b",text)) for p in PATTERNS]


def estimate(model):
    # Nominal class in billions of parameters. Not a measured FLOP count.
    return 3 if model.endswith(":3b") else 7


def select(scores, work, latency, tolerance=.05, floor=0., limit=0.):
    allowed=[i for i,p in enumerate(scores) if p>=floor and (not limit or latency[i]<=limit)]
    if not allowed:
        return None
    cutoff=max(scores[i] for i in allowed)-tolerance
    return min((i for i in allowed if scores[i]>=cutoff),
               key=lambda i:(work[i],-scores[i],latency[i],i))


def decision(bundle, q, tolerance=.05, floor=.5, limit=0.):
    x=np.array([features(q)])
    scores=[float(clf.predict_proba(x)[0,1]) for clf in bundle["models"]]
    cost=bundle["cost"]
    speed=bundle["latency"]
    i=select(scores,cost,speed,tolerance,floor,limit)
    return dict(model=bundle["names"][i] if i is not None else None,
                reason="No model cleared both gates. Send for review." if i is None else
                "Lowest median work within tolerance of the best eligible score.",
                candidates=[dict(model=m,score=p,work=w,seconds=s) for m,p,w,s in
                            zip(bundle["names"],scores,cost,speed)])
'@ | Set-Content -Encoding utf8 -LiteralPath router.py
@'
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


def load_runs():
    bird=b.select(b.load(),5)
    extra=cases()
    expected=bird+extra
    names=list(PREFIX.values())
    rows=[]
    fingerprints={}
    for key,model in PREFIX.items():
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


def train():
    qs,names,rows,digests=load_runs()
    x=np.array([features(q) for q in qs])
    groups=np.array([q["db_id"] for q in qs])
    n,k=len(qs),len(names)
    def matrix(fn):
        return np.array([fn(r) for r in rows]).reshape(k,n).T
    y=matrix(lambda r:int(r["correct"]))
    seconds=matrix(lambda r:r["seconds"])
    work=matrix(lambda r:estimate(r["model"])*(r["input_tokens"]+r["output_tokens"]))
    scores={m:np.zeros((n,k)) for m in METHODS}
    expected=np.zeros((n,k))
    latency=np.zeros((n,k))
    best=np.zeros(n,dtype=int)
    for tr,te in LeaveOneGroupOut().split(x,groups=groups):
        assert not set(groups[tr]) & set(groups[te])
        expected[te]=np.median(work[tr],axis=0)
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
                        seconds=r["seconds"],work=int(work[i,j]),predicted_work=expected[i,j],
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
    fitted=[learner(DEFAULT).fit(x,y[:,j]) for j in range(k)]
    bundle=dict(names=names,models=fitted,digests=digests,cost=np.median(work,axis=0).tolist(),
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
    train()
'@ | Set-Content -Encoding utf8 -LiteralPath train.py
@'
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
'@ | Set-Content -Encoding utf8 -LiteralPath evaluate.py
@'
"""Loopback-only routing API. Only known local benchmark DBs can be selected."""
from contextlib import asynccontextmanager
from threading import Lock
import json
import sqlite3
import time
import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
import benchmark as b
from router import decision, structure

lock=Lock()


@asynccontextmanager
async def lifespan(app):
    app.state.bundle=joblib.load(b.OUT/"router.joblib")
    yield


app=FastAPI(title="SQL routing lab",lifespan=lifespan)


class Request(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid",allow_inf_nan=False)
    db_id:str=Field(min_length=1,max_length=64)
    question:str=Field(min_length=3,max_length=800)
    evidence:str=Field(default="",max_length=300)
    tolerance:float=Field(default=.05,ge=0,le=1)
    floor:float=Field(default=.5,ge=0,le=1)
    limit:float=Field(default=0,ge=0,le=300)


@app.get("/health")
def health():
    return dict(status="ready",databases=app.state.bundle["dbs"],models=app.state.bundle["names"])


@app.post("/route")
def route(request:Request):
    bundle=app.state.bundle
    if request.db_id not in bundle["dbs"]:
        raise HTTPException(422,"Choose an indexed database")
    return decision(bundle,request.model_dump(),request.tolerance,request.floor,request.limit)


@app.post("/generate")
def generate(request:Request):
    result=route(request)
    model=result["model"]
    if not model:
        return result
    if not lock.acquire(blocking=False):
        raise HTTPException(429,"Local model busy. Try again shortly.")
    try:
        versions={x["name"]:x["digest"] for x in b.api("tags")["models"]}
        if versions.get(model)!=app.state.bundle["digests"][model]:
            raise HTTPException(409,"The selected model is unavailable or its digest changed.")
        out=b.generate(model,b.prompt(request.model_dump(),structure(request.db_id)))
        result.update(out)
        # No SQL execution from free text. Interactive mode returns a draft for review.
        return result
    except (OSError,RuntimeError,KeyError,ValueError) as err:
        raise HTTPException(503,"Local Ollama could not generate the draft. Check its status.") from err
    finally:
        lock.release()
'@ | Set-Content -Encoding utf8 -LiteralPath api.py
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 17

~~~~~powershell
Set-Location ../intelligent-llm-routing
.\.venv\Scripts\python.exe -B -c "import train,api,router; print('ready',len(router.FEATURES));print(train.PREFIX)"
Get-Content results/download.log -Tail 6
Get-Date
~~~~~

## Command 18

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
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
    work=matrix(lambda r:estimate(r["model"])*(r["input_tokens"]+r["output_tokens"]))
    scores={m:np.zeros((n,k)) for m in METHODS}
    expected=np.zeros((n,k))
    latency=np.zeros((n,k))
    best=np.zeros(n,dtype=int)
    for tr,te in LeaveOneGroupOut().split(x,groups=groups):
        assert not set(groups[tr]) & set(groups[te])
        expected[te]=np.median(work[tr],axis=0)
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
                        seconds=r["seconds"],work=int(work[i,j]),predicted_work=expected[i,j],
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
    fitted=[learner(DEFAULT).fit(x,y[:,j]) for j in range(k)]
    bundle=dict(names=names,models=fitted,digests=digests,cost=np.median(work,axis=0).tolist(),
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
    train()
'@ | Set-Content -Encoding utf8 -LiteralPath train.py
.\.venv\Scripts\python.exe train.py --partial *> results/provisional.log
Get-Content results/provisional.log -Tail 8
~~~~~

## Command 19

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
Get-Content train.py -Tail 7
~~~~~

## Command 20

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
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
    work=matrix(lambda r:estimate(r["model"])*(r["input_tokens"]+r["output_tokens"]))
    scores={m:np.zeros((n,k)) for m in METHODS}
    expected=np.zeros((n,k))
    latency=np.zeros((n,k))
    best=np.zeros(n,dtype=int)
    for tr,te in LeaveOneGroupOut().split(x,groups=groups):
        assert not set(groups[tr]) & set(groups[te])
        expected[te]=np.median(work[tr],axis=0)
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
                        seconds=r["seconds"],work=int(work[i,j]),predicted_work=expected[i,j],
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
    fitted=[learner(DEFAULT).fit(x,y[:,j]) for j in range(k)]
    bundle=dict(names=names,models=fitted,digests=digests,cost=np.median(work,axis=0).tolist(),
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
'@ | Set-Content -Encoding utf8 -LiteralPath train.py
.\.venv\Scripts\python.exe train.py --partial *> results/provisional_fixed.log
Get-Content results/provisional_fixed.log -Tail 6
~~~~~

## Command 21

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 22

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
"""Streamlit front end. Offline replay works even when the local API is stopped."""
import json
import os
from collections import Counter
from statistics import mean
import httpx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from evaluate import compare, replay, metrics
from router import METHODS, DEFAULT
import benchmark as b

st.set_page_config(page_title="Switchboard | SQL routing",page_icon="↗",layout="wide")
st.markdown("""<style>
.block-container{padding-top:2.6rem;max-width:1450px}
[data-testid=stMetric]{border:1px solid #dce7eb;border-radius:14px;padding:14px 18px;background:#fff}
[data-testid=stMetricValue]{color:#123646;font-weight:650}
h1,h2,h3{letter-spacing:-.035em;color:#113647}
.top{font-size:12px;font-weight:750;color:#08786a;letter-spacing:.16em}
.banner{padding:20px 24px;border-radius:14px;background:#0e3546;color:white;font-size:16px;margin-bottom:16px}
.banner strong{color:#78e5c8}
</style>""",unsafe_allow_html=True)
url=os.getenv("ROUTER_API","http://127.0.0.1:8765")
path=b.OUT/"replay.json"
if not path.exists():
    st.error("Run train.py to build the evaluation first.")
    st.stop()
data=json.loads(path.read_text("utf8"))
names=[a["model"] for a in data[0]["answers"]]
dbs=sorted(set(q["db_id"] for q in data))
st.markdown('<div class="top">SWITCHBOARD &nbsp; / &nbsp; LOCAL SQL LAB</div>',unsafe_allow_html=True)
st.title("Which model should handle this question?")
st.caption(f"{len(names)} local models  ·  {len(dbs)} databases  ·  {len(data)} questions  ·  V1 prompt  ·  held-out database evaluation")
with st.sidebar:
    st.header("Policy controls")
    source=st.radio("Workload",["Combined","BIRD","Controlled"],help="55 BIRD pilot questions plus 88 template-written database tasks.")
    method=st.selectbox("Replay classifier",METHODS)
    tol=st.slider("Score tolerance (points)",0,100,5,5,help="Among models this close to the highest eligible score, choose the one with the lowest typical work.")/100
    floor=st.slider("Minimum score (%)",0,100,0,5)/100
    limit=st.slider("Median time limit (s)",0.,10.,0.,.1,help="Zero removes the gate. A historical median cannot guarantee a response time.")
    st.caption("Below the gates, the router sends the request for review. Review cost is unknown.")
    st.divider()
    st.markdown("**How to read work**")
    st.caption("Nominal billions of parameters × input and output tokens. This rough proxy ignores hardware and caching. It does not measure money or electricity.")
    if st.button("Reload results"):
        st.rerun()

group=[q for q in data if source=="Combined" or q["source"]==source]
choices=[replay(q,method,tol,floor,limit) for q in group]
served=[a for a in choices if a is not None]
stats=compare(group,tol)
base=max(stats[:len(names)],key=lambda s:(s["Matches"],-s["Work / served"]))
oracle=sum(any(a["correct"] for a in q["answers"]) for q in group)
tabs=st.tabs(["Policy replay","Model comparison","Inspect SQL","Live router","Method"])
with tabs[0]:
    n=len(group)
    won=sum(a["correct"] for a in served)
    acc=f"{won/len(served):.1%}" if served else "—"
    cols=st.columns(4)
    for c,label,value in zip(cols,["Matches / all","Served accuracy","Sent for review","Work / served"],
                              [f"{won} / {n}",acc,n-len(served),f"{mean(a['work'] for a in served):,.0f}" if served else "—"]):
        c.metric(label,value)
    if len(served)==n:
        change=100*(mean(a["work"] for a in served)/base["Work / served"]-1)
        text=f"Compared with <strong>{base['Policy']}</strong>, the best single model on this slice, the router delivered <strong>{won-base['Matches']:+d} matches</strong> and <strong>{change:+.1f}% work</strong>."
    else:
        text=f"The router covered <strong>{len(served)/n:.1%}</strong> of requests. Review outcomes and costs are unknown. Compare full coverage by setting both gates to zero."
    st.markdown('<div class="banner">'+text+'</div>',unsafe_allow_html=True)
    left,right=st.columns([1.6,1])
    with left:
        st.subheader("Quality vs. computational work")
        fig=go.Figure()
        for section,color,label in [(stats[:len(names)],"#0c8274","Single model"),(stats[-4:],"#e4783e","ML policy")]:
            fig.add_trace(go.Scatter(x=[a["Work / served"] for a in section],y=[a["Accuracy %"] for a in section],
                mode="markers",text=[a["Policy"] for a in section],name=label,marker=dict(color=color,size=14,line=dict(width=1,color="white")),
                hovertemplate="%{text}<br>%{y:.1f}% matched<br>%{x:,.0f} work<extra></extra>"))
        if len(served)==n:
            fig.add_trace(go.Scatter(x=[mean(a["work"] for a in served)],y=[won/n*100],mode="markers",name=method,
                         marker=dict(symbol="star",size=20,color="#153952")))
        fig.update_layout(height=330,margin=dict(t=10,b=10,l=0,r=10),legend=dict(orientation="h",y=-.28),
                          xaxis_title="Mean work per question  ·  lower is better",yaxis_title="Matches (%)")
        st.plotly_chart(fig,width="stretch")
        st.caption("Full coverage at the selected tolerance. Gates apply to the cards and route mix only. Hover to inspect a point.")
    with right:
        st.subheader("Route mix")
        counts=Counter(a["model"] if a else "Review" for a in choices)
        for name in names+["Review"]:
            st.progress(counts[name]/n,text=f"{name}  ·  {counts[name]} questions")
        st.caption(f"With perfect hindsight, at most {oracle}/{n} could be matched by these models.")
    st.info("BIRD and controlled tasks differ sharply. Check each workload separately before interpreting the combined score.")
with tabs[1]:
    st.subheader("All policies at full coverage")
    st.caption("The table uses your workload and tolerance. Confidence and latency gates are disabled for equal coverage.")
    st.dataframe(pd.DataFrame(stats),hide_index=True,width="stretch")
    st.subheader("Where each model struggles")
    breakdown=[]
    for j,m in enumerate(names):
        a=[q["answers"][j] for q in group]
        breakdown.append({"Model":m,"Matched":sum(r["correct"] for r in a),"SQL failed":sum(bool(r["error"]) for r in a),
                          "Ran but wrong":sum(not r["error"] and not r["correct"] for r in a),
                          "Missing table / column":sum((r["error"] or "").startswith(("no such column","no such table")) for r in a)})
    st.dataframe(pd.DataFrame(breakdown),hide_index=True,width="stretch")
    st.download_button("Download all paired predictions",(b.OUT/"predictions.csv").read_bytes(),"predictions.csv","text/csv")
with tabs[2]:
    db=st.selectbox("Filter database",["All"]+dbs)
    filtered=[q for q in group if db=="All" or q["db_id"]==db]
    q=st.selectbox("Question",filtered,format_func=lambda r:f"#{r['question_id']} · {r['question']}")
    st.write(q["question"])
    st.caption(f"{q['source']} / {q['db_id']} / {q['difficulty']}")
    chosen=replay(q,method,tol,floor,limit)
    st.write("**Policy decision**",chosen["model"] if chosen else "Review")
    a=st.selectbox("Inspect prediction",q["answers"],format_func=lambda x:f"{x['model']} · {x['scores'][method]:.1%} estimated · "+("match" if x["correct"] else "error" if x["error"] else "mismatch"))
    left,right=st.columns(2)
    left.markdown("**Reference**")
    left.code(q["SQL"],language="sql",wrap_lines=True)
    right.markdown("**Model output**")
    right.code(a["sql"],language="sql",wrap_lines=True)
    if a["error"]:
        st.warning(a["error"])
    st.caption(f"{a['seconds']:.2f} s · {a['input_tokens']} input tokens · {a['output_tokens']} output tokens")
with tabs[3]:
    st.subheader("Try a new question")
    st.caption("Live requests use the full-data logistic model with the sidebar gates and tolerance. Replay classifier and workload filters do not affect live requests.")
    database=st.selectbox("Database",dbs,index=dbs.index("financial"))
    question=st.text_area("Request","How many rows are in loan?",max_chars=800)
    evidence=st.text_input("Optional context",max_chars=300)
    with st.expander("Database schema"):
        st.code(b.schema(database),wrap_lines=True)
    route,generate=st.columns(2)
    preview=route.button("Preview decision",type="primary",width="stretch")
    draft=generate.button("Route and draft SQL locally",width="stretch")
    if preview or draft:
        try:
            r=httpx.post(url+("/generate" if draft else "/route"),timeout=260,
                json=dict(db_id=database,question=question,evidence=evidence,tolerance=tol,floor=floor,limit=limit))
            if r.is_success:
                result=r.json()
                st.write("**Recommendation**",result["model"] or "Review")
                st.caption(result["reason"])
                st.dataframe(pd.DataFrame(result["candidates"]),hide_index=True,width="stretch")
                if "sql" in result:
                    st.code(result["sql"],language="sql",wrap_lines=True)
                    st.caption(f"Draft only · {result['seconds']:.2f} s · SQL has not been executed.")
            else:
                st.warning(str(r.json().get("detail")))
        except httpx.HTTPError:
            st.error("Cannot reach FastAPI. Start the API from the project directory.")
with tabs[4]:
    st.subheader("What this pilot can establish")
    st.markdown("""**55 BIRD questions** span 11 databases. The 88 controlled questions use eight templates repeated across the same databases. Their SQL references were written in advance. The measured outcomes come from local Ollama runs.

**Validation** leaves one whole database out at a time. Each model gets its own success predictor using only question and schema features. Shared templates make controlled examples easier to recognize. This is exploratory validation.

**Decision** filters by estimated match score and historical median latency. Among the remaining models close to the top score, the policy selects the lowest historical median work. Ties prefer higher scores and lower time.

**Scoring** compares sets of result rows. Order, duplicates and logical errors hidden by the data can escape detection. Work units are approximate. No production savings have been established.""")
    st.markdown("**Out-of-fold Brier score** · lower means smaller probability errors across all tasks and models.")
    st.json(json.loads((b.OUT/"brier.json").read_text()))
    st.markdown("**Live logistic coefficients** · change in log odds per standard deviation, fitted on all examples. Correlated features complicate interpretation.")
    st.dataframe(pd.DataFrame(json.loads((b.OUT/"coefficients.json").read_text())),width="stretch")
'@ | Set-Content -Encoding utf8 -LiteralPath app.py
@'
import json
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from api import app
from router import select, features, FEATURES
import benchmark as b
from evaluate import replay, compare


class Tests(unittest.TestCase):
    def test_constraints_and_ties(self):
        self.assertEqual(select([.8,.83],[1,5],[1,1]),0)
        self.assertEqual(select([.8,.9],[1,5],[1,2]),1)
        self.assertEqual(select([.8,.9],[1,5],[1,2],limit=1.1),0)
        self.assertIsNone(select([.8,.9],[1,5],[1,2],floor=.95))
        self.assertIsNone(select([.8,.9],[1,5],[1,2],limit=.1))

    def test_no_target_features(self):
        q=dict(db_id="financial",question="Count loans")
        self.assertEqual(features(q),features(dict(q,difficulty="hard",SQL="SELECT 1",correct=True)))
        self.assertEqual(len(features(q)),len(FEATURES))

    def test_read_only(self):
        for sql in ["DELETE FROM loan","ATTACH 'file' AS t","PRAGMA table_info(loan)"]:
            with self.assertRaises(ValueError):
                b.execute("financial",sql)

    def test_paired(self):
        rows=json.loads((b.OUT/"replay.json").read_text("utf8"))
        self.assertEqual(len(set(r["question_id"] for r in rows)),143)
        self.assertEqual(sum(r["source"]=="BIRD" for r in rows),55)
        for r in rows:
            self.assertEqual(len(r["answers"]),len(rows[0]["answers"]))
            result=replay(r,"Logistic")["model"]
            for a in r["answers"]:
                a.update(seconds=100,work=5,correct=False,error="hidden")
            self.assertEqual(replay(r,"Logistic")["model"],result)
        self.assertTrue(all(x["Served"]==143 for x in compare(rows)))

    def test_api(self):
        with TestClient(app) as client:
            self.assertEqual(len(client.get("/health").json()["databases"]),11)
            q=dict(db_id="financial",question="How many loans?",floor=0)
            self.assertTrue(client.post("/route",json=q).json()["model"])
            self.assertEqual(client.post("/route",json=dict(q,db_id="../bad")).status_code,422)
            self.assertEqual(client.post("/route",json=dict(q,question=" ")).status_code,422)
            self.assertEqual(client.post("/route",json=dict(q,floor=1.1)).status_code,422)
            with patch("api.b.generate") as mock:
                self.assertIsNone(client.post("/generate",json=dict(q,limit=.001)).json()["model"])
                mock.assert_not_called()

    def test_dashboard(self):
        page=AppTest.from_file(str(b.ROOT/"app.py"),default_timeout=60).run()
        self.assertFalse(page.exception)
        self.assertEqual(len(page.tabs),5)
        page.radio[0].set_value("BIRD")
        page.slider[1].set_value(100)
        page.run()
        self.assertFalse(page.exception)
        self.assertEqual(page.metric[2].value,"55")
        page.radio[0].set_value("Controlled")
        page.slider[1].set_value(0)
        page.selectbox[0].set_value("Forest")
        page.run()
        self.assertFalse(page.exception)
        self.assertEqual(page.metric[2].value,"0")


if __name__=="__main__":
    unittest.main()
'@ | Set-Content -Encoding utf8 -LiteralPath test_project.py
@'
fastapi==0.138.1
httpx==0.28.1
numpy==1.26.4
pandas==2.2.2
plotly==6.5.2
pydantic==2.13.4
scikit-learn==1.5.0
streamlit==1.54.0
uvicorn==0.49.0
xgboost==2.0.3
lightgbm==4.6.0
joblib
scipy
'@ | Set-Content -Encoding utf8 -LiteralPath requirements.txt
New-Item -Type Directory -Force .streamlit | Out-Null
@'
[theme]
base = "light"
primaryColor = "#097d71"
backgroundColor = "#f8fbfc"
secondaryBackgroundColor = "#edf4f5"
textColor = "#143446"
[browser]
gatherUsageStats = false
[server]
headless = true
address = "127.0.0.1"
port = 8517
'@ | Set-Content -Encoding utf8 -LiteralPath .streamlit/config.toml
.\.venv\Scripts\python.exe -m unittest -v test_project *> results/tests.log
Get-Content results/tests.log -Tail 20
~~~~~

## Command 23

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
Get-Content results/tests.log -First 12
~~~~~

## Command 24

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
import json
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from api import app
from router import select, features, FEATURES
import benchmark as b
from evaluate import replay, compare


class Tests(unittest.TestCase):
    def test_constraints_and_ties(self):
        self.assertEqual(select([.8,.83],[1,5],[1,1]),0)
        self.assertEqual(select([.8,.9],[1,5],[1,2]),1)
        self.assertEqual(select([.8,.9],[1,5],[1,2],limit=1.1),0)
        self.assertIsNone(select([.8,.9],[1,5],[1,2],floor=.95))
        self.assertIsNone(select([.8,.9],[1,5],[1,2],limit=.1))

    def test_no_target_features(self):
        q=dict(db_id="financial",question="Count loans")
        self.assertEqual(features(q),features(dict(q,difficulty="hard",SQL="SELECT 1",correct=True)))
        self.assertEqual(len(features(q)),len(FEATURES))

    def test_read_only(self):
        for sql in ["DELETE FROM loan","ATTACH 'file' AS t","PRAGMA table_info(loan)"]:
            with self.assertRaises(ValueError):
                b.execute("financial",sql)

    def test_paired(self):
        rows=json.loads((b.OUT/"replay.json").read_text("utf8"))
        self.assertEqual(len(set(r["question_id"] for r in rows)),143)
        self.assertEqual(sum(r["source"]=="BIRD" for r in rows),55)
        for r in rows:
            self.assertEqual(len(r["answers"]),len(rows[0]["answers"]))
            result=replay(r,"Logistic")["model"]
            for a in r["answers"]:
                a.update(seconds=100,work=5,correct=False,error="hidden")
            self.assertEqual(replay(r,"Logistic")["model"],result)
        self.assertTrue(all(x["Served"]==143 for x in compare(rows)))

    def test_api(self):
        with TestClient(app) as client:
            self.assertEqual(len(client.get("/health").json()["databases"]),11)
            q=dict(db_id="financial",question="How many loans?",floor=0)
            self.assertTrue(client.post("/route",json=q).json()["model"])
            self.assertEqual(client.post("/route",json=dict(q,db_id="../bad")).status_code,422)
            self.assertEqual(client.post("/route",json=dict(q,question=" ")).status_code,422)
            self.assertEqual(client.post("/route",json=dict(q,floor=1.1)).status_code,422)
            with patch("api.b.generate") as mock:
                self.assertIsNone(client.post("/generate",json=dict(q,limit=.001)).json()["model"])
                mock.assert_not_called()

    def test_dashboard(self):
        page=AppTest.from_file(str(b.ROOT/"app.py"),default_timeout=60).run()
        self.assertFalse(page.exception)
        self.assertEqual(len(page.tabs),5)
        page.radio[0].set_value("BIRD")
        page.slider[1].set_value(100)
        page.run()
        self.assertFalse(page.exception)
        self.assertEqual(page.metric[2].value,"55")
        page.radio[0].set_value("Controlled")
        page.slider[1].set_value(0)
        page.sidebar.selectbox[0].set_value("Forest")
        page.run()
        self.assertFalse(page.exception)
        self.assertEqual(page.metric[2].value,"0")


if __name__=="__main__":
    unittest.main()
'@ | Set-Content -Encoding utf8 -LiteralPath test_project.py
@'
"""Loopback-only routing API. Only known local benchmark DBs can be selected."""
from contextlib import asynccontextmanager
from threading import Lock
import json
import os
import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
import benchmark as b
from router import decision, structure

b.HOST=os.getenv("OLLAMA_ENDPOINT",b.HOST)
lock=Lock()


@asynccontextmanager
async def lifespan(app):
    app.state.bundle=joblib.load(b.OUT/"router.joblib")
    yield


app=FastAPI(title="SQL routing lab",lifespan=lifespan)


class Request(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid",allow_inf_nan=False)
    db_id:str=Field(min_length=1,max_length=64)
    question:str=Field(min_length=3,max_length=800)
    evidence:str=Field(default="",max_length=300)
    tolerance:float=Field(default=.05,ge=0,le=1)
    floor:float=Field(default=.5,ge=0,le=1)
    limit:float=Field(default=0,ge=0,le=300)


@app.get("/health")
def health():
    return dict(status="ready",databases=app.state.bundle["dbs"],models=app.state.bundle["names"])


@app.post("/route")
def route(request:Request):
    bundle=app.state.bundle
    if request.db_id not in bundle["dbs"]:
        raise HTTPException(422,"Choose an indexed database")
    return decision(bundle,request.model_dump(),request.tolerance,request.floor,request.limit)


@app.post("/generate")
def generate(request:Request):
    result=route(request)
    model=result["model"]
    if not model:
        return result
    if not lock.acquire(blocking=False):
        raise HTTPException(429,"Local model busy. Try again shortly.")
    try:
        versions={x["name"]:x["digest"] for x in b.api("tags")["models"]}
        if versions.get(model)!=app.state.bundle["digests"][model]:
            raise HTTPException(409,"The selected model is unavailable or its digest changed.")
        out=b.generate(model,b.prompt(request.model_dump(),structure(request.db_id)))
        result.update(out)
        # No SQL execution from free text. Interactive mode returns a draft for review.
        return result
    except (OSError,RuntimeError,KeyError,ValueError) as err:
        raise HTTPException(503,"Local Ollama could not generate the draft. Check its status.") from err
    finally:
        lock.release()
'@ | Set-Content -Encoding utf8 -LiteralPath api.py
@'
param([switch]$Open)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path results/router.joblib) -or !(Test-Path results/replay.json)) {throw 'Train the router first.'}
function Test-RoutingService([string]$url) {
    try { return (Invoke-WebRequest $url -TimeoutSec 3).StatusCode -eq 200 }
    catch { return $false }
}
function Start-RoutingService([string]$name,[string]$url,[string[]]$arguments) {
    if (Test-RoutingService $url) {Write-Output "$name already responding at $url";return}
    $proc = Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -WorkingDirectory $PSScriptRoot -PassThru -RedirectStandardOutput "results/$name.out.log" -RedirectStandardError "results/$name.err.log"
    $proc.Id | Set-Content "results/$name.pid"
    for ($i=0;$i -lt 45;$i++) {
        if ($proc.HasExited) {throw "$name exited. See results/$name.err.log"}
        if (Test-RoutingService $url) {Write-Output "$name ready at $url";return}
        Start-Sleep -Seconds 1
    }
    throw "Timed out waiting for $name"
}
Start-RoutingService 'api' 'http://127.0.0.1:8765/health' @('-m','uvicorn','api:app','--host','127.0.0.1','--port','8765')
Start-RoutingService 'dashboard' 'http://127.0.0.1:8517/_stcore/health' @('-m','streamlit','run','app.py','--server.headless','true','--server.address','127.0.0.1','--server.port','8517')
if ($Open) { Start-Process 'http://127.0.0.1:8517' }
'@ | Set-Content -Encoding utf8 -LiteralPath start.ps1
@'
FROM python:3.11-slim
WORKDIR /lab
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py databases.lock.json ./
COPY .streamlit .streamlit
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0","--port","8765"]
'@ | Set-Content -Encoding utf8 -LiteralPath Dockerfile
@'
services:
  api:
    build: .
    environment:
      OLLAMA_ENDPOINT: http://host.docker.internal:11434
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - ./data:/lab/data:ro
      - ./results:/lab/results:ro
    ports:
      - "127.0.0.1:8765:8765"
  dashboard:
    build: .
    environment:
      ROUTER_API: http://api:8765
    command: ["python","-m","streamlit","run","app.py","--server.address","0.0.0.0","--server.port","8517"]
    volumes:
      - ./data:/lab/data:ro
      - ./results:/lab/results:ro
    ports:
      - "127.0.0.1:8517:8517"
    depends_on:
      - api
'@ | Set-Content -Encoding utf8 -LiteralPath compose.yaml
@'
*
!*.py
!requirements.txt
!databases.lock.json
!.streamlit
!.streamlit/config.toml
'@ | Set-Content -Encoding utf8 -LiteralPath .dockerignore
@'
.venv/
data/
__pycache__/
*.pyc
results/*.pid
results/*.log
results/*.joblib
.env
'@ | Set-Content -Encoding utf8 -LiteralPath .gitignore
docker compose config --quiet
.\.venv\Scripts\python.exe -m unittest -v test_project *> results/tests.log
Get-Content results/tests.log -Tail 20
~~~~~

## Command 25

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 26

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 27

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 28

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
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
'@ | Set-Content -Encoding utf8 -LiteralPath audit.py
@'
# Switchboard | Local SQL model routing

**Decision.** Given a question and SQLite schema, which local model should draft the query? Replay the measured answers before trusting a routing rule. Start with [the decision record](results/decision.md), [all policies](results/evaluation.md) and [the 55-question pilot](results/specialists.md).

## Run on Windows

This project uses Python 3.11 and local Ollama. The prepared workspace already has the data and fitted router. Run these commands from the project directory in PowerShell.

~~~powershell
.\start.ps1 -Open
~~~

The launcher starts FastAPI on [port 8765](http://127.0.0.1:8765/docs) and Streamlit on [port 8517](http://127.0.0.1:8517). It writes process IDs and logs in results. If the launcher is unavailable, run the services in separate terminals.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8765
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

**Policy replay** compares a held-out routing choice with the strongest fixed model on the displayed slice. A score floor or median latency gate can send requests to review. Look at coverage and total matches together. An all-review policy solves zero questions automatically.

**Model comparison** includes fixed models, the best training-fold model, the lowest training-fold median work, seeded random choice, a 15-word rule and four learned policies. All use full coverage for this table. **Inspect SQL** shows exactly what was generated. **Live router** uses the fitted logistic model and the sidebar thresholds. Drafts are returned for human review. Free-form SQL never runs against the database. Only approved public database identifiers are accepted.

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
- **Verification** uses leave-one-database-out predictions for offline decisions. The live model is refit on all 143 questions. Examples share templates across folds. The pilot informed design. There is no independent production test set. The historical V2 experiment is excluded from training.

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
'@ | Set-Content -Encoding utf8 -LiteralPath README.md
@'
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
function Invoke-RoutingCheck([string]$log, [string[]]$paramsList) {
    & $python @paramsList *> "results/$log.log"
    $result = $LASTEXITCODE
    Get-Content "results/$log.log" -Tail 6
    if ($result -ne 0) {throw "Failed $log"}
}
Invoke-RoutingCheck 'specialist_check' @('specialists.py')
Invoke-RoutingCheck 'fit' @('train.py')
Invoke-RoutingCheck 'audit' @('audit.py')
Invoke-RoutingCheck 'tests' @('-m','unittest','-v','test_project')
'@ | Set-Content -Encoding utf8 -LiteralPath validate.ps1
@'
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$health=Invoke-RestMethod 'http://127.0.0.1:8765/health'
if ($health.models.Count -ne 5) {throw 'Expected five models'}
$body=@{question='How many rows are in loan?';db_id='financial';tolerance=0.05;floor=0.5} | ConvertTo-Json
$preview=Invoke-RestMethod 'http://127.0.0.1:8765/route' -Method Post -ContentType application/json -Body $body
$draft=Invoke-RestMethod 'http://127.0.0.1:8765/generate' -Method Post -ContentType application/json -Body $body -TimeoutSec 260
if (!$draft.sql -or $draft.model -ne $preview.model) {throw 'Draft and preview inconsistent'}
$dashboard=Invoke-RestMethod 'http://127.0.0.1:8517/_stcore/health'
if ($dashboard -ne 'ok') {throw 'Dashboard health check failed'}
@{services=$health;preview=$preview;draft=$draft;streamlit=$dashboard} | ConvertTo-Json -Depth 8 | Set-Content results/smoke.json
$draft | Select-Object model,sql,seconds | Format-List
Write-Output "Streamlit health $dashboard"
'@ | Set-Content -Encoding utf8 -LiteralPath smoke.ps1
docker compose config --quiet
Write-Output "Compose exit $LASTEXITCODE"
Get-Content results/download.log -Tail 6
.\.venv\Scripts\python.exe -m compileall -q -x 'venv|weight_cache' .
~~~~~

## Command 29

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 30

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
~~~~~

## Command 31

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
Get-Content results/download.log -Tail 8
~~~~~

## Command 32

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content "$HOME/AppData/Local/Ollama/server.log" -Tail 5 | ForEach-Object { $_ -replace 'https://[^"]+', '<url>' }
Get-Content results/download.log -Tail 3
Get-Content results/workload_run.log -Tail 3
Get-Date
~~~~~

## Command 33

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/download.log -Tail 4
Get-ChildItem data/weight_cache/*.ranges | ForEach-Object { $_.Name.Substring(0,7); (Get-Content $_).Count }
Get-ChildItem results/*.jsonl | ForEach-Object { "$($_.Name) $((Get-Content $_).Count)" }
Get-Date
Get-Content results/workload_run.log -Tail 2
Get-Content results/specialist_sql7.jsonl -First 1
~~~~~

## Command 34

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
"""Expand command history with verbatim source bodies, including earlier revisions."""
import json
from pathlib import Path

def expand(token):
    src,_,version=token.partition("#")
    text=Path(src).read_text("utf8").strip()
    if src=="train.py":
        start=text.index('    work=matrix')
        text=text[:start]+'    work=matrix(lambda r:estimate(r["model"])*(r["input_tokens"]+r["output_tokens"]))\n'+text[text.index('    scores={'):]
        text=text.replace('np.nanmedian(observed','np.median(work').replace('work=float(work','work=int(work')
        text="\n".join(l for l in text.splitlines() if 'work[te]=np.where' not in l)
    if src=="test_project.py":
        text=text[:text.index("    def test_full_artifacts")]+text[text.index("    def test_api"):]
    if src=="app.py":
        text=text[:text.index('    missing=sum')]+text[text.index('    st.subheader("Where each model struggles")'):]
        text=text[:text.index('    if a["input_tokens"] is None:')]+text[text.index('        st.caption(f"{a[')+4:]
    if version=="draft":
        return text.replace("at least two records","at least two distinct {v} values").replace("COUNT(*) >= 2","COUNT(DISTINCT {v}) >= 2")
    if version=="early":
        return text.replace("import os","import sqlite3\nimport time").replace('b.HOST=os.getenv("OLLAMA_ENDPOINT",b.HOST)\n','')
    if version=="wrong_selector":
        return text.replace("page.sidebar.selectbox[0]","page.selectbox[0]")
    if version in ("initial","partial"):
        text=text.split('    import argparse')[0]+'    train()'
        if version=="initial":
            text=text[:text.index("    selected = dict")]+"    names=list(PREFIX.values())\n"+text[text.index("    rows=[]"):]
            text=text.replace("selected.items()","PREFIX.items()").replace("partial=False","").replace("load_runs(partial)","load_runs()")
    return text

import sys
import re
items=json.loads(sys.stdin.read())
if not items:
    raise ValueError("Pass the recorded PowerShell blocks as a JSON array on stdin")
out=["# Completion command record","","PowerShell 7 invocations in order. The environment starts each shell in burstgpt-capacity-planning. The project directory change is included. The log writer expands saved source bodies and restores earlier variants. Session polling adds no shell commands. This file is a history. Use README.md for reruns.",""]
for i,cmd in enumerate(items,1):
    cmd=re.sub(r"<<body:([^>]+)>>",lambda m:expand(m[1]),cmd)
    out.extend(["## Command "+str(i),"","~~~~~powershell",cmd,"~~~~~",""])
Path("RUNBOOK.md").write_text("\n".join(out),encoding="utf8")
'@ | Set-Content -Encoding utf8 -LiteralPath record_commands.py
@'
# Completion notes | 15 December 2026

## Operations and recovery

1. Reviewed the two interrupted downloads, pilot manifests, original scoring code, virtual environment and the Ollama inventory. Resumed in the sibling routing folder and left the original runs unchanged. The interrupted parallel downloader exited on DNS failures. No partially downloaded model was treated as ready.
2. The original bulk pip install timed out and then reported no FastAPI distribution. The sandbox Python launcher could not see the per-user interpreter. Found Python 3.11.6 and most libraries already installed at the user installation path. Created the project environment with system packages enabled, installed LightGBM 4.6.0 locally, then verified imports. [Original pip log](results/install.log). A fully isolated reinstall was not tested.
3. Confirmed HTTP 206 byte range support and GGUF headers on both official layers. [fetch_weights.py](fetch_weights.py) splits downloads into 4 MiB chunks. It validates Content-Range and length, retries failed chunks, journals completed offsets, verifies SHA-256 against the registry and posts the verified layer to Ollama on localhost before pulling the native manifest. Timeout, remote disconnect and short-read errors were retried. [Download log](results/download.log).
4. [workload.py](workload.py) verifies the 55 pilot prompt digest and question order, and preserves all the previous rows. The original 55 are never mixed into the reported 88 controlled matches. A draft reference returned no rows for student club income (ID 1063). Before generating any answers, revised the last template in every database to require two records per category instead of two distinct values. All 88 references then returned data. [Draft validation](results/workload.log) and [execution progress](results/workload_run.log).
5. Ran one Ollama model at a time, one warm-up, one generation per question, with unchanged V1 options. No RAG, manual repairs or answer retries. Generated observations are saved after each request. Database file hashes, model and prompt hashes guard against mixing configurations. Kept the original 15-second SQLite and 50,000-row limits.
6. Created the four-classifier evaluation, fixed and heuristic baselines, score thresholds and the work model. An early three-model check attempted to read missing 7B manifests because the partial flag was not wired into the command line. Corrected the entry point and verified 429 provisional outcomes. Never interpret the provisional log as the final report.
7. Created the FastAPI service and Streamlit UI. Live input is restricted to known database names. A low score or high expected time can trigger a manual review. The API only generates a SQL draft and checks model digests. It does not execute user-supplied SQL. TestClient warns about a future HTTP library change. A UI test initially targeted the database dropdown instead of the classifier. Corrected it to select the sidebar control and repeated all tests.
8. Added local startup, a validated Compose configuration, PowerShell validation and a live smoke test. Docker images were not built. Python modules compiled and Compose configuration parsing passed. The desktop launch uses local Python.
9. The command transcript covers completion in addition to [prior actions](ACTIONS.md), [the prior prompt experiment](EXPERIMENT.md), [its commands](COMMANDS.md), and [earlier recovery](PHASE_3_1.md). The history records file writes and command bodies, not an unredacted transcript of tool outputs. Machine-generated signed URLs are excluded. The PowerShell log generation itself is summarized to avoid recursion.

## Reproduction and evidence

See [README](README.md) for a clean setup and [RUNBOOK](RUNBOOK.md) for the command history. Follow the [decision record](results/decision.md) to the [raw paired predictions](results/predictions.csv). The pilot is unsuitable for automated deployment without stronger evidence. No claims of dollar savings are made.
'@ | Set-Content -Encoding utf8 -LiteralPath COMPLETION.md
Get-Content results/workload_run.log -Tail 3
Get-Content results/download.log -Tail 4
Get-Date
~~~~~

## Command 35

~~~~~powershell
Set-Location ../intelligent-llm-routing
.\.venv\Scripts\python.exe -B -c "import benchmark as b;print([(p.name,len(rs:=b.read_lines(p)),sum(r['correct'] for r in rs),sum('error' in r for r in rs)) for p in b.OUT.glob('*.jsonl') if p.name.startswith(('controlled_','specialist_'))])"
Get-Content results/download.log -Tail 3
Get-Content results/workload_run.log -Tail 2
Get-Date
~~~~~

## Command 36

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content "$HOME/AppData/Local/Ollama/server.log" -Tail 120 | Select-String 'error|fail|500 |panic|fatal' | Select-Object -Last 10 | ForEach-Object {$_.Line.substring(0,[math]::Min(220,$_.Line.Length))}
Get-Content results/workload_run.log -Tail 21
~~~~~

## Command 37

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
import workload as w,urllib.error
try:
    w.b.run(w.cases(),"controlled_sql7",model_names=("sqlcoder:7b",))
except urllib.error.HTTPError as e:
    print(e.read()[:300])
'@ | .\.venv\Scripts\python.exe -u -
~~~~~

## Command 38

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
from pathlib import Path
p=Path("benchmark.py")
s=p.read_text()
old='                res = generate(model, prompt_fn(row, structures[db]))'
assert old in s
s=s.replace("from urllib.request import Request, urlopen","from urllib.request import Request, urlopen\nfrom urllib.error import HTTPError")
s=s.replace(old,'''                started = time.perf_counter()
                try:
                    res = generate(model, prompt_fn(row, structures[db]))
                except HTTPError as e:
                    if e.code != 500 or b"token repeat limit reached" not in e.read():
                        raise
                    res = dict(sql="", seconds=round(time.perf_counter()-started,4), load_s=None,
                               input_tokens=None, output_tokens=None, stop="repeat_limit",
                               error="Ollama token repeat limit")''')
s=s.replace('                    predicted = execute(db, res["sql"])','                    if "error" in res:\n                        raise ValueError(res["error"])\n                    predicted = execute(db, res["sql"])')
p.write_text(s)
p=Path("train.py")
s=p.read_text().replace('work=matrix(lambda r:estimate(r["model"])*(r["input_tokens"]+r["output_tokens"]))','''work=matrix(lambda r:float(estimate(r["model"])*(r["input_tokens"]+r["output_tokens"]))
                if r["input_tokens"] is not None else np.nan)
    observed=work.copy()''')
s=s.replace('expected[te]=np.median(work[tr],axis=0)','expected[te]=np.nanmedian(observed[tr],axis=0)\n        work[te]=np.where(np.isnan(observed[te]), expected[te], observed[te])')
s=s.replace('cost=np.median(work,axis=0)','cost=np.nanmedian(observed,axis=0)')
p.write_text(s)
'@ | .\.venv\Scripts\python.exe -
if ($LASTEXITCODE -eq 0) { .\.venv\Scripts\python.exe -u workload.py --wait *> results/resumed.log
Get-Content results/resumed.log -Tail 6 }
~~~~~

## Command 39

~~~~~powershell
Set-Location ../intelligent-llm-routing
.\.venv\Scripts\python.exe -B -c "import benchmark as b;print([(p.name,len(rs:=b.read_lines(p)),sum(r['correct'] for r in rs),sum('error' in r for r in rs)) for p in b.OUT.glob('*.jsonl') if p.name.startswith(('controlled_','specialist_'))])"
Get-Content results/download.log -Tail 3
Get-Content results/resumed.log -Tail 2
Get-Date
~~~~~

## Command 40

~~~~~powershell
Set-Location ../intelligent-llm-routing
.\.venv\Scripts\python.exe -B -c "import benchmark as b;print([(p.name,len(rs:=b.read_lines(p)),sum(r['correct'] for r in rs),sum('error' in r for r in rs)) for p in b.OUT.glob('*.jsonl') if p.name.startswith(('controlled_','specialist_'))])"
Get-Content results/download.log -Tail 3
Get-Content results/resumed.log -Tail 2
Get-Date
Get-Content results/specialist_coder7.jsonl | Select-String '"correct": true' | ForEach-Object { ($_.Line | ConvertFrom-Json).question_id }
~~~~~

## Command 41

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
from pathlib import Path
p=Path("app.py")
s=p.read_text().replace("st.caption(f\"{a['seconds']:.2f} s", """if a["input_tokens"] is None:
        st.caption("Generation aborted. Token counts unavailable. Work estimated from the training fold.")
    else:
        st.caption(f"{a['seconds']:.2f} s""")
s=s.replace('st.subheader("Where each model struggles")','''missing=sum(a["input_tokens"] is None for r in group for a in r["answers"])
    if missing:
        st.caption(f"{missing} aborted generations had no token count. Their work uses the training-fold median for that model.")
    st.subheader("Where each model struggles")''')
p.write_text(s)
p=Path("test_project.py")
s=p.read_text().replace("    def test_api(self):",'''    def test_full_artifacts(self):
        import csv
        with (b.OUT/"predictions.csv").open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),715)
        self.assertEqual(len({(r["model"],r["question_id"]) for r in rows}),715)
        for row in rows:
            if row["input_tokens"]=="":
                self.assertIn("repeat limit",row["error"])
                self.assertEqual(float(row["work"]),float(row["predicted_work"]))

    def test_api(self):''')
p.write_text(s)
p=Path("train.py")
s=p.read_text().replace("work=int(work[i,j])","work=float(work[i,j])")
p.write_text(s)
'@ | .\.venv\Scripts\python.exe -
Get-Content results/resumed.log -Tail 3
~~~~~

## Command 42

~~~~~powershell
Set-Location ../intelligent-llm-routing
.\.venv\Scripts\python.exe -B -c "import benchmark as b;print([(p.name,len(rs:=b.read_lines(p)),sum(r['correct'] for r in rs),sum('error' in r for r in rs)) for p in b.OUT.glob('*.jsonl') if p.name.startswith(('controlled_','specialist_'))])"
Get-Content results/download.log -Tail 3
Get-Content results/resumed.log -Tail 2
Get-Date
Get-Content results/specialists.md -First 23
~~~~~

## Command 43

~~~~~powershell
Set-Location ../intelligent-llm-routing
$ErrorActionPreference='Stop'
.\validate.ps1
.\start.ps1
.\smoke.ps1
~~~~~

## Command 44

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/fit.log -Tail 4
Get-Content results/audit.log -Tail 4
Get-Content results/controlled_sql7.jsonl | Select-String 'repeat_limit' | Measure-Object | Select-Object Count
~~~~~

## Command 45

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-Content results/decision.md -First 28
Import-Csv results/sensitivity.csv | Where-Object { $_.slice -eq 'Combined' -and [int]$_.matches -ge 76 } | Format-Table
Get-Content results/smoke.json -First 14
~~~~~

## Command 46

~~~~~powershell
Set-Location ../intelligent-llm-routing
Import-Csv results/sensitivity.csv | Where-Object { $_.classifier -eq 'Forest' -and [double]$_.tolerance -le 0.05 } | Format-Table
Get-Content results/api.pid,results/dashboard.pid
Get-Content results/api.err.log -Tail 4
Get-Content results/dashboard.err.log -Tail 3
Get-Date
~~~~~

## Command 47

~~~~~powershell
Set-Location ../intelligent-llm-routing
Get-NetTCPConnection -LocalPort 8765,8517 -State Listen | Select-Object LocalPort,OwningProcess
Get-CimInstance Win32_Process -Filter 'ProcessId=14768 OR ParentProcessId=10968 OR ProcessId=18236 OR ProcessId=10968' | Select-Object ProcessId,ParentProcessId,CommandLine | Format-List
Invoke-RestMethod http://127.0.0.1:8765/health
Invoke-RestMethod http://127.0.0.1:8517/_stcore/health
~~~~~

## Follow-up command 1

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
from pathlib import Path

def edit(file, replacements):
    p=Path(file)
    s=p.read_text(encoding="utf8")
    for old,new in replacements:
        assert old in s,old
        s=s.replace(old,new)
    if p.suffix==".py":
        compile(s,file,"exec")
    p.write_text(s,encoding="utf8")

edit("train.py", [("fitted=[learner(DEFAULT).fit(x,y[:,j]) for j in range(k)]",
"""live={m:[learner(m).fit(x,y[:,j]) for j in range(k)] for m in METHODS}
    fitted=live[DEFAULT]"""),("models=fitted,digests","models=live,digests")])
edit("router.py",[("floor=.5, limit=0.):","floor=.5, limit=0., method=DEFAULT):"),('in bundle["models"]]','in bundle["models"][method]]'),('return dict(model=bundle','return dict(classifier=method,model=bundle')])
edit("api.py",[("import os","import os\nfrom typing import Literal"),
("    tolerance:float",'    classifier:Literal["Logistic","Forest","XGBoost","LightGBM"]="Logistic"\n    tolerance:float'),
("request.floor,request.limit)","request.floor,request.limit,request.classifier)")])
edit("app.py",[('"Replay classifier"','"Routing classifier"'),('"Score tolerance (points)",0,100,5,5','"Score tolerance (points)",0.0,100.0,5.0,2.5'),
("Live requests use the full-data logistic model with the sidebar gates and tolerance. Replay classifier and workload filters do not affect live requests.","Live requests use the selected classifier refit on all questions and the sidebar gates. Workload filters apply only to replay."),
("json=dict(db_id=database","json=dict(classifier=method,db_id=database"),
("    st.subheader(\"All policies at full coverage\")",'''    st.subheader("All policies at full coverage")
    st.caption("Explore Forest at 2.5 points with both gates off. This setting was identified after comparing the results. Compare the BIRD and Controlled slices before drawing conclusions.")''')])
edit("test_project.py",[('            self.assertTrue(client.post("/route",json=q).json()["model"])','''            self.assertTrue(client.post("/route",json=q).json()["model"])
            for method in ["Forest","LightGBM","XGBoost","Logistic"]:
                result=client.post("/route",json=dict(q,classifier=method,tolerance=.025)).json()
                self.assertEqual(result["classifier"],method)
                self.assertIn(result["model"],client.get("/health").json()["models"])
            self.assertEqual(client.post("/route",json=dict(q,classifier="bad")).status_code,422)''')])
edit("README.md",[("uses the fitted logistic model","uses the selected full-data classifier"),("The live model is refit on all 143 questions.","Each live classifier is refit on all 143 questions. Use the classifier field (Logistic, Forest, XGBoost, LightGBM) in either API route.")])
edit("specialists.py",[("would add {len(union)-best} matches over","would add {len(union)-best} to the match count over")])
'@ | .\.venv\Scripts\python.exe -
if ($LASTEXITCODE -ne 0) {throw 'Source edit failed'}
.\validate.ps1
if ($LASTEXITCODE -ne 0) {throw 'Validation failed'}
$server = Get-CimInstance Win32_Process -Filter 'ProcessId=14768'
if ($server -and $server.ParentProcessId -eq 18236 -and $server.CommandLine.Contains('uvicorn api:app --host 127.0.0.1 --port 8765') -and (Get-CimInstance Win32_Process -Filter 'ProcessId=18236').CommandLine.Contains($PWD.Path)) {
    Stop-Process -Id 14768
    Start-Sleep -Seconds 2
}
.\start.ps1
.\smoke.ps1
$body=@{question='How many rows are in loan?';db_id='financial';classifier='Forest';tolerance=0.025;floor=0} | ConvertTo-Json
Invoke-RestMethod 'http://127.0.0.1:8765/route' -Method Post -ContentType application/json -Body $body | Select-Object classifier,model
Select-String RUNBOOK.md -Pattern '<<body:' | ForEach-Object {$_.Line.Substring(0,[Math]::Min(140,$_.Line.Length))}
~~~~~

## Follow-up command 2

~~~~~powershell
Set-Location ../intelligent-llm-routing
@'
from streamlit.testing.v1 import AppTest
from pathlib import Path
import json
from evaluate import replay
page=AppTest.from_file("app.py",default_timeout=50).run()
page.sidebar.selectbox[0].set_value("Forest")
page.slider[0].set_value(2.5)
page.run()
assert not page.exception and page.metric[0].value=="77 / 143"
print([m.value for m in page.metric])
qs=json.loads(Path("results/replay.json").read_text(encoding="utf8"))
for source in ["BIRD","Controlled","Combined"]:
    rows=[q for q in qs if source=="Combined" or q["source"]==source]
    for t in [0,.025]:
        rr=[replay(r,"Forest",t) for r in rows]
        print(source,t,sum(a["correct"] for a in rr),sum(a["work"] for a in rr),sum(a["input_tokens"] is None for a in rr))
print("Matched pairs",sum(a["correct"] for r in qs for a in r["answers"]))
'@ | .\.venv\Scripts\python.exe -B -
Get-ChildItem data/weight_cache -File | Select-Object Name,Length
~~~~~

## Follow-up command 3

~~~~~powershell
Set-Location ../intelligent-llm-routing
$ErrorActionPreference='Stop'
foreach ($hash in '60e05f2100071479f596b964f89f510f057ce397ea22f2833a0cfe029bfc2463','bd9d5f911cb214dba65cc678b115d022b042da77507429bd24c5082262209a20') {
    $file=Join-Path $PWD "data/weight_cache/$hash"
    $installed=Join-Path $HOME ".ollama/models/blobs/sha256-$hash"
    if ((Get-FileHash -LiteralPath $installed -Algorithm SHA256).Hash -eq $hash -and (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -eq $hash) {
        Remove-Item -LiteralPath $file
        Remove-Item -LiteralPath "$file.ranges"
        Write-Output "Released verified duplicate $hash"
    }
}
~~~~~

## Documentation operations

The two log-generation calls wrote record_commands.py, COMPLETION.md and the JSON command blocks in results/commands_a.json and results/commands_b.json. They expanded both arrays with record_commands.py and verified the output. The final documentation call appended this section, updated COMPLETION.md and ACTIONS.md, wrote DECISION.md and checked the local endpoints and output counts. The first attempt to append the history hit a PowerShell parser error because it contained nested here-strings. Retried using a quoted string with escaped apostrophes. These file-writing wrappers are summarized to avoid including their own contents recursively.
