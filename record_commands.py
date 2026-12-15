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
