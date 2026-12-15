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


def decision(bundle, q, tolerance=.05, floor=.5, limit=0., method=DEFAULT):
    x=np.array([features(q)])
    scores=[float(clf.predict_proba(x)[0,1]) for clf in bundle["models"][method]]
    cost=bundle["cost"]
    speed=bundle["latency"]
    i=select(scores,cost,speed,tolerance,floor,limit)
    return dict(classifier=method,model=bundle["names"][i] if i is not None else None,
                reason="No model cleared both gates. Send for review." if i is None else
                "Lowest median work within tolerance of the best eligible score.",
                candidates=[dict(model=m,score=p,work=w,seconds=s) for m,p,w,s in
                            zip(bundle["names"],scores,cost,speed)])
