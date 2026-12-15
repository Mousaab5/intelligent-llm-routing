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
