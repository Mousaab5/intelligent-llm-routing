"""Paired local BIRD Mini-Dev evaluation on Python 3.11+."""
from contextlib import closing
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import argparse
import hashlib
import json
import random
import re
import sqlite3
import time

from prepare import DATA, QUESTIONS_SHA, sha

ROOT = DATA.parent
OUT = ROOT / "results"
HOST = "http://127.0.0.1:11434"
MODELS = ("qwen2.5:3b", "qwen2.5:7b")
OPTIONS = dict(seed=42, temperature=0, num_ctx=8192, num_predict=384)
ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
           sqlite3.SQLITE_RECURSIVE}


def read_lines(path):
    return [json.loads(line) for line in path.read_text("utf8").splitlines()]


def load():
    path = DATA / "questions.jsonl"
    assert sha(path) == QUESTIONS_SHA
    rows = read_lines(path)
    assert len(rows) == 500 and len({r["question_id"] for r in rows}) == 500
    assert all(r["SQL"].strip() and r["question"].strip() for r in rows)
    lock = json.loads((ROOT / "databases.lock.json").read_text())
    assert set(lock) == {r["db_id"] for r in rows}
    for db, meta in lock.items():
        if sha(DATA / f"{db}.sqlite") != meta["sha256"]:
            raise ValueError(f"Database changed: {db}")
    return rows


def select(rows, per_db):
    if not per_db:
        return rows
    rng = random.Random(42)
    selected = []
    for db in sorted({r["db_id"] for r in rows}):
        group = [r for r in rows if r["db_id"] == db]
        rng.shuffle(group)
        first = {}
        for r in group:
            first.setdefault(r["difficulty"], r)
        chosen = list(first.values()) + [r for r in group if r not in first.values()]
        selected.extend(chosen[:per_db])
    return selected


def connect(db):
    return sqlite3.connect((DATA / f"{db}.sqlite").as_uri() + "?mode=ro&immutable=1", uri=True)


def schema(db):
    lines = []
    with closing(connect(db)) as conn:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' "
                              "AND name NOT LIKE 'sqlite_%' ORDER BY name")
        for (name,) in tables:
            cols = conn.execute("SELECT name, pk FROM pragma_table_info(?)", (name,))
            lines.append(name + "(" + ", ".join(c + (" PK" if pk else "") for c, pk in cols) + ")")
            for col, other, target in conn.execute(
                    'SELECT "from","table","to" FROM pragma_foreign_key_list(?)', (name,)):
                lines.append(f"  {col} -> {other}.{target}")
    return "\n".join(lines)


def authorize(action, a, b, *_):
    if action in ALLOWED and (b or "").lower() != "load_extension":
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def execute(db, sql, timeout=15):
    if not re.match(r"^\s*(SELECT|WITH)\b", sql, re.I):
        raise ValueError("Expected SELECT or WITH")
    with closing(connect(db)) as conn:
        conn.execute("PRAGMA query_only=ON")
        conn.set_authorizer(authorize)
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 8_000_000)
        deadline = time.monotonic() + timeout
        conn.set_progress_handler(lambda: time.monotonic() >= deadline, 5000)
        rows = conn.execute(sql).fetchmany(50001)
        if len(rows) > 50000:
            raise ValueError("Row limit")
        return set(rows)


def prompt(row, structure):
    return ("Write exactly one read-only SQLite SELECT query. Return only SQL, no explanation. "
            "Use only the listed tables and columns. Quote identifiers with spaces. "
            "Return only the requested columns in the order requested.\nSchema:\n" + structure +
            "\nQuestion: " + row["question"] + "\nEvidence: " + (row.get("evidence") or "") + "\nSQL:\n")


def api(endpoint, body=None):
    data = json.dumps(body).encode() if body else None
    req = Request(HOST + "/api/" + endpoint, data, {"Content-Type": "application/json"})
    with urlopen(req, timeout=240) as response:
        return json.load(response)


def generate(model, text):
    start = time.perf_counter()
    raw = api("generate", dict(model=model, prompt=text, options=OPTIONS,
                               stream=False, keep_alive="15m"))
    duration = time.perf_counter() - start
    sql = re.sub(r"^\x60{3}(?:sqlite|sql)?\s*|\s*\x60{3}$", "", raw["response"].strip(), flags=re.I).strip()
    if raw["prompt_eval_count"] + raw.get("eval_count", 0) >= OPTIONS["num_ctx"]:
        raise RuntimeError("Context limit reached, inspect prompt")
    return dict(sql=sql, seconds=round(duration, 4), load_s=raw.get("load_duration", 0)/1e9,
                input_tokens=raw["prompt_eval_count"], output_tokens=raw.get("eval_count", 0),
                stop=raw.get("done_reason"))


def audit(rows):
    path = OUT / "reference.jsonl"
    done = {r["question_id"]: r for r in read_lines(path)} if path.exists() else {}
    with path.open("a", encoding="utf8") as out:
        for r in rows:
            key, db = r["question_id"], r["db_id"]
            if key in done:
                continue
            result = dict(question_id=key, db_id=db, difficulty=r["difficulty"])
            try:
                result["unique_rows"] = len(execute(db, r["SQL"]))
            except (sqlite3.Error, ValueError) as e:
                result["error"] = str(e)
                print(key, e, flush=True)
            print(json.dumps(result), file=out, flush=True)
            done[key] = result
    return done


def run(rows, name, prompt_fn=prompt, model_names=MODELS):
    models = {m["name"]: m["digest"] for m in api("tags")["models"]}
    structures = {db: schema(db) for db in {r["db_id"] for r in rows}}
    meta = dict(models={m: models[m] for m in model_names}, options=OPTIONS,
                ollama=api("version")["version"], dataset=QUESTIONS_SHA,
                sqlite=sqlite3.sqlite_version, ids=[r["question_id"] for r in rows],
                prompts=hashlib.sha256(json.dumps([prompt_fn(r, structures[r["db_id"]])
                                                  for r in rows]).encode()).hexdigest())
    manifest = OUT / f"{name}.json"
    if manifest.exists() and json.loads(manifest.read_text()) != meta:
        raise ValueError("Configuration changed. Choose a new output name.")
    manifest.write_text(json.dumps(meta, indent=2) + "\n")
    path = OUT / f"{name}.jsonl"
    seen = {(r["model"], r["question_id"]) for r in read_lines(path)} if path.exists() else set()
    with path.open("a", encoding="utf8") as out:
        for model in model_names:
            pending = [r for r in rows if (model, r["question_id"]) not in seen]
            if not pending:
                continue
            generate(model, "Reply with OK.")
            for i, row in enumerate(pending, 1):
                key, db = row["question_id"], row["db_id"]
                gold = execute(db, row["SQL"])
                started = time.perf_counter()
                try:
                    res = generate(model, prompt_fn(row, structures[db]))
                except HTTPError as e:
                    if e.code != 500 or b"token repeat limit reached" not in e.read():
                        raise
                    res = dict(sql="", seconds=round(time.perf_counter()-started,4), load_s=None,
                               input_tokens=None, output_tokens=None, stop="repeat_limit",
                               error="Ollama token repeat limit")
                res.update(model=model, question_id=key, db_id=db, difficulty=row["difficulty"],
                           correct=False, gold_empty=not gold)
                try:
                    if "error" in res:
                        raise ValueError(res["error"])
                    predicted = execute(db, res["sql"])
                    res.update(correct=predicted == gold, unique_rows=len(predicted))
                except (sqlite3.Error, ValueError) as e:
                    res["error"] = str(e)
                print(json.dumps(res), file=out, flush=True)
                print(model, i, "/", len(pending), key, res["seconds"], res["correct"],
                      res.get("error", "")[:80], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-db", type=int, default=5, help="0 for all 500 questions")
    parser.add_argument("--name")
    parser.add_argument("--prompt", choices=["v1", "v2"], default="v1")
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    data = load()
    sample = select(data, args.per_db)
    prompt_fn = prompt
    if args.prompt == "v2":
        from prompt_v2 import prompt_v2
        prompt_fn = prompt_v2
        baseline = json.loads((OUT / "pilot.json").read_text())
        if baseline["ids"] != [r["question_id"] for r in sample]:
            raise ValueError("Expected the exact pilot sample in the same order")
    name = args.name or ("pilot_v2" if args.prompt == "v2" else "pilot")
    checks = audit(sample)
    if not args.audit_only:
        run([r for r in sample if "error" not in checks[r["question_id"]]], name, prompt_fn)
