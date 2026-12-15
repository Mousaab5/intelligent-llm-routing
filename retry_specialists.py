"""Resume two independent pulls. Score one model at a time using the original evaluator."""
import contextlib, datetime, hashlib, json, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import benchmark as b
from specialists import TARGETS, check_run

def log(*values):
    msg = " ".join(map(str,[datetime.datetime.now().astimezone().isoformat(timespec="seconds"),*values]))
    print(msg,flush=True)
    with (b.OUT/"retry.log").open("a",encoding="utf8") as f:
        print(msg,file=f)

def fetch(model):
    if model in {x['name'] for x in b.api('tags')['models']}:
        log(model,"already present")
        return model
    for attempt in range(1,4):
        try:
            log(model,"pull attempt",attempt)
            request=urllib.request.Request(b.HOST+"/api/pull",json.dumps(dict(model=model)).encode())
            last=0
            with urllib.request.urlopen(request,timeout=200) as response:
                for line in response:
                    d=json.loads(line)
                    if "error" in d:
                        raise RuntimeError(d["error"])
                    if time.time()-last>60 or d["status"]=="success":
                        log(model,d["status"],d.get("completed"),d.get("total"))
                        last=time.time()
            if model in {x['name'] for x in b.api('tags')['models']}:
                return model
        except Exception as e:
            log(model,type(e).__name__,str(e).split("https:")[0][:120],str(e).rsplit('"',1)[-1][:85] if 'no such host' in str(e) else '')
            if attempt<3:time.sleep(20)
    raise RuntimeError("Download failed for "+model)

if __name__=="__main__":
    data=b.load()
    base,_,_=check_run("pilot",b.prompt,{q["question_id"]:q for q in data})
    rows=b.select(data,5)
    assert base["ids"]==[r["question_id"] for r in rows]
    assert base["options"]==b.OPTIONS
    log("Verified pilot prompt digest, 55 IDs and generation settings",b.api("version"))
    failures=[]
    with ThreadPoolExecutor(2) as pool:
        jobs={pool.submit(fetch,m):k for k,m in TARGETS.items() if k!="coder3"}
        for job in as_completed(jobs):
            k=jobs[job]
            try:
                model=job.result()
                log("Scoring",model)
                name="specialist_"+k
                b.run(rows,name,model_names=(model,))
                rr=b.read_lines(b.OUT/(name+".jsonl"))
                assert [r["question_id"] for r in rr]==base["ids"]
                log(model,"matches",sum(r["correct"] for r in rr),"errors",sum("error" in r for r in rr))
            except Exception as e:
                failures.append(k)
                log(k,type(e).__name__,str(e).split("https:")[0][:120])
    if failures:sys.exit("Incomplete "+str(failures))
    subprocess.run([sys.executable,"specialists.py"],check=True)
    log("Report complete")
