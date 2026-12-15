"""Fetch BIRD questions and only the SQLite layer of each official DB image."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen, Request, HTTPRedirectHandler, build_opener
import hashlib
import json
import shutil
import tarfile
import tempfile
import time

DATA = Path(__file__).resolve().parent / "data"
REPO = "3036197201/bird-mini-dev-sqlite"
HF = "https://huggingface.co/datasets/birdsql/bird_mini_dev/resolve/main/"
QUESTIONS_SHA = "926af2a0d1b47e5d0d15a7aa8a34d4721007f4550a881555b6a89496b54a2606"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(db):
    dest = DATA / f"{db}.sqlite"
    if dest.exists() and db in lock and lock[db]["sha256"] == sha(dest):
        return db, lock[db]
    tag = lock[db]["tag"] if db in lock else next(
        t for t in tags if t.startswith("harbor-minidev1024-r1-" + db + "-"))
    def registry(path):
        req = Request("https://registry-1.docker.io/v2/" + REPO + "/" + path)
        req.add_unredirected_header("Authorization", "Bearer " + token)
        req.add_header("Accept", "application/vnd.docker.distribution.manifest.v2+json, "
                       "application/vnd.oci.image.manifest.v1+json, application/vnd.oci.image.index.v1+json")
        return urlopen(req, timeout=120)

    for attempt in range(3):
        try:
            manifest = json.load(registry("manifests/" + tag))
            if "manifests" in manifest:
                manifest = json.load(registry("manifests/" + manifest["manifests"][0]["digest"]))
            dig = manifest["layers"][-1]["digest"]
            if db in lock and dig != lock[db]["digest"]:
                raise ValueError("Unexpected layer for " + db)
            with tempfile.TemporaryDirectory(dir=DATA) as temp:
                layer = Path(temp) / "layer"
                with registry("blobs/" + dig) as src, layer.open("wb") as out:
                    shutil.copyfileobj(src, out)
                if "sha256:" + sha(layer) != dig:
                    raise ValueError("Incomplete download")
                with tarfile.open(layer) as tar:
                    files = [f for f in tar if f.isfile() and f.name.endswith((".sqlite", ".db"))]
                    if len(files) != 1:
                        raise ValueError(str(tar.getnames()[:10]))
                    tmp = Path(temp) / "db"
                    with tar.extractfile(files[0]) as src, tmp.open("wb") as out:
                        shutil.copyfileobj(src, out)
                    checksum = sha(tmp)
                    if db in lock and lock[db]["sha256"] != checksum:
                        raise ValueError("Database mismatch")
                    tmp.replace(dest)
            print(db, dest.stat().st_size, flush=True)
            return db, dict(tag=tag, digest=dig, sha256=checksum)
        except OSError as error:
            print(db, error, flush=True)
            if attempt == 2:
                raise
            time.sleep(3)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    questions = DATA / "questions.jsonl"
    if not questions.exists():
        questions.write_bytes(urlopen(HF + "data/mini_dev_sqlite.jsonl").read())
    if sha(questions) != QUESTIONS_SHA:
        raise ValueError("Expected the pinned version of BIRD Mini-Dev")
    dbs = sorted({json.loads(line)["db_id"] for line in questions.read_text("utf8").splitlines()})
    path = DATA.parent / "databases.lock.json"
    lock = json.loads(path.read_text()) if path.exists() else {}
    tags = [t["name"] for t in json.load(urlopen(
        "https://hub.docker.com/v2/repositories/" + REPO + "/tags/?page_size=100"))["results"]]
    token = json.load(urlopen("https://auth.docker.io/token?service=registry.docker.io&scope=repository:"
                              + REPO + ":pull"))["token"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = dict(pool.map(fetch, dbs))
    path.write_text(json.dumps(result, indent=2) + "\n")
