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
